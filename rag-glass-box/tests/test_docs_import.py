"""Ship Log phase 2: the docs-aware import (cleaning, links, glossary terms, chunking)."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from glassbox.chunking import Document, chunk_documents, load_documents  # noqa: E402
from glassbox.docs_import import GlossaryTerm, chunk_sections, clean_page, resolve_link  # noqa: E402

SHIPLOG = Path(__file__).resolve().parent.parent / "data" / "sources" / "shiplog"
GLOSSARY = {"pod": GlossaryTerm("pod", "Pod", "A Pod represents a set of running containers in your cluster."),
            "deployment": GlossaryTerm("deployment", "Deployment", "Manages a replicated application.")}


class CleanPage(unittest.TestCase):
    def test_front_matter_title_and_comments_removed(self):
        title, text, _, _ = clean_page("---\ntitle: Pods\nweight: 10\n---\n<!-- overview -->\nHello.\n")
        self.assertEqual(title, "Pods")
        self.assertEqual(text, "Hello.")

    def test_glossary_tooltip_keeps_text_and_records_term(self):
        _, text, _, terms = clean_page('Run a {{< glossary_tooltip text="Pod" term_id="pod" >}} now.', GLOSSARY)
        self.assertEqual(text, "Run a Pod now.")
        self.assertEqual(terms, ["pod"])

    def test_tooltip_without_text_uses_glossary_title(self):
        _, text, _, terms = clean_page('Managed by a {{< glossary_tooltip term_id="deployment" >}}.', GLOSSARY)
        self.assertEqual(text, "Managed by a Deployment.")
        self.assertEqual(terms, ["deployment"])

    def test_glossary_definition_expands_to_real_text(self):
        _, text, _, _ = clean_page('{{< glossary_definition term_id="pod" length="short" >}}', GLOSSARY)
        self.assertIn("A Pod represents a set of running containers", text)

    def test_note_shortcode_becomes_label(self):
        _, text, _, _ = clean_page("{{< note >}}\nUse labels.\n{{< /note >}}")
        self.assertIn("**Note:**", text)
        self.assertIn("Use labels.", text)
        self.assertNotIn("{{", text)

    def test_mkdocs_admonition_is_dedented(self):
        _, text, _, _ = clean_page('!!! info "Dedicated service"\n    Use a catchall router.\n\nAfter.')
        self.assertIn("**Dedicated service:**\nUse a catchall router.", text)
        self.assertIn("After.", text)

    def test_github_admonition_including_indented(self):
        _, text, _, _ = clean_page("> [!NOTE]\n> Not for production.\n\n   > [!TIP]\n   > Use names.")
        self.assertIn("**Note:**\nNot for production.", text)
        self.assertIn("**Tip:**", text)
        self.assertNotIn("[!", text)

    def test_links_recorded_even_when_wrapped_across_lines(self):
        _, text, links, _ = clean_page("See the [Service\nAPI](/docs/concepts/services-networking/service/) page.")
        self.assertEqual(links, ["/docs/concepts/services-networking/service/"])
        self.assertIn("Service\nAPI", text)
        self.assertNotIn("](", text)

    def test_version_shortcode_inside_link_url(self):
        _, text, links, _ = clean_page('[patch](/docs/reference/api/{{< param "version" >}}/#patch)')
        self.assertEqual(text, "patch")
        self.assertEqual(len(links), 1)

    def test_code_blocks_untouched(self):
        raw = "Intro.\n\n```yaml\nspec:\n  name: {{< glossary_tooltip text=\"x\" >}}\n  [a](b)\n```\n"
        _, text, links, _ = clean_page(raw)
        self.assertIn("spec:\n  name: {{< glossary_tooltip", text)   # code is copied verbatim
        self.assertEqual(links, [])


class Links(unittest.TestCase):
    def test_site_absolute_kubernetes(self):
        self.assertEqual(resolve_link("/docs/concepts/workloads/pods/#x", "https://kubernetes.io/docs/a/",
                                      "k8s/a.md", "https://kubernetes.io/docs/"),
                         "https://kubernetes.io/docs/concepts/workloads/pods/")

    def test_traefik_relative_md_returns_file_path(self):
        self.assertEqual(resolve_link("../../setup/docker.md", "https://doc.traefik.io/traefik/expose/docker/basic/",
                                      "traefik/expose/docker/basic.md", "https://doc.traefik.io/traefik/"),
                         "traefik/setup/docker.md")

    def test_traefik_site_absolute_gets_prefix(self):
        self.assertEqual(resolve_link("/setup/docker/", "https://doc.traefik.io/traefik/x/", "traefik/x.md",
                                      "https://doc.traefik.io/traefik/"),
                         "https://doc.traefik.io/traefik/setup/docker/")

    def test_anchor_only_is_ignored(self):
        self.assertIsNone(resolve_link("#top", "https://docs.docker.com/a/", "docker/a.md", "https://docs.docker.com/"))


class SectionChunks(unittest.TestCase):
    def doc(self, text):
        return Document(id="k8s/x", title="Deployments", filename="x.md", text=text,
                        url="https://kubernetes.io/docs/x/")

    def test_chunk_starts_with_page_and_section_and_keeps_url(self):
        chunks = chunk_sections(self.doc("## Strategy\n\nUse rolling updates."), 160)
        self.assertTrue(chunks[0].text.startswith("Deployments › Strategy\n\n"))
        self.assertEqual(chunks[0].url, "https://kubernetes.io/docs/x/")
        self.assertEqual(chunks[0].id, "k8s/x#1")

    def test_code_block_with_blank_lines_is_never_split(self):
        code = "```yaml\na: 1\n\nb: 2\n\nc: 3\n```"
        chunks = chunk_sections(self.doc("## Example\n\n" + "word " * 150 + "\n\n" + code), 160)
        self.assertTrue(any(code in c.text for c in chunks))
        self.assertTrue(all(c.text.count("```") % 2 == 0 for c in chunks))

    def test_oversized_code_is_cut_on_lines_and_refenced(self):
        code = "```yaml\n" + "\n".join(f"key{i}: value {i} more words here" for i in range(60)) + "\n```"
        chunks = chunk_sections(self.doc("## Big\n\n" + code), 100)
        self.assertGreater(len(chunks), 1)
        for c in chunks:
            self.assertEqual(c.text.count("```"), 2)
            self.assertIn("```yaml", c.text)

    def test_heading_hierarchy_in_context(self):
        chunks = chunk_sections(self.doc("## Spec\n\nA.\n\n### Strategy\n\nB."), 5)
        self.assertTrue(any(c.text.startswith("Deployments › Spec › Strategy") for c in chunks))


@unittest.skipUnless((SHIPLOG / "manifest.json").exists(), "Ship Log sources not fetched")
class RealCorpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = load_documents(SHIPLOG)
        cls.chunks = chunk_documents(cls.docs, "section", 200)

    def test_all_pages_load_with_unique_ids_and_urls(self):
        ids = [d.id for d in self.docs]
        self.assertEqual(len(ids), 54)
        self.assertEqual(len(set(ids)), len(ids))
        self.assertTrue(all(d.url.startswith("https://") for d in self.docs))

    def test_no_site_markup_left_outside_code(self):
        for c in self.chunks:
            prose = re.sub(r"```.*?```", "", c.text, flags=re.S)
            self.assertNotRegex(prose, r"\{\{[<%]|^\s*!!!|\[!NOTE\]|<!--|\]\(", c.id)

    def test_code_fences_balanced_and_every_chunk_has_url(self):
        for c in self.chunks:
            self.assertEqual(c.text.count("```") % 2, 0, c.id)
            self.assertTrue(c.url, c.id)

    def test_chunk_count_in_planned_range(self):
        self.assertGreaterEqual(len(self.chunks), 500)
        self.assertLessEqual(len(self.chunks), 900)

    def test_known_links_resolve(self):
        by_id = {d.id: d for d in self.docs}
        self.assertIn("k8s/workloads/pods", by_id["k8s/workloads/controllers/deployment"].links)
        self.assertIn("traefik/reference/install-configuration/providers/docker", by_id["traefik/setup/docker"].links)
        self.assertIn("pod", by_id["k8s/workloads/controllers/deployment"].terms)


if __name__ == "__main__":
    unittest.main()
