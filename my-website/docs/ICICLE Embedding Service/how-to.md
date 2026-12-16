---
tags:
  - CI4AI
  - AI4CI
  - Software
title: "ICICLE Embedding Service: How-To Guides"
sidebar_label: "How-To Guides"
pagination_label: "How-To Guides"
description: "How-To Guides for ICICLE Embedding Service. Quickstart · Configuration · API · Architecture · Docs · Issues"
---
# How-To Guides

## How to Use the OpenAI SDK

```python
from openai import OpenAI

client = OpenAI(base_url="http://localhost:8001/v2", api_key="<access token, or anything when AUTH_PRESET=none>")
MODEL = client.models.list().data[0].id

docs = client.embeddings.create(model=MODEL, input=["Photosynthesis converts light into chemical energy."])
query = client.embeddings.create(
    model=MODEL,
    input="how do plants make food",
    extra_body={"input_type": "query"},  # applies the model's query prompt
)
print(len(docs.data[0].embedding), docs.usage.prompt_tokens)
```

The SDK sends the key as `Authorization: Bearer <key>`, so with auth enabled pass your access token as `api_key` (and keep `Authorization` in `AUTH_HEADERS`, which is the `oidc` default).

## How to Embed Documents and Queries

Set `input_type: "query"` on search queries and leave the default (`document`) for passages. The service wraps each in the model's prompt, so clients never format prompts themselves. With the default EmbeddingGemma 2:

| `input_type` | Prompt sent to the model | Setting |
| --- | --- | --- |
| `document` (default) | `title: {title} \| text: {text}` | `DOCUMENT_TEMPLATE` |
| `query` | `task: {instruction} \| query: {text}` | `QUERY_TEMPLATE` |

Using the right prompt on each side materially improves retrieval quality.

```bash
curl -s http://localhost:8001/v2/embeddings \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{
    "model": "onnx-community/embeddinggemma-2-ONNX",
    "input": "how do plants make food",
    "input_type": "query",
    "instruction": "question answering"
  }'
```

`instruction` is optional and only applies to queries; it defaults to `DEFAULT_QUERY_INSTRUCTION` (`search result`). EmbeddingGemma 2 tasks include `search result`, `question answering`, `fact checking`, `code retrieval`, `classification`, `clustering` and `sentence similarity`.

### Document titles

Send `title` with documents to give each chunk its context, such as the page and section it came from. The title fills the prompt's `{title}` slot, so it doesn't take space in `text` or end up in the text your search index stores. This helps most when many chunks look alike, for example the install steps of several different components.

```bash
curl -s http://localhost:8001/v2/embeddings \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{
    "model": "onnx-community/embeddinggemma-2-ONNX",
    "input": ["Run `uv sync`, then `uv run main.py --config config.yaml`.", "Set `CACHE_ENABLED=true`."],
    "title": ["Embed Service - How-To Guides > Install", "Embed Service - How-To Guides > Caching"]
  }'
```

The model receives `title: Embed Service - How-To Guides > Install | text: Run uv sync, ...`.

- `title` can be one string for every input, or a list with one entry per input (`null` entries mean no title). A list of a different length is rejected.
- A missing, empty or `null` title becomes `none`, so requests without `title` get the same vectors as before.
- Each title can be up to 1,000 characters; whitespace is collapsed to a single line.
- `title` is ignored for queries and when `DOCUMENT_TEMPLATE` has no `{title}` placeholder (for example `{text}` for Qwen3).
- With the OpenAI SDK, pass it via `extra_body={"title": ...}`. `/v1/embed` accepts it too.
- To get the benefit, embed documents with titles at indexing time. Queries don't change.

## How to Get Smaller Vectors or Base64 Output

