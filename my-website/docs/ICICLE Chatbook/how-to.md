---
tags:
  - AI4CI
  - Software
title: "ICICLE Chatbook: How-To Guides"
sidebar_label: "How-To Guides"
pagination_label: "How-To Guides"
description: "How-To Guides for ICICLE Chatbook. An interactive marimo app with two modes, switched by tabs at the top of the page:"
---
# How-To Guides

## Configure the app (environment variables)

No service address or collection name is built into the app — all of them come from the environment.

- **Locally:** `cp .env.example .env` and fill it in. marimo loads `.env` from the project root on start.
- **On a Tapis pod:** set the same keys in the pod's environment and restart the pod. `.env` is never copied into the image.

If a required key is missing, the top of the page lists it and nothing else runs until it is set.

**Required**

| Key | What to put there |
| --- | --- |
| `LITELLM_BASE_URL` | Base address of the OpenAI-compatible model proxy (LiteLLM). The app calls `/v1/models`, `/model/info` and `/v1/chat/completions` under it |
| `EMBED_BASE_URL` | Base address of the ICICLE AI embed service (`/v1/embed`, `/v1/model`) |
| `VECTOR_BASE_URL` | Base address of the ICICLE AI vector service (v1 for the RAG Lab, v2 for ICICLE Chat) |
| `PORTAL_URL` | The Tapis portal users sign in to and copy their token from |
| `KB_COLLECTION` | Shared collection ICICLE Chat searches |
| `KB_TOPIC` | Topic inside that collection to search |

Give addresses without a trailing slash.

**Optional**

