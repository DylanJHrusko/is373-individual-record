"""Ship Log phase 3: the graph built from doc links, glossary terms and the extra term list."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from glassbox import pipeline  # noqa: E402
from glassbox.chunking import Chunk, Document, chunk_documents  # noqa: E402
from glassbox.config import Settings  # noqa: E402
from glassbox.docs_graph import build_docs_graph, build_docs_triples  # noqa: E402
from glassbox.docs_import import GlossaryTerm, load_docs_corpus  # noqa: E402
from glassbox.store import Store  # noqa: E402

SHIPLOG = Path(__file__).resolve().parent.parent / "data" / "corpora" / "shiplog"


class SmallGraph(unittest.TestCase):
    def setUp(self):
        self.glossary = {"pod": GlossaryTerm("pod", "Pod", "A set of containers.", [], "/docs/pods"),
                         "container": GlossaryTerm("container", "Container", "A packaged process.")}
        self.docs = [
            Document(id="k8s/pods", title="Pods", filename="p.md", text="", url="https://kubernetes.io/docs/pods/",
                     source="k8s", links=["traefik/https"], terms=["pod"],
                     link_anchors={"traefik/https": ["serve over HTTPS"]}),
            Document(id="traefik/https", title="HTTPS with Traefik", filename="t.md", text="",
                     url="https://doc.traefik.io/traefik/https/", source="traefik"),
        ]
        self.chunks = [
            Chunk("k8s/pods#1", "k8s/pods", "Pods", 1, "Pods\n\nA Pod runs one or more containers.", 7),
            Chunk("k8s/pods#2", "k8s/pods", "Pods", 2, "Pods › Exposing\n\nYou can serve over HTTPS later.", 6),
            Chunk("traefik/https#1", "traefik/https", "HTTPS with Traefik", 1,
                  "HTTPS with Traefik › Let's Encrypt\n\nTraefik gets a TLS certificate from Let's Encrypt.", 9),
        ]

    def test_link_edge_is_tied_to_the_passage_with_the_link_text(self):
        triples = build_docs_triples(self.docs, self.chunks, self.glossary)
        link = [t for t in triples if t["relation"] == "links to"]
        self.assertEqual(link, [{"subject": "Pods", "relation": "links to", "object": "HTTPS with Traefik",
                                 "chunk": "k8s/pods#2"}])

    def test_glossary_full_link_gives_explained_in(self):
        self.docs[0].url = "https://kubernetes.io/docs/pods"
        triples = build_docs_triples(self.docs, self.chunks, self.glossary)
        self.assertIn({"subject": "Pod", "relation": "is explained in", "object": "Pods", "chunk": "k8s/pods#1"},
                      triples)

    def test_extra_terms_and_aliases_reach_traefik(self):
        g = build_docs_graph(self.docs, self.chunks, self.glossary)
        names = [g.names[n] for n, _ in g.link("How do I get HTTPS from Let's Encrypt?")]
        self.assertIn("Let's Encrypt", names)
        self.assertIn("TLS certificate", names)          # "HTTPS" is an alias
        self.assertEqual([c for c, _ in g.retrieve([n for n, _ in g.link("Let's Encrypt HTTPS")], 2)["chunks"]][0],
                         "traefik/https#1")

    def test_every_fact_cites_a_real_chunk(self):
        ids = {c.id for c in self.chunks}
        for t in build_docs_triples(self.docs, self.chunks, self.glossary):
            self.assertIn(t["chunk"], ids)


@unittest.skipUnless((SHIPLOG / "manifest.json").exists(), "Ship Log sources not fetched")
class RealGraph(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs, cls.glossary = load_docs_corpus(SHIPLOG)
        cls.chunks = chunk_documents(cls.docs, "section", 200)
        cls.g = build_docs_graph(cls.docs, cls.chunks, cls.glossary)

    def top(self, q, k=4):
        return [c for c, _ in self.g.retrieve([n for n, _ in self.g.link(q)], k)["chunks"]]

    def test_longest_match_wins(self):
        names = [self.g.names[n] for n, _ in self.g.link("my containers on a bridge network")]
        self.assertIn("bridge network", names)
        self.assertNotIn("Init Container", names)

    def test_cross_tool_questions_reach_the_right_tool(self):
        self.assertTrue(all(c.startswith("docker/engine/network") for c in
                            self.top("Why can't my two containers reach each other on a bridge network?")))
        self.assertTrue(self.top("How does Traefik get a Let's Encrypt certificate?")[0].startswith("traefik/"))
        self.assertTrue(self.top("How do I pass environment variables to a service in Docker Compose?")[0]
                        .startswith("docker/compose/how-tos/environment-variables"))

    def test_question_with_no_known_concepts_gets_no_seeds(self):
        self.assertEqual(self.g.link("How much does it cost on DigitalOcean?"), [])

    def test_graph_connects_more_than_one_tool(self):
        tools = {}
        for e in self.g.edges:
            if e.relation == "mentions":
                tools.setdefault(e.target, set()).add(e.chunk.split("/")[0])
        self.assertGreaterEqual(sum(1 for v in tools.values() if len(v) > 1), 10)


@unittest.skipUnless((SHIPLOG / "manifest.json").exists(), "Ship Log sources not fetched")
class OfflinePipelineBuild(unittest.TestCase):
    """The real pipeline builds the docs corpus with no API key: keyword + TF-IDF + docs graph."""

    def test_build_and_graph_retrieval_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            corpora = Path(tmp) / "corpora"
            corpora.mkdir()
            (corpora / "shiplog").symlink_to(SHIPLOG)
            old = pipeline.CORPORA
            pipeline.CORPORA = corpora
            try:
                box = pipeline.GlassBox(Settings("", "gemini-embedding-001", "x", 768, 0), Store(Path(tmp) / "t.sqlite"))
                events = list(box.build("shiplog", "section", 200))
                self.assertEqual(events[-1]["type"], "ready")
                self.assertTrue(any("doc links and glossary" in e.get("message", "") for e in events))
                status = events[-1]["status"]
                self.assertTrue(status["graph_ready"])
                ask = list(box.ask("How does Traefik get a Let's Encrypt certificate?", 4, "graph", "tfidf", True))
                retrieve = next(e for e in ask if e.get("id") == "retrieve")
                self.assertTrue(retrieve["chosen"][0].startswith("traefik/"))
            finally:
                pipeline.CORPORA = old


class DocsCitations(unittest.TestCase):
    def test_docs_ids_with_slashes_are_recognized_as_citations(self):
        from glassbox.pipeline import parse_citations
        self.assertEqual(parse_citations("25% [k8s/workloads/controllers/deployment#11]. See [docker/engine#1, traefik/setup/docker#2]."),
                         ["k8s/workloads/controllers/deployment#11", "docker/engine#1", "traefik/setup/docker#2"])


if __name__ == "__main__":
    unittest.main()
