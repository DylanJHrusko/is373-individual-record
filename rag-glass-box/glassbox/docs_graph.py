"""Ship Log graph: built from the documentation's own structure, not from LLM guesses.

The course corpus graph was extracted by Gemini (it could miss or invent facts). For
the Kubernetes/Docker/Traefik docs the structure is already there:

  * TERMS: the 163 Kubernetes glossary terms, plus a short list of Docker and Traefik
    terms written for this project (EXTRA_TERMS below, because those docs have no glossary).
  * mentions:     page —mentions→ term       for the passages most ABOUT that term
                  (term in the section heading first, then how often it appears; at most
                  MAX_CHUNKS_PER_TERM per term, so common words like "container" don't flood it)
  * explained in: term —is explained in→ page   (the glossary's own "full_link")
  * links to:     page —links to→ page          (a real hyperlink, tied to the passage
                  that contains the link text)

Every fact keeps the chunk it came from, so graph answers can still be cited and checked.
Output is a list of triples for KnowledgeGraph.from_triples(), so retrieval and the
on-screen panel are unchanged.
"""
from __future__ import annotations

import math
import re
from collections import defaultdict

from .chunking import Chunk, Document
from .docs_import import GlossaryTerm

# Docker and Traefik concepts (their docs have no glossary). id: (display name, aliases)
EXTRA_TERMS: dict[str, tuple[str, list[str]]] = {
    "dockerfile": ("Dockerfile", ["Dockerfiles"]),
    "build-context": ("build context", []),
    "docker-compose": ("Docker Compose", ["Compose file", "compose.yaml", "docker compose"]),
    "bind-mount": ("bind mount", ["bind mounts"]),
    "bridge-network": ("bridge network", ["bridge networks", "bridge driver", "user-defined bridge"]),
    "published-port": ("published port", ["port publishing", "publish a port", "published ports"]),
    "environment-variable": ("environment variable", ["environment variables", "env var", "env file"]),
    "docker-network": ("Docker network", ["Docker networks", "container network"]),
    "reverse-proxy": ("reverse proxy", ["reverse proxies"]),
    "load-balancer": ("load balancer", ["load balancing", "load-balancing"]),
    "traefik-router": ("router", ["routers", "HTTP router"]),
    "entrypoint": ("entrypoint", ["entrypoints", "entry point", "entry points"]),
    "middleware": ("middleware", ["middlewares"]),
    "provider": ("provider", ["providers", "Docker provider"]),
    "certificate-resolver": ("certificate resolver", ["certificate resolvers", "certResolver"]),
    "acme": ("ACME", ["ACME protocol"]),
    "lets-encrypt": ("Let's Encrypt", ["LetsEncrypt", "Let’s Encrypt"]),
    "tls-certificate": ("TLS certificate", ["TLS certificates", "HTTPS", "SSL certificate"]),
    "routing-rule": ("routing rule", ["routing rules", "Host rule", "PathPrefix"]),
    "docker-label": ("Docker label", ["Docker labels", "container labels"]),
    "dns-name": ("DNS name", ["service discovery", "DNS resolution"]),
}

MAX_CHUNKS_PER_TERM = 10
MAX_TERMS_PER_CHUNK = 6
SKIP_TERMS = {"api-group", "app-container", "cluster", "controller", "object", "kubernetes-api"}  # too generic to help


def _term_pattern(names: list[str]) -> re.Pattern:
    alts = []
    for n in sorted({n for n in names if n}, key=len, reverse=True):
        esc = re.escape(n).replace(r"\ ", r"[\s-]+")
        alts.append(esc + (r"s?" if n[-1].isalpha() else ""))
    return re.compile(r"(?<![\w-])(?:" + "|".join(alts) + r")(?![\w-])", re.I)


def build_vocabulary(glossary: dict[str, GlossaryTerm]) -> dict[str, tuple[str, re.Pattern]]:
    vocab: dict[str, tuple[str, re.Pattern]] = {}
    for tid, term in glossary.items():
        if tid in SKIP_TERMS or len(term.title) < 3:
            continue
        vocab[tid] = (term.title, _term_pattern([term.title, *term.aka]))
    for tid, (name, aliases) in EXTRA_TERMS.items():
        vocab[tid] = (name, _term_pattern([name, *aliases]))
    return vocab


def _prose(text: str) -> str:
    return re.sub(r"```.*?```", " ", text, flags=re.S)       # don't count words inside code


