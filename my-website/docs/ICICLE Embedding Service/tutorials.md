---
tags:
  - CI4AI
  - AI4CI
  - Software
title: "ICICLE Embedding Service: Tutorials"
sidebar_label: "Tutorials"
pagination_label: "Tutorials"
description: "Tutorials for ICICLE Embedding Service. Quickstart · Configuration · API · Architecture · Docs · Issues"
---
# Tutorials

## Quickstart

### Prerequisites

- Python 3.11+ (no C/C++ toolchain needed - every dependency ships as a wheel)
- ~3 GB free RAM and ~1.5 GB free disk for the **one-time** first boot (download + quantize); afterwards ~240 MB on disk and ~0.6 GB RAM idle, up to ~2.5 GB under large batches

### Step 1: Configure

```bash
cp .env.example .env
```

The defaults run the ONNX backend with **auth disabled** (`AUTH_PRESET=none`, `APP_ENV=dev`), which is fine on your laptop. See [Configuration](./explanation.md#configuration) for every variable, and [How to Deploy to Production](./how-to.md#how-to-deploy-to-production) before exposing it to anyone else.

### Step 2: Install and Run

```bash
uv venv && source .venv/bin/activate
uv pip install -e .
uvicorn src.app.main:app --port 8001
```

First boot downloads the fp32 EmbeddingGemma 2 export (~1.1 GB) to a temp dir, quantizes it once (a few seconds) and keeps only the ~240 MB result under `$HF_HOME/onnx-models`. Later boots load from that cache in about a second, also offline.

### Step 3: Embed something

```bash
curl -s http://localhost:8001/v2/embeddings \
  -H "Content-Type: application/json" \
  -d '{"model": "onnx-community/embeddinggemma-2-ONNX", "input": "hello world"}'
```
