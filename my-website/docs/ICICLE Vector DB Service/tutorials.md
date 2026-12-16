---
tags:
  - CI4AI
  - AI4CI
  - Software
title: "ICICLE Vector DB Service: Tutorials"
sidebar_label: "Tutorials"
pagination_label: "Tutorials"
description: "Tutorials for ICICLE Vector DB Service. Quickstart · Configuration · API · Architecture · Docs · Issues"
---
# Tutorials

## Quickstart: run it and search in five minutes

You need Docker and an access token (for ICICLE AI, see [How to get your access token](./how-to.md#how-to-get-your-access-token)).

**1. Start Qdrant**

```bash
docker run -d --name qdrant -p 6333:6333 qdrant/qdrant
```

**2. Configure.** Copy the template and fill in your values. Only `QDRANT_URL` is required:

```bash
cp .env.example .env
```

```bash
QDRANT_URL=http://host.docker.internal:6333

# Auth (optional): your identity provider's issuer
AUTH_PRESET=oidc
AUTH_ISSUER=<your issuer URL>
AUTH_AUDIENCE=<your API audience>
```

Without `AUTH_PRESET` the service runs **without authentication** and logs a warning; use that only on a trusted network. Tapis deployments use `AUTH_PRESET=tapis` (see [How to configure authentication](./how-to.md#how-to-configure-authentication)). Every variable is listed in [docs/configuration.md](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs/configuration.md).

**3. Run the service**

```bash
docker run --env-file .env -p 8000:8000 ghcr.io/icicle-ai/icicle-ai-vector-service:latest
curl localhost:8000/readyz        # {"ready": true}
```

Interactive API docs are at [http://localhost:8000/docs](http://localhost:8000/docs).

**4. Store two passages.** Use your own embedding model; three dimensions keep the example short.

```bash
export TOKEN=...   # your access token
curl -s -X POST localhost:8000/v2/collections/biology/embeddings \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"items": [
        {"embedding": [0.9, 0.1, 0.0], "chunks": ["Photosynthesis turns light into chemical energy."], "embedding_model": "demo"},
        {"embedding": [0.1, 0.9, 0.0], "chunks": ["Mitosis produces two identical daughter cells."], "embedding_model": "demo"}
      ]}'
```

**5. Search** by meaning, by keyword, or both:

```bash
curl -s localhost:8000/v2/search -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"collection": "biology", "mode": "hybrid", "query_embedding": [0.8, 0.2, 0.0], "query_text": "light energy", "top_k": 1}'
```

The first passage comes back with its score, text, metadata and timestamps.

## Local development

```bash
uv venv && uv pip install -e ".[dev]"
uvicorn src.app.main:app --reload     # reads .env from the working directory
```
