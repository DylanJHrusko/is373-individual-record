"""Graph retrieval: facts as (subject) —relation→ (object), each tied to its chunk.

BUILD  Gemini reads chunks (about 8 per call) and writes down the facts it sees as
       triples, e.g.  Membership Committee —reviews→ membership applications [committee#1].
       Entities with the same normalized name become one node.
ASK    1. LINK:     find entities the question mentions ("membership applications")
       2. TRAVERSE: follow relationships up to 2 hops out from them (breadth-first)
       3. COLLECT:  the facts found, plus the chunks they came from (so citations still work)

Vectors answer "what text sounds like my question?"  Graphs answer "what is connected
to the things my question names?" — good for who/which/relationship questions.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict, deque
from dataclasses import dataclass, field

EXTRACT_SYSTEM = """You build a knowledge graph from source passages.
For each passage, list the concrete facts it states as triples.
Rules:
- subject and object are short noun phrases naming specific things: roles, groups, people,
  documents, tools, models, products, techniques, events or named concepts (2-5 words).
- relation is a short verb phrase (1-4 words), e.g. "reviews", "is coordinated by", "costs".
- Keep negations in the relation, e.g. "does not approve".
- Only facts stated in the passage. No opinions, no instructions, no generic filler.
- At most 6 triples per passage. Skip passages with no concrete facts.
- "chunk" must be the passage ID exactly as given in square brackets.
Return JSON only: {"triples": [{"subject": "...", "relation": "...", "object": "...", "chunk": "..."}]}"""

ARTICLES = {"the", "a", "an", "this", "that", "these", "those", "each", "every", "its", "their"}
WEAK = {"it", "they", "them", "you", "we", "i", "he", "she", "one", "user", "student", "students",
        "thing", "things", "example", "information", "text", "data"}


def normalize(name: str) -> str:
    words = re.sub(r"[^a-z0-9 ]+", " ", name.lower()).split()
    words = [w for w in words if w not in ARTICLES]
    words = [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in words]
    return " ".join(words)


def parse_triples(raw: str, valid_chunks: set[str]) -> list[dict]:
    """Defensive JSON parsing: the model's output is untrusted."""
    text = raw.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.S)
        if not match:
            return []
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError:
            return []
    items = data.get("triples", []) if isinstance(data, dict) else data if isinstance(data, list) else []
    out = []
    for t in items:
        if not isinstance(t, dict):
            continue
        s, r, o, c = (str(t.get(k, "")).strip() for k in ("subject", "relation", "object", "chunk"))
        c = c.strip("[]")
        if not (s and r and o) or c not in valid_chunks:
            continue
        if normalize(s) in WEAK or normalize(o) in WEAK or normalize(s) == normalize(o):
            continue
        out.append({"subject": s[:80], "relation": r[:60], "object": o[:80], "chunk": c})
    return out


@dataclass
class Edge:
    source: str      # node key
    relation: str
    target: str      # node key
    chunk: str

    def label(self, names: dict[str, str]) -> str:
        return f"{names[self.source]} —{self.relation}→ {names[self.target]}"


