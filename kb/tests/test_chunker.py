import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import chunker  # noqa: E402
from chunker import chunk_page, split_sections, tokens  # noqa: E402
from textclean import clean_api_mdx, clean_markdown  # noqa: E402


class SectionTests(unittest.TestCase):
    def test_headings_split_and_h1_title_dropped(self):
        text = "# Tool\n\nIntro.\n\n## Install\n\nStep.\n\n### Linux\n\nApt.\n\n## Use\n\nRun."
        secs = split_sections(text, "Tool")
        self.assertEqual([s.path for s in secs], [[], ["Install"], ["Install", "Linux"], ["Use"]])
        self.assertEqual(secs[2].anchor, "linux")

    def test_heading_inside_code_fence_is_not_a_section(self):
        text = "## A\n\n```bash\n# not a heading\necho hi\n```\n\n## B\n\nx"
        self.assertEqual([s.path for s in split_sections(text, "T")], [["A"], ["B"]])

    def test_boilerplate_sections_dropped(self):
        text = "## Usage\n\nx\n\n## Acknowledgements\n\nNSF\n\n## Issue reporting\n\nissues\n\n### License\n\nMIT"
        self.assertEqual([s.path for s in split_sections(text, "T")], [["Usage"]])


class ChunkTests(unittest.TestCase):
    def test_long_section_splits_with_overlap(self):
        sentences = [f"Sentence number {i} explains one more detail of the install." for i in range(120)]
        paras = "\n\n".join(" ".join(sentences[i:i + 6]) for i in range(0, 120, 6))
        chunks = chunk_page(f"## Install\n\n{paras}", "T")
        self.assertGreater(len(chunks), 2)
        for a, b in zip(chunks, chunks[1:]):
            self.assertLessEqual(tokens(a.text), chunker.MAX_TOKENS)
            tail = a.text.rsplit(". ", 1)[-1].strip()
            self.assertIn(tail, b.text, "next chunk should start with the end of the previous one")
        self.assertEqual([c.ordinal for c in chunks], list(range(len(chunks))))

    def test_code_block_never_cut_unless_huge(self):
        code = "```python\n" + "\n".join(f"x{i} = {i}" for i in range(40)) + "\n```"
        chunks = chunk_page(f"## Example\n\nIntro text here for the example.\n\n{code}", "T")
        joined = "\n".join(c.text for c in chunks)
        self.assertEqual(joined.count("```"), 2 * sum(c.text.count("```python") for c in chunks))

    def test_huge_code_block_split_into_valid_fences(self):
        code = "```python\n" + "\n".join(f"value_{i} = compute_something({i})" for i in range(300)) + "\n```"
        chunks = chunk_page(f"## Big\n\n{code}", "T")
        self.assertGreater(len(chunks), 1)
        for c in chunks:
            self.assertTrue(c.text.lstrip().startswith("```"), c.text[:40])
            self.assertTrue(c.text.rstrip().endswith("```"), c.text[-40:])

    def test_tiny_section_merges_into_previous(self):
        body = " ".join(["Long enough paragraph text."] * 30)
        chunks = chunk_page(f"## A\n\n{body}\n\n## B\n\nTiny.", "T")
        self.assertEqual(len(chunks), 1)
        self.assertIn("## B", chunks[0].text)

    def test_deterministic(self):
        text = "## A\n\n" + "word " * 2000
        self.assertEqual([c.text for c in chunk_page(text, "T")], [c.text for c in chunk_page(text, "T")])


class CleanTests(unittest.TestCase):
    def test_markdown_cleanup_keeps_code(self):
        md = (
            '<div align="center">\n\n[![GitHub](https://img.shields.io/x)](https://github.com/o/r)\n\n</div>\n\n'
            "See [the docs](https://x.y/z) and ![img](a.png).\n\n```bash\n[keep](this) <div>\n```"
        )
        out = clean_markdown(md)
        self.assertNotIn("shields.io", out)
        self.assertIn("See the docs (https://x.y/z) and .", out)
        self.assertIn("[keep](this) <div>", out)

    def test_api_mdx_components_rendered(self):
        mdx = (
            'import X from "@theme/X";\n\n<Heading\n  as={"h1"}\n  children={"Add Store"}\n>\n</Heading>\n\n'
            '<MethodEndpoint\n  method={"post"}\n  path={"/api/stores"}\n>\n</MethodEndpoint>\n\nAdds a store.\n\n'
            '<ParamsDetails\n  parameters={[{"name":"id","in":"path","required":true}]}\n>\n</ParamsDetails>\n\n'
            '<StatusCodes\n  responses={{"200":{"description":"OK"}}}\n>\n</StatusCodes>'
        )
        out = clean_api_mdx(mdx)
        self.assertIn("# Add Store", out)
        self.assertIn("`POST /api/stores`", out)
        self.assertIn("- id (in path, required)", out)
        self.assertIn("Responses: 200 OK", out)
        self.assertNotIn("import", out)


if __name__ == "__main__":
    unittest.main()
