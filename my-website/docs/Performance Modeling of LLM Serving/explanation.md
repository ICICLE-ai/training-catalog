---
tags:
  - CI4AI
title: "Performance Modeling of LLM Serving: Explanation"
sidebar_label: "Explanation"
pagination_label: "Explanation"
description: "Explanation for Performance Modeling of LLM Serving. A CPU-only simulator for performance and energy modeling of LLM inference serving."
---
# Explanation

## What the simulator does

The simulator runs a real vLLM 0.19.1 OpenAI-compatible server in which all CUDA execution is monkey-patched away: model weights are never loaded (`--load-format dummy`) and each engine step is *predicted* instead of executed. Per-operator tensor shapes are computed analytically from the model architecture; a clustering model routes each step to a cluster-specific set of XGBoost regressors that predict step latency and energy, with step-level error-correction and inter-step gap-power models on top. Because the server, scheduler, batching, and HTTP API are real vLLM, replaying a production trace with AIPerf yields realistic request-level latency/throughput together with per-step energy estimates — on a CPU-only machine.

## Resource folder layout

A resource folder is the single input to `run.py` (`--resource-path`). It is fully self-contained — all paths inside it are resource-relative, so it works offline, on any machine, inside or outside the container:

```
cardinal_PowerMoE-3b_azure_code/
├── run_config.yml                 # master config: serving params, SIM_* env, hf_home, trace, aiperf
├── regressors_map.yml             # cluster_N -> regressors/cluster_N (resource-relative paths)
│
├── regressors/                    # per-step time/energy XGBoost regressors
│   ├── cluster_0/
│   ├── ...
│   └── cluster_4/
├── cluster/
│   ├── cluster_model.joblib       # step -> cluster classifier
│   └── summary.csv                # per-cluster calibration
├── step_error_regressors/         # step-level error-correction + inter-step power models
├── shape_compute/
│   └── PowerMoE-3b.py             # per-operator tensor shapes (regressor input features)
│
├── configs/
│   ├── infer_columns_config.yml           # regressor feature-column definitions
│   ├── model_archi_configs.yml            # model architecture parameters
│   └── cardinal_fixed_operator_costs.yml  # fixed operator costs measured on the cluster
│
├── p20s0_azure_code.jsonl         # request trace to replay (mooncake_trace format)
└── hf_cache/                      # HF config + tokenizer only (no weights), offline
```

`run_config.yml` + `regressors_map.yml` tell `run.py` and the server **how to run**; `regressors/`, `cluster/`, `step_error_regressors/`, `shape_compute/`, `configs/` are the simulator's **models and parameters**; the trace `.jsonl` is the **workload to replay**; `hf_cache/` provides the **offline tokenizer/config**.

## Output layout

After a run, `--sim-output-dir` contains:

```
<sim-output-dir>/
├── rank_0.csv                       # per-step simulation results, one CSV per rank
│                                    #   (rank_1.csv, ... when tp/pp/dp > 1): step id,
│                                    #   start/end timestamps, step_time(us), step_energy(uj),
│                                    #   inter_step_gap(us) + gap energy, num_reqs, token counts,
│                                    #   attention shape features, rank/parallelism info
├── sim-server.log                   # full stdout/stderr of the simulator server
└── aiperf/                          # AIPerf client artifacts
    ├── profile_export_aiperf.csv    #   summary metrics table (TTFT, ITL, latency, throughput)
    ├── profile_export_aiperf.json   #   same summary as JSON
    ├── profile_export_console.txt   #   the console summary AIPerf prints
    ├── profile_export.jsonl         #   per-request records (timestamps, in/out tokens, latency)
    ├── server_metrics_export.csv    #   server-side metrics over time
    ├── server_metrics_export.json   #   same as JSON
    └── logs/aiperf.log              #   AIPerf's own log
```

The main scientific output is `rank_N.csv` (per-step time and energy predictions); `aiperf/` gives the request-level latency/throughput view of the same replay.

### `rank_N.csv` structure

One row per engine step. Real sample (first rows of a demo run):

```csv
step,step_start(us),step_end(us),step_time(us),step_energy(uj),inter_step_gap(us),inter_step_gap_energy(uj),num_reqs,total_tokens,world_total_tokens,is_dummy,atten_num_actual_tokens,atten_seqlens_q,atten_seqused_k,atten_block_table_shape,atten_req_blocks,atten_total_req_blocks,atten_total_kv_blocks,global_rank,pp_rank,pp_size,tp_rank,tp_size,dp_rank,dp_size
1,1796195002288039.5,1796195002446721.5,37603.137,11454152.410,,,1,2830,2830,False,2830,[2830],[2830],"[1, 1024]",[177],177,78104,0,0,1,0,1,0,1
2,1796195002450981.8,1796195002495947.0,44888.974,15451889.635,4260.2,1294735.1,6,6157,6157,False,6157,"[2122, 651, 1035, 2327, 21, 1]","[2122, 651, 1035, 2327, 21, 2831]","[6, 1024]","[133, 41, 65, 146, 2, 177]",564,78104,0,0,1,0,1,0,1
3,1796195002496646.2,1796195002534333.2,37606.355,13216497.377,699.2,239827.8,7,3405,3405,False,3405,"[3399, 1, 1, 1, 1, 1, 1]","[3399, 2832, 2123, 652, 1036, 2328, 22]","[7, 1024]","[213, 177, 133, 41, 65, 146, 2]",777,78104,0,0,1,0,1,0,1
```

| Column group | Columns | Meaning |
|---|---|---|
| Step timing / energy | `step`, `step_start(us)`, `step_end(us)`, `step_time(us)`, `step_energy(uj)` | Step id and the predicted execution window, duration (µs) and energy (µJ) of the step |
| Inter-step gap | `inter_step_gap(us)`, `inter_step_gap_energy(uj)` | Idle time since the previous step and the energy predicted for that gap (empty on the first step) |
| Batch composition | `num_reqs`, `total_tokens`, `world_total_tokens`, `is_dummy` | Requests in the batch, tokens processed by this rank / by all ranks, and whether the step is a dummy (no real work) |
| Attention shape features | `atten_num_actual_tokens`, `atten_seqlens_q`, `atten_seqused_k`, `atten_block_table_shape`, `atten_req_blocks`, `atten_total_req_blocks`, `atten_total_kv_blocks` | Per-request query lengths, KV lengths and KV-cache block usage — the shape features the regressors see (lists have one entry per request) |
| Parallelism identity | `global_rank`, `pp_rank`, `pp_size`, `tp_rank`, `tp_size`, `dp_rank`, `dp_size` | Which rank wrote the row and the tp/pp/dp topology |

In the sample above, step 1 is a pure prefill of one 2830-token request; step 2 batches five new prefills with one decode token of the first request (`atten_seqlens_q` ends in `1`); step 3 is mostly decode (six `1`-token entries) plus one new 3399-token prefill.
