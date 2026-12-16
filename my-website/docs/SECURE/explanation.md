---
tags:
  - CI4AI
  - Software
title: "SECURE: Explanation"
sidebar_label: "Explanation"
pagination_label: "Explanation"
description: "Explanation for SECURE. Dataset storage, privacy tooling (differential privacy, location privacy, k-anonymity), local model training for collaborative…"
---
# Explanation

## How the services fit together

This repository is the **participant server**.

```
browser ──> frontend (secureprivacy, Nginx)
              ├─ /         static React build
              └─ /api/...  ─> app server (secureprivacyapp) ── dataset routes ──> participant server (secureprivacyparticipant)
                                     └── /api/start_training ──> param server (secureprivacyparam) ──> participant server
```

The browser only calls relative `/api/...` URLs. The frontend's Nginx forwards them to the app
server, which is the only backend the browser reaches. All three backends share one MongoDB-compatible
database, and each runs in its own Tapis pod, deployed from its own repository.

## Privacy tools

- **Differential privacy:** numeric columns get Laplace noise with scale *sensitivity / ε*, where the
  sensitivity is approximated by the column's observed range.
- **Location privacy:** latitude/longitude pairs are moved by a random distance drawn from the planar
  Laplace distribution, which gives ε-geo-indistinguishability.
- **k-anonymity check:** after dropping direct identifiers, every remaining column is treated as a
  quasi-identifier and the smallest group size is compared with *k* (5 by default).
- **Noisy summaries for matching:** datasets are projected with a saved PCA model and perturbed with Laplace
  noise before being compared across participants.

## Local training and risk analysis

When the param server starts collaborative training, it calls `/api/trainLocalModel` on this server for each
collaborator. The model is trained here on that participant's stored data, and only the weights are
returned. `/api/model_risk_analysis` estimates how exposed a trained model is to membership inference,
using the black-box attack from the Adversarial Robustness Toolbox.
