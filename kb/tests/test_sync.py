"""plan() rules, the safety brakes, and a full ingest run against an in-process fake
embed + vector service (first load, no-op re-run, edit, page removal, purge)."""

import copy
import json
import os
import sys
import tempfile
import threading
import unittest
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import ingest  # noqa: E402
from records import KB_SOURCE, Record  # noqa: E402
from sync import BrakeError, check_brakes, plan  # noqa: E402


def rec(key, content="c", meta="m"):
    return Record(key, content, "t", "x", "t\n\nx", {"kb_source": KB_SOURCE, "chunk_key": key, "content_hash": content, "meta_hash": meta})


def point(pid, key, content="c", meta="m", source=KB_SOURCE):
    return {"id": pid, "metadata": {"kb_source": source, "chunk_key": key, "content_hash": content, "meta_hash": meta}}


class PlanTests(unittest.TestCase):
    def test_first_load_adds_everything(self):
        p = plan([rec("a"), rec("b")], [])
        self.assertEqual((len(p.add), len(p.delete)), (2, 0))

    def test_unchanged_metadata_change_content_change_removal(self):
        desired = [rec("same"), rec("meta", meta="m2"), rec("edit", content="c2")]
        existing = [point("1", "same"), point("2", "meta"), point("3", "edit"), point("4", "gone")]
        p = plan(desired, existing)
        self.assertEqual(p.unchanged, 1)
        self.assertEqual([pid for pid, _ in p.patch], ["2"])
        self.assertEqual([r.chunk_key for r in p.add], ["edit"])
        self.assertEqual(sorted(p.delete), ["3", "4"])
        self.assertEqual((p.replaced, p.removed), (1, 1))

    def test_duplicates_cleaned_and_foreign_points_untouched(self):
        existing = [point("1", "a"), point("2", "a"), point("9", "z", source="someone-else")]
        p = plan([rec("a")], existing)
        self.assertEqual(p.delete, ["2"])
        self.assertEqual((p.duplicates, p.foreign_points), (1, 1))

    def test_full_rebuild_replaces_all(self):
        p = plan([rec("a")], [point("1", "a")], full_rebuild=True)
        self.assertEqual((len(p.add), p.delete), (1, ["1"]))

    def test_delete_brake(self):
        existing = [point(str(i), f"k{i}") for i in range(40)]
        p = plan([rec(f"k{i}") for i in range(20)], existing)
        with self.assertRaises(BrakeError):
            check_brakes(p, 20, 0.25, allow_large_delete=False)
        check_brakes(p, 20, 0.25, allow_large_delete=True)

    def test_empty_manifest_brake(self):
        with self.assertRaises(BrakeError):
            check_brakes(plan([], []), 0, 0.25, allow_large_delete=True)


# --- fake services -----------------------------------------------------------------

class FakeState:
    def __init__(self):
        self.points: dict[str, dict] = {}
        self.embedded = 0
        self.requests = 0
        self.token_limit = 16_384


