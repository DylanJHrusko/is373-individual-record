#!/usr/bin/env python3
"""Ship Log (built on RAG Glass Box) — run `python3 app.py` and open http://localhost:8000

Commands:
  python3 app.py               start the web app (default)
  python3 app.py doctor        test your Gemini key: one embedding + one short answer
  python3 app.py ingest        pre-embed both document sets (do this the night before)
  python3 app.py ask "..."     run one question in the terminal, printing every stage

Standard library only: no pip install needed.
"""
from __future__ import annotations

import itertools
import json
import os
import mimetypes
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from glassbox.config import DATA, ROOT, get_settings
from glassbox.gemini import Gemini, GeminiError
from glassbox.pipeline import GlassBox
from glassbox.store import Store

STATIC = ROOT / "static"
settings = get_settings()
box = GlassBox(settings, Store(Path(os.environ.get("GLASSBOX_DB", DATA / "glassbox.sqlite"))))


HOST = os.environ.get("HOST", "127.0.0.1")   # the container sets 0.0.0.0; locally stay on loopback
def read_release() -> dict:
    """Which build is running. Read from release.json baked into the image (see Dockerfile);
    env vars are only a fallback, because an updater that recreates the container copies the
    old container's environment and would report a stale commit."""
    try:
        data = json.loads((ROOT / "release.json").read_text(encoding="utf-8"))
        return {"commit": str(data.get("commit", "local")), "built_at": str(data.get("built_at", "unavailable"))}
    except (OSError, ValueError):
        return {"commit": os.environ.get("COMMIT_SHA", "local"), "built_at": os.environ.get("BUILT_AT", "unavailable")}


RELEASE = read_release()

# Public hosting: limit the routes that spend Gemini quota, per client IP, per minute.
# 0 turns the limit off (the default for local use). /api/check asks 6 questions, so it costs 6.
RATE_LIMIT = int(os.environ.get("RATE_LIMIT_PER_MINUTE", "0"))
# Hosted mode: visitors may switch doc sets (cached, free) but not re-chunk, because new chunk
# settings mean new embedding calls on my key and would change the index for every visitor.
PUBLIC_MODE = os.environ.get("PUBLIC_MODE", "0") == "1"
DEFAULT_CHUNKING = ("section", 200, 0)
DEFAULT_CORPUS = "shiplog"
ROUTE_COST = {"/api/ask": 1, "/api/check": 6, "/api/index": 3}
_hits: dict[str, list[float]] = {}
_hits_lock = threading.Lock()


def rate_limited(client: str, cost: int, now: float | None = None) -> bool:
    """Sliding one-minute window. Returns True when this request would exceed the limit."""
    if RATE_LIMIT <= 0:
        return False
    now = time.monotonic() if now is None else now
    with _hits_lock:
        window = [t for t in _hits.get(client, []) if now - t < 60]
        if len(window) + cost > RATE_LIMIT:
            _hits[client] = window
            return True
        _hits[client] = window + [now] * cost
        if len(_hits) > 10_000:   # forget idle clients so memory stays bounded
            for key in [k for k, v in _hits.items() if not v or now - v[-1] >= 60]:
                _hits.pop(key, None)
        return False


def redact(text: str) -> str:
    """Last line of defense: the API key must never appear in anything sent to a browser."""
    return text.replace(settings.api_key, "[redacted]") if settings.api_key else text


def client_ip(handler: BaseHTTPRequestHandler) -> str:
    """Behind Traefik, the LAST X-Forwarded-For entry is the address Traefik itself saw.
    Earlier entries are whatever the client claimed, so trusting them would let anyone
    dodge the rate limit by sending a fake header."""
    forwarded = handler.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return handler.client_address[0]


def _int(q: dict, key: str, default: int) -> int:
    try:
        return int(q.get(key, [default])[0])
    except (TypeError, ValueError):
        return default


