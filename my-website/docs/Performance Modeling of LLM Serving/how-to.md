---
tags:
  - CI4AI
title: "Performance Modeling of LLM Serving: How-To Guides"
sidebar_label: "How-To Guides"
pagination_label: "How-To Guides"
description: "How-To Guides for Performance Modeling of LLM Serving. A CPU-only simulator for performance and energy modeling of LLM inference serving."
---
# How-To Guides

## How to run your own simulation (custom resource folder)

A simulation is fully described by one self-contained *resource folder* (see **Explanation** for its layout). The image is not tied to the bundled demo — bind-mount your folder and point `--resource-path` at the mount:

```bash
docker run --rm -v /path/to/my_resources:/resources -v "$PWD/out":/out \
    biyaozhang/llm-infer-simulator:v001 \
    --resource-path /resources --sim-output-dir /out
```

To create a new resource folder, copy `simulator_v001/demos/cardinal_PowerMoE-3b_azure_code/` and replace its contents: the serving configuration (`run_config.yml`), the trained regressors, the trace, and the HF config/tokenizer cache for your model.

## How to get a resource folder (in progress)

A resource folder is produced by a **sampling + regressor-build pipeline** that is not part of this release yet:

1. **Sampling** — profile the target model on the target GPU cluster: per-operator latency/energy measurements across systematically varied tensor shapes and batch compositions, plus step-level traces from live serving.
2. **Regressor build** — compute shape features, cluster the sampled steps, train the per-cluster XGBoost time/energy regressors and the step-error / gap-power correction models, and calibrate them against measured runs.

The output of that pipeline is exactly the folder documented under **Resource folder layout** below. Until the pipeline is released, the bundled demo (`simulator_v001/demos/cardinal_PowerMoE-3b_azure_code/` — PowerMoE-3b on the cardinal cluster) is the reference resource folder; for other model/cluster combinations, open a GitHub Issue.

## How to run a different trace against the demo models

Drop your trace (mooncake_trace `.jsonl`) into a copy of the demo folder, set its filename under `trace:` in `run_config.yml`, and run as above. AIPerf replays requests on their original timestamps (`--fixed-schedule`).
