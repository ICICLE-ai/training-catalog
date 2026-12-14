# Knowledge base sync

Keeps a vector knowledge base of the whole training catalog (component docs, API
references, Education, workshops, resources) in the shared vector collection, topic
`icicle-kb`, so chat and search clients can retrieve catalog text with a link back to
the exact page section.

```
npm run build (KB_MANIFEST=1)
  └─ src/plugins/kb-manifest.js → build/kb-manifest.json   one record per page, never committed
kb/ingest.py
  chunk → list store → diff → brakes → embed changed only → add → patch → delete → smoke test
```

| File | Role |
|---|---|
| `textclean.py` | Markdown/MDX → clean text: drops badges, images, HTML, link targets; rewrites API-page components into plain text; keeps code blocks |
| `chunker.py` | Heading-aware chunks with overlap (target ~350 tokens, max 500, 50-token overlap, tiny sections merged, code blocks kept whole) |
| `records.py` | Chunks + metadata + hashes (`chunk_key`, `content_hash`, `meta_hash`) |
| `sync.py` | `plan()` diff, safety brakes, `apply()` in add → patch → delete order |
| `client.py` | Embed and vector service clients: retries, backoff, readiness wait |
| `ingest.py` | Command line and GitHub job entry point |
| `eval_queries.json` | Retrieval smoke test: query → component expected in the top 5; entries with `contains` are answer checks (that text, e.g. a repo URL, must be in a top-5 chunk) and must all pass |

Stdlib only: run with plain `python3`, no virtualenv. Tests: `python3 -m unittest discover -s kb/tests`.

## When it runs

| Trigger | What happens |
|---|---|
| Deploy of `main` succeeds | Incremental sync of the deployed commit into `icicle-kb`, then the smoke test |
| Release tag workflow succeeds | Same, for the tagged commit |
| Pull request touching `kb/`, the plugin or the workflow | Unit tests + offline chunking dry run (no secrets) |
| Manual run | Whatever you choose, below |

## Manual runs

**Actions → Knowledge base sync → Run workflow** (branch `main`). The inputs:

- **mode**
  - `incremental`: only new or changed chunks are embedded; removed ones are deleted. The normal choice.
  - `full_rebuild`: re-embed every chunk, then delete the old ones. Use after changing the chunker or the embedding model.
  - `purge`: delete every training-catalog point in the topic. Type the topic again in **confirm_purge**.
  - `eval`: only run the smoke test against what is stored.
- **topic**: `icicle-kb-staging` or `icicle-kb` (see staging below). Defaults to staging.
- **dry_run**: on by default. Shows the plan (adds, changes, deletes) in the run summary and writes nothing.
- **allow_large_delete**: lets a run remove more than 25% of the chunks, for when many pages really were deleted.

### What staging means

A topic is a label on each point inside the same shared collection. `icicle-kb` is what
clients search; `icicle-kb-staging` is a scratch copy nobody searches. Writing to staging
first lets you check the result (counts, smoke test, a few searches of your own) without
touching what users see. When it looks right, run the same mode against `icicle-kb`
(the embed service caches vectors, so the second run is quick), then purge staging.

### First load

1. `incremental`, topic `icicle-kb-staging`, dry run **on** → check the chunk count and plan.
2. Same, dry run **off** → writes staging and runs the smoke test.
3. `incremental`, topic `icicle-kb`, dry run **off** → production.
4. `purge`, topic `icicle-kb-staging`, confirm_purge `icicle-kb-staging`, dry run off → clean up.

From then on, every deploy keeps `icicle-kb` current by itself.

### Fixes

- A doc was wrong: fix it and merge. The deploy triggers the sync; nothing else to do.
- The KB looks stale or a run failed half-way: run `incremental` on `icicle-kb`. A run
  reconciles against what is stored, so re-running is always safe.
- Chunker or model changed: `full_rebuild` on staging, check, then on `icicle-kb`.

## Safety

