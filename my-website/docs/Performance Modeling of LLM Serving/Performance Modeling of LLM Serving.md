---
tags:
  - CI4AI
  - Release 2026-12
---
# Performance Modeling of LLM Serving

A CPU-only simulator for performance and energy modeling of LLM inference serving. It mocks vLLM's CUDA execution with learned XGBoost regressors that predict per-step latency and energy, replays production request traces against a real OpenAI-compatible server endpoint via AIPerf, and needs no GPU, no model weights, and no network access. It ships as source (`simulator_v001/`) and as a ready-to-run Docker image.

<div align="center">

[![GitHub Repo](https://img.shields.io/badge/GitHub-Repository-black?logo=github&style=flat-square)](https://github.com/ICICLE-ai/Performance_Modeling_of_LLM_Serving)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/ICICLE-ai/Performance_Modeling_of_LLM_Serving/blob/main/LICENSE)

</div>



## References

- Docker image: [`docker.io/biyaozhang/llm-infer-simulator:v001`](https://hub.docker.com/r/biyaozhang/llm-infer-simulator)
- [vLLM](https://github.com/vllm-project/vllm) — the serving engine whose scheduler and API the simulator reuses (v0.19.1, CUDA kernels mocked)
- [AIPerf](https://pypi.org/project/aiperf/) — the load generator used to replay request traces (mooncake_trace format)
- [ibm-research/PowerMoE-3b](https://huggingface.co/ibm-research/PowerMoE-3b) — the model used by the bundled demo
- [XGBoost](https://xgboost.readthedocs.io/) — the regressor family behind the per-step time/energy predictions

## Acknowledgements

*National Science Foundation (NSF) funded AI institute for Intelligent Cyberinfrastructure with Computational Learning in the Environment (ICICLE) (OAC 2112606)*

## Issue reporting

Please report bugs and feature requests via [GitHub Issues](https://github.com/ICICLE-ai/Performance_Modeling_of_LLM_Serving/issues).