- `"dimensions": 256` returns the first 256 components, re-normalized. EmbeddingGemma 2 is trained Matryoshka-style for 768, 512, 256 and 128 dimensions, so truncated vectors stay useful (other values work but aren't trained). Use the same value for indexing and querying.
- **Server-wide default:** set `DEFAULT_DIMENSIONS=256` (for example) and every response is 256-d unless the request sends its own `dimensions`, which always wins (up to the model's own size). Unset or `0` means no truncation: you get whatever size the model produces (768 for the default EmbeddingGemma 2, 1024 from a Qwen3 remote server, and so on). It applies to the deprecated `/v1/embed` too, so all clients get vectors that fit the same index. The service refuses to start if it is larger than the model.
- `"encoding_format": "base64"` returns little-endian float32 bytes, base64-encoded (about 4x smaller on the wire). The OpenAI SDK requests and decodes this automatically.

## How to Batch Embed

Send a list (up to `MAX_INPUTS_PER_REQUEST` strings, each up to `MAX_CHARS_PER_INPUT` characters). The ONNX backend sorts inputs by length and runs them in batches of `BATCH_SIZE`, then returns vectors in input order.

## How to Configure Authentication

Auth is chosen entirely by env, so the same image works with any identity provider.

**No auth (local dev, or behind a trusted gateway).** This is the default:

```bash
AUTH_PRESET=none
```

**Any OIDC provider.** The JWKS URL is discovered from the issuer's `/.well-known/openid-configuration` at startup, unless `AUTH_JWKS_URL` is set:

```bash
AUTH_PRESET=oidc
AUTH_ISSUER=https://keycloak.example.org/realms/myrealm
AUTH_AUDIENCE=embed-service            # optional; aud is checked only when set
AUTH_REQUIRED_CLAIMS={"scope": "embed"} # optional
```

**Several issuers or tenants:**

```bash
AUTH_PRESET=oidc
AUTH_ISSUERS=[{"issuer":"https://kc.example.org/realms/a"},{"issuer":"https://kc.example.org/realms/b"}]
# or one issuer whose tokens carry a tenant claim:
AUTH_TENANT_CLAIM=tenant
AUTH_REQUIRED_CLAIMS={"tenant": ["a", "b"]}
```

**Any other JWT issuer** (no OIDC discovery document, custom header and claims):

```bash
AUTH_PRESET=oidc
AUTH_ISSUER=https://auth.example.org/tokens
AUTH_JWKS_URL=https://auth.example.org/tokens/jwks.json
AUTH_HEADERS=X-Api-Token,Authorization          # first header present wins
AUTH_USERNAME_CLAIM=org/username,sub            # first claim present wins
AUTH_TENANT_CLAIM=org/tenant
AUTH_REQUIRED_CLAIMS={"org/token_type": "access", "org/tenant": ["team-a", "team-b"]}
```

No identity provider is special-cased in the code: everything provider-specific is one of the `AUTH_*` settings above.

How a request is checked:
1. The token is taken from the first header in `AUTH_HEADERS` that is present.
2. Its `iss` must be one of the configured issuers. Unknown issuers are rejected, and keys are never fetched from a URL inside the token.
3. The signature is verified with that issuer's JWKS (cached, refetched when a new `kid` appears), then `exp`/`nbf`/`iss` are checked, plus `aud` if configured.
4. `AUTH_REQUIRED_CLAIMS` are checked. A mismatch on the tenant claim returns `403`; everything else returns `401`.

## How to Choose a Backend (onnx or remote)

Each running instance uses **exactly one** backend, set by `EMBED_BACKEND` at startup. It is not both at once: switching is an env change plus a restart, with no rebuild. To use both, run two deployments of the same image, one per backend.

| | `EMBED_BACKEND=onnx` (default) | `EMBED_BACKEND=remote` |
| --- | --- | --- |
| Where the model runs | In this pod, on CPU (onnxruntime) | On another server (llama.cpp, vLLM, TEI, a hosted API), on CPU or GPU |
| This pod needs | ~0.6 GB RAM idle, up to ~2.5 GB under load (~3 GB on first boot while quantizing), 4+ cores | About 200 MB RAM, 1 core |
| Use when | One small, self-contained deployment | You want a GPU, to scale the model on its own, or to share one model server between services |

Either way this service still handles auth, caching, query templates, normalization, `dimensions` and limits, so clients see the same API.

Minimal env, CPU in-process:

```bash
EMBED_BACKEND=onnx
N_THREADS=4                 # match the pod's CPU limit
AUTH_PRESET=oidc
AUTH_ISSUER=https://idp.example.org/realms/main
ALLOWED_ORIGINS=["https://app.example.org"]
```

Minimal env, remote model server (set the prompts for whatever model it serves, see [How to Use a Different Model](#how-to-use-a-different-model)):

```bash
EMBED_BACKEND=remote
REMOTE_BASE_URL=http://embed-model:8080/v1
MODEL_NAME=embeddinggemma-2
MAX_CONCURRENT_REQUESTS=4
AUTH_PRESET=oidc
AUTH_ISSUER=https://idp.example.org/realms/main
```

## How to Use a Different Model

The defaults are EmbeddingGemma 2's. To run another model, change the model and its prompts together. Vectors from different models aren't comparable, so switching means re-indexing.

**Qwen3-Embedding-0.6B** (in-process, 1024-d, also pinned to a tested commit):

```bash
MODEL_REPO=onnx-community/Qwen3-Embedding-0.6B-ONNX
QUERY_TEMPLATE="Instruct: {instruction}\nQuery: {text}"
DEFAULT_QUERY_INSTRUCTION="Given a web search query, retrieve relevant passages that answer the query"
DOCUMENT_TEMPLATE={text}
POOLING=last
PADDING_SIDE=left
```

**A model without prompts** (most BERT-style models): `QUERY_TEMPLATE={text}`, `DOCUMENT_TEMPLATE={text}`, and the `POOLING` from its model card (usually `mean` or `cls`).

Exports that output a pooled `sentence_embedding` (like EmbeddingGemma 2) ignore `POOLING`. Other models are downloaded from `main` unless you set `MODEL_REVISION`; pin one so vectors can't change underneath your index.

## How to Run llama.cpp (or vLLM / TEI) on a Separate Pod

Run the model server on its own pod and point this service at it with `EMBED_BACKEND=remote`. This service keeps auth, caching, prompts, normalization, `dimensions` and request limits; the model server only runs the model. The prompts are applied here, so set them for the model the server runs. Example with Qwen3-Embedding on llama.cpp:

```bash
# model pod
llama-server -m Qwen3-Embedding-0.6B-Q8_0.gguf --embeddings --pooling last \
  --host 0.0.0.0 --port 8080 -c 8192 -ub 8192

# this service
EMBED_BACKEND=remote
REMOTE_BASE_URL=http://llama-embed:8080/v1     # or https://... (REMOTE_VERIFY_TLS / CA bundle)
MODEL_NAME=qwen3-embedding-0.6b                 # id your clients send
MAX_CONCURRENT_REQUESTS=4                       # in-flight calls to the model pod
QUERY_TEMPLATE="Instruct: {instruction}\nQuery: {text}"
DEFAULT_QUERY_INSTRUCTION="Given a web search query, retrieve relevant passages that answer the query"
DOCUMENT_TEMPLATE={text}
```

The two pods can start in any order. If the model server is down at boot, this service logs a warning, `/readyz` returns `503`, and requests return `502` until it is reachable again. Failed calls (connection errors, 408/429/5xx) are retried `REMOTE_MAX_RETRIES` times with backoff, honouring `Retry-After`. Use `REMOTE_API_KEY` if the model server needs a static key, or `REMOTE_FORWARD_AUTH=true` to pass the caller's token through.

### What the remote backend does and doesn't change

**By default (nothing extra set), this service:**
- returns vectors at **the size the remote model produces**. A 1024-d model gives 1024-d vectors, a 768-d model 768-d. The size is read from the server's replies, never assumed from the default in-process model.
- always asks the model server for full-size vectors. `dimensions` is never forwarded, so servers that don't support it (such as llama-server) work.
- adds the prompts from `QUERY_TEMPLATE` / `DOCUMENT_TEMPLATE` before sending text. They default to EmbeddingGemma 2's, so **set them for the model the server runs** (or `{text}` for a model without prompts).
- normalizes vectors to unit length, as OpenAI does.
- caches query vectors in Redis and reports usage from the server's token count.

**Vectors are shortened only if you ask for it:**
- a request sends `dimensions` (it always wins, up to the model's size), or
- the operator sets `DEFAULT_DIMENSIONS` (applies when a request sends none).

Only shorten models trained for it (Matryoshka, e.g. EmbeddingGemma 2, Qwen3-Embedding). For other models leave both unset.

**Not done for you:** model choice and quantization (the model server's job), and checking `DEFAULT_DIMENSIONS` at startup when the server is down then. In that case it is checked on each request instead (`500` if it is larger than the model).

## How to Deploy with Docker

```bash
docker build -t embed-service .

# local try-out without auth (the image defaults to APP_ENV=prod, which requires auth)
docker run --rm -p 8001:8000 -e APP_ENV=dev \
  -v embed-models:/home/app/.cache/huggingface embed-service

# real deployment
docker run -d -p 8000:8000 --env-file prod.env \
  -v embed-models:/home/app/.cache/huggingface embed-service
```

Mount any persistent storage at `/home/app/.cache/huggingface` (Docker volume, Kubernetes PVC, or your platform's volume) so the quantized model survives restarts. About 250 MB is needed for the default model (about 620 MB for Qwen3-Embedding-0.6B). The fp32 source used for quantization goes to the container's temp dir (or `ONNX_SOURCE_DIR`) and is deleted afterwards.

- Use `/healthz` for liveness and `/readyz` for readiness.
- Set `N_THREADS` to the container's CPU limit; onnxruntime otherwise sizes its pool from the host's cores.
- The image runs one uvicorn worker on purpose. Scale with replicas. `UVICORN_HOST`, `UVICORN_PORT` and `UVICORN_WORKERS` can be overridden.

## How to Deploy to Production

`APP_ENV` switches the service between permissive local defaults and production guards:

| | `APP_ENV=dev` (default for `uvicorn`) | `APP_ENV=prod` (default in the Docker image) |
| --- | --- | --- |
| `AUTH_PRESET=none` | allowed, with a warning | **refuses to start** unless `AUTH_ALLOW_NONE=true` |
| `ALLOWED_ORIGINS=["*"]` without auth | warning | **refuses to start** |
| `REMOTE_VERIFY_TLS=false` | warning | **refuses to start** |
| Tokens sent over plain `http` to a non-local remote/MLflow host | warning | **refuses to start** |
| `ALLOWED_ORIGINS=["*"]` with auth | warning | warning |

Nothing else changes between the two: limits, logging and API behaviour are identical.

Checklist:
1. **Auth:** set `AUTH_PRESET=oidc` and your issuer (see [How to Configure Authentication](#how-to-configure-authentication)). Use `AUTH_ALLOW_NONE=true` only if a gateway in front of the service already authenticates every request.
2. **CORS:** leave `ALLOWED_ORIGINS` empty unless a web page calls the API directly from the browser. If one does, list exactly its origin(s), e.g. `["https://app.example.org"]`. SDKs, backends and curl don't use CORS at all.
3. **TLS:** terminate HTTPS in front of the service (ingress, load balancer or reverse proxy). Tokens are bearer credentials.
4. **Limits:** review `MAX_INPUTS_PER_REQUEST`, `MAX_TOKENS_PER_REQUEST`, `MAX_REQUEST_BYTES` and `QUEUE_TIMEOUT_SECONDS` for your hardware. Add per-user rate limiting at your gateway if the service is shared widely.
5. **Model:** keep the default pinned revision, or pin your own with `MODEL_REVISION`, so vectors don't change underneath your index.
6. **Resources:** set `N_THREADS` to the CPU limit, mount a volume for the model cache, and use `/readyz` as the readiness probe.

## How to Migrate from /v1

`/v1/embed` and `/v1/model` still work, but respond with `Deprecation: true` and a `Link` header pointing to `/v2` (plus `Sunset` when `V1_SUNSET_DATE` is set).

| v1 | v2 |
| --- | --- |
| `POST /v1/embed` `{input, input_type, instruction, normalize}` | `POST /v2/embeddings` `{model, input, input_type, instruction, dimensions, encoding_format}` |
| response `{model, dim, input_type, normalized, data:[{index, embedding}]}` | response `{object:"list", data:[{object:"embedding", index, embedding}], model, usage}` |
| `GET /v1/model` | `GET /v2/models`, `GET /v2/models/{id}` |
| errors `{"detail": ...}` | errors `{"error": {message, type, param, code}}` |

v2 vectors are always unit-length (as in OpenAI). If you relied on `normalize: false`, keep using v1 for now.

**Upgrading from 0.2.x:** the default model changed from Qwen3-Embedding-0.6B (GGUF, 1024-d) to EmbeddingGemma 2 (768-d). Re-embed your corpus, or keep Qwen with the settings in [How to Use a Different Model](#how-to-use-a-different-model). v1 clients that send Qwen-style `instruction` sentences should switch to EmbeddingGemma task names (e.g. `question answering`) or drop `instruction`.

## Troubleshooting

- **Startup exits with "Refusing to start"**: the message names the setting. Common cases: `APP_ENV=prod` (the Docker default) without `AUTH_PRESET=oidc`; OIDC discovery can't reach `<issuer>/.well-known/openid-configuration` (set `AUTH_JWKS_URL`); or an unsafe combination listed in [How to Deploy to Production](#how-to-deploy-to-production).
- **`413 request_too_large`**: the body exceeds `MAX_REQUEST_BYTES`. Split the batch.
- **`400` "...MAX_TOKENS_PER_REQUEST"**: the batch has too many tokens in total. Split it into smaller requests.
- **Browser gets a CORS error**: add the page's origin to `ALLOWED_ORIGINS`.
- **`401`**: check the header name (`AUTH_HEADERS`), that the token isn't expired, and that its `iss` exactly matches a configured issuer (including trailing slashes).
- **`404 model_not_found`**: send the id from `GET /v2/models` as `model`.
- **`503 Server is busy`**: requests waited longer than `QUEUE_TIMEOUT_SECONDS` for an inference slot. Add replicas, or raise `MAX_CONCURRENT_REQUESTS` for remote backends.
- **First boot killed (OOM)**: quantization briefly needs about 2x the fp32 model in RAM (~2.5 GB for the default, ~4.5 GB for Qwen3-Embedding-0.6B). Quantize once somewhere bigger and mount the cache, or point `MODEL_PATH` at a pre-quantized model with `ONNX_QUANTIZE=none`.
- **Slow in a container**: set `N_THREADS` to the CPU limit.
- **Very long inputs are slow**: attention cost grows with the square of the length, so a single 4k-8k-token input takes seconds on CPU. Chunk documents on the client (512-1024 tokens is typical for retrieval), or lower `MAX_SEQ_LEN`, which truncates.
- **Redis or MLflow unreachable**: requests keep working. Both fail open and log a warning.
