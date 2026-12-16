---
tags:
  - CI4AI
  - AI4CI
  - Software
title: "ICICLE Embedding Service: Explanation"
sidebar_label: "Explanation"
pagination_label: "Explanation"
description: "Explanation for ICICLE Embedding Service. Quickstart · Configuration · API · Architecture · Docs · Issues"
---
# Explanation

## Architecture

The same image runs in one of two shapes, chosen by `EMBED_BACKEND`.

**Remote backend:** this service is a thin gateway (auth, cache, limits, `/v2` API) and the model runs on a separate server, on CPU or GPU.

<p align="center">
  <img src="https://raw.githubusercontent.com/ICICLE-ai/icicle-ai-embed-service/main/assets/architecture-remote.png" alt="Remote backend architecture" width="820" />
</p>

**In-process backend (default):** the model, EmbeddingGemma 2 by default, runs inside the service on CPU with ONNX Runtime.

<p align="center">
  <img src="https://raw.githubusercontent.com/ICICLE-ai/icicle-ai-embed-service/main/assets/architecture-onnx-gemma2.png" alt="In-process ONNX architecture with EmbeddingGemma 2" width="820" />
</p>

Request flow inside the service:

```
client ──> FastAPI ──> auth ──> validate ──> cache (queries only) ──hit──> response
                                                   │
                                                  miss
                                                   v
                                    limiter (MAX_CONCURRENT_REQUESTS)
                                                   │
                                     ┌─────────────┴─────────────┐
                                     v                           v
                              onnx backend                remote backend
                        onnxruntime, in-process     POST {REMOTE_BASE_URL}/embeddings
                                     └─────────────┬─────────────┘
                                                   v
                                normalize ─> dimensions ─> JSON (orjson)
```

The pipeline lives in `src/app/service.py`. Backends (`src/app/backends/`) only turn formatted text into raw vectors, so query templates, normalization, `dimensions`, caching and limits behave the same whichever backend runs the model.

## Why EmbeddingGemma 2, ONNX, and Which Quantization

