---
tags:
  - AI4CI
  - Software
  - Release 2026-05
  - Release 2026-09
  - Release 2026-12
---
# ICICLE AI Chatbook

An interactive [marimo](https://marimo.io/) app with two modes, switched by tabs at the top of the page:

<div align="center">

[![GitHub Repo](https://img.shields.io/badge/GitHub-Repository-black?logo=github&style=flat-square)](https://github.com/ICICLE-ai/icicle-chatbook)
[![License: GPL 3.0](https://img.shields.io/badge/License-GPL%203.0-yellow.svg)](https://www.gnu.org/licenses/gpl-3.0)

</div>


- **💬 Chat with ICICLE AI**: pick an AI model and ask about what ICICLE is building, its components and services, and how to use them. Answers come from a shared ICICLE knowledge base, a shared collection on the vector service, and each answer shows the passages it used.
- **🧪 RAG Lab**: a hands-on RAG (retrieval-augmented generation) playground. Paste or upload a document (**PDF**, **DOCX**, **TXT**, **MD**, up to 2 MB), or reuse a collection you saved before. Then experiment with how passages are cut and picked, compare models, see an LLM-as-a-judge (G-Eval) score for every answer, and download your session. Every step is visible, from embeddings and chunking to retrieval, reranking, grounded prompting and evaluation.

Chat history is not saved by the app (download it to keep it), and documents added in the RAG Lab are stored unencrypted.


## References

- ICICLE AI Tapis portal — where you log in and grab an access token. Its address is set in `PORTAL_URL` (see [Configure the app](./how-to.md#configure-the-app-environment-variables)).
- [Embedding service (`icicleaiembedserver`)](https://github.com/ICICLE-ai/icicle-ai-embed-service) — text embeddings (EmbeddingGemma 2 by default) behind a JWT-gated FastAPI.
- [Vector service (`icicleaivecserver`) API docs](https://github.com/ICICLE-ai/icicle-ai-vector-service) — Qdrant-backed store with private per-user collections, shared collections (v2), hybrid search, and reranking (MMR, cosine rescore, cross-encoder).
- [marimo documentation](https://docs.marimo.io/) — the reactive Python notebook used to host this playground.
- [uv documentation](https://docs.astral.sh/uv/) — the package/env manager used to bootstrap the project.

## Acknowledgements

<!-- Please include other funding sources above this line. -->

*National Science Foundation (NSF) funded AI institute for Intelligent Cyberinfrastructure with Computational Learning in the Environment (ICICLE) (OAC 2112606)*

## Issue reporting

File bugs, ideas, or questions on the [GitHub issues page](https://github.com/thevyasamit/icicle-chatbook/issues).
