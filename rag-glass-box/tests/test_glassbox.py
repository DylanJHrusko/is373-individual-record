"""Run: python3 -m unittest discover -s tests -v   (no key or internet needed)"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fake_gemini  # noqa: E402
from glassbox.bm25 import BM25  # noqa: E402
from glassbox.chunking import Document, chunk_documents, clean_markdown  # noqa: E402
from glassbox.config import Settings  # noqa: E402
from glassbox.gemini import Gemini, GeminiError  # noqa: E402
from glassbox.graph import KnowledgeGraph, parse_triples
from glassbox.graph import normalize as normalize_name  # noqa: E402
from glassbox.pipeline import GlassBox, parse_citations, reciprocal_rank_fusion, verify_citations  # noqa: E402
from glassbox.store import Store  # noqa: E402
from glassbox.vectors import Projection, TfidfEmbedder, cosine, normalize  # noqa: E402
from glassbox import pipeline as _pipeline  # noqa: E402

# The live app now serves the Ship Log docs; these tests keep using the small fictional
# Harbor Club fixture (and its check-mode questions) from tests/fixtures/.
FIXTURES = Path(__file__).resolve().parent / "fixtures"
_pipeline.CORPORA = FIXTURES / "corpora"
_pipeline.DATA = FIXTURES

DOC = Document("events", "Events", "events.txt",
               "# Events\n\nThe Events Committee organizes monthly workshops.\n\n"
               "Visitors sign in at the welcome desk.\n\nNo date has been announced for the annual meeting.")


class Chunking(unittest.TestCase):
    def test_paragraph_ids_are_stable_and_traceable(self):
        a = chunk_documents([DOC], "paragraph", 20, 0)
        b = chunk_documents([DOC], "paragraph", 20, 0)
        self.assertEqual([c.id for c in a], [c.id for c in b])
        self.assertTrue(all(c.id.startswith("events#") for c in a))

    def test_small_paragraphs_are_glued_until_limit(self):
        big = chunk_documents([DOC], "paragraph", 200, 0)
        self.assertEqual(len(big), 1)

    def test_overlap_copies_previous_words(self):
        chunks = chunk_documents([DOC], "fixed", 20, 5)
        self.assertGreater(len(chunks), 1)
        self.assertEqual(chunks[1].overlap_words, 5)
        self.assertIn(" … ", chunks[1].text)

    def test_frontmatter_and_links_removed(self):
        text, title = clean_markdown("---\ntitle: Hello\n---\n\nSee [the docs](https://x.y/z).")
        self.assertEqual(title, "Hello")
        self.assertEqual(text, "See the docs.")


class Retrieval(unittest.TestCase):
    def test_bm25_prefers_exact_terms(self):
        bm = BM25(["welcome desk sign in", "monthly workshops committee", "annual meeting date"])
        self.assertEqual(bm.search("who runs the workshops?")[0]["index"], 1)
        self.assertEqual(bm.search("zebra"), [])

    def test_cosine_and_normalize(self):
        self.assertAlmostEqual(cosine(normalize([1, 0]), normalize([0.8, 0.6])), 0.8)
        self.assertAlmostEqual(cosine(normalize([1, 0]), normalize([0, 1])), 0.0)

    def test_tfidf_and_projection(self):
        texts = ["cats purr", "dogs bark loudly", "cats and dogs", "fees cost money"]
        emb = TfidfEmbedder(texts)
        vecs = [emb.embed(t) for t in texts]
        proj = Projection(vecs)
        self.assertEqual(len(proj.points), 4)
        self.assertEqual(len(proj.project(emb.embed("cats"))), 2)

    def test_rrf_rewards_agreement(self):
        fused = reciprocal_rank_fusion([{"index": 1, "score": .9}, {"index": 2, "score": .5}],
                                       [{"index": 2, "score": 9}, {"index": 3, "score": 4}], k=3)
        self.assertEqual(fused[0]["index"], 2)


class Citations(unittest.TestCase):
    def test_parse_handles_groups(self):
        self.assertEqual(parse_citations("A [events#1]. B [events#2, club#3]. [not a cite]"),
                         ["events#1", "events#2", "club#3"])

    def test_verify_flags_invented_and_unsent(self):
        chunks = chunk_documents([DOC], "paragraph", 10, 0)
        result = verify_citations(f"x [{chunks[0].id}] y [{chunks[1].id}] z [ghost#9]",
                                  chunks[:1], chunks, True)
        self.assertEqual([c["status"] for c in result["cited"]], ["retrieved", "not_sent", "invented"])

    def test_abstain_detected(self):
        self.assertTrue(verify_citations("I don't know based on these sources.", [], [], True)["abstained"])


class Graph(unittest.TestCase):
    TRIPLES = [
        {"subject": "Membership Committee", "relation": "reviews", "object": "membership applications", "chunk": "committee#1"},
        {"subject": "The secretary", "relation": "does not approve", "object": "membership applications", "chunk": "committee#1"},
        {"subject": "Secretary", "relation": "confirms receipt by", "object": "email", "chunk": "membership#1"},
        {"subject": "Events Committee", "relation": "organizes", "object": "monthly workshops", "chunk": "events#1"},
    ]

    def test_normalize_merges_variants(self):
        self.assertEqual(normalize_name("The Secretary"), normalize_name("secretary"))
        self.assertEqual(normalize_name("membership applications"), "membership application")

    def test_parse_rejects_unknown_chunks_and_junk(self):
        raw = '```json\n{"triples": [{"subject": "A B", "relation": "r", "object": "C", "chunk": "x#1"},' \
              '{"subject": "A", "relation": "r", "object": "C", "chunk": "nope#2"},' \
              '{"subject": "it", "relation": "r", "object": "C", "chunk": "x#1"}]}\n```'
        self.assertEqual(len(parse_triples(raw, {"x#1"})), 1)
        self.assertEqual(parse_triples("not json at all", {"x#1"}), [])

    def test_link_and_two_hop_traversal(self):
        g = KnowledgeGraph.from_triples(self.TRIPLES)
        seeds = [n for n, _ in g.link("Who approves membership applications?")]
        self.assertEqual(seeds, ["membership application"])
        res = g.retrieve(seeds, k=3)
        relations = {f["relation"] for f in res["facts"]}
        self.assertIn("does not approve", relations)           # 1 hop
        self.assertIn("confirms receipt by", relations)        # 2 hops: application → secretary → email
        self.assertEqual(res["chunks"][0][0], "committee#1")
        self.assertNotIn("events#1", [c for c, _ in res["chunks"]])   # not connected

    def test_partial_name_seed_dropped_when_longer_matches(self):
        g = KnowledgeGraph.from_triples(self.TRIPLES + [
            {"subject": "committee", "relation": "meets", "object": "monthly", "chunk": "events#1"}])
        seeds = [n for n, _ in g.link("What does the events committee do?")]
        self.assertEqual(seeds, ["event committee"])


class WithFakeGemini(unittest.TestCase):
    """End-to-end plumbing against tests/fake_gemini.py (shapes only — not real AI)."""

    @classmethod
    def setUpClass(cls):
        cls.server = fake_gemini.start(0)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}/v1beta/models/"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        fake_gemini.STATE.update(fail_next_429=0, require_nested=False, calls=[])
        self.tmp = tempfile.TemporaryDirectory()
        self.settings = Settings("fake", "gemini-embedding-001", "gemini-2.5-flash-lite", 768, 0, self.base)
        self.box = GlassBox(self.settings, Store(Path(self.tmp.name) / "t.sqlite"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_embed_and_nested_fallback(self):
        fake_gemini.STATE["require_nested"] = True
        g = Gemini(self.settings)
        vecs = g.embed_batch(["a", "b"], "RETRIEVAL_DOCUMENT")
        self.assertEqual(len(vecs), 2)
        self.assertEqual(len(vecs[0]), 768)
        self.assertAlmostEqual(cosine(vecs[0], vecs[0]), 1.0, places=5)
        self.assertTrue(g._nested_config)

    def test_bad_key_is_clear_error(self):
        g = Gemini(Settings("wrong", "m", "c", 768, 0, self.base))
        with self.assertRaises(GeminiError) as ctx:
            g.embed_batch(["x"], "RETRIEVAL_QUERY")
        self.assertEqual(ctx.exception.status, 403)

    def test_full_pipeline_with_retry_cache_and_replay(self):
        events = list(self.box.build("club"))
        self.assertTrue(events[-1]["status"]["gemini_ready"])
        # second build hits the embedding cache: no new embedding calls
        fake_gemini.STATE["calls"] = []
        list(self.box.build("club"))
        self.assertEqual(fake_gemini.STATE["calls"], [])

        fake_gemini.STATE["fail_next_429"] = 1          # first call is rate-limited
        evs = list(self.box.ask("Who organizes workshops?", k=3))
        kinds = [e.get("id") or e["type"] for e in evs]
        for stage in ("embed", "retrieve", "map", "prompt", "generate", "verify", "done"):
            self.assertIn(stage, kinds)
        self.assertTrue(any(e["type"] == "warn" and "retrying" in e["message"] for e in evs))
        self.assertIn("token", kinds)
        verify = next(e for e in evs if e.get("id") == "verify")
        self.assertEqual({c["status"] for c in verify["cited"]}, {"retrieved", "invented"})

        # Gemini goes away → retrieval falls back to TF-IDF, answer replays from cache
        self.box.gemini.s = Settings("fake", "gemini-embedding-001", "x", 768, 0, "http://127.0.0.1:9/")
        evs = list(self.box.ask("Who organizes workshops?", k=3))
        gen = next(e for e in evs if e.get("id") == "generate")
        emb = next(e for e in evs if e.get("id") == "embed")
        self.assertEqual(emb["backend"], "tfidf")
        self.assertTrue(gen["replayed"])

    def test_graph_build_and_graph_mode(self):
        events = list(self.box.build("club"))
        status = events[-1]["status"]
        self.assertTrue(status["graph_ready"])
        self.assertEqual(status["graph"]["edges"], 5)          # ghost#1 triple was rejected
        fake_gemini.STATE["calls"] = []
        list(self.box.build("club"))                            # triples are cached too
        self.assertFalse(any(c.endswith(":generateContent") for c in fake_gemini.STATE["calls"]))

        evs = list(self.box.ask("What does the Membership Committee review?", k=3, mode="graph"))
        graph = next(e for e in evs if e.get("id") == "graph")
        self.assertEqual(graph["seeds"], ["Membership Committee"])
        self.assertTrue(graph["used"])
        retrieve = next(e for e in evs if e.get("id") == "retrieve")
        self.assertEqual(len(retrieve["chosen"]), 3)
        prompt = next(e for e in evs if e.get("id") == "prompt")
        self.assertIn("FACTS FROM THE KNOWLEDGE GRAPH", prompt["user"])

    def test_check_mode(self):
        list(self.box.build("club"))
        rows = [e["row"] for e in self.box.run_check(k=3, pause=0) if e["type"] == "check_row"]
        self.assertEqual(len(rows), 6)
        president = rows[-1]
        self.assertTrue(president["expect_abstain"])
        self.assertEqual(president["verdict"], "pass")


if __name__ == "__main__":
    unittest.main()