| Key | Default | Purpose |
| --- | --- | --- |
| `KB_SEARCH_MODE` | `hybrid` | ICICLE Chat search: `hybrid`, `similarity`, `mmr` or `keyword` |
| `KB_TOP_K` | `5` | Passages ICICLE Chat reads per question |
| `ICICLE_EVAL_ENABLED` | `1` | Answer checking (G-Eval) on by default in the RAG Lab |
| `ICICLE_JUDGE_MODEL` | `gpt-oss-120b` | Preferred checker model |
| `ICICLE_TOKEN_SOURCE` | `auto` | Where the Tapis token comes from: `auto`, `cookie`, `manual` |
| `TAPIS_TOKEN` | *(empty)* | Prefills the token box for local runs. Never set it on a shared pod |
| `MLFLOW_*` | off | Run and trace logging; see [Score answers with an LLM judge (G-Eval) and log to MLflow](#score-answers-with-an-llm-judge-g-eval-and-log-to-mlflow) |

## Set up the shared collection for ICICLE Chat

The **💬 Chat with ICICLE AI** tab searches one shared collection through the vector service's v2 API (`GET /v2/collections?scope=shared`, then `POST /v2/search`). Every signed-in user of the tenant can search a shared collection; only its editors can add to it.

**1. On the vector service** (v2), declare the collection in `SHARED_COLLECTIONS` and restart the pod. Its `dimension` and `embedding_model` must match what the embed service returns from `GET /v1/model` (`dim` and `model`):

```bash
SHARED_COLLECTIONS={"shared_docs":{"dimension":768,"embedding_model":"onnx-community/embeddinggemma-2-ONNX","editors":["<your-tapis-username>"],"admins":["<your-tapis-username>"]}}
```

**2. Fill it** as an editor: embed each passage with the embed service (`input_type: "document"`) and `POST /v2/collections/shared_docs/embeddings` (with `topic: "icicle-kb"`) with the same `embedding_model`. See the vector service's `docs/shared-collections.md`.

**3. On this app**, set these keys (see [Configure the app](#configure-the-app-environment-variables)):

| Variable | Default | Meaning |
| --- | --- | --- |
| `KB_COLLECTION` | *(required)* | Name of the shared collection, e.g. `shared_docs` |
| `KB_TOPIC` | *(required)* | Only search passages filed under this topic, e.g. `icicle-kb` |
| `KB_SEARCH_MODE` | `hybrid` | `hybrid` (meaning + keywords), `similarity`, `mmr` or `keyword`. Hybrid falls back to similarity on collections without a keyword index |
| `KB_TOP_K` | `5` | Passages read per question |

Before searching, the app checks that the collection exists, isn't empty, and was built with the same embedding model and vector size the embed service uses now. If any check fails, the tab explains why instead of returning unrelated passages. Each query also sends `embedding_model`, so the service rejects a mismatch too.

In ICICLE Chat the RAG Lab's experiment settings don't apply: retrieval uses the values above, the conversation is always remembered, and answers aren't judged.

## Get a Tapis access token

1. Open the Tapis portal (the address in `PORTAL_URL`) and sign in (TACC account, fresh signup, or CILogon).
2. Click your **username** in the bottom-left corner.
3. Choose **Copy Access Token** and paste the JWT into the notebook.

![Where to copy your Tapis access token in the ICICLE AI portal](https://raw.githubusercontent.com/ICICLE-ai/icicle-chatbook/main/assets/access_token_ss.png)

> ⏰ Tokens expire after ~4 hours. If you start seeing `401 Token expired`, refresh the token from the Tapis UI and paste it again.

## Tune how documents are added and answered

**🔧 Advanced options for adding documents** (under the Step 2 box):

- **Label** — a topic label stored with every passage you add (e.g. `paper-2024`). One collection can hold several labels; the chat can later search one of them or all. The collection itself is named next to the **🚀 Add document** button.
- **Passage size / Overlap between passages** — the chunking budget in tokens. Larger passages keep more context per vector; overlap reduces "split at a bad spot" misses.

**⚙️ Answer settings** (in Step 3, above the question box):

- **AI model** — the list is fetched live from LiteLLM's `/v1/models` when you sign in, so it always matches what TACC actually hosts (audio models like `whisper-large-v3` are filtered out). The line under it shows the model's limits, read from LiteLLM's `/model/info`; models that don't publish limits use safe defaults.
- **Answer length** — *Short* (~400 tokens), *Medium* (~1,200) or *Detailed* (~3,000, the default). The cap never exceeds the model's own maximum output, or half its context window, and shrinks further so the prompt and reply always fit. Each length also changes how the model is asked to write. If a reply still hits the cap, the answer is marked as cut off.
- **🧠 Remember the conversation** — see [Take notes while you read](#take-notes-while-you-read-study-mode).
- **🔬 Experiment settings → Passages to read per question** (top-K) — how many passages to pull back per question. Raise it for broader context; lower it to keep prompts tight.
- **🔬 Experiment settings → How to pick passages** — the rerank method; see [Choose a rerank method](#choose-a-rerank-method).
- **🔬 Experiment settings → Checking answers** — turn the second-AI answer check on or off and choose the **checker model**. The model answering your questions is never offered as the checker; see [Score answers with an LLM judge](#score-answers-with-an-llm-judge-g-eval-and-log-to-mlflow).

## Manage collections and choose what to chat with

**🗂️ Your saved collections** (below the Step 2 box) lists every collection you own — three per page, with
page numbers to click — showing its passage count, labels and vector dimension. The table's own
toolbar lets you search and filter it.

- **💬 Use in chat** — select **one** row to point the chat at it. That row is highlighted and marked
  **💬 Selected** in the table, and a green *Now asking about …* banner appears
  above the chat with an **Only documents labelled** picker: **All labels**, or one label to narrow
  retrieval to a single document.
- **Adding a document** also points the chat at the collection you just filled, filtered to the label you
  added it under.
- **🗑️ Delete selected…** — select **one or more** rows. A red confirmation lists them first, and only
  **Yes, delete permanently** removes them. **Cancel** leaves everything as it was.
- Until a collection is picked or ingested, the chat asks you to do one or the other.

Collections are **private to your token**: the vector service keeps each user's collections
separately, so two people can both have `icicle-demo-collection` without seeing each other's data.
Names are normalised by the service — `icicle-demo-collection` is listed as `icicle_demo_collection`
and both refer to the same collection.

## Choose a rerank method

Plain vector search returns the top-K chunks by cosine similarity. Reranking asks the vector service
for a wider shortlist (`max(20, 5 × top-K)` candidates) and reorders it before the top K reach the
model. Pick one in *🔬 Experiment settings → How to pick passages*:

| Method (label in the app) | What it does | Pick it when | Cost |
| --- | --- | --- | --- |
| **MMR** — *Relevant and varied* *(default)* | Balances relevance against diversity, so near-duplicate chunks don't crowd the context | General use; documents that repeat themselves or overlapping chunks | Fast |
| **Cross-encoder** — *Most accurate, slowest* | A model reads the question and each chunk *together* and scores true relevance | Precise questions where the best chunk must win; the most accurate option | Slowest; the first call loads the model |
| **Cosine rescore** — *Exact re-sort* | Recomputes exact cosine over the shortlist and re-sorts | You want plain similarity ranking, minus the small errors of approximate search | Fast |
| **Off** — *Closest matches only* | Top-K straight from vector search | Baseline comparisons, or the fastest answers | Fastest |

With reranking on, each chunk under an answer shows both its **rerank score** (what the order is based
on) and its original cosine **score**, and the footer names the method used. The method is also logged
to MLflow, so you can compare methods on the **Found the right passages** score. If the cross-encoder
isn't installed on the service, the answer says so — pick another method.

## Take notes while you read (Study mode)

A question occurs to you halfway through a long answer, and asking it scrolls away what you were
reading. **📚 Study mode** (the switch beside **💬 Chat**) puts a notes panel next to the conversation.

1. Type a thought, click **➕ Add**, and tag it **❓ Ask later** or **📝 Just a note**. Notes are never
   sent anywhere; **✖** drops an item.
2. Click **📤 Ask N questions**. With two or more queued you can tick **Answer them together in one
   reply** — one prompt, one retrieval, faster but less precise.
3. A confirmation panel lists what will go out before anything is sent.
4. **⬇️ Download this run (.md)** downloads every question and answer, the setup each was answered
   with (collection, model, answer length, passages, rerank method), any answer-check scores, and your
   notes. Chats aren't saved in this release, so download anything you want to keep.
   **🧹 Start a new conversation** clears the screen and the remembered turns.

Both ways of asking feed one conversation. The question box stays at the top; the newest answer sits
right under it and earlier questions are listed below that, newest first. While an answer is being
written, its question and a progress note take the newest-answer slot, so nothing above the chat moves.
The switch only shows
or hides the panel, so nothing is lost.

By default the conversation **remembers itself**: the last three turns are folded into the prompt, so
a follow-up like *"explain the second one"* resolves against what was just said. Retrieval still
embeds your question on its own, so chunk selection stays predictable. Turn the behaviour off with
the **🧠 Remember the conversation** switch in **⚙️ Answer settings**.

## Score answers with an LLM judge (G-Eval) and log to MLflow

Every answer can be graded in the background by a second model, with the scores logged to MLflow so
you can see whether a settings change actually helped.

### What gets scored

Four dimensions, each 1–5, each judged by its own prompt:

| Dimension | Question it answers |
| --- | --- |
| **Faithfulness** | Is every claim in the answer supported by the retrieved chunks? (the hallucination check) |
| **Answer relevance** | Does the answer address what was actually asked? |
| **Context relevance** | Were the retrieved chunks any good? — this scores the **retriever**, so it's the number to watch when tuning Top-K and chunk size |
| **Coherence** | Is the answer well organised and readable? |

Alongside those, each turn logs metrics that cost nothing extra: mean/max/min retrieval score,
per-stage latency (embed, retrieve, chat, judge), chunk count, answer length, token usage
(`prompt_tokens`, `completion_tokens`, `total_tokens`) and whether the answer was cut off
(`answer_truncated`).

The checker is **never the model that answered**, because a model asked to grade its own output
scores it generously. The answering model is left out of the checker list, and the default is
`ICICLE_JUDGE_MODEL` (or the first other working model). With only one model available, answer
checking is unavailable.

### Turning it on

Evaluation runs by default and shows scores inline. MLflow logging is separate: the **hosted
chatbook already logs to the ICICLE MLflow pod**, so there's nothing to set up. Running locally, it
stays off until you point it at an MLflow of your own:

```bash
export MLFLOW_ENABLED=true
export MLFLOW_TRACKING_URI="https://<your-mlflow>"
uv run marimo run notebooks/rag_chat_marimo.py
```

| Variable | Default | Purpose |
| --- | --- | --- |
| `MLFLOW_ENABLED` | `false` | Master switch for metric logging |
| `MLFLOW_TRACKING_URI` | *(empty)* | MLflow server. Empty → logging disabled |
| `MLFLOW_EXPERIMENT` | `icicle-chatbook` | Experiment to log into |
| `MLFLOW_TIMEOUT_SECONDS` | `2.0` | Per-call timeout |
| `MLFLOW_LOG_CONTENT` | `1` | Log questions/answers/rationales; `0` = metrics only |
| `MLFLOW_TRACING_ENABLED` | follows `MLFLOW_ENABLED` | GenAI trace emission (the Traces tab) |
| `ICICLE_JUDGE_MODEL` | `gpt-oss-120b` | Default judge model |
| `ICICLE_EVAL_ENABLED` | `1` | Judge kill switch |
| `ICICLE_TOKEN_SOURCE` | `auto` | Where the Tapis token comes from — `auto`, `cookie`, `manual` |

These are read at startup, so set them before launching. On a pod they go in the pod's environment
config; nothing MLflow-related is baked into the image. In the app you can still switch judge model
or turn judging off for the session.

One MLflow run per session, one step per turn, so each dimension plots as a curve. Give it its own
experiment name — `icicle-ai-embed-service` logs one run per *request*, and mixing both shapes in one
experiment makes the run table unreadable.

> ⚠️ **Cost:** 4 extra model calls per answer. **Privacy:** questions, answers, chunks and judge
> reasoning are logged; `MLFLOW_LOG_CONTENT=0` keeps metrics only.

### Trace each turn into MLflow's GenAI tab

Metrics fill MLflow's *experiment* table; the **Traces** tab shows one RAG turn as a tree. Set
`MLFLOW_TRACING_ENABLED=true` (it follows `MLFLOW_ENABLED`). Needs MLflow 3.x with a SQL-backed
store — a file store can't ingest traces.

| Span | Type | Carries |
| --- | --- | --- |
| `rag_turn` | `CHAIN` | question, answer, topic/top-K/rerank method, per-stage latency |
| `embed_query` | `EMBEDDING` | vector dimension |
| `retrieve` | `RETRIEVER` | retrieved (and reranked) chunks as `Document`s, with scores and provenance |
| `generate` | `LLM` | model id, chunk count, answer |

The `RETRIEVER` type matters: MLflow's built-in RAG judges only see retrieval when a span is typed
that way with `Document` outputs. `MLFLOW_LOG_CONTENT=0` applies here too — spans keep their shape
and drop the text.

### Which models are actually up

`GET /v1/models` lists what the proxy is configured with, not what answers. So once your token
validates, the notebook pings every model in the background and marks both dropdowns: **✅** answered,
**❌** didn't (sorted last). One line underneath gives the tally and a **🔄 Re-check** button. A model
that fails its ping is never left selected.

### Reading the results

Scores appear under each answer as a plain-language **🧪 Answer check**, out of 5 and colour-coded
(🟢 4–5 · 🟡 3–3.9 · 🔴 below 3). They land a few seconds after the answer — the judge runs in a
background thread.

| Shown as | G-Eval dimension | What it checks |
|---|---|---|
| Sticks to the document | Faithfulness | Every claim is backed by the retrieved passages |
| Answers the question | Answer relevance | It addresses what was asked |
| Found the right passages | Context relevance | Retrieval quality, judged without seeing the answer |
| Clearly written | Coherence | Structure and readability |

**What do these scores mean?** expands each check with the judge's own reasoning.

## Sign-in: pasted token or Tapis session

On a Tapis pod the browser already holds an `X-Tapis-Token` cookie, and marimo passes the request to
the kernel — so the notebook reads the token from there, validates on load, and tucks the paste box
and the token walkthrough into a collapsed *Session expired? Paste a token instead* fallback. Locally
there's no cookie, so you paste one as usual.

| `ICICLE_TOKEN_SOURCE` | Behaviour |
| --- | --- |
| `auto` *(default)* | Cookie if there is one, otherwise paste — right in both places |
| `cookie` | Same, but says so when the cookie is missing |
| `manual` | Ignore the cookie; test the paste flow on a pod |

Tokens expire after ~4 hours, and the pod's cookie is **not** refreshed by being signed in at the Tapis
portal — that's a separate login. When the cookie's token has expired, the notebook shows the paste box
up front; paste a fresh token (or clear the site's cookies and reload to sign in again). **🔄 Re-check
Tapis session** re-reads the cookie the browser holds at click time.

### Preload a token via environment variable

Locally, skip the paste step by exporting `TAPIS_TOKEN` before launching marimo — the token input
prefills from `os.environ["TAPIS_TOKEN"]`.

```bash
export TAPIS_TOKEN="eyJ..."
uv run marimo run notebooks/rag_chat_marimo.py
```

## Reset the local environment

If dependencies get out of sync or you want a clean rebuild:

```bash
rm -rf .venv uv.lock
uv sync
```
