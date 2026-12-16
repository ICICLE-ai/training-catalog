---
tags:
  - CI4AI
  - AI4CI
  - Software
title: "ICICLE Vector DB Service: Explanation"
sidebar_label: "Explanation"
pagination_label: "Explanation"
description: "Explanation for ICICLE Vector DB Service. Quickstart · Configuration · API · Architecture · Docs · Issues"
---
# Explanation

## Architecture

```mermaid
flowchart LR
    C[Clients] -- JWT --> API["FastAPI<br/>v2 (+ deprecated v1)"]
    API --> S[Services]
    S --> VS{{VectorStore interface}}
    VS --> Q[(Qdrant)]
    S --> P[[CPU pool<br/>BM25 · MMR · ONNX cross-encoder]]
    S -. optional .-> R[(Reranker service<br/>TEI · vLLM · Infinity)]
```

- Routes call services.
- Services depend only on the `VectorStore` interface, so another database is one adapter plus a passing contract test.
- CPU-heavy work runs in a bounded thread pool, so it never blocks the event loop.
- By default the image runs two uvicorn workers.

More in [docs/architecture.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/architecture.md).

## Design choices

| Choice | Why | Trade-off / when to change |
|---|---|---|
| A stateless service in front of the vector database | Adds per-user isolation, shared-collection roles, hybrid search and reranking from your login tokens. Qdrant alone has one key that sees all data | One extra hop (a few ms). Scale the service and the database separately |
| The database behind an interface (`VectorStore`) | Swapping Qdrant for another database is one adapter plus a passing contract test | Features a database lacks fall back to the service or answer `501` |
| One physical collection per user and name | Strong isolation; deleting a user's data is dropping their collections | Many users × collections strains Qdrant; then move to one collection with a tenant field |
| Clients send vectors; the service never embeds | Any embedding model works, and no GPU is needed here | Shared collections must declare the clients' model and dimension |
| Reranker in-process on CPU (ONNX) by default | No extra service, no network, runs anywhere; small models are fast on a shortlist | Each worker loads its own copy. Use an external reranker for GPUs, big models or heavy traffic |
| Cheap math (BM25, MMR, RRF) stays in-process | Milliseconds of work; a network hop would cost more | — |
| CPU work in a bounded thread pool | The event loop keeps serving while models run | Pool size = CPU limit ÷ workers, set automatically |
| `WEB_CONCURRENCY` workers (default 2) | A second event loop uses another core for parsing and validation | Memory: every worker holds its own models. Start with 1, measure, then try 2 |
| All configuration from env; auth by preset | One image deploys anywhere without code changes | Misconfiguration fails at startup, not at request time |
| English only (BM25, rerank models) | Matches the models shipped | Other languages need other models |

## How user isolation works

- **Identity comes only from the signed token**, verified against a configured issuer. A `user_id` sent in a request body is ignored.
- **Personal collections are physically separate.** `alice` + `biology` is stored as `alice_<hash>__biology`. The hash covers both tenant and username, so two users can never share a collection.
- **Every query is also pinned to the caller** (`user_id = caller`) as defence in depth. That rule is built in exactly one function, and caller filters can only narrow results, never widen them.
- **Other users' ids answer `404`**, the same as missing ones, so nobody can tell what exists.
- **Shared collections live under a reserved prefix** that no user namespace can produce. Readers, editors and admins are enforced in one module.
- **Logs never contain user information.** That covers usernames, collection names, query text and IPs. Tests enforce it.

## Why v2

- Hybrid and keyword search need query text, with different required fields per mode, and reranking belongs inside the same call.
- Fitting that into `/v1/retrieve` and `/v1/rerank` would have changed what their fields mean and broken existing clients.
- So `/v2` is a new strict contract with RFC 9457 errors, and `/v1` stays as deprecated adapters over the same code.

The migration table is in [docs/api.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/api.md#migrating-from-v1).

---

# Reference

## API endpoints

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `POST` | `/v2/search` | yes | Search: `similarity`, `mmr`, `hybrid` or `keyword`, optional `rerank` |
| `GET` | `/v2/collections` | yes | List collections you can read (personal and shared) |
| `DELETE` | `/v2/collections?confirm=true` | yes | Delete everything you own (shared data untouched) |
| `GET` | `/v2/collections/{c}` | yes | Inspect one collection |
| `DELETE` | `/v2/collections/{c}` | yes | Delete one collection (shared: admins only) |
| `POST` | `/v2/collections/{c}/embeddings` | yes | Add embeddings (batch) |
| `GET` | `/v2/collections/{c}/embeddings` | yes | Page through embeddings |
| `GET` · `PATCH` · `DELETE` | `/v2/collections/{c}/embeddings/{id}` | yes | Read / update / delete one embedding |
| `POST` | `/v2/collections/{c}/embeddings:delete` | yes | Delete by ids, filter, or all |
| `GET` | `/v2/capabilities` | no | Modes, rerank models, store features, limits, auth header |
| `GET` | `/healthz` · `/readyz` | no | Liveness · readiness |
| | `/v1/*` | yes | **Deprecated**, still served. See [docs/api.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/api.md#versioning) |

Errors on `/v2` are RFC 9457 `application/problem+json` with a stable `code`.

## Configuration at a glance

Only `QDRANT_URL` is always required. Every variable, with defaults: [docs/configuration.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/configuration.md).

| Variable | Default | Purpose |
| --- | --- | --- |
| `QDRANT_URL` / `QDRANT_API_KEY` | — / none | Vector store |
| `AUTH_PRESET` | `none` | `none`, `oidc` or `tapis` |
| `AUTH_ISSUER` / `AUTH_JWKS_URL` | — / discovered | Token issuer (required for `oidc`/`tapis`) |
| `AUTH_TENANTS` | — | Accepted tenants (required for `tapis`) |
| `AUTH_HEADERS` | from preset | Token headers, e.g. `X-Tapis-Token,Authorization` |
| `RERANK_BACKEND` | `onnx` | `onnx` (in-process), `tei` or `cohere` (remote, needs `RERANK_URL`) |
| `RERANK_MODEL` | `Xenova/ms-marco-MiniLM-L-6-v2` | Default cross-encoder |
| `RERANK_PRELOAD` | `false` | Load the reranker at startup |
| `SHARED_COLLECTIONS` | none | Shared collections (JSON), see above |
| `WEB_CONCURRENCY` | `2` | Uvicorn workers; start with `1` and measure |
| `ALLOWED_ORIGINS` | `*` | Browser origins (CORS) |
| `LOG_FORMAT` / `LOG_LEVEL` | `text` / `INFO` | Logging |

## Documentation

| Document | Contents |
| --- | --- |
| [docs/api.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/api.md) | Every endpoint, request and response fields, error codes, v1 → v2 migration |
| [docs/search.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/search.md) | Retrieval modes, reranking, models, filters, tuning |
| [docs/configuration.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/configuration.md) | Every environment variable |
| [docs/shared-collections.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/shared-collections.md) | Declaring and managing shared collections |
| [docs/architecture.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/architecture.md) | Components, layers, request flow, adding a vector store |
| [docs/operations.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/operations.md) | Running, sizing, probes, logging, upgrading |
| [openapi.json](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/openapi.json) | Machine-readable API schema; served live at `/openapi.json`, Swagger UI at `/docs` |
