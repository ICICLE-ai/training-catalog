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

# ICICLE AI Embed Service

**Self-hosted, OpenAI-compatible text embeddings on CPU, or in front of any model server.**

<div align="center">

[![GitHub Repo](https://img.shields.io/badge/GitHub-Repository-black?logo=github&style=flat-square)](https://github.com/ICICLE-ai/icicle-ai-embed-service)
[![License: GPLv3](https://img.shields.io/badge/License-GPLv3-yellow.svg)](https://www.gnu.org/licenses/gpl-3.0)

</div>

:::tip API reference
This component exposes an HTTP API — see its API documentation on this site: [v2](/api/ICICLE%20Embedding%20Service/v2/embed-service-v-2-api) (current) and [v1](/api/ICICLE%20Embedding%20Service/v1/embed-service-v-1-api).
:::



[![Build](https://github.com/ICICLE-ai/icicle-ai-embed-service/actions/workflows/build-push-deploy.yml/badge.svg)](https://github.com/ICICLE-ai/icicle-ai-embed-service/actions/workflows/build-push-deploy.yml)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Version](https://img.shields.io/badge/version-0.3.0-informational.svg)](https://github.com/ICICLE-ai/icicle-ai-embed-service/blob/main/component-info.yaml)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB.svg?logo=python&logoColor=white)](https://github.com/ICICLE-ai/icicle-ai-embed-service/blob/main/pyproject.toml)
[![OpenAI compatible](https://img.shields.io/badge/API-OpenAI%20compatible-412991.svg)](./explanation.md#post-v2embeddings)
[![ONNX Runtime](https://img.shields.io/badge/ONNX%20Runtime-CPU-005CED.svg)](https://onnxruntime.ai/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED.svg?logo=docker&logoColor=white)](./how-to.md#how-to-deploy-with-docker)

[Quickstart](./tutorials.md#quickstart) · [Configuration](./explanation.md#configuration) · [API](./explanation.md#api-endpoints) · [Architecture](./explanation.md#architecture) · [Docs](https://icicle-ai.github.io/training-catalog/docs/ICICLE%20Embedding%20Service) · [Issues](https://github.com/ICICLE-ai/icicle-ai-embed-service/issues)

</div>

Self-hosted, **OpenAI-compatible** text embedding service. Point any OpenAI client (OpenAI SDK, LangChain, LlamaIndex, ...) at `base_url=https://<host>/v2` and get vectors back from a model you run yourself.

- **Two backends, picked by env:** run the model in-process on CPU with **onnxruntime** (default: Google's **EmbeddingGemma 2**, weight-only int8, 768-d; Qwen3-Embedding or other ONNX models via env), or forward to any OpenAI-compatible server such as **llama.cpp `llama-server`** on a separate pod, vLLM or Hugging Face TEI.
- **Vendor-neutral auth, picked by env:** `none` for local dev, or JWTs from **any issuer** that publishes a JWKS (Keycloak, Auth0, Okta, Entra ID, Google, or your own). Header names, claims and multiple issuers/tenants are all configurable.
- **One image, any deployment:** every setting is an environment variable; nothing provider-specific is baked in.
- **Secure by default in containers:** the image runs with `APP_ENV=prod`, which refuses to start without auth and rejects risky settings.

Pairs with the [ICICLE AI Vector Service](https://github.com/ICICLE-ai/icicle-ai-vector-service): this service produces vectors, that service stores and searches them.


## References

- [EmbeddingGemma 2 model card](https://huggingface.co/google/embeddinggemma-2) (default model)
- [EmbeddingGemma 2 ONNX export](https://huggingface.co/onnx-community/embeddinggemma-2-ONNX)
- [Qwen3-Embedding ONNX export](https://huggingface.co/onnx-community/Qwen3-Embedding-0.6B-ONNX) (optional model)
- [OpenAI Embeddings API](https://platform.openai.com/docs/api-reference/embeddings)
- [ONNX Runtime](https://onnxruntime.ai/)
- [llama.cpp server](https://github.com/ggml-org/llama.cpp/tree/master/tools/server)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [OpenID Connect Discovery](https://openid.net/specs/openid-connect-discovery-1_0.html)
- [Diataxis Framework](https://diataxis.fr/)

## Acknowledgements

*National Science Foundation (NSF) funded AI institute for Intelligent Cyberinfrastructure with Computational Learning in the Environment (ICICLE) (OAC 2112606)*

## Issue Reporting

Please report issues via [GitHub Issues](https://github.com/ICICLE-ai/icicle-ai-embed-service/issues). Include steps to reproduce, expected behavior, and any relevant logs.