def build_docs_triples(docs: list[Document], chunks: list[Chunk],
                       glossary: dict[str, GlossaryTerm]) -> list[dict]:
    vocab = build_vocabulary(glossary)
    doc_by_id = {d.id: d for d in docs}
    page_name = {d.id: d.title for d in docs}
    # disambiguate identical page titles across tools ("Volumes" could exist twice)
    seen: dict[str, int] = defaultdict(int)
    for d in docs:
        seen[d.title.lower()] += 1
    label = {"k8s": "Kubernetes", "docker": "Docker", "traefik": "Traefik"}
    for d in docs:
        if seen[d.title.lower()] > 1:
            page_name[d.id] = f"{d.title} ({label.get(d.source, d.source)})"
    chunks_by_doc: dict[str, list[Chunk]] = defaultdict(list)
    for c in chunks:
        chunks_by_doc[c.doc_id].append(c)

    triples: list[dict] = []

    # 1. mentions: score every (term, chunk) pair, keep each term's best chunks
    candidates: dict[str, list[tuple[float, Chunk]]] = defaultdict(list)
    for c in chunks:
        context, _, body = c.text.partition("\n\n")
        prose = _prose(body)
        tagged = set(doc_by_id[c.doc_id].terms) if c.doc_id in doc_by_id else set()
        for tid, (_, pat) in vocab.items():
            hits = len(pat.findall(prose))
            in_heading = bool(pat.search(context))
            if not hits and not in_heading:
                continue
            score = (3.0 if in_heading else 0.0) + min(hits, 5) + (1.0 if tid in tagged else 0.0)
            candidates[tid].append((score, c))
    per_chunk: dict[str, list[tuple[float, str]]] = defaultdict(list)
    for tid, scored in candidates.items():
        scored.sort(key=lambda x: (-x[0], x[1].id))
        for score, c in scored[:MAX_CHUNKS_PER_TERM]:
            per_chunk[c.id].append((score, tid))
    chunk_by_id = {c.id: c for c in chunks}
    for cid, terms in per_chunk.items():
        terms.sort(key=lambda x: -x[0])
        c = chunk_by_id[cid]
        for _, tid in terms[:MAX_TERMS_PER_CHUNK]:
            triples.append({"subject": page_name[c.doc_id], "relation": "mentions",
                            "object": vocab[tid][0], "chunk": cid})

    # 2. explained in: glossary full_link points at a page in the corpus
    url_to_doc = {d.url.rstrip("/").replace("https://kubernetes.io", ""): d.id for d in docs if d.source == "k8s"}
    for tid, term in glossary.items():
        target = url_to_doc.get(term.full_link.rstrip("/"))
        if not target or tid not in vocab:
            continue
        pat = vocab[tid][1]
        first = next((c for c in chunks_by_doc[target] if pat.search(c.text)), None) or chunks_by_doc[target][0]
        triples.append({"subject": term.title, "relation": "is explained in",
                        "object": page_name[target], "chunk": first.id})

    # 3. links to: a real hyperlink, tied to the passage containing its link text
    for d in docs:
        for target in d.links:
            if target not in page_name:
                continue
            anchors = [a for a in d.link_anchors.get(target, []) if len(a) > 2]
            where = next((c for c in chunks_by_doc[d.id]
                          if any(a.lower() in c.text.lower() for a in anchors)), None) \
                or chunks_by_doc[d.id][0]
            triples.append({"subject": page_name[d.id], "relation": "links to",
                            "object": page_name[target], "chunk": where.id})
    return triples


# ---------------------------------------------------------------- graph with exact term matching

from .graph import KnowledgeGraph, normalize  # noqa: E402