class Handler(BaseHTTPRequestHandler):
    server_version = "RAGGlassBox/1.0"

    def log_message(self, fmt, *args):  # quieter console
        if "/api/" in (args[0] if args else ""):
            sys.stderr.write("  " + (fmt % args) + "\n")

    # ---- plumbing ----
    def _json(self, data, status: int = 200):
        body = redact(json.dumps(data)).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _sse(self, events):
        """Server-Sent Events: push each pipeline event to the browser immediately."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        try:
            for ev in events:
                self.wfile.write(f"data: {redact(json.dumps(ev))}\n\n".encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            return  # browser navigated away
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            self.wfile.write(f"data: {redact(json.dumps({'type': 'error', 'message': str(exc)}))}\n\n".encode())
        self.wfile.write(b'data: {"type": "end"}\n\n')
        self.wfile.flush()

    def _static(self, rel: str):
        path = (STATIC / rel).resolve()
        if STATIC.resolve() not in path.parents or not path.is_file():
            self.send_error(404)
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    # ---- routes ----
    def do_GET(self):
        url = urlparse(self.path)
        q = parse_qs(url.query)
        corpus = q.get("corpus", [""])[0]
        strategy = q.get("strategy", [DEFAULT_CHUNKING[0]])[0]
        size, overlap = _int(q, "size", DEFAULT_CHUNKING[1]), _int(q, "overlap", 0)

        if url.path in ROUTE_COST:
            # Behind Traefik the real client is the first X-Forwarded-For address.
            if rate_limited(client_ip(self), ROUTE_COST[url.path]):
                self.send_response(429)
                self.send_header("Retry-After", "60")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return

        if url.path == "/":
            return self._static("index.html")
        if url.path == "/health":
            st = box.status()
            return self._json({"status": "ok" if box.state else "starting", **RELEASE,
                               "has_key": settings.has_key, "corpus": st.get("corpus"),
                               "chunks": st.get("chunk_count"), "gemini_ready": st.get("gemini_ready")})
        if url.path.startswith("/static/"):
            return self._static(url.path[len("/static/"):])
        if url.path == "/api/status":
            return self._json({**box.status(), "public": PUBLIC_MODE})
        if url.path == "/api/preview":
            if not corpus:
                return self._json({"error": "corpus required"}, 400)
            return self._json(box.preview(corpus, strategy, size, overlap))
        if url.path == "/api/index":
            if PUBLIC_MODE and (strategy, size, overlap) != DEFAULT_CHUNKING:
                note = {"type": "warn", "message": "Re-chunking is turned off on the hosted demo "
                        "(it would spend embedding quota and change the index for everyone). "
                        "Using the default settings. Run the app locally to try other chunk sizes."}
                strategy, size, overlap = DEFAULT_CHUNKING
                return self._sse(itertools.chain([note], box.build(corpus or DEFAULT_CORPUS, strategy, size, overlap)))
            return self._sse(box.build(corpus or DEFAULT_CORPUS, strategy, size, overlap))
        if url.path == "/api/ask":
            return self._sse(box.ask(
                q.get("q", [""])[0], _int(q, "k", 4), q.get("mode", ["vector"])[0],
                q.get("backend", ["gemini"])[0], q.get("rag", ["1"])[0] != "0"))
        if url.path == "/api/check":
            return self._sse(box.run_check(_int(q, "k", 4), q.get("mode", ["vector"])[0],
                                           q.get("backend", ["gemini"])[0]))
        self.send_error(404)


# ------------------------------------------------------------------ CLI commands

def print_events(events):
    for ev in events:
        kind = ev.get("type")
        if kind == "token":
            print(ev["text"], end="", flush=True)
        elif kind in ("progress", "warn", "error"):
            print(f"[{kind}] {ev['message']}")
        elif kind == "step":
            sid = ev["id"]
            if sid == "generate":
                print()
            summary = {k: v for k, v in ev.items() if k not in ("type", "preview", "lists", "user", "system", "answer")}
            print(f"── {sid.upper()} ── {json.dumps(summary)[:400]}")
            if sid == "retrieve":
                for name, cards in ev["lists"].items():
                    print(f"   {name:8s}: " + ", ".join(f"{c['id']}({c['score']})" for c in cards))
        elif kind == "ready":
            st = ev["status"]
            print(f"[ready] {st['corpus']}: {st['chunk_count']} chunks, Gemini vectors: {st['gemini_ready']}")


def doctor():
    print(f"Embedding model: {settings.embed_model} ({settings.embed_dim} dims)")
    print(f"Chat model:      {settings.chat_model}")
    if not settings.has_key:
        print("✗ GEMINI_API_KEY is not set. Copy .env.example to .env and paste your key.")
        return 1
    g = Gemini(settings)
    try:
        t = time.perf_counter()
        v = g.embed_batch(["Who organizes workshops?"], "RETRIEVAL_QUERY")[0]
        print(f"✓ Embedding OK: {len(v)} numbers in {int((time.perf_counter()-t)*1000)} ms. First five: {[round(x, 4) for x in v[:5]]}")
        if g._nested_config:
            print("  (API needed the embedContentConfig request shape — handled automatically)")
    except GeminiError as exc:
        print(f"✗ Embedding failed: {exc}")
        return 1
    try:
        t = time.perf_counter()
        print("✓ Generation: ", end="", flush=True)
        for piece in g.iter_stream(g.open_stream("Reply in one short sentence.", "Say hello to an IS373 class.")):
            if "text" in piece:
                print(piece["text"], end="", flush=True)
            else:
                print(f"\n  ({int((time.perf_counter()-t)*1000)} ms, usage={piece['usage']})")
    except GeminiError as exc:
        print(f"\n✗ Generation failed: {exc}")
        print("  Tip: set GEMINI_CHAT_MODEL in .env to a model your key can use.")
        return 1
    print("All good — run `python3 app.py ingest`, then `python3 app.py`.")
    return 0


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "serve"
    if cmd == "doctor":
        return doctor()
    if cmd == "ingest":
        for corpus in [c["id"] for c in box.corpora()]:
            print(f"\n== {corpus} ==")
            print_events(box.build(corpus, *DEFAULT_CHUNKING))
        return 0
    if cmd == "ask":
        print_events(box.build(DEFAULT_CORPUS if len(argv) < 4 else argv[3], *DEFAULT_CHUNKING))
        print_events(box.ask(argv[2] if len(argv) > 2 else "What is chunking?"))
        return 0
    if cmd != "serve":
        print(__doc__)
        return 2

    # Serve right away and build in the background: a first import on a fresh server can take
    # minutes (free-tier pacing), and /health should answer "starting" meanwhile, not time out.
    print("Building the index in the background…")
    threading.Thread(target=lambda: print_events(box.build(DEFAULT_CORPUS, *DEFAULT_CHUNKING)), daemon=True).start()
    server = ThreadingHTTPServer((HOST, settings.port), Handler)
    server.daemon_threads = True
    print(f"\n  Ship Log running →  http://localhost:{settings.port}\n  (Ctrl+C to stop)\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
