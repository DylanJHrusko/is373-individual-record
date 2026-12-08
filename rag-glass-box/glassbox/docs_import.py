"""Ship Log import: turn real documentation pages into clean, traceable passages.

The course corpus was plain Markdown. The Kubernetes, Docker and Traefik docs are
written for static-site generators (Hugo and MkDocs), so before chunking we:

  * remove front matter, HTML comments and site markup (Hugo shortcodes,
    MkDocs/GitHub admonitions), keeping the human-readable text inside them;
  * record every link BEFORE removing it, resolved to a page in the corpus when
    possible. These links become knowledge-graph edges (phase 3);
  * record the Kubernetes glossary terms a page tags ({{< glossary_tooltip >}});
  * keep code blocks whole and give every chunk its page title and section heading,
    so a retrieved passage still makes sense on its own and cites its official URL.

Standard library only.
"""
from __future__ import annotations

import json
import posixpath
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from .chunking import Chunk, Document

# ---------------------------------------------------------------- data

@dataclass
class GlossaryTerm:
    id: str
    title: str
    short: str
    aka: list[str] = field(default_factory=list)
    full_link: str = ""


FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
FENCE = re.compile(r"^(\s*)(```+|~~~+)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
SHORTCODE = re.compile(r"\{\{[<%]\s*(/?)\s*([\w-]+)((?:[^}]|\}(?!\}))*?)\s*[>%]\}\}")
ATTR = re.compile(r'(\w+)\s*=\s*"([^"]*)"')
POS_ARG = re.compile(r'"([^"]*)"')
IMAGE = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
LINK = re.compile(r"\[((?:[^\[\]]|\[[^\]]*\])+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
REF_LINK_DEF = re.compile(r"^\s*\[[^\]]+\]:\s+\S+.*$")
HTML_TAG = re.compile(r"</?(?:a|span|div|p|br|em|strong|b|i|code|img|figure|figcaption|sup|sub|table|thead|tbody|tr|td|th|ul|ol|li|details|summary|center|small|kbd)\b[^>]*>", re.I)
GH_ADMONITION = re.compile(r"^(\s*)>\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*$", re.I)
MK_ADMONITION = re.compile(r'^(\s*)(!!!|\?\?\?\+?)\s*([\w-]+)(?:\s+"([^"]*)")?\s*$')
MK_TAB = re.compile(r'^(\s*)===\+?\s+"([^"]+)"\s*$')
ATTR_LIST = re.compile(r"\s*\{:\s*[^}]*\}")
CURRENT_VERSION = "\x01CURRENTVERSION\x01"
PROSE = "\x00"      # internal marker: this line is prose (safe to clean), not code
CALLOUT_NAMES = {"note": "Note", "caution": "Caution", "warning": "Warning", "alert": "Note",
                 "tip": "Tip", "important": "Important", "info": "Info", "example": "Example",
                 "danger": "Warning", "abstract": "Summary", "question": "Question"}


def _parse_frontmatter(raw: str) -> tuple[dict, str]:
    m = FRONTMATTER.match(raw)
    if not m:
        return {}, raw
    meta: dict = {}
    for line in m.group(1).splitlines():
        if re.match(r"^[A-Za-z_]+:", line):
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip().strip('"').strip("'")
    return meta, raw[m.end():]


def load_glossary(folder: Path) -> dict[str, GlossaryTerm]:
    terms: dict[str, GlossaryTerm] = {}
    if not folder.is_dir():
        return terms
    for path in sorted(folder.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        m = FRONTMATTER.match(raw)
        block = m.group(1) if m else ""
        meta, _ = _parse_frontmatter(raw)
        short = ""
        sm = re.search(r"^short_description:\s*>?-?\s*\n((?:[ \t]+.*\n?)+)", block, re.M)
        if sm:
            short = " ".join(line.strip() for line in sm.group(1).splitlines()).strip()
        elif meta.get("short_description") not in (None, "", ">", ">-"):
            short = meta["short_description"]
        aka = [a.strip("- ").strip() for a in re.findall(r"^aka:\s*\n((?:\s*-\s*.*\n?)+)", block, re.M)[0].splitlines()] \
            if re.search(r"^aka:\s*\n\s*-", block, re.M) else []
        tid = meta.get("id") or path.stem
        short = SHORTCODE.sub(lambda mm: _tooltip_text(mm, terms_seed={}), short)
        terms[tid] = GlossaryTerm(id=tid, title=meta.get("title", tid), short=short,
                                  aka=[a for a in aka if a], full_link=meta.get("full_link", ""))
    return terms


def _tooltip_text(m: re.Match, terms_seed: dict) -> str:
    attrs = dict(ATTR.findall(m.group(3)))
    return attrs.get("text") or attrs.get("term_id", "").replace("-", " ")


# ---------------------------------------------------------------- cleaning

def clean_page(raw: str, glossary: dict[str, GlossaryTerm] | None = None,
               pairs: list | None = None) -> tuple[str, str, list[str], list[str]]:
    """Return (title, cleaned_markdown, raw_link_targets, glossary_term_ids).

    If `pairs` is given, it is filled with (link text, href) so the graph can tie a
    link to the passage it appears in. Code blocks are copied through untouched.
    """
    glossary = glossary or {}
    meta, body = _parse_frontmatter(raw)
    title = meta.get("title", "")
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)

    links: list[str] = []
    terms: list[str] = []
    out: list[str] = []
    in_fence: str | None = None
    callout_indent: int | None = None   # MkDocs block: dedent following indented lines
    in_gh_callout = False

    def shortcode(m: re.Match) -> str:
        closing, name, args = m.group(1), m.group(2).lower(), m.group(3)
        attrs = dict(ATTR.findall(args))
        if closing:
            return ""
        if name == "glossary_tooltip":
            tid = attrs.get("term_id", "")
            if tid:
                terms.append(tid)
            return attrs.get("text") or (glossary[tid].title if tid in glossary else tid.replace("-", " "))
        if name == "glossary_definition":
            tid = attrs.get("term_id", "")
            if tid:
                terms.append(tid)
            term = glossary.get(tid)
            return f"{term.title}: {term.short}" if term and term.short else ""
        if name in CALLOUT_NAMES:
            label = attrs.get("title") or CALLOUT_NAMES[name]
            return f"**{label}:** "
        if name == "heading":
            pos = POS_ARG.findall(args)
            return pos[0].replace("-", " ").capitalize() if pos else ""
        if name == "feature-state":
            ver, state = attrs.get("for_k8s_version", ""), attrs.get("state", "")
            return f"(Feature state: Kubernetes {ver} [{state}])" if ver or state else ""
        if name == "code_sample":
            f = attrs.get("file", "")
            return f"(Example file: `{f}`)" if f else ""
        if name == "tab":
            return f"**{attrs.get('name', 'Tab')}:**"
        if name == "figure":
            text = attrs.get("alt") or attrs.get("caption") or ""
            return f"(Figure: {text})" if text else ""
        if name in ("param", "skew"):
            return "the current version"
        return ""   # tabs, grid, tutorials, api-reference, thirdparty-content, include, ...

    for line in body.splitlines():
        fence = FENCE.match(line)
        if in_fence is not None:
            out.append(line[callout_indent:] if callout_indent and line.startswith(" " * callout_indent) else line)
            if fence and fence.group(2)[0] == in_fence[0] and len(fence.group(2)) >= len(in_fence):
                in_fence = None
            continue
        if fence:
            in_fence = fence.group(2)
            out.append(line[callout_indent:] if callout_indent and line.startswith(" " * callout_indent) else line)
            continue

        # MkDocs admonitions / tabs: header line, then an indented body
        if callout_indent is not None:
            if line.strip() == "":
                out.append("")
                continue
            if line.startswith(" " * callout_indent):
                line = line[callout_indent:]
            else:
                callout_indent = None
        mk = MK_ADMONITION.match(line) or None
        tab = MK_TAB.match(line) or None
        if mk:
            kind, label = mk.group(3).lower(), mk.group(4)
            out.append(f"**{label or CALLOUT_NAMES.get(kind, kind.capitalize())}:**")
            callout_indent = len(mk.group(1)) + 4
            continue
        if tab:
            out.append(f"**{tab.group(2)}:**")
            callout_indent = len(tab.group(1)) + 4
            continue

        # GitHub-style "> [!NOTE]" admonitions (Docker docs)
        gh = GH_ADMONITION.match(line)
        if gh:
            out.append(f"{gh.group(1)}**{gh.group(2).capitalize()}:**")
            in_gh_callout = True
            continue
        if in_gh_callout:
            if line.lstrip().startswith(">"):
                indent = line[: len(line) - len(line.lstrip())]
                line = indent + line.lstrip()[1:].lstrip()
            else:
                in_gh_callout = False

        if REF_LINK_DEF.match(line) or line.strip().startswith("--8<--"):
            continue
        out.append(PROSE + line.rstrip())

    # Substitute links/shortcodes per run of prose lines, so markup that wraps across
    # lines is still caught. Code lines (no PROSE marker) are never touched.
    def link(m: re.Match) -> str:
        links.append(m.group(2))
        if pairs is not None:
            pairs.append((m.group(1), m.group(2)))
        return m.group(1)

    def clean_prose(run: list[str]) -> list[str]:
        joined = "\n".join(run)
        # version shortcodes can sit inside link URLs; use a space-free placeholder until links are parsed
        joined = re.sub(r"\{\{[<%]\s*(?:param|skew)\b[^}]*[>%]\}\}", CURRENT_VERSION, joined)
        joined = SHORTCODE.sub(shortcode, joined)
        joined = IMAGE.sub("", joined)
        joined = LINK.sub(link, joined)
        joined = HTML_TAG.sub("", joined)
        joined = ATTR_LIST.sub("", joined)
        joined = joined.replace(CURRENT_VERSION, "the current version")
        return [ln.rstrip() for ln in joined.split("\n")]

    final: list[str] = []
    run: list[str] = []
    for line in out:
        if line.startswith(PROSE):
            run.append(line[len(PROSE):])
            continue
        if run:
            final.extend(clean_prose(run)); run = []
        final.append(line)
    if run:
        final.extend(clean_prose(run))

    text = "\n".join(final)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not title:
        h = re.search(r"^#\s+(.+)$", text, re.M)
        title = h.group(1).strip() if h else ""
    return title, text, links, terms


# ---------------------------------------------------------------- links

def _norm_site_path(path: str) -> str:
    path = path.split("#", 1)[0].split("?", 1)[0]
    if path.endswith(".md"):
        path = path[:-3]
    for suffix in ("/_index", "/index"):
        if path.endswith(suffix):
            path = path[: -len(suffix)]
    if path in ("_index", "index"):
        path = ""
    path = posixpath.normpath("/" + path.lstrip("/")) if path else "/"
    return path.rstrip("/") + "/"


def resolve_link(href: str, page_url: str, page_file: str, source_root_url: str) -> str | None:
    """Resolve a link found on a page to an absolute official URL (or None for anchors)."""
    href = href.strip()
    if not href or href.startswith(("#", "mailto:")):
        return None
    root = urlparse(source_root_url)
    if href.startswith(("http://", "https://")):
        u = urlparse(href)
        return f"{u.scheme}://{u.netloc}{_norm_site_path(u.path)}"
    if href.startswith("/"):
        base = root.path.rstrip("/")
        # kubernetes.io and docs.docker.com links are already site-absolute;
        # Traefik's docs live under /traefik/
        path = href if not base or href.startswith(base + "/") or base == "/docs" else base + href
        if base == "/docs" and not href.startswith("/docs/"):
            path = href          # e.g. /blog/... on kubernetes.io
        return f"{root.scheme}://{root.netloc}{_norm_site_path(path)}"
    # relative link
    clean = href.split("#", 1)[0]
    if clean.endswith(".md") or clean.endswith(".md/"):
        target_file = posixpath.normpath(posixpath.join(posixpath.dirname(page_file), clean))
        return target_file      # resolved to a file path; mapped to a URL by the caller
    page_dir = urlparse(page_url).path
    return f"{root.scheme}://{root.netloc}{_norm_site_path(posixpath.join(page_dir, clean))}"


# ---------------------------------------------------------------- loading

def load_docs_corpus(folder: Path) -> tuple[list[Document], dict[str, GlossaryTerm]]:
    """Load a docs corpus described by folder/manifest.json (written by scripts/fetch_docs.py)."""
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    glossary = load_glossary(folder / "k8s-glossary")
    sources = manifest["sources"]

    by_url = {_norm_site_path(urlparse(p["url"]).path): p["id"] for p in manifest["pages"]}
    host_of = {name: urlparse(s["url"]).netloc for name, s in sources.items()}
    # repo file path (relative to the source folder) -> official URL, for relative .md links
    file_to_url = {p["file"]: p["url"] for p in manifest["pages"]}

    docs: list[Document] = []
    for page in manifest["pages"]:
        raw = (folder / page["file"]).read_text(encoding="utf-8")
        pairs: list = []
        title, text, raw_links, terms = clean_page(raw, glossary, pairs)
        anchor_of = {href: anchor for anchor, href in pairs}
        anchors: dict[str, list[str]] = {}
        src = sources[page["source"]]
        targets: list[str] = []
        external: list[str] = []
        for href in raw_links:
            resolved = resolve_link(href, page["url"], page["file"], src["url"])
            if not resolved:
                continue
            if not resolved.startswith("http"):          # relative .md file path
                url = file_to_url.get(resolved)
                if url is None:
                    rel_in_source = resolved.split("/", 1)[1] if "/" in resolved else resolved
                    url = src["url"] + _norm_site_path(rel_in_source).lstrip("/")
                resolved = url
            u = urlparse(resolved)
            key = _norm_site_path(u.path)
            target = by_url.get(key) if u.netloc in host_of.values() else None
            if target and target != page["id"]:
                if target not in targets:
                    targets.append(target)
                anchor = re.sub(r"[`*_]", "", anchor_of.get(href, "")).strip()
                if anchor and anchor not in anchors.setdefault(target, []):
                    anchors[target].append(anchor)
            elif not target and resolved not in external:
                external.append(resolved)
        docs.append(Document(id=page["id"], title=title or page["id"], filename=page["file"], text=text,
                             url=page["url"], source=page["source"], links=targets,
                             terms=list(dict.fromkeys(terms)), external_links=external,
                             link_anchors=anchors))
    return docs, glossary


# ---------------------------------------------------------------- chunking

def _blocks(lines: list[str]) -> list[str]:
    """Split a section into blocks: whole code fences, or blank-line separated paragraphs."""
    blocks, buf, fence = [], [], None
    for line in lines:
        f = FENCE.match(line)
        if fence is not None:
            buf.append(line)
            if f and f.group(2)[0] == fence[0] and len(f.group(2)) >= len(fence):
                blocks.append("\n".join(buf)); buf, fence = [], None
            continue
        if f:
            if buf:
                blocks.append("\n".join(buf)); buf = []
            fence = f.group(2)
            buf.append(line)
            continue
        if line.strip() == "":
            if buf:
                blocks.append("\n".join(buf)); buf = []
            continue
        buf.append(line)
    if buf:
        blocks.append("\n".join(buf))
    return [b for b in blocks if b.strip()]


def _split_big(block: str, max_words: int) -> list[str]:
    """A block bigger than max_words: code is cut on line boundaries (re-fenced), prose by sentences."""
    lines = block.split("\n")
    if FENCE.match(lines[0]):
        opener = lines[0].strip()
        closer = re.match(r"^\s*(`+|~+)", lines[0]).group(1)
        body = lines[1:-1] if len(lines) > 1 and FENCE.match(lines[-1]) else lines[1:]
        parts, cur, words = [], [], 0
        for ln in body:
            n = len(ln.split())
            if cur and words + n > max_words:
                parts.append("\n".join([opener, *cur, closer])); cur, words = [], 0
            cur.append(ln); words += n
        if cur:
            parts.append("\n".join([opener, *cur, closer]))
        return parts
    sentences = re.split(r"(?<=[.!?])\s+", block)
    parts, cur = [], []
    for s in sentences:
        if cur and len(" ".join(cur + [s]).split()) > max_words:
            parts.append(" ".join(cur)); cur = []
        if len(s.split()) > max_words:            # one giant "sentence": window it
            w = s.split()
            parts.extend(" ".join(w[i:i + max_words]) for i in range(0, len(w), max_words))
            continue
        cur.append(s)
    if cur:
        parts.append(" ".join(cur))
    return parts


def chunk_sections(doc: Document, max_words: int = 160) -> list[Chunk]:
    """Heading-aware chunks. Each chunk starts with 'Page title › Section' and never splits a code block."""
    sections: list[tuple[list[str], list[str]]] = []      # (heading path, lines)
    path: list[tuple[int, str]] = []
    cur: list[str] = []
    in_fence = None
    for line in doc.text.split("\n"):
        f = FENCE.match(line)
        if in_fence is None and not f:
            h = HEADING.match(line)
            if h:
                if cur:
                    sections.append(([t for _, t in path], cur)); cur = []
                level = len(h.group(1))
                path = [(lv, t) for lv, t in path if lv < level] + [(level, h.group(2).strip())]
                continue
        if f:
            in_fence = None if in_fence is not None and f.group(2)[0] == in_fence[0] else (in_fence or f.group(2))
        cur.append(line)
    if cur:
        sections.append(([t for _, t in path], cur))

    pieces: list[tuple[str, str]] = []                    # (context line, body)
    for heads, lines in sections:
        heads = [h for h in heads if h != doc.title]
        context = " › ".join([doc.title, *heads]) if heads else doc.title
        buf: list[str] = []
        words = 0
        for block in _blocks(lines):
            n = len(block.split())
            if n > max_words:
                if buf:
                    pieces.append((context, "\n\n".join(buf))); buf, words = [], 0
                pieces.extend((context, part) for part in _split_big(block, max_words))
                continue
            if buf and words + n > max_words:
                pieces.append((context, "\n\n".join(buf))); buf, words = [], 0
            buf.append(block); words += n
        if buf:
            pieces.append((context, "\n\n".join(buf)))

    # fold tiny tails (e.g. a lone heading sentence) into the previous chunk of the same section
    merged: list[tuple[str, str]] = []
    for context, body in pieces:
        if merged and merged[-1][0] == context and len(body.split()) < 25 \
                and len(merged[-1][1].split()) + len(body.split()) <= max_words * 1.25:
            merged[-1] = (context, merged[-1][1] + "\n\n" + body)
        else:
            merged.append((context, body))

    chunks = []
    for n, (context, body) in enumerate(merged, 1):
        text = f"{context}\n\n{body}"
        chunks.append(Chunk(id=f"{doc.id}#{n}", doc_id=doc.id, title=doc.title, ordinal=n,
                            text=text, words=len(body.split()), url=doc.url))
    return chunks
