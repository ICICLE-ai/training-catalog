---
tags:
  - CI4AI
  - Software
title: "SECURE: Tutorials"
sidebar_label: "Tutorials"
pagination_label: "Tutorials"
description: "Tutorials for SECURE. Dataset storage, privacy tooling (differential privacy, location privacy, k-anonymity), local model training for collaborative learning…"
---
# Tutorials

## Run the participant server locally

This walkthrough starts the participant server on your machine against a local MongoDB and checks that it responds.

**Prerequisites:** Python 3.12, [uv](https://docs.astral.sh/uv/) and Docker.

1. Start a local MongoDB:

   ```bash
   docker run -d --name mongo -p 27017:27017 mongo:9.0
   ```

2. Create a `.env` file in the repository root:

   ```bash
   MONGODB_URI=mongodb://localhost:27017/secure_privacy
   TAPIS_BASE_URL=https://icicleai.tapis.io
   ```

3. Install the dependencies and start the server:

   ```bash
   uv sync
   uv run python app.py
   ```

   Dependencies are locked with uv: after changing `pyproject.toml`, run `uv lock` and commit `uv.lock`.

4. Check that it is up:

   ```bash
   curl http://localhost:8000/health   # {"build_sha": "unknown", "status": "ok", ...}
   ```