def make_handler(state: FakeState):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body):
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n) or b"{}")

        def _authed(self):
            return self.headers.get("X-Tapis-Token") == "tok"

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/readyz":
                return self._send(200, {"status": "ok"})
            if not self._authed():
                return self._send(401, {"detail": "no"})
            if u.path == "/v2/models":
                return self._send(200, {"data": [{"id": "fake-gemma"}]})
            if u.path.endswith("/embeddings"):
                q = parse_qs(u.query)
                topic = q.get("topic", [None])[0]
                items = [{"id": k, **v} for k, v in state.points.items() if v["topic"] == topic]
                start = int(q.get("cursor", ["0"])[0])
                page = items[start:start + 500]
                nxt = str(start + 500) if start + 500 < len(items) else None
                return self._send(200, {"items": page, "next_cursor": nxt})
            self._send(404, {})

        def do_POST(self):
            if not self._authed():
                return self._send(401, {"detail": "no"})
            u = urlparse(self.path)
            body = self._body()
            if u.path == "/v2/embeddings":
                assert body["input_type"] in ("document", "query")
                if body["input_type"] == "document":
                    assert len(body["title"]) == len(body["input"])
                est = sum(len(t) for t in body["input"]) // 3
                if est > state.token_limit:
                    return self._send(400, {"error": {"message": f"Request has {est} tokens; the limit is "
                                                      f"{state.token_limit} (MAX_TOKENS_PER_REQUEST)."}})
                state.embedded += len(body["input"])
                state.requests += 1
                return self._send(200, {"data": [{"index": i, "embedding": [0.1] * body["dimensions"]} for i in range(len(body["input"]))]})
            if u.path.endswith("/embeddings:delete"):
                if "ids" in body:
                    n = sum(1 for i in body["ids"] if state.points.pop(i, None))
                else:
                    f = body["filter"]
                    ids = [k for k, v in state.points.items() if v["topic"] == f["topic"]
                           and all(v["metadata"].get(mk) == mv for mk, mv in f["metadata"].items())]
                    n = len([state.points.pop(i) for i in ids])
                return self._send(200, {"deleted": n})
            if u.path.endswith("/embeddings"):
                out = []
                for item in body["items"]:
                    assert len(item["embedding"]) == 768 and item["chunks"] and item["embedding_model"]
                    pid = str(uuid.uuid4())
                    state.points[pid] = {"topic": item["topic"], "metadata": item["metadata"], "chunks": item["chunks"]}
                    out.append({"id": pid})
                return self._send(200, {"items": out})
            if u.path == "/v2/search":
                hits = [{"id": k, "metadata": v["metadata"], "chunks": v["chunks"], "score": 1.0}
                        for k, v in state.points.items() if v["topic"] == body["filter"]["topic"]]
                hits.sort(key=lambda h: -sum(w in h["chunks"][0].lower() for w in body["query_text"].lower().split()))
                return self._send(200, {"results": hits[: body["top_k"]]})
            self._send(404, {})

        def do_PATCH(self):
            pid = urlparse(self.path).path.rsplit("/", 1)[-1]
            body = self._body()
            state.points[pid]["metadata"] = body["metadata"]
            if "chunks" in body:
                state.points[pid]["chunks"] = body["chunks"]
            self._send(200, {})

    return H


def page(permalink, body, tags=None, folder="Widget", source="docs/Widget/widget.md"):
    return {"plugin": "docs", "id": permalink, "source": source, "folder": folder, "folder_label": folder,
            "title": folder, "description": "", "permalink": permalink, "tags": tags or ["Software"],
            "last_updated": "2026-01-01T00:00:00.000Z", "api_info": False, "body": body}


def manifest(pages):
    return {"schema": 1, "site": {"origin": "https://example.org", "base_url": "/tc/", "commit": "abc", "version": None},
            "category_slugs": {"Widget": "widget"}, "pages": pages}


