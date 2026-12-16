---
tags:
  - CI4AI
  - AI4CI
  - Software
  - Release 2026-05
  - Release 2026-09
  - Release 2026-12
---
<div align="center">

# ICICLE AI Vector Service

**Secure, multi-tenant vector search for RAG: hybrid search, plug-in rerankers and shared collections, configured entirely by env.**

<div align="center">

[![GitHub Repo](https://img.shields.io/badge/GitHub-Repository-black?logo=github&style=flat-square)](https://github.com/ICICLE-ai/icicle-ai-vector-service)
[![License: GPLv3](https://img.shields.io/badge/License-GPLv3-yellow.svg)](https://www.gnu.org/licenses/gpl-3.0)

</div>

:::tip API reference
This component exposes an HTTP API — see its API documentation on this site: [v2](/api/ICICLE%20Vector%20DB%20Service/v2/icicle-ai-vector-service-v-2-api) (current) and [v1](/api/ICICLE%20Vector%20DB%20Service/v1/icicle-ai-vector-service-v-1-api).
:::



[![Build](https://github.com/ICICLE-ai/icicle-ai-vector-service/actions/workflows/build-push-deploy.yml/badge.svg)](https://github.com/ICICLE-ai/icicle-ai-vector-service/actions/workflows/build-push-deploy.yml)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Version](https://img.shields.io/badge/version-2.0.0-informational.svg)](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/pyproject.toml)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB.svg?logo=python&logoColor=white)](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/pyproject.toml)
[![OpenAPI](https://img.shields.io/badge/OpenAPI-3.1-6BA539.svg?logo=openapiinitiative&logoColor=white)](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/openapi.json)
[![Qdrant](https://img.shields.io/badge/Qdrant-vector%20store-DC244C.svg)](https://qdrant.tech/)
[![ONNX Runtime](https://img.shields.io/badge/ONNX%20Runtime-CPU-005CED.svg)](https://onnxruntime.ai/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED.svg?logo=docker&logoColor=white)](./how-to.md#how-to-deploy-on-tapis-or-anywhere)

[Quickstart](./tutorials.md#quickstart-run-it-and-search-in-five-minutes) · [Configuration](./explanation.md#configuration-at-a-glance) · [API](./explanation.md#api-endpoints) · [Architecture](./explanation.md#architecture) · [Docs](https://github.com/ICICLE-ai/icicle-ai-vector-service/blob/main/docs) · [Issues](https://github.com/ICICLE-ai/icicle-ai-vector-service/issues)

</div>

Self-hosted retrieval API for RAG. Clients send embeddings from any model; the service stores them per user and returns ranked results through one versioned REST API.

- **Four search modes, one endpoint:** `similarity`, `mmr`, `hybrid` (dense + BM25, fused with RRF) and `keyword` (BM25), with filters on topic, metadata, text and time.
- **Plug-in rerankers, picked by env:** a cross-encoder in-process on CPU (ONNX, `bge-reranker-base` or MiniLM), or any TEI, vLLM, Infinity or Cohere-compatible reranking server on CPU or GPU. Scores are 0–1.
- **Isolated by default, shareable on purpose:** every user's collections are physically separate; shared collections that the whole tenant can search, with editor and admin roles, are declared in env.
- **Vendor-neutral auth, picked by env:** `none` for local dev, any OIDC provider (Keycloak, Auth0, Entra ID, Okta, …), or Tapis. Several issuers and tenants are supported.
- **One image, any deployment:** every setting is an environment variable; nothing provider-specific is baked in. The vector store sits behind an interface (Qdrant today).

Pairs with the [ICICLE AI Embed Service](https://github.com/ICICLE-ai/icicle-ai-embed-service): that service produces vectors, this one stores and searches them.


## References

- [Qdrant Documentation](https://qdrant.tech/documentation/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [fastembed (ONNX BM25 and cross-encoders)](https://github.com/qdrant/fastembed)
- [ONNX Runtime](https://onnxruntime.ai/)
- [Text Embeddings Inference (reranking server)](https://github.com/huggingface/text-embeddings-inference)
- [OpenID Connect Discovery](https://openid.net/specs/openid-connect-discovery-1_0.html)
- [RFC 9457: Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457)
- [Tapis Project](https://tapis-project.org/)
- [Diataxis Framework](https://diataxis.fr/)

## Acknowledgements

*National Science Foundation (NSF) funded AI institute for Intelligent Cyberinfrastructure with Computational Learning in the Environment (ICICLE) (OAC 2112606)*

## Issue Reporting

Please report issues via [GitHub Issues](https://github.com/ICICLE-ai/icicle-ai-vector-service/issues). Include steps to reproduce, expected behavior, and any relevant logs. Quote the `X-Request-ID` from the response when reporting a failed request.
