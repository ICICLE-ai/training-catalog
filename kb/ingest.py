#!/usr/bin/env python3
"""Sync the training-catalog knowledge base into the shared vector collection.

Reads build/kb-manifest.json (written by my-website/src/plugins/kb-manifest.js when the
site is built with KB_MANIFEST=1), chunks every page, compares with what the store
holds, and embeds/writes only what changed. Stdlib only: run with plain python3.

Modes
  incremental   default: add new + changed chunks, patch metadata-only changes,
                delete chunks that left the site
  full_rebuild  re-embed every chunk (after a chunker/model change), then drop the old
  purge         delete every training-catalog point in --topic (e.g. clear staging);
                needs --confirm-purge <topic>
  eval          only run the retrieval smoke test

Configuration (environment)
  KB_EMBED_URL, KB_VECTOR_URL   service base URLs (GitHub secrets)
  TAPIS_TOKEN                   token of the collection's editor (GitHub secret)
  KB_COLLECTION                 shared collection name
  KB_TOPIC                      default topic (overridden by --topic), e.g. icicle-kb
  KB_EMBEDDING_MODEL            optional: model name stored on points; must match the
                                shared collection's embedding_model (default: the id
                                the embed service reports)
  KB_DIMENSIONS                 default 768

Without URLs/token, --dry-run still chunks the manifest and prints statistics.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from client import ApiError, EmbedClient, Http, VectorClient  # noqa: E402
from records import KB_SOURCE, build_records, embed_profile  # noqa: E402
from sync import BrakeError, apply, check_brakes, plan  # noqa: E402


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", default=str(HERE.parent / "my-website" / "build" / "kb-manifest.json"))
    ap.add_argument("--mode", choices=["incremental", "full_rebuild", "purge", "eval"], default="incremental")
    ap.add_argument("--topic", default=env("KB_TOPIC", "icicle-kb"))
    ap.add_argument("--dry-run", action="store_true", help="plan only; write nothing")
    ap.add_argument("--allow-large-delete", action="store_true")
    ap.add_argument("--max-delete-ratio", type=float, default=0.25)
    ap.add_argument("--confirm-purge", default="", help="must equal --topic for --mode purge")
    ap.add_argument("--eval", action="store_true", help="run the retrieval smoke test after syncing")
    ap.add_argument("--eval-file", default=str(HERE / "eval_queries.json"))
    ap.add_argument("--min-pass", type=float, default=0.75)
    ap.add_argument("--summary", default=env("GITHUB_STEP_SUMMARY"), help="append a markdown report here")
    ap.add_argument("--plan-out", default="", help="write the plan (JSON) here")
    ap.add_argument("--wait-ready", type=float, default=600, help="seconds to wait for /readyz")
    return ap.parse_args(argv)


class Report:
    def __init__(self, path: str):
        self.path = path
        self.lines: list[str] = []

    def add(self, text: str = "") -> None:
        print(text)
        self.lines.append(text)

    def write(self) -> None:
        if self.path:
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write("\n".join(self.lines) + "\n")


def chunk_stats(records, report: Report) -> None:
    toks = [r.metadata["token_estimate"] for r in records]
    report.add(
        f"- Chunks: **{len(records)}** from {len({r.metadata['page_url'] for r in records})} pages, "
        f"{len({r.metadata.get('component') for r in records if r.metadata.get('component')})} components"
    )
    if toks:
        q = sorted(toks)
        report.add(
            f"- Tokens per chunk (estimated): median {statistics.median(toks):.0f}, "
            f"p95 {q[int(0.95 * (len(q) - 1))]}, max {q[-1]}"
        )
    by_type = Counter(r.metadata["doc_type"] for r in records)
    report.add("- By type: " + ", ".join(f"{k} {v}" for k, v in by_type.most_common()))


def _matches(hit: dict, case: dict) -> bool:
    """One hit satisfies a case: right component, right summary type, answer text present."""
    meta = hit.get("metadata") or {}
    text = " ".join(hit.get("chunks") or []).lower()
    if case.get("expect") and meta.get("component") != case["expect"]:
        return False
    if case.get("doc_type") and meta.get("doc_type") != case["doc_type"]:
        return False
    return all(t.lower() in text for t in case.get("contains", []))


def run_eval(embed: EmbedClient, vectors: VectorClient, topic: str, model: str, path: str, report: Report) -> tuple[float, int]:
    """Returns (share of cases passed, number of failed answer checks).

    A case with "contains" is an answer check: some top-5 chunk must hold that text (e.g. the
    repo URL), so the basic facts can't silently drop out of what clients read. Answer checks
    must all pass; plain component cases only need to reach --min-pass overall."""
    cases = json.loads(Path(path).read_text(encoding="utf-8"))
    report.add("\n#### Retrieval smoke test (hybrid search, top 5)\n")
    report.add("| Query | Expected | Rank |\n|---|---|---|")
    passed = failed_answers = 0
    rerank: dict | None = {"method": "cross_encoder", "fetch_k": 50}
    for case in cases:
        vec = embed.embed([case["query"]], input_type="query")[0]
        body = {
            "mode": "hybrid",
            "query_embedding": vec,
            "query_text": case["query"],
            "top_k": 5,
            "embedding_model": model,
            "filter": {"topic": topic, "metadata": {"kb_source": KB_SOURCE}},
        }
        try:
            res = vectors.search({**body, "rerank": rerank} if rerank else body)
        except ApiError as e:
            if not rerank or e.status not in (400, 404, 422, 501):
                raise
            rerank = None  # reranker not available on this deployment
            res = vectors.search(body)
        hits = res.get("results", [])
        rank = next((i for i, h in enumerate(hits, 1) if _matches(h, case)), None)
        passed += rank is not None
        answer_check = bool(case.get("contains"))
        if answer_check and rank is None:
            failed_answers += 1
        want = " · ".join(x for x in (case.get("expect"), case.get("doc_type"),
                                      *(f'"{t}"' for t in case.get("contains", []))) if x)
        report.add(f"| {case['query']} | {want}{' (answer check)' if answer_check else ''} | {rank or 'miss'} |")
    score = passed / len(cases) if cases else 1.0
    report.add(f"\nPassed **{passed}/{len(cases)}** ({score:.0%}); answer checks failed: {failed_answers}; "
               f"reranker: {'cross_encoder' if rerank else 'none'}")
    return score, failed_answers


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    report = Report(args.summary)
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    report.add(f"### Knowledge base: `{args.mode}`{' (dry run)' if args.dry_run else ''} -> topic `{args.topic}`\n")

    embed_url, vector_url, token = env("KB_EMBED_URL"), env("KB_VECTOR_URL"), env("TAPIS_TOKEN")
    collection = env("KB_COLLECTION")
    dims = int(env("KB_DIMENSIONS", "768"))
    online = bool(embed_url and vector_url and token and collection)

    if not online and not args.dry_run:
        print("KB_EMBED_URL, KB_VECTOR_URL, TAPIS_TOKEN and KB_COLLECTION are required (or use --dry-run).", file=sys.stderr)
        return 2
    if args.mode == "purge" and args.confirm_purge != args.topic:
        print(f"--mode purge deletes every training-catalog point in '{args.topic}'; pass --confirm-purge {args.topic}", file=sys.stderr)
        return 2

    embed = vectors = None
    model = env("KB_EMBEDDING_MODEL") or "unknown-model"
    if online:
        embed = EmbedClient(Http(embed_url, token, label="embed-service"), dims)
        vectors = VectorClient(Http(vector_url, token, label="vector-service"), collection)
        try:
            if args.mode != "purge":
                embed.http.wait_ready(max_wait=args.wait_ready)
            vectors.http.wait_ready(max_wait=args.wait_ready)
            model_id = embed.model if args.mode != "purge" else model
        except ApiError as e:
            report.add(f"**Service not reachable:** {e}")
            report.write()
            return 1
        model = env("KB_EMBEDDING_MODEL") or model_id

    try:
        if args.mode == "purge":
            if args.dry_run:
                n = sum(1 for p in vectors.list(args.topic) if (p.get("metadata") or {}).get("kb_source") == KB_SOURCE)
                report.add(f"- Would delete **{n}** point(s)")
            else:
                n = vectors.delete_filter(args.topic, {"kb_source": KB_SOURCE})
                report.add(f"- Deleted **{n}** point(s)")
            report.write()
            return 0

        if args.mode == "eval":
            score, failed = run_eval(embed, vectors, args.topic, model, args.eval_file, report)
            report.write()
            return 0 if score >= args.min_pass and not failed else 1

        manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        profile = embed_profile(model, dims)
        commit = manifest["site"].get("commit") or ""
        records = build_records(manifest, profile, indexed_commit=commit, indexed_at=started)
        report.add(f"- Site commit `{commit[:12]}`, version `{manifest['site'].get('version') or 'none'}`, embed profile `{profile}`")
        chunk_stats(records, report)

        if not online:
            report.add("\n_Offline dry run: no store credentials, so only chunking was checked._")
            report.write()
            return 0

        existing = vectors.list(args.topic)
        p = plan(records, existing, full_rebuild=args.mode == "full_rebuild")
        s = p.summary()
        report.add("\n| Plan | Count |\n|---|---|")
        for k, v in s.items():
            report.add(f"| {k.replace('_', ' ')} | {v} |")
        if args.plan_out:
            Path(args.plan_out).write_text(json.dumps({
                **s,
                "add_keys": [r.chunk_key for r in p.add],
                "patch_keys": [r.chunk_key for _, r in p.patch],
                "delete_ids": p.delete,
            }, indent=1), encoding="utf-8")

        check_brakes(p, len(records), args.max_delete_ratio, args.allow_large_delete)
        if args.dry_run:
            report.add("\n_Dry run: nothing written._")
            report.write()
            return 0

        if p.add or p.patch or p.delete:
            result = apply(p, embed, vectors, args.topic, model)
            report.add(f"\n**Applied:** added {result['added']}, patched {result['patched']}, deleted {result['deleted']}")
        else:
            report.add("\n**Already up to date.**")

        if args.eval:
            score, failed = run_eval(embed, vectors, args.topic, model, args.eval_file, report)
            if score < args.min_pass or failed:
                report.add(f"\n**Smoke test failed (need {args.min_pass:.0%} overall and every answer check): "
                           "see the table above.**")
                report.write()
                return 1
    except BrakeError as e:
        report.add(f"\n**Stopped by a safety brake, nothing written:** {e}")
        report.write()
        return 1
    except ApiError as e:
        report.add(f"\n**Service error:** {e}\n\nPoints already in the store were not deleted; the next run reconciles.")
        report.write()
        return 1
    report.write()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