- Only points with `metadata.kb_source = "training-catalog"` are ever changed or deleted.
- New points are added before old ones are deleted; if any write fails, nothing is deleted.
- Brakes stop a run before writing if the site yields no chunks, if more than 25% of chunks
  would be removed, or if the chunk count halves (a broken build).
- One run per topic at a time. The plan of every run is kept as an artifact for 30 days.
- A cold embed pod takes 6-7 minutes to load; the job waits for `/readyz` (up to 10 minutes).

## What a stored chunk looks like

Clients often pass only the chunk text to a model, so the basic facts are written into the
text as well as the metadata:

```
Component: HARP
Tags: AI4CI, CI4AI
Released in ICICLE releases: 2023-04
Repository: https://github.com/ICICLE-ai/harp
License: https://opensource.org/licenses/BSD-3-Clause
Catalog page: https://icicle-ai.github.io/training-catalog/docs/category/harp
Page last updated: 2025-06-19
Component docs last updated: 2026-09-28
Source page: https://icicle-ai.github.io/training-catalog/docs/HARP/#overview

HARP › Overview
<section text, links kept as "text (url)">
```

If only the header changes (a new release tag, a new date), the point's text and metadata are
patched; the vector is reused.

**Summary chunks** answer list questions that no single page does: one per release ("what
was released in 2026-11?"), one per tag ("which components are Smart-Foodsheds?"), a
recently-updated list, and a catalog overview (latest release, counts). Each lists the
components with description, tags, releases, last update and links, and points to the
site's own tag page. Glossary pages are split one chunk per term.

The dates are when the component's pages last changed in this catalog (the site's "Last
updated"), not the component's own code release.

## Metadata on every chunk

`kb_source`, `kb_schema`, `chunk_key`, `content_hash`, `meta_hash`, `embed_profile`,
`section`, `doc_type` (overview, tutorial, how-to, explanation, api-endpoint,
api-overview, education, workshop, resource), `component`, `page_title`, `page_url`,
`anchor_url`, `breadcrumbs`, `heading_path`, `tags`, `releases`, `release`, `repo_url`,
`license_url`, `api_url`, `category_url`, `last_updated`, `component_last_updated`,
`source_path`, `chunk_index`, `chunk_count`, `token_estimate`, `text_hash`,
`indexed_commit`, `indexed_at`. Summary chunks add `components` (the names they list).

The embed `title` is the breadcrumb (e.g. `ArrayMorph › How-To Guides › Install
dependencies`); the stored chunk text is the breadcrumb plus the body, so keyword search
matches component and section names too.

## Configuration

Settings → Secrets and variables → **Actions**, at repository level (`TAPIS_TOKEN` can be
the ICICLE-ai organization secret, as long as this repo is in its repository access).
Manual runs only proceed when started from `main`:

| Name | Kind | Value |
|---|---|---|
| `TAPIS_TOKEN` | secret | Token of the shared collection's editor (same token the service deploys use) |
| `KB_EMBED_URL` | secret | Embed service base URL, no trailing `/v2` |
| `KB_VECTOR_URL` | secret | Vector service base URL, no trailing `/v2` |
| `KB_COLLECTION` | variable | Shared collection name |
| `KB_TOPIC` | variable | `icicle-kb` (used by the automatic runs) |
| `KB_EMBEDDING_MODEL` | variable, optional | Model name stored on points; must equal the collection's `embedding_model` |

Service side, once: the shared collection in the vector service's `SHARED_COLLECTIONS`
(dimension 768, the EmbeddingGemma 2 model name, the token's user as editor), the token's
tenant in `AUTH_TENANTS`, and an embed service version that accepts `title`.

Local run (reads the same variables from your shell):

```bash
cd my-website && KB_MANIFEST=1 UMAMI_WEBSITE_ID=x UMAMI_ANALYTICS_DOMAIN=example.com \
  UMAMI_DATA_HOST_URL=https://example.com npm run build && cd ..
python3 kb/ingest.py --dry-run                       # offline: chunk statistics only
python3 kb/ingest.py --topic icicle-kb-staging --dry-run   # with KB_* and TAPIS_TOKEN set: full plan
```