class EndToEndTests(unittest.TestCase):
    def setUp(self):
        self.state = FakeState()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.state))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{self.server.server_port}"
        self.env = mock.patch.dict(os.environ, {"KB_EMBED_URL": url, "KB_VECTOR_URL": url, "TAPIS_TOKEN": "tok",
                                                "KB_COLLECTION": "icicle-shared", "KB_TOPIC": "icicle-kb-staging"})
        self.env.start()
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.env.stop()
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def run_ingest(self, pages, *extra):
        path = Path(self.tmp.name) / "m.json"
        path.write_text(json.dumps(manifest(pages)))
        with mock.patch("builtins.print"):
            return ingest.main(["--manifest", str(path), "--summary", "", "--wait-ready", "5", *extra])

    def test_lifecycle(self):
        long = "\n\n".join("The widget installs with pip and stores data on the cloud. " * 8 for _ in range(6))
        pages = [
            page("/tc/docs/Widget/", f"# Widget\n\nA widget for widgets.\n\n## Install\n\n{long}\n\n## Acknowledgements\n\nNSF"),
            page("/tc/docs/Widget/how-to", "## Configure\n\nSet WIDGET_HOME to a folder you can write to before running.",
                 source="docs/Widget/how-to.md"),
        ]
        def page_points():
            return {k: v for k, v in self.state.points.items() if not v["metadata"]["doc_type"].endswith("-summary")}

        self.assertEqual(self.run_ingest(pages), 0)
        first = len(page_points())
        self.assertGreater(first, 2)
        self.assertGreater(len(self.state.points), first, "summary chunks are stored too")
        self.assertFalse(any("NSF" in p["chunks"][0] for p in self.state.points.values()))
        self.assertTrue(all("Source page: https://example.org/tc/docs/Widget/" in p["chunks"][0] for p in page_points().values()))
        self.assertTrue(all("Page last updated: 2026-01-01" in p["chunks"][0] for p in page_points().values()))
        self.assertTrue(any(p["metadata"]["doc_type"] == "recent-summary" for p in self.state.points.values()))

        # Re-run with no change: nothing embedded, nothing deleted.
        embedded, total = self.state.embedded, len(self.state.points)
        self.assertEqual(self.run_ingest(pages), 0)
        self.assertEqual((len(self.state.points), self.state.embedded), (total, embedded))

        # Tag change only: page chunks keep their vectors (patched); only summaries re-embed.
        ids = set(page_points())
        retagged = copy.deepcopy(pages)
        retagged[1]["tags"] = ["Software", "Release 2026-12"]
        self.assertEqual(self.run_ingest(retagged), 0)
        self.assertEqual(set(page_points()), ids)
        self.assertTrue(all("2026-12" in p["metadata"].get("releases", []) for p in page_points().values()))
        self.assertTrue(all("Released in ICICLE releases: 2026-12" in p["chunks"][0] for p in page_points().values()))
        self.assertTrue(any(p["metadata"]["doc_type"] == "release-summary" for p in self.state.points.values()))

        # Edit one page: only its chunk is re-embedded.
        embedded = self.state.embedded
        edited = copy.deepcopy(retagged)
        edited[1]["body"] = "## Configure\n\nSet WIDGET_HOME and WIDGET_CACHE before running the widget."
        self.assertEqual(self.run_ingest(edited), 0)
        self.assertEqual((len(page_points()), self.state.embedded), (first, embedded + 1))

        # Remove a page: its chunk is deleted.
        self.assertEqual(self.run_ingest(edited[:1]), 0)
        self.assertEqual(len(page_points()), first - 1)

        # Eval finds the component.
        evalf = Path(self.tmp.name) / "e.json"
        evalf.write_text(json.dumps([{"query": "install the widget with pip", "expect": "Widget"}]))
        self.assertEqual(self.run_ingest(edited[:1], "--mode", "eval", "--eval-file", str(evalf)), 0)
        # Answer checks: the fact must be in a returned chunk, and a missing one fails the run.
        evalf.write_text(json.dumps([
            {"query": "install the widget with pip", "expect": "Widget", "contains": ["Source page: https://example.org/tc/docs/Widget/"]}]))
        self.assertEqual(self.run_ingest(edited[:1], "--mode", "eval", "--eval-file", str(evalf)), 0)
        evalf.write_text(json.dumps([
            {"query": "install the widget with pip", "expect": "Widget"},
            {"query": "install the widget with pip", "expect": "Widget"},
            {"query": "install the widget with pip", "expect": "Widget"},
            {"query": "install the widget with pip", "expect": "Widget", "contains": ["not-in-any-chunk"]}]))
        self.assertEqual(self.run_ingest(edited[:1], "--mode", "eval", "--eval-file", str(evalf)), 1,
                         "75% overall must not hide a failed answer check")

        # Purge needs confirmation, then clears the topic.
        self.assertEqual(self.run_ingest(edited[:1], "--mode", "purge"), 2)
        self.assertEqual(self.run_ingest(edited[:1], "--mode", "purge", "--confirm-purge", "icicle-kb-staging"), 0)
        self.assertEqual(len(self.state.points), 0)

    def test_large_inputs_respect_the_token_limit(self):
        # 40 long sections: by count they'd go 16 per request and break a small token limit.
        self.state.token_limit = 4_000
        body = "\n\n".join(f"## Part {i}\n\n" + ("Widget setup detail sentence number %d. " % i) * 40 for i in range(40))
        self.assertEqual(self.run_ingest([page("/tc/docs/Widget/", body)]), 0)
        self.assertGreaterEqual(self.state.embedded, 40)
        self.assertGreater(self.state.requests, 3)

    def test_dry_run_writes_nothing_and_bad_token_fails(self):
        pages = [page("/tc/docs/Widget/", "## Install\n\nRun pip install widget and you are done.")]
        self.assertEqual(self.run_ingest(pages, "--dry-run"), 0)
        self.assertEqual(len(self.state.points), 0)
        with mock.patch.dict(os.environ, {"TAPIS_TOKEN": "wrong"}):
            self.assertEqual(self.run_ingest(pages), 1)


if __name__ == "__main__":
    unittest.main()
