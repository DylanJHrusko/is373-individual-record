#!/usr/bin/env python3
"""Ship Log, phase 1: fetch the permitted source docs at pinned commits.

Downloads exactly the files listed in MANIFEST from GitHub (raw files at a fixed
commit, so the corpus is reproducible), plus each repo's license, and writes:

    data/corpora/shiplog/<source>/<path as in the repo>
    data/corpora/shiplog/<source>/LICENSE
    data/corpora/shiplog/manifest.json   (one row per page: id, path, official URL, words)

Standard library only. Run from rag-glass-box/:  python3 scripts/fetch_docs.py
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "corpora" / "shiplog"

SOURCES = {
    "k8s": {
        "repo": "kubernetes/website",
        "commit": "91e8a7cbcdccfc9139b4fcd967b16710e3fb7f50",
        "license": "CC-BY-4.0",
        "license_file": "LICENSE",
        "attribution": "Kubernetes Documentation, © The Kubernetes Authors",
        "prefix": "content/en/docs/",
        "url": "https://kubernetes.io/docs/",
    },
    "docker": {
        "repo": "docker/docs",
        "commit": "14f1c00e924943343abf574a45abe455d874d531",
        "license": "Apache-2.0",
        "license_file": "LICENSE",
        "attribution": "Docker Documentation, © Docker Inc.",
        "prefix": "content/manuals/",
        "url": "https://docs.docker.com/",
    },
    "traefik": {
        "repo": "traefik/traefik",
        "commit": "43b27758c5ffc5fd92f50652fa1bcb7a4d97cf2b",
        "license": "MIT",
        "license_file": "LICENSE.md",
        "attribution": "Traefik Documentation, © Traefik Labs",
        "prefix": "docs/content/",
        "url": "https://doc.traefik.io/traefik/",
    },
}

# Beginner core (decided Dec 8, 2026). Paths are relative to each source's prefix.
MANIFEST = {
    "k8s": [
        "concepts/overview/_index.md",
        "concepts/overview/components.md",
        "concepts/overview/kubectl.md",
        "concepts/overview/working-with-objects/_index.md",
        "concepts/overview/working-with-objects/labels.md",
        "concepts/overview/working-with-objects/namespaces.md",
        "concepts/architecture/_index.md",
        "concepts/architecture/nodes.md",
        "concepts/architecture/controller.md",
        "concepts/architecture/self-healing.md",
        "concepts/containers/_index.md",
        "concepts/containers/images.md",
        "concepts/workloads/pods/_index.md",
        "concepts/workloads/controllers/deployment.md",
        "concepts/workloads/controllers/replicaset.md",
        "concepts/services-networking/_index.md",
        "concepts/services-networking/service.md",
        "concepts/services-networking/ingress.md",
        "concepts/services-networking/ingress-controllers.md",
        "concepts/configuration/configmap.md",
        "concepts/configuration/secret.md",
        "tutorials/kubernetes-basics/_index.md",
        "tutorials/kubernetes-basics/create-cluster/cluster-intro.md",
        "tutorials/kubernetes-basics/deploy-app/deploy-intro.md",
        "tutorials/kubernetes-basics/explore/explore-intro.md",
        "tutorials/kubernetes-basics/expose/expose-intro.md",
        "tutorials/kubernetes-basics/scale/scale-intro.md",
        "tutorials/kubernetes-basics/update/update-intro.md",
    ],
    "docker": [
        "engine/_index.md",
        "build/concepts/overview.md",
        "build/concepts/dockerfile.md",
        "build/concepts/context.md",
        "engine/network/_index.md",
        "engine/network/drivers/bridge.md",
        "engine/storage/_index.md",
        "engine/storage/volumes.md",
        "engine/storage/bind-mounts.md",
        "compose/_index.md",
        "compose/intro/compose-application-model.md",
        "compose/intro/features-uses.md",
        "compose/how-tos/networking.md",
        "compose/how-tos/environment-variables/set-environment-variables.md",
        "compose/how-tos/startup-order.md",
    ],
    "traefik": [
        "getting-started/index.md",
        "getting-started/configuration-overview.md",
        "getting-started/docker.md",
        "getting-started/faq.md",
        "expose/overview.md",
        "expose/docker/basic.md",
        "expose/docker/advanced.md",
        "setup/docker.md",
        "reference/install-configuration/providers/docker.md",
        "reference/install-configuration/tls/certificate-resolvers/acme.md",
        "reference/routing-configuration/http/routing/rules-and-priority.md",
    ],
}

# Graph data only (phase 3): every Kubernetes glossary term file, not used as answer text.
GLOSSARY_DIR = "reference/glossary/"


def raw_url(src: dict, path: str) -> str:
    return f"https://raw.githubusercontent.com/{src['repo']}/{src['commit']}/{path}"


def fetch(url: str, attempts: int = 4) -> bytes:
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "shiplog-fetch/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001 - retry any network error
            if attempt == attempts - 1:
                raise RuntimeError(f"could not fetch {url}: {exc}") from None
            time.sleep(2 ** attempt)
    raise AssertionError("unreachable")


def page_url(src: dict, rel: str) -> str:
    """Official page URL for a doc path (Hugo/MkDocs: _index.md / index.md = the folder)."""
    stem = rel[:-3]
    for index in ("/_index", "_index", "/index", "index"):
        if stem.endswith(index):
            stem = stem[: -len(index)]
            break
    return src["url"] + (stem.strip("/") + "/" if stem.strip("/") else "")


def doc_id(source: str, rel: str) -> str:
    """Stable, unique, readable ID, e.g. k8s/workloads/controllers/deployment."""
    stem = rel[:-3]
    for index in ("/_index", "/index"):
        if stem.endswith(index):
            stem = stem[: -len(index)]
    if stem in ("_index", "index"):
        stem = "index"
    stem = stem.removeprefix("concepts/")
    return f"{source}/{stem}"


def glossary_files(src: dict) -> list[str]:
    api = f"https://api.github.com/repos/{src['repo']}/contents/{src['prefix']}{GLOSSARY_DIR}?ref={src['commit']}"
    listing = json.loads(fetch(api))
    return [item["name"] for item in listing if item["name"].endswith(".md") and item["name"] != "_index.md"]


def main() -> int:
    rows, total_words = [], 0
    for name, src in SOURCES.items():
        base = OUT / name
        base.mkdir(parents=True, exist_ok=True)
        (base / "LICENSE").write_bytes(fetch(raw_url(src, src["license_file"])))
        for rel in MANIFEST[name]:
            text = fetch(raw_url(src, src["prefix"] + rel)).decode("utf-8")
            dest = base / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, encoding="utf-8")
            words = len(text.split())
            total_words += words
            rows.append({"id": doc_id(name, rel), "source": name, "path": src["prefix"] + rel,
                         "file": f"{name}/{rel}", "url": page_url(src, rel), "words_raw": words})
            print(f"  {words:6d}  {doc_id(name, rel)}")
    gloss = SOURCES["k8s"]
    gdir = OUT / "k8s-glossary"
    gdir.mkdir(parents=True, exist_ok=True)
    names = glossary_files(gloss)
    for fname in names:
        (gdir / fname).write_bytes(fetch(raw_url(gloss, gloss["prefix"] + GLOSSARY_DIR + fname)))
    meta = {
        "fetched": time.strftime("%Y-%m-%d"),
        "sources": {k: {kk: v[kk] for kk in ("repo", "commit", "license", "attribution", "url")} for k, v in SOURCES.items()},
        "pages": rows,
        "glossary_terms": len(names),
        "total_words_raw": total_words,
    }
    (OUT / "manifest.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    ids = [r["id"] for r in rows]
    dupes = {i for i in ids if ids.count(i) > 1}
    print(f"\n{len(rows)} pages, {total_words} raw words, {len(names)} glossary terms")
    if dupes:
        print("DUPLICATE IDS:", sorted(dupes))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