class DocsKnowledgeGraph(KnowledgeGraph):
    """Same traversal as KnowledgeGraph, but questions are matched to terms with the exact
    term patterns (aliases like "HTTPS" -> "TLS certificate", plurals), preferring the longest
    match, instead of loose word overlap. Page titles still match when named in full."""

    term_patterns: dict = None   # node key -> compiled pattern

    def link(self, question: str) -> list[tuple[str, float]]:
        spans = []
        for node, pat in (self.term_patterns or {}).items():
            if node not in self.adjacency:
                continue
            for m in pat.finditer(question):
                spans.append((m.start(), m.end(), node))
        # longest match wins: drop matches inside a longer match ("container" inside "init container")
        spans.sort(key=lambda s: (-(s[1] - s[0]), s[0]))
        taken: list[tuple[int, int]] = []
        seeds: list[tuple[str, float]] = []
        for start, end, node in spans:
            if any(start >= a and end <= b for a, b in taken) or any(node == n for n, _ in seeds):
                continue
            taken.append((start, end))
            seeds.append((node, 1.0 + 0.01 * len(node.split())))
        q = set(normalize(question).split())
        for node in self.names:                       # a page named in full ("Bridge network driver")
            words = node.split()
            if node not in (self.term_patterns or {}) and len(words) >= 2 and all(w in q for w in words) \
                    and all(node != n for n, _ in seeds):
                seeds.append((node, 0.9))
        return seeds[:6]

    # chunk id -> text (for re-ranking), node -> how many chunks mention it at all
    chunk_text: dict = None
    term_df: dict = None
    page_of: dict = None          # chunk id -> page node key

    def retrieve(self, seeds: list[str], k: int, max_hops: int = 2, max_edges: int = 14) -> dict:
        """Rank passages by the question's concepts they are about, weighting rare concepts higher
        (IDF), with a small bonus for pages linked to a seed's page. The facts panel still comes
        from the normal 2-hop traversal."""
        base = super().retrieve(seeds, k, max_hops, max_edges)
        if not seeds or not self.chunk_text:
            return base
        n = max(1, len(self.chunk_text))
        weight = {s: math.log(1 + n / (1 + (self.term_df or {}).get(s, 0))) for s in seeds}
        candidates: dict[str, float] = defaultdict(float)
        for s in seeds:
            for idx in self.adjacency.get(s, []):
                e = self.edges[idx]
                candidates[e.chunk] += 0.0          # every passage tied to a seed is a candidate
        seed_pages = {self.page_of.get(c) for c in candidates}
        for e in self.edges:                         # pages linked from/to a seed's page: small bonus
            if e.relation == "links to" and (e.source in seed_pages or e.target in seed_pages):
                candidates[e.chunk] += 0.15
        scored = []
        for cid, bonus in candidates.items():
            text = self.chunk_text.get(cid, "")
            heading = text.split("\n", 1)[0]              # "Page › Section" line
            hits = [s for s in seeds if self.term_patterns.get(s) is not None and self.term_patterns[s].search(text)]
            about = [s for s in hits if self.term_patterns[s].search(heading)]
            score = (sum(weight[s] for s in hits) + 0.75 * sum(weight[s] for s in about)) \
                * (1 + 0.5 * (len(hits) - 1)) + bonus
            if score > 0:
                scored.append((round(score, 3), cid))
        scored.sort(key=lambda x: (-x[0], x[1]))
        chosen = [(cid, sc) for sc, cid in scored[:k]]
        chosen_ids = {cid for cid, _ in chosen}
        seed_set = set(seeds)
        own = sorted((i for i, e in enumerate(self.edges) if e.chunk in chosen_ids),
                     key=lambda i: -((self.edges[i].source in seed_set) + (self.edges[i].target in seed_set)))
        facts = [{"source": self.edges[i].source, "target": self.edges[i].target,
                  "relation": self.edges[i].relation, "chunk": self.edges[i].chunk,
                  "text": self.edges[i].label(self.names),
                  "score": 1.0 + (self.edges[i].source in seed_set) + (self.edges[i].target in seed_set)} for i in own]
        facts += [f for f in base["facts"] if f["chunk"] not in chosen_ids]
        return {**base, "chunks": chosen, "facts": facts[:max_edges]}


def build_docs_graph(docs: list[Document], chunks: list[Chunk],
                     glossary: dict[str, GlossaryTerm]) -> DocsKnowledgeGraph:
    triples = build_docs_triples(docs, chunks, glossary)
    graph = DocsKnowledgeGraph.from_triples(triples)
    vocab = build_vocabulary(glossary)
    graph.term_patterns = {normalize(name): pat for name, pat in vocab.values()}
    graph.chunk_text = {c.id: c.text for c in chunks}
    graph.term_df = {normalize(name): sum(1 for c in chunks if pat.search(c.text)) for name, pat in vocab.values()}
    titles = {t["chunk"]: normalize(t["subject"]) for t in triples if t["relation"] in ("mentions", "links to")}
    graph.page_of = titles
    return graph
