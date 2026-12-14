import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from records import _repo_link, build_records  # noqa: E402


def page(source, body, label="Tool"):
    return {"plugin": "docs", "id": source, "source": source, "folder": label, "folder_label": label,
            "title": label, "description": "", "permalink": "/tc/" + source, "tags": [],
            "last_updated": None, "api_info": False, "body": body}


class RepoUrlTests(unittest.TestCase):
    def test_badge_beats_earlier_plain_link(self):
        body = ("Built from https://github.com/othneildrew/Best-README-Template.\n\n"
                "[![GitHub Repo](https://img.shields.io/x)](https://github.com/ICICLE-ai/Food-Access-Model)")
        self.assertEqual(_repo_link(body), (0, "https://github.com/ICICLE-ai/Food-Access-Model"))

    def test_build_status_badge_is_not_the_repo(self):
        body = "[![Build](https://x/badge.svg)](https://github.com/o/r/actions/workflows/ci.yml)\n\nSee https://github.com/o/r"
        self.assertEqual(_repo_link(body), (1, "https://github.com/o/r"))

    def test_main_page_badge_wins_over_subpage(self):
        manifest = {"site": {"origin": "https://e.org", "base_url": "/tc/"}, "category_slugs": {}, "pages": [
            page("docs/Tool/how-to.md", "## Install\n\nClone https://github.com/someone/fork and build it."),
            page("docs/Tool/tool.md", "## About\n\n[![GitHub](https://img)](https://github.com/ICICLE-ai/Tool) Tool does things."),
        ]}
        recs = build_records(manifest, "p")
        self.assertTrue(recs)
        pages = [r for r in recs if not r.metadata["doc_type"].endswith("-summary")]
        self.assertEqual({r.metadata["repo_url"] for r in pages}, {"https://github.com/ICICLE-ai/Tool"})
        self.assertTrue(all("Repository: https://github.com/ICICLE-ai/Tool" in r.store_text for r in pages))


if __name__ == "__main__":
    unittest.main()
