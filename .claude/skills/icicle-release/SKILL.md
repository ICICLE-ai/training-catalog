---
name: icicle-release
disable-model-invocation: true
description: End-to-end, multi-agent ICICLE release workflow for the training-catalog. Given a release-testing CSV (or a single component), it fans out up to 5 parallel MAP agents (≥5 components each, coordinated through a shared gitignored run dir .release-run/<YYYY-MM>/ — brief.md instructions written once, release_worker.py runs the mechanical pipeline with README caching + skip-if-unchanged manifest, results land as bundles/<Component>.json files — validate README structure via icicle-readme-skill, deploy docs via icicle-tc-deploy-doc, deploy API docs via icicle-tc-deploy-api when there's an OpenAPI spec, prep the resource link via icicle-tc-deploy-resource, prep component-info via icicle-component-info-skill) into disjoint per-component folders, then a single serial REDUCE step reads the bundle files and applies the shared-file edits (docusaurus.config.js, other_resources/0_intro.md, release_catalog.yml), runs one global build, appends+validates each catalog entry via catalog_parser.py, and — after explicit human approval at each gate — pushes the site repo and the external CI-Components-Catalog dev branch. Pushing release_catalog.yml triggers the catalog's sync-neo4j.yml workflow (graphml regen + Neo4j ingest) using GitHub Secrets, so the agent never handles the Neo4j password. Modular and idempotent: run to publish or update. Never commits or pushes without explicit user permission. Supports --autorun: no mid-run questions, all judgment calls logged to RELEASE_REVIEW.md, hard-stop after the clean build + catalog validate (pushes stay manual). Use when the user asks to run an ICICLE release / publish or update a batch of components. Only makes sense inside the training-catalog repo.
---

# ICICLE Release — Multi-Agent Orchestrator

One reusable workflow that publishes (or updates) a batch of ICICLE components into
the training-catalog **and** the external component catalog. It does **not**
re-implement anything — it **sequences the existing skills** and adds the two steps
that had no tooling (resource listing, catalog append/validate). Additive and
idempotent: same flow for an initial publish or an update.

## Architecture: MAP (parallel) → REDUCE (serial) → human-gated push

The per-component pipelines are independent **only for the work that writes to
disjoint paths**. Docs live in `docs/<Component>/` and API docs in
`api-docs/<Component>/` — safe to build in parallel. But every release also converges
on **shared files** — `docusaurus.config.js`, `other_resources/0_intro.md`,
`release_catalog.yml` — plus **one global `npm run build`** and **gated git pushes to
two repos**. Parallel writers to a shared file corrupt it, and `hasDependentComponents`
can reference another component in the **same** batch. So the design is fan-out/gather,
not N independent end-to-end pipelines.

```
                 ┌──────────── MAP: up to 5 agents in parallel ────────────┐
 release CSV ──► │ worker/slice: release_worker.py run (mechanical pipeline) │
 (.release-run/  │            → fill judgment fields in the bundle           │
  brief.md is    │ writes ONLY disjoint docs/<C>/ , api-docs/<C>/            │
  the shared     │ writes a bundle FILE per component (config plugin block,  │
  instruction    │ resource entry, catalog entry+URL+deps) to                │
  source)        │ .release-run/<YYYY-MM>/bundles/<Component>.json           │
                 └──────────────────────────┬──────────────────────────────┘
                                            ▼
                 ┌──────── REDUCE: single writer, sequential ──────────────┐
                 │ apply bundles one at a time to the shared files          │
                 │ (docusaurus.config.js, 0_intro.md, release_catalog.yml)  │
                 │ → ONE global `npm run build` (fix MDX until clean)        │
                 │ → catalog_parser append + VALIDATE (deps must resolve)   │
                 └──────────────────────────┬──────────────────────────────┘
                                            ▼
        ┌──── HUMAN GATES (checks in the loop) ────┐
        │ H1 review site diff  → push release branch → PR to main (deploy)  │
        │ H2 review release_catalog.yml diff → push CI-Components-Catalog dev│
        └──────────────────────────┬──────────────────────────────────────┘
                                   ▼
        CI takes over: push to dev fires sync-neo4j.yml
        (build_graphml.py → commit graphml → load_neo4j.py ingest,
         secrets from GitHub Secrets — agent never sees the Neo4j password)
```

**Scale note (calibrated by the measured 2026-07-11 run — see `ARCHITECTURE.md`).**
Fitting the measured per-agent totals gives `tokens_MAP(A) ≈ A·B + m·N` vs
`tokens_seq ≈ B + m·N`, with **B ≈ 24k** tokens of fixed bootstrap per spawned
agent and **m ≈ 0.5k** marginal tokens per doc-only component (a full release has
larger m, which only helps amortization). Therefore:
- **< ~10 components:** run the MAP steps inline (no subagents). The bottleneck is
  the global build + human review, which don't parallelize; fan-out only multiplies
  tokens (measured: 4.3× tokens for 10 components at 2/agent).
- **Larger batches:** `A = clamp(ceil(N/5), 1, 5)` concurrent agents — never spawn
  a worker for **fewer than 5 components**. Before fanning out, compute the
  predicted multiplier `(A·B + m·N)/(B + m·N)`, log it to `RELEASE_REVIEW.md`, and
  if it exceeds ~2× without the user having prioritized wall-clock, reduce A.
- **Worker prompts are pointer prompts** (template below): the orchestrator
  distills the sub-skills **once** into the run dir's `brief.md` instead of
  inlining them into every prompt; prompts stay byte-identical except the
  component slice, which maximizes prompt-cache prefix hits (a **cost** saving —
  it won't show in raw token counts). Workers must **not** open SKILL.md files,
  explore the repo, or WebFetch READMEs (`release_worker.py` fetches out-of-context).
- **Worker model:** Haiku for doc-only/mechanical batches, Sonnet when rows carry
  OpenAPI specs or judgment-heavy fields; record the choice in `RELEASE_REVIEW.md`.
The REDUCE step is always single-writer.

## Scope & guardrails

- Run only inside `training-catalog` (guard on `my-website/docusaurus.config.js`).
  Site build commands run from `my-website/`.
- **Never commit, push, or deploy without explicit user approval** — for **both** the
  site repo (release branch → PR to protected `main` → live site) and the catalog
  repo (`dev` → live catalog). Each push is its own human gate. Never push to
  `main` directly (ruleset) or to `docusaurus-demo` (locked archive).
- **The agent never handles the Neo4j password.** The graph/DB sync runs in CI from
  GitHub Secrets (see "Graph & Neo4j sync"). Never read or print any `.env`/secret.
- MAP agents write only to their own `docs/<Component>/` and `api-docs/<Component>/`
  and must **not** edit shared files, run the global build, or run git. Those are
  REDUCE-only.

## Inputs

- **Batch:** the release-testing CSV. Columns (case-insensitive / prefix-matched):
  `Component`, `README`, `Tags…`, `Release Dates`, `OpenAPI JSON`, `Resource Link`,
  `Component Catalog YAML File` (a GitHub link to the component's `component-info.yaml`).
  Rows lacking a given column are skipped by that step. **Tags come from each
  README's `**Tags:**` line**; `Tags…` is only a fallback (and may be dropped from the
  CSV). A component with tags in neither place is **flagged** — `release_worker.py run`
  marks it `failed` with a `FLAG:` error and writes no docs — and goes into
  `RELEASE_REVIEW.md` → Failures & skips. The bundle records `tags_source`.
- **Single component:** its GitHub README URL plus whatever applies.
- **Subset:** pass component names to each step's `--only` (comma-separated).

Confirm the release `YYYY-MM` up front.

## Shared run directory — `.release-run/<YYYY-MM>/` (repo root, gitignored)

All cross-agent state lives in one per-release directory at the repo root (like
`RELEASE_REVIEW.md`). It is **kept between runs** — the manifest is what makes
re-runs skip unchanged components — and always safe to delete (next run rebuilds it).
Create it and normalize the CSV in one step:

```bash
python3 .claude/skills/icicle-release/release_worker.py init \
  --csv <release-testing.csv> --run-dir .release-run/<YYYY-MM> --release <YYYY-MM>
```

```
.release-run/<YYYY-MM>/
  brief.md                  # common worker instructions, written ONCE by the orchestrator
  rows.csv                  # normalized copy of the release CSV (canonical headers)
  bundles/<Component>.json  # one bundle per component, written by MAP workers
  manifest.json             # per-component input hash + status → skip-if-unchanged
  cache/readme/<slug>.md    # fetched README bodies (hashed into the manifest)
  logs/agent-<k>.csv        # "<Component>,<epoch>" completion lines
```

`release_worker.py manifest --run-dir …` reports changed/unchanged per component
without deploying — drop unchanged+ok components from MAP entirely on a re-run.

## MAP — per component (parallel, cap 5; steps sequential within a component)

Each worker handles a slice of ≥ 5 components (see the scale note; below ~10
components, no workers — the orchestrator runs these steps inline). The
**orchestrator** follows each skill per its own `SKILL.md` and distills the
per-component steps **once** into `.release-run/<YYYY-MM>/brief.md`; workers get a
short pointer prompt and execute what the brief says. The mechanical steps are one
call per slice:

```bash
python3 .claude/skills/icicle-release/release_worker.py run \
  --run-dir .release-run/<YYYY-MM> --only "<A>, <B>, …" --log agent-<k>
```

which per component fetches+caches the README (out-of-context), checks Diátaxis/
license structure, runs `readme_parser.py --only`, stages the OpenAPI spec +
prints the config block (if any), checks the resource link (if any), and writes a
**skeleton bundle** with every mechanical field filled. The worker LLM then only
fills the judgment fields in each bundle — `resource.description`,
`resource.placement`, `catalog.depends_on`, `catalog.component_version`, `notes` —
per the sub-skill rules in the brief.

**Worker pointer-prompt template** (byte-identical except lines 2's slice —
guardrails stay inline, everything mechanical lives in `brief.md`):

```
You are MAP worker <k> for icicle-release run <YYYY-MM>.
1. Read .release-run/<YYYY-MM>/brief.md and follow it exactly — your only instruction source.
2. Your components (rows <N>–<M> of .release-run/<YYYY-MM>/rows.csv): <A>, <B>, …
3. Write one bundle per component to .release-run/<YYYY-MM>/bundles/<Component>.json
   (schema in the brief); completion lines go to logs/agent-<k>.csv (release_worker
   --log does this).
4. Final message: exactly one line per component — "<Component>: ok|failed|skipped".
   Nothing else.
Never open any SKILL.md, never explore the repo, never WebFetch a README
(release_worker.py fetches out-of-context), never edit shared files, never run the
global build or git.
```

The skill steps the brief distills, per component:

1. **README structure check — `icicle-readme-skill`.** The doc parser splits on
   `# Tutorials` / `# How-To Guides` / `# Explanation` (delimited by `---`) and lifts
   tags + license, so the README must conform first. Fix upstream if needed.
2. **Deploy docs — `icicle-tc-deploy-doc`.** `readme_parser.py` (repo-root `.venv`),
   `--only "<Component>"`. Writes the disjoint `docs/<Component>/`.
3. **Deploy API docs — `icicle-tc-deploy-api`** (only if `OpenAPI JSON`). Stages the
   spec and writes `api-docs/<Component>/`. The **config-block edit and `gen-api-docs`
   run in REDUCE** (they touch shared `docusaurus.config.js`); the MAP agent just
   emits the config block to apply.
4. **Resource link PREP — `icicle-tc-deploy-resource`** (only if `Resource Link`).
   `check-link`, write the one-sentence description, decide placement. The actual
   `insert` into shared `0_intro.md` happens in REDUCE. **Never invent a version.**
5. **component-info PREP — `icicle-component-info-skill`.** Ensure the upstream
   `component-info.yaml` is valid: **ask about dependencies**, **confirm `componentVersion`**,
   fill `licenseUrl`. Leave `trainingTutorialsUrl` blank here — it's set catalog-side
   in REDUCE (the component's own repo can't know its catalog URL yet).

### Bundle file contract — `bundles/<Component>.json`

Workers do **not** relay results through chat (final message = status lines only).
Each component's shared-file edits travel as a JSON file, which makes REDUCE
resumable and immune to truncated messages. `release_worker.py run` writes the
skeleton; the worker fills the nulls:

```json
{
  "component": "HARP",
  "status": "ok | failed | skipped",
  "error": null,
  "docs_dir": "my-website/docs/HARP/",
  "tags": ["CI4AI"],
  "api": { "slug": "harp", "spec_path": "my-website/api_config_files/harp.json",
           "config_block": "<verbatim docusaurus.config.js plugin block>" },
  "resource": { "name": "HARP", "link": "https://…", "link_ok": true,
                "description": "one sentence", "placement": "top-level | container:<Section>" },
  "catalog": { "source_yaml_url": "https://github.com/…/component-info.yaml",
               "training_url": "https://icicle-ai.github.io/training-catalog/docs/category/<slug>",
               "depends_on": ["PatraToolkit:0.2.0"], "component_version": "1.2.0",
               "release": "2026-07" },
  "notes": ["judgment calls, verbatim, for RELEASE_REVIEW.md"]
}
```

`api` / `resource` are `null` when the CSV row lacks that column (the existing
"rows lacking a column are skipped by that step" rule). Components that failed have
a manifest entry but no ok bundle — REDUCE processes `bundles/*.json` with
`status: ok` in CSV order.

## REDUCE — single writer, sequential

1. **Apply the bundles one at a time** — read `bundles/*.json` (CSV order, `status:
   ok` only): paste each `api.config_block` into `docusaurus.config.js` and run
   `npx docusaurus gen-api-docs <slug> -p openapi-<slug>` (then `api_parser.py
   inject-tags` with the bundle's `tags` + `API` + `Release <YYYY-MM>`); run each
   resource `insert` into `0_intro.md` from the bundle's `resource` fields; re-run
   the doc step for any API component so its `:::tip` cross-link resolves. Collect
   every bundle's `notes` into `RELEASE_REVIEW.md`.
2. **One global build gate** from `my-website/`, fix MDX until clean:
   ```bash
   UMAMI_WEBSITE_ID=local-verify UMAMI_ANALYTICS_DOMAIN=example.com \
   UMAMI_DATA_HOST_URL=https://example.com UMAMI_DATA_DOMAINS=example.com \
   npm run build
   ```
3. **Catalog append + validate** (next section).
4. **Human gates, then pushes** (next section).

## Catalog append + validate (CI-Components-Catalog)

The catalog is a **separate repo**, and **`catalog_parser.py` lives there** —
`CI-Components-Catalog/scripts/catalog_parser.py`, next to `build_graphml.py` and
`load_neo4j.py` (it operates only on catalog files, and CI can call it too). There is
deliberately **no copy in training-catalog**. Run it from the catalog clone root.

> **ICICLE-specific note (by design).** Single-maintainer model, **direct push to
> `dev`**; **`master` is not used** for the component catalog as of writing. Revisit if
> governance changes (multiple maintainers, PR review, a promoted release branch).

1. **Locate the clone.** Find a local `CI-Components-Catalog` checkout; if absent, ask
   the user for a clone URL (then clone) or the existing path. Don't guess.
2. **Fresh `dev`.** `git checkout dev && git pull`; verify you're on `dev`.
3. **Append each entry — `release_catalog.yml` ONLY**, from the CSV's
   `Component Catalog YAML File` link:
   ```bash
   python3 scripts/catalog_parser.py append --catalog release_catalog.yml \
     --source <github blob link to component-info.yaml> \
     --release <YYYY-MM> \
     --training-url https://icicle-ai.github.io/training-catalog/docs/category/<slug>
   ```
   Idempotent: re-appending the same `id` replaces its block in place.
4. **Validate — the guard that prevents a CI crash:**
   ```bash
   python3 scripts/catalog_parser.py validate --catalog release_catalog.yml
   ```
   Every `related_to` must resolve to an existing `id`. `build_graphml.py` raises
   `KeyError` on an unknown ref, so a bad dep would crash `sync-neo4j.yml`. **Do not
   push until validate exits 0.**

### Catalog field rules (the lessons this workflow encodes)

- **`targetIcicleRelease` = the release you're deploying.** Pass `--release <YYYY-MM>`
  for any component being released/updated now. **Exception — rename-only:** when a
  *prior-release* component is merely renamed in the training catalog, **keep its
  original release** (omit `--release`; only change id/name/URLs).
- **`trainingTutorialsUrl` = the deployed category route**,
  `…/docs/category/<slug>`, where `<slug>` is the Docusaurus slug of the component
  folder (lowercase, spaces→`-`, `&`→dropped, e.g. `Intelligent Semantic Segmentation
  & Annotation` → `intelligent-semantic-segmentation--annotation`). **Verify it
  resolves** in the build output (`my-website/build/docs/category/<slug>.html`) — the
  canonical page is the base slug, not a `-1`/`-2` collision variant. Pass
  `--also-usage-url` if the entry's `usageDocumentationUrl` also points at a stale
  training-catalog link.
- **`dependsOn` must resolve — and source `component-info.yaml` files can be stale.** A
  component repo's `component-info.yaml` may carry an unresolvable `related_to` (seen:
  `Patra:0.1.0` where the real id is `PatraToolkit:0.2.0`; `icicleai-tapisui-extension:0.1.1`
  vs the real `:0.1.0`). `append` copies the source verbatim, so **`validate` will flag
  these** — resolve by fixing the upstream `component-info.yaml` (preferred) or correcting the
  ref in `release_catalog.yml`, pinning to the latest matching catalog id. Validate
  after **all** appends (a component may depend on another in the same batch).
- **Rename mechanics:** change `id` + `name` + URLs together; keep everything else
  (including `targetIcicleRelease`); confirm nothing else `related_to` the old id.

## Human gates & pushes

- **H1 — site.** Show the site `git diff` and the clean build. On approval, commit on
  a `release/<YYYY-MM>` branch and push that branch; the user opens the PR to `main`.
  The PR build check must pass, and merging the PR triggers the live GitHub Pages deploy.
- **H2 — catalog.** Show the `release_catalog.yml` diff and the passing `validate`.
  On approval, `git push origin dev` on the catalog repo.

Never push either repo without its explicit approval. Any ambiguity (versions,
dependencies, unresolved `validate`) pauses for the human.

## Graph & Neo4j sync (CI — no agent involvement)

Pushing `release_catalog.yml` to `dev` triggers the catalog repo's
`.github/workflows/sync-neo4j.yml`:
1. `build_graphml.py` regenerates `release_catalog.graphml` from the yml and commits it
   back (`[skip ci]`), outputting the commit SHA.
2. `load_neo4j.py` wipes Neo4j and APOC-imports the graphml from a **SHA-pinned raw
   URL**, with credentials from **GitHub Secrets**.

The agent's only job is to leave `release_catalog.yml` valid and pushed. It does **not**
run the notebook or touch the Neo4j password. If you need a manual re-ingest, run
`scripts/load_neo4j.py` locally with a `.env` (which the agent must not read).

## Autorun mode (`--autorun`)

For a fully unattended run up to (and including) the clean build and catalog
validate. Invoked as `/icicle-release <csv-or-component> --autorun [<YYYY-MM>]`.

- **One question maximum, at kickoff:** the release `YYYY-MM` — and only if it
  wasn't passed in the invocation. After that, **no mid-run questions of any kind**
  (no AskUserQuestion, no "should I…?" pauses).
- **Wherever a skill says "ask"** (component dependencies, `componentVersion`,
  resource descriptions, ambiguous tags, stale `related_to` refs), make the
  best-supported choice from the README / repo / existing catalog — and **log it**.
- **`RELEASE_REVIEW.md`** (repo root, overwritten each run) is the contract with the
  human. Sections: **Per-component summary** (what was deployed/updated, OK/FAIL),
  **Decisions made** (each judgment call + the evidence used), **Failures & skips**
  (e.g. a 404 README — record, skip that component's dependent steps, continue),
  **Open questions** (anything genuinely unresolvable), **Build & validate status**.
- **Never stall on a blocker:** record it, skip what depends on it, keep going with
  the rest of the batch.
- **Hard stop after REDUCE:** clean global build + `catalog_parser validate` = 0.
  In autorun the H1/H2 gates are **not** interactive prompts — they are the user
  reviewing `RELEASE_REVIEW.md` + `git diff` in both repos afterwards, editing if
  needed, and pushing manually. **Autorun never commits and never pushes.**

## Order of operations

```
SETUP: release_worker.py init → .release-run/<YYYY-MM>/ (rows.csv, manifest)
       orchestrator writes brief.md ONCE; manifest drops unchanged components
MAP (parallel, cap 5, ≥5 components/worker — disjoint per-component work):
  per slice: release_worker.py run --only … --log agent-<k>
             (readme-validate → deploy-doc → deploy-api-prep → resource-prep)
             → worker fills judgment fields in bundles/<Component>.json
REDUCE (serial, single writer):
  read bundles/*.json → apply config/resource edits → ONE global npm run build (fix MDX)
  → catalog_parser append (--release, --training-url) → catalog_parser VALIDATE (must pass)
HUMAN GATES:
  H1 review site diff  → push release/<YYYY-MM> branch → user merges PR to main (deploys)
  H2 review release_catalog.yml diff (+ validate 0) → push CI-Components-Catalog dev
CI (automatic): sync-neo4j.yml → build_graphml → commit graphml → load_neo4j ingest
NOTES (final): icicle-release-notes → ICICLE-Release-<YYYY-MM>.md (gitignored draft)
TAG (optional, H3): after merge + green deploy → release.yml with vYYYY.MM.N
```

Do not commit/push either repo without explicit user permission.

## Release notes — final step (`icicle-release-notes`)

After the gates, hand off to the **`icicle-release-notes`** sub-skill to draft the
public announcement. It is deliberately last: it *describes* what was published, so it
consumes what the earlier steps produced rather than re-deriving anything —

- **name / version / description / source URL** ← the catalog entries appended in
  REDUCE (which came from each component's `component-info.yaml`, validated by
  `icicle-component-info-skill`)
- **new vs changelog** ← the accumulated `Release <YYYY-MM>` frontmatter tags that
  `readme_parser.py` merged onto each deployed doc
- **category heading** ← `primaryThrust`, falling back to the component's canonical
  README tags (from `icicle-readme-skill`) when the thrust is a retired one

Output is `ICICLE-Release-<YYYY-MM>.md` at the repo root — gitignored, for review and
publication to the website / mailing list. It edits nothing else. See its `SKILL.md`.

## Release tag — optional last step (H3)

Once the release PR is merged **and** the deploy run on `main` is green, offer to mark
the release. Ask first; never tag without explicit approval.

- **Version:** `vYYYY.MM.N` — the ICICLE release month, `N` = 0 for the first tag that
  month, then 1, 2, … for later fixes. Check existing tags (`git tag -l 'v*'`) and pick
  the next free number.
- **How:** the user runs **Actions → Release tag → Run workflow** with that version
  (`.github/workflows/release.yml`). It tags the tip of `main` and publishes a GitHub
  Release with auto-generated notes. Alternatively, on approval, `git tag -a <tag>
  origin/main -m "Training Catalog release <tag>" && git push origin <tag>`; the same
  workflow then creates the Release.
- **Notes:** suggest pasting the reviewed `ICICLE-Release-<YYYY-MM>.md` into the
  Release description on GitHub.
- These git tags are separate from the `Release <YYYY-MM>` doc tags, and tagging does
  not deploy anything.
