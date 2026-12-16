---
tags:
  - CI4AI
  - AI4CI
  - Software
title: "ICICLE Vector DB Service: How-To Guides"
sidebar_label: "How-To Guides"
pagination_label: "How-To Guides"
description: "How-To Guides for ICICLE Vector DB Service. Quickstart · Configuration · API · Architecture · Docs · Issues"
---
# How-To Guides

## How to get your access token

Every endpoint except `/healthz`, `/readyz` and `/v2/capabilities` needs a JWT whenever auth is on. Get it from your identity provider and send it in the header the deployment expects: `Authorization: Bearer <token>` (oidc) or `X-Tapis-Token: <token>` (tapis). `GET /v2/capabilities` → `auth.headers` shows which. The examples here use `Authorization: Bearer`.

ICICLE AI users: in the [ICICLE AI Tapis UI](https://icicleai.tapis.io), click your username (bottom left) → **Copy Access Token**, and send it as `X-Tapis-Token`.

![Getting your Tapis access token](https://raw.githubusercontent.com/ICICLE-ai/icicle-ai-vector-service/main/docs/images/tapis-access-token.png)

## How to configure authentication

Authentication is vendor-neutral and set entirely through environment variables:

| `AUTH_PRESET` | For | You also set |
|---|---|---|
| `none` *(default)* | Local development, trusted networks | Nothing. Every request acts as `AUTH_ANONYMOUS_USER`, and a warning is logged at startup |
| `oidc` | Keycloak, Auth0, Entra ID, Okta, Google, … | `AUTH_ISSUER` (keys found by OIDC discovery), usually `AUTH_AUDIENCE` |
| `tapis` | Tapis tenants | `AUTH_ISSUER`, `AUTH_JWKS_URL`, `AUTH_TENANTS` |

- Several issuers can be accepted at once with `AUTH_ISSUERS`.
- Headers, claims, audience and algorithms can each be overridden with `AUTH_*` variables.
- Signing keys are cached per issuer and refreshed on key rotation.
- Tokens from issuers that aren't configured are rejected without any network call.

Full list, caching details and provider examples: [docs/configuration.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/configuration.md#auth).

| Problem | Status | `code` |
|---|---|---|
| No token | `401` | `unauthenticated` (the message lists the accepted headers) |
| Expired, malformed, wrongly signed or unknown-issuer token | `401` | `unauthenticated` (generic message) |
| Token from a tenant that isn't allowed | `403` | `forbidden` |

## How to add embeddings

```bash
curl -s -X POST localhost:8000/v2/collections/biology/embeddings \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"items": [{
        "embedding": [0.12, -0.34, 0.56],
        "chunks": ["Photosynthesis converts light into chemical energy."],
        "embedding_model": "BAAI/bge-base-en-v1.5",
        "topic": "plant",
        "metadata": {"source": "notes.pdf", "page": 1}
      }]}'
```

- Up to `MAX_BATCH` (256) items per call, all with the same dimension.
- The first write creates the collection and fixes its dimension.
- `topic` and `metadata` can be filtered on later.
- `chunks` (or `text`) feed keyword search and the cross-encoder.

## How to search

One endpoint, `POST /v2/search`. Pick a `mode`:

| `mode` | Send | Use it for |
|---|---|---|
| `similarity` | `query_embedding` | Semantic match (the default choice) |
| `mmr` | `query_embedding` (+ `fetch_k`, `lambda`) | Results without near-duplicates |
| `keyword` | `query_text` | Exact terms, names, codes |
| `hybrid` | both | General RAG: meaning plus exact terms |

Narrow any mode with `filter`:

```json
"filter": {"topic": "plant", "metadata": {"source": ["a.pdf", "b.pdf"]},
           "text_contains": "chlorophyll", "created_after": "2026-01-01T00:00:00Z"}
```

Keyword and hybrid search work on collections created by v2. Older collections answer `409 sparse_index_missing`, while similarity and MMR keep working on them. See [docs/search.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/search.md) for how each mode works and how to tune it.

## How to rerank

Add a `rerank` stage to any search:

```json
{"collection": "facts", "mode": "similarity", "query_embedding": [...],
 "query_text": "What is the capital of France?", "top_k": 5,
 "rerank": {"method": "cross_encoder", "fetch_k": 50}}
```

- **`cross_encoder`** reads the query and each passage together, so it judges relevance rather than vector distance. It needs `query_text`. `rerank_score` is 0–1. It runs in-process on CPU (ONNX) by default, or on a separate reranking service (below).
- **`cosine_rescore`** recomputes exact cosine similarity over the candidates. It needs `query_embedding`.

Choose a model with `rerank.model` from `GET /v2/capabilities`.

## How to use an external reranker (CPU or GPU service)

Point the service at any reranking server that speaks one of two common APIs:

```bash
# Text Embeddings Inference (POST /rerank)
RERANK_BACKEND=tei
RERANK_URL=http://reranker:8080/rerank
RERANK_MODEL=BAAI/bge-reranker-base   # the model that server hosts

# vLLM, Infinity, Jina or Cohere (POST /v1/rerank)
RERANK_BACKEND=cohere
RERANK_URL=http://reranker:8000/v1/rerank
RERANK_MODEL=BAAI/bge-reranker-base
RERANK_API_KEY=<optional bearer token>
```

- The API and requests stay the same. Only the place where scoring runs changes.
- If the reranker is down or times out (`RERANK_TIMEOUT_SECONDS`, default 10), a cross-encoder rerank request answers `503`. Searches without rerank are unaffected.
- `tei` hosts one model, so only `RERANK_MODEL` can be requested. With `cohere`, requests can pick any model in `RERANK_ALLOWED_MODELS`.

## How to share a collection with everyone in the tenant

Declare it in the environment and restart. Without `SHARED_COLLECTIONS` the service runs with personal collections only.

```bash
SHARED_COLLECTIONS={"shared_docs":{"dimension":768,"embedding_model":"google/embeddinggemma-300m","editors":["alice","bob"],"admins":["alice"]}}
```

`dimension` and `embedding_model` must match the model your clients embed with. The service never runs that model: it rejects vectors of another length, and requests that name a different model.

| Field | Set it to |
|---|---|
| `dimension` | Your model's output size, from its model card (e.g. 768) |
| `embedding_model` | The model name your clients send as `embedding_model` |
| `editors` | Usernames (as in the token) who may add, update and delete points |
| `admins` | Editors who may also empty or delete the collection (default: all editors) |

- Every user can search `shared_docs`.
- Clients use the same endpoints with `"collection": "shared_docs"`.
- Several collections, or a mounted file instead (`SHARED_COLLECTIONS_FILE`): see [docs/shared-collections.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/shared-collections.md).

## How to update and delete

```bash
# Partial update; the keyword index follows the new text
curl -s -X PATCH localhost:8000/v2/collections/biology/embeddings/$ID \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"topic": "botany"}'

# One point
curl -s -X DELETE localhost:8000/v2/collections/biology/embeddings/$ID -H "Authorization: Bearer $TOKEN"

# Many points: by ids, by filter, or all
curl -s -X POST localhost:8000/v2/collections/biology/embeddings:delete \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"filter": {"topic": "botany"}}'

# Everything you own, across your personal collections (shared data is untouched)
curl -s -X DELETE "localhost:8000/v2/collections?confirm=true" -H "Authorization: Bearer $TOKEN"
```

## How to deploy on Tapis (or anywhere)

1. Use the published image `ghcr.io/icicle-ai/icicle-ai-vector-service:<version>`.
2. Set the environment variables from `.env.example` on the pod. For Tapis that means `AUTH_PRESET=tapis` plus `AUTH_ISSUER`, `AUTH_JWKS_URL` and `AUTH_TENANTS`. Pods upgraded from v1 **must rename** `TAPIS_ISSUER` → `AUTH_ISSUER`, `TAPIS_JWKS_URL` → `AUTH_JWKS_URL`, `TAPIS_TENANT_ID` → `AUTH_TENANTS` and add `AUTH_PRESET=tapis`. Startup refuses to run while an old name is set, rather than starting without authentication.
3. Set `WEB_CONCURRENCY` (default `2`). Start with `1`, load-test, then try `2` (see [Design choices](./explanation.md#design-choices)).
4. Restart. The pod is ready when `/readyz` returns `200`.

Sizing (workers, CPU pool, memory), logging and upgrade notes are in [docs/operations.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/operations.md).

## How to run the tests

```bash
uv pip install -e ".[dev]"
pytest -q --cov                 # as CI runs it; coverage floor in pyproject.toml
python scripts/export_openapi.py  # after changing a route or schema (CI checks it)
```

The suite is hermetic: it uses an in-memory Qdrant and a stubbed user, so it needs no server and no token. Only the small BM25 and cross-encoder models download, once.

| Folder | What it covers |
|---|---|
| `tests/unit` | Filters (property-based), auth with real signed tokens, settings, logging, components, startup |
| `tests/contract` | One behavioural suite run against every vector-store implementation |
| `tests/v1` | The deprecated API, unchanged, including the isolation guarantees |
| `tests/v2` | Search modes, embeddings, collections, shared-collection access, event-loop and log-privacy checks, a second backend |

Load and quality benchmarks are in [benchmark/](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/benchmark/README.md).