**Model.** [EmbeddingGemma 2](https://huggingface.co/google/embeddinggemma-2) (Google DeepMind, Apache 2.0) is multimodal (text, images, video, audio in one 768-d space). Its modality encoders are separate files, and this service loads only the 270M-parameter text model. Measured against the previous default on BEIR retrieval (NDCG@10, CPU, both weight-only int8):

| Model | SciFact | NFCorpus | Docs throughput (4 threads) | Query latency | RAM | Disk | Dim |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **EmbeddingGemma 2 (default)** | **0.848** | **0.372** | **1,685 tok/s** | **8.6 ms** | **2.5 GB** | **239 MB** | 768 |
| Qwen3-Embedding-0.6B | 0.698 | 0.367 | 603 tok/s | 22.6 ms | 4.3 GB | 610 MB | 1024 |

SciFact is a fact-checking task, which EmbeddingGemma was trained on, so expect a smaller gap on your own data; the point is that it is at least as good while being ~2.7x faster and less than half the size. Qwen3-Embedding remains a supported option.

**Quantization.** EmbeddingGemma 2 variants on SciFact (Apple M3 Pro, 4 threads):

| Variant | NDCG@10 | Docs throughput | Disk |
| --- | --- | --- | --- |
| ONNX fp32 | 0.851 | - | 1.08 GB |
| Hub `model_q4` | 0.843 | 965 tok/s | 175 MB |
| **ONNX weight-only int8 + int4 embeddings (default)** | **0.848** | **1,685 tok/s** | **239 MB** |

- The int8 exports published on the Hub use *dynamic activation* quantization. On Qwen3-Embedding it measurably damaged vectors (0.79-0.89 cosine vs the reference), and the result even changes with what else is in the batch. They are not used.
- Weight-only quantization (`MatMulNBits`) keeps activations in float, so results are deterministic and close to fp32. It runs once on first boot and only the result is cached.
- **Why ONNX over llama.cpp:** with Qwen3-Embedding-0.6B (the previous llama.cpp Q8_0 GGUF setup), ONNX weight-only int8 matched it (0.998 cosine) and was ~1.8x faster on batches (2.8 s vs 5.2 s for 32 texts) and on long inputs (2k tokens: 3.6 s vs 7.9 s).

## Request Handling and the Event Loop

- **One uvicorn worker.** onnxruntime already uses `N_THREADS` cores for a single call, so more processes would only multiply RAM and fight over cores. Scale with replicas.
- **Nothing CPU-heavy on the event loop.** JWT signature checks and JWKS fetches, tokenization, inference, base64 encoding and JSON serialization all run in worker threads. `/healthz` keeps answering in milliseconds while a large batch is being embedded.
- **Bounded concurrency.** A limiter (`MAX_CONCURRENT_REQUESTS`) queues bursts instead of oversubscribing cores; a request that waits longer than `QUEUE_TIMEOUT_SECONDS` gets `503` with `Retry-After`.
- **Fast JSON.** Vectors stay numpy float32 end to end and are serialized by orjson directly from the arrays.

## Design Decisions

- **OpenAI-compatible v2, deprecated v1.** Standard clients work unchanged. `input_type`/`instruction`/`title` are optional extensions that the OpenAI SDK passes via `extra_body`.
- **Vendor-neutral by default.** Auth defaults to `none`; JWT verification is an explicit choice, and no identity provider is special-cased in code.
- **Prompts applied by the service.** Clients set `input_type` (and optionally `instruction` or `title`) instead of formatting prompts themselves; `QUERY_TEMPLATE` and `DOCUMENT_TEMPLATE` make this work for any prompted model, in-process or remote.
- **Cache queries, not documents.** Queries repeat; documents are embedded once and live in the vector store. Query vectors are written to Redis after the response (write-behind), and the cache fails open.
- **Exact-match cache, not semantic.** Finding a "similar" cached query would need an embedding first, which is the work being saved, and would return a neighbour's vector. Queries get meaning-preserving cleanup before the key and the model (Unicode NFC, trim, collapse whitespace). Case is kept, because models are case-sensitive (`US` vs `us`, gene names, code).
- **Self-invalidating keys.** The key includes a fingerprint of everything that changes vectors (model repo/revision/file, quantization, pooling, upstream URL/model, prompt templates), so changing any of them never serves stale vectors. Old entries age out by TTL/LFU.
- **LFU eviction.** Query traffic is skewed: a few queries repeat constantly. `allkeys-lfu` keeps those even when a burst of one-off queries arrives; use `volatile-lfu` if the Redis instance is shared with other apps. 1 GB holds about 300k EmbeddingGemma 2 (768-d) or 230k Qwen3 (1024-d) query vectors, twice that with `CACHE_FLOAT16=true`.
- **No server-side chunking.** Chunking strategy is domain-specific, so callers own it.

## Security Posture

- **Secure defaults where it matters.** The container image runs with `APP_ENV=prod`: it won't start without auth unless you opt out explicitly, and it rejects insecure transport settings. Local `uvicorn` runs default to `dev` for convenience.
- **JWT verification.** Only asymmetric algorithms are accepted (`none` and HS* are refused), `exp` is required, and the issuer must be in the configured allowlist. Keys are never fetched from a URL inside a token. A token with an unknown key id triggers a JWKS refetch at most once per `AUTH_JWKS_MIN_REFRESH_SECONDS` per issuer, so forged tokens can't hammer your identity provider; real key rotation is still picked up.
- **No cross-origin browser access by default.** `ALLOWED_ORIGINS` is empty, and CORS never enables credentials (tokens travel in headers, not cookies).
- **Bounded work per request.** The body size is capped (`MAX_REQUEST_BYTES`, checked before parsing), as are the number of inputs, characters per input, total tokens per request (`MAX_TOKENS_PER_REQUEST`, checked before inference) and tokens per input (`MAX_SEQ_LEN`). Concurrency is bounded too: a request that waits longer than `QUEUE_TIMEOUT_SECONDS` gets `503`. `/readyz` is unauthenticated and triggers at most one upstream probe every 5 seconds.
- **Pinned model.** The default model (and Qwen3-Embedding-0.6B) is downloaded at a fixed, tested commit. ONNX and tokenizer files are data, not executable code.
- **Credentials stay put.** Caller tokens are forwarded only if you enable it (`REMOTE_FORWARD_AUTH`, MLflow), and never over plain http to a non-local host in prod. Upstream error bodies are logged, never returned to clients.
- **No request-body logging.** Logs record payload shape and the authenticated username, never input text or tokens.
- **Anonymous metrics only.** MLflow receives request shape (counts, tokens, cache hits, latency, model, backend), never usernames, tenants, claims or text.
- **Container hygiene.** Runs as a non-root user, has no compilers in the image, and keeps model files on a mountable volume.
- **Out of scope:** per-user rate limiting and TLS termination belong in your gateway or ingress.

> **Data handling notice:** input text is held in memory only for the duration of the request. When the cache is enabled, **query** vectors are stored in Redis under a SHA-256 hash of (model fingerprint, instruction, normalize flag, storage type, cleaned text), expiring after `CACHE_TTL_SECONDS`. Document vectors are never cached.

---

# Reference

## API Endpoints

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `POST` | `/v2/embeddings` | yes | OpenAI-compatible embeddings |
| `GET` | `/v2/models` | yes | OpenAI-compatible model list |
| `GET` | `/v2/models/{id}` | yes | One model |
| `POST` | `/v1/embed` | yes | **Deprecated** - use `/v2/embeddings` |
| `GET` | `/v1/model` | yes | **Deprecated** - use `/v2/models` |
| `GET` | `/healthz` | no | Liveness |
| `GET` | `/readyz` | no | Readiness (model loaded / remote reachable) |

## `POST /v2/embeddings`

| Field | Required | Description |
| --- | --- | --- |
| `model` | yes | Id from `GET /v2/models` (`MODEL_NAME`). Anything else returns `404 model_not_found`. |
| `input` | yes | String or list of strings. Token arrays are not supported. |
| `encoding_format` | no | `float` (default) or `base64`. |
| `dimensions` | no | Keep the first N components, re-normalized. Must be &lt;= the model's dimension. |
| `user` | no | Accepted for compatibility; ignored. |
| `input_type` | no | Extension: `document` (default) or `query`. |
| `instruction` | no | Extension: query task instruction (max 2000 chars). |

Response: `{"object": "list", "data": [{"object": "embedding", "index": 0, "embedding": [...]}], "model": "...", "usage": {"prompt_tokens": N, "total_tokens": N}}`. Errors use the OpenAI shape `{"error": {"message", "type", "param", "code"}}`.

## Configuration

Every variable is optional. `.env.example` shows the common ones; this table lists them all.

| Variable | Default | Description |
| --- | --- | --- |
| `EMBED_BACKEND` | `onnx` | `onnx` (in-process) or `remote` (OpenAI-compatible server). |
| `MODEL_NAME` | derived | Model id reported to clients. |
| `DEFAULT_DIMENSIONS` | `0` (full size) | Vector size when a request sends no `dimensions` (Matryoshka truncation, re-normalized). Requests can override it. |
| `QUERY_TEMPLATE` | `task: {instruction} \| query: {text}` | Applied to `input_type=query`; `{instruction}` and `{text}` are filled in. |
| `DEFAULT_QUERY_INSTRUCTION` | `search result` | Instruction used when a query request doesn't send one. |
| `DOCUMENT_TEMPLATE` | `title: {title} \| text: {text}` | Applied to `input_type=document`; `{title}` (the request's `title`, or `none`) and `{text}` are filled in. Use `{text}` for models without prompts. |
| `MODEL_REPO` | `onnx-community/embeddinggemma-2-ONNX` | Hugging Face repo (onnx backend). |
| `MODEL_FILE` | `onnx/model.onnx` | ONNX file inside the repo or `MODEL_PATH`. |
| `MODEL_PATH` | empty | Local model dir instead of downloading. |
| `MODEL_REVISION` | tested commit (EmbeddingGemma 2, Qwen3-Embedding-0.6B) / `main` | Hugging Face commit or tag to download. |
| `ONNX_QUANTIZE` | `int8` | `none`, `int8` or `int4` weight-only quantization on first boot. |
| `ONNX_QUANTIZE_EMBEDDINGS` | `true` | Also quantize the token-embedding table to 4-bit. |
| `ONNX_CACHE_DIR` | `$HF_HOME/onnx-models` | Model cache (put it on a volume). |
| `ONNX_SOURCE_DIR` | system temp | Scratch dir for the fp32 source during quantization. |
| `N_THREADS` | `0` (all cores) | onnxruntime threads. |
| `MAX_SEQ_LEN` (alias `N_CTX`) | `8192` | Max tokens per input; longer inputs are truncated. |
| `BATCH_SIZE` | `16` | Texts per onnxruntime call. |
| `POOLING` | `mean` | `last`, `mean` or `cls`. Ignored for exports that output a pooled `sentence_embedding` (EmbeddingGemma 2). Qwen3: `last`. |
| `PADDING_SIDE` | `right` | Tokenizer padding side. Qwen3: `left`. |
| `REMOTE_BASE_URL` | empty | Required for `remote`, e.g. `http://llama:8080/v1`. |
| `REMOTE_API_KEY` | empty | Static bearer key for the remote server. |
| `REMOTE_MODEL` | `MODEL_NAME` | Model id sent upstream. |
| `REMOTE_TIMEOUT_SECONDS` | `60` | Per-call timeout. |
| `REMOTE_MAX_RETRIES` | `2` | Retries on connection errors / 408 / 429 / 5xx. |
| `REMOTE_VERIFY_TLS` | `true` | `true`, `false` or a CA bundle path. |
| `REMOTE_BATCH_SIZE` | `64` | Texts per upstream call. |
| `REMOTE_FORWARD_AUTH` | `false` | Forward the caller's token upstream. |
| `MAX_CONCURRENT_REQUESTS` | `1` | Concurrent inference calls. |
| `QUEUE_TIMEOUT_SECONDS` | `30` | Max wait for an inference slot before `503`. |
| `MAX_INPUTS_PER_REQUEST` | `256` | Max strings per request. |
| `MAX_CHARS_PER_INPUT` | `200000` | Max characters per string. |
| `MAX_TOKENS_PER_REQUEST` | `32768` | Max total tokens per request (onnx backend), e.g. 64 chunks of 512 tokens. Keeps one call to about 20 s on CPU so others do not hit `QUEUE_TIMEOUT_SECONDS`. |
| `MAX_REQUEST_BYTES` | `16000000` | Max HTTP body size; larger bodies get `413`. |
| `APP_ENV` | `dev` (`prod` in the image) | `prod` enforces auth and safe settings at startup. |
| `ALLOWED_ORIGINS` | `[]` | Browser origins allowed via CORS (JSON list). Empty = none. |
| `V1_SUNSET_DATE` | empty | `Sunset` header value for `/v1`. |
| `AUTH_PRESET` | `none` | `none` or `oidc` (JWTs from any JWKS-publishing issuer). |
| `AUTH_ALLOW_NONE` | `false` | Allow `AUTH_PRESET=none` under `APP_ENV=prod`. |
| `AUTH_HEADERS` | preset | Comma list of token headers; `Authorization` strips `Bearer `. |
| `AUTH_ISSUER` / `AUTH_JWKS_URL` | empty | Single issuer; JWKS discovered if empty. |
| `AUTH_ISSUERS` | empty | JSON list of `{issuer, jwks_url?, audience?}`. |
| `AUTH_AUDIENCE` | empty | Required `aud` (checked only when set). |
| `AUTH_ALGORITHMS` | `RS256` | Allowed asymmetric algorithms. |
| `AUTH_USERNAME_CLAIM` | preset | Claim(s) used as username (comma list, first present wins). |
| `AUTH_TENANT_CLAIM` | preset | Claim recorded as tenant; mismatches return `403`. |
| `AUTH_REQUIRED_CLAIMS` | empty | JSON map claim -> value or any-of list. |
| `AUTH_JWKS_CACHE_SECONDS` | `3600` | JWKS cache lifetime. |
| `AUTH_JWKS_MIN_REFRESH_SECONDS` | `60` | Min interval between JWKS refetches for unknown key ids. |
| `CACHE_ENABLED` | `true` | Redis query cache (fail-open). |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis URL. |
| `REDIS_TIMEOUT_SECONDS` | `0.5` | Redis timeout. |
| `CACHE_TTL_SECONDS` | `2592000` | Cached vector TTL. |
| `CACHE_KEY_PREFIX` | `emb:v2:` | Key prefix. Model/template changes invalidate automatically; bump only to force a flush. |
| `CACHE_FLOAT16` | `false` | Store cached vectors as float16 (half the memory, cosine ~0.9999). |
| `REDIS_MAXMEMORY` / `REDIS_MAXMEMORY_POLICY` | empty / `allkeys-lfu` | Pushed to Redis at startup (best effort; managed Redis may ignore it). |
| `MLFLOW_ENABLED` | `false` | Anonymous per-request metrics. |
| `MLFLOW_TRACKING_URI` | empty | MLflow URL. |
| `MLFLOW_EXPERIMENT` | `embed-service` | Experiment name. |
| `MLFLOW_TOKEN_HEADER` | `Authorization` | Header carrying the token to MLflow. |
| `MLFLOW_TOKEN` | empty | Static MLflow token; empty reuses the caller's token. |
| `UVICORN_HOST` / `UVICORN_PORT` / `UVICORN_WORKERS` | `0.0.0.0` / `8000` / `1` | Server binding (image defaults). |

Every variable has a default, so the service starts with none set. Some become required once you choose a mode: `AUTH_PRESET=oidc` needs an issuer, `EMBED_BACKEND=remote` needs `REMOTE_BASE_URL`, and `APP_ENV=prod` needs auth (or `AUTH_ALLOW_NONE=true`). Missing ones stop startup with a message naming them.

## OpenAPI Schema

The OpenAPI 3.1 spec is in [`openapi.json`](https://github.com/ICICLE-ai/icicle-ai-embed-service/blob/main/openapi.json). The running app serves it at `GET /openapi.json`, with Swagger UI at `GET /docs`.
