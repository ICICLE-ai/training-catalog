---
tags:
  - AI4CI
  - Software
title: "ICICLE Chatbook: Tutorials"
sidebar_label: "Tutorials"
pagination_label: "Tutorials"
description: "Tutorials for ICICLE Chatbook. An interactive marimo app with two modes, switched by tabs at the top of the page:"
---
# Tutorials

## Run the RAG playground end-to-end

This tutorial walks a first-time user from a clean checkout to chatting with their own document.

### Prerequisites

- macOS or Linux shell (the commands below are zsh/bash).
- [`uv`](https://docs.astral.sh/uv/) installed (`brew install uv` on macOS).
- A free account on the ICICLE AI Tapis portal (the address in `PORTAL_URL`) — TACC login, CILogon (university SSO), or self-signup all work.
- The service addresses for your deployment, for the `.env` file (ask the maintainer).

### Steps

1. **Clone and enter the repo.**
   ```bash
   git clone https://github.com/thevyasamit/icicle-chatbook.git
   cd icicle-chatbook
   ```
2. **Sync the environment.** `uv` reads `pyproject.toml` + `uv.lock` and creates `.venv/` with `marimo` and `requests` pinned.
   ```bash
   uv sync
   ```
3. **Configure the app.** Copy the template and fill in every required key (see [Configure the app](./how-to.md#configure-the-app-environment-variables)). marimo loads `.env` automatically; it is ignored by git and the Docker build.
   ```bash
   cp .env.example .env
   ```
   If a required key is missing, the app says which one at the top of the page and waits.
4. **Launch the notebook in app mode** (code hidden, chat-style UI):
   ```bash
   uv run marimo run notebooks/rag_chat_marimo.py
   ```
   Or in editor mode (code visible, hot-reload) while developing:
   ```bash
   uv run marimo edit notebooks/rag_chat_marimo.py
   ```
5. **Grab a Tapis access token** from the Tapis portal (`PORTAL_URL`) (click your username in the bottom-left → *Copy Access Token*; screenshot in [Get a Tapis access token](./how-to.md#get-a-tapis-access-token)), paste it into the token box, and click **🔐 Sign in**. Deployed as a Tapis pod, this step disappears — see [Sign-in: pasted token or Tapis session](./how-to.md#sign-in-pasted-token-or-tapis-session).
6. **Chat with ICICLE AI (default tab).** Pick an AI model, then ask a question or click an example. Answers come from the shared ICICLE collection; open **📎 Sources** under an answer to see the passages. It searches the shared collection named in `KB_COLLECTION` (see [Set up the shared collection for ICICLE Chat](./how-to.md#set-up-the-shared-collection-for-icicle-chat)); if that collection can't be used, the tab says why and points you to the RAG Lab.

   To experiment with your own document instead, switch to the **🧪 RAG Lab** tab and carry on with the steps below. Each tab keeps its own conversation, so switching doesn't mix them.
7. **Give the chat something to search** (RAG Lab) — either:
   - **Add a document (Step 2):** paste text, upload a file, or both (each becomes its own document), check the collection name next to the button, and click **🚀 Add document**. The chat switches to that collection automatically; or
   - **Reuse a saved one:** in **🗂️ Your saved collections**, select a row and click **💬 Use in chat**. No need to add it again.
8. **Ask questions** in **Step 3**: pick an AI model and answer length, type into the question box and click **Ask ➤**. The newest answer appears right under the box, and earlier ones are listed below it. Each message embeds the question, retrieves and reranks the nearest chunks, stitches them into a grounded prompt, and sends it to the chat model. Ask directly for back-and-forth, or turn on the **📚 Study mode** switch to keep notes beside the conversation while you read.

### End result

A working in-browser RAG demo backed by your own document. The notebook surfaces the retrieved chunks (with their scores) under each answer so you can see exactly what the model was given.

> 🧪 **This is an experimental setup, and the page says so at the top.** Chats aren't saved: closing the tab or letting the session expire loses the conversation, so use **⬇️ Download** under the chat to keep a copy (each tab downloads its own conversation). Documents you add *are* kept on the vector service. They are private to your account but **not encrypted**, so don't add sensitive material. When the host turns on MLflow content logging, the page also says that questions, answers, passages and scores are recorded there.