@dataclass
class KnowledgeGraph:
    names: dict[str, str] = field(default_factory=dict)          # node key -> display name
    edges: list[Edge] = field(default_factory=list)
    adjacency: dict[str, list[int]] = field(default_factory=lambda: defaultdict(list))

    @classmethod
    def from_triples(cls, triples: list[dict]) -> "KnowledgeGraph":
        g = cls()
        seen = set()
        for t in triples:
            s, o = normalize(t["subject"]), normalize(t["object"])
            if not s or not o:
                continue
            key = (s, t["relation"].lower(), o, t["chunk"])
            if key in seen:
                continue
            seen.add(key)
            g.names.setdefault(s, t["subject"])
            g.names.setdefault(o, t["object"])
            g.edges.append(Edge(s, t["relation"], o, t["chunk"]))
            idx = len(g.edges) - 1
            g.adjacency[s].append(idx)
            g.adjacency[o].append(idx)
        return g

    # ---------------------------------------------------------------- 1. LINK
    def link(self, question: str) -> list[tuple[str, float]]:
        """Which graph entities does the question mention? Returns (node, score)."""
        q = set(normalize(question).split())
        found = []
        for node in self.names:
            words = node.split()
            if not words:
                continue
            overlap = sum(1 for w in words if w in q)
            score = overlap / len(words)
            # whole-name match, or most of a multi-word name
            if score == 1.0 or (len(words) >= 2 and score >= 0.5 and overlap >= 2):
                found.append((node, score + 0.01 * len(words)))   # prefer longer, more specific names
        found.sort(key=lambda x: -x[1])
        # drop a seed that is just a piece of a longer seed ("committee" inside "events committee")
        seeds: list[tuple[str, float]] = []
        for node, score in found:
            if not any(node != other and f" {node} " in f" {other} " for other, _ in seeds):
                seeds.append((node, score))
        seeds = seeds[:5]
        # Simple entity resolution: "secretary" in the question should also reach the
        # "club secretary" node. Add up to 3 longer names that contain each seed.
        aliases = []
        for node, score in seeds:
            longer = [n for n in self.names if n != node and f" {node} " in f" {n} "
                      and len(n.split()) <= len(node.split()) + 2]
            longer.sort(key=lambda n: -len(self.adjacency[n]))
            aliases += [(n, score - 0.1) for n in longer[:3] if all(n != s for s, _ in seeds + aliases)]
        return seeds + aliases[:4]

    # ---------------------------------------------------------------- 2. TRAVERSE + 3. COLLECT
    def retrieve(self, seeds: list[str], k: int, max_hops: int = 2, max_edges: int = 14) -> dict:
        hop = {s: 0 for s in seeds}
        queue = deque(seeds)
        while queue:                                   # breadth-first search
            node = queue.popleft()
            if hop[node] >= max_hops:
                continue
            for idx in self.adjacency.get(node, []):
                e = self.edges[idx]
                other = e.target if e.source == node else e.source
                if other not in hop:
                    hop[other] = hop[node] + 1
                    queue.append(other)
        scored = []
        seed_set = set(seeds)
        for idx, e in enumerate(self.edges):
            if e.source in hop and e.target in hop:
                near = min(hop[e.source], hop[e.target])
                if near >= max_hops:
                    continue
                score = 1.0 / (1 + near) + (0.5 if e.source in seed_set and e.target in seed_set else 0)
                scored.append((score, idx))
        scored.sort(key=lambda x: -x[0])
        facts = scored[:max_edges]
        chunk_score: dict[str, float] = defaultdict(float)
        for score, idx in scored:
            chunk_score[self.edges[idx].chunk] += score
        chunks = sorted(chunk_score.items(), key=lambda x: -x[1])[:k]
        used_nodes = {n for _, i in facts for n in (self.edges[i].source, self.edges[i].target)}
        return {
            "chunks": chunks,
            "facts": [{"source": self.edges[i].source, "target": self.edges[i].target,
                       "relation": self.edges[i].relation, "chunk": self.edges[i].chunk,
                       "text": self.edges[i].label(self.names), "score": round(s, 3)} for s, i in facts],
            "nodes": [{"id": n, "name": self.names[n], "hop": hop[n], "seed": n in seed_set,
                       "degree": len(self.adjacency[n])} for n in sorted(used_nodes | seed_set, key=lambda n: hop[n])],
        }

    def entities_in_chunk(self, chunk_id: str) -> list[str]:
        return list(dict.fromkeys(n for e in self.edges if e.chunk == chunk_id for n in (e.source, e.target)))

    def stats(self) -> dict:
        top = sorted(self.names, key=lambda n: -len(self.adjacency[n]))[:8]
        return {"nodes": len(self.names), "edges": len(self.edges),
                "top": [{"name": self.names[n], "degree": len(self.adjacency[n])} for n in top]}
