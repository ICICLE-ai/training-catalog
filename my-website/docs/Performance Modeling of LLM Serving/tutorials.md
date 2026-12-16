---
tags:
  - CI4AI
title: "Performance Modeling of LLM Serving: Tutorials"
sidebar_label: "Tutorials"
pagination_label: "Tutorials"
description: "Tutorials for Performance Modeling of LLM Serving. A CPU-only simulator for performance and energy modeling of LLM inference serving."
---
# Tutorials

## Run the bundled demo with Docker (recommended)

The demo simulates a PowerMoE-3b deployment on the *cardinal* cluster replaying an Azure code trace. Everything it needs is baked into the image; `run.py` is the image ENTRYPOINT, and arguments after the image name go straight to it:

```bash
docker pull biyaozhang/llm-infer-simulator:v001

docker run --rm -v "$PWD/out":/out biyaozhang/llm-infer-simulator:v001 \
    --resource-path /workspace/simulator_v001/demos/cardinal_PowerMoE-3b_azure_code \
    --sim-output-dir /out
```

The run starts the simulated server, waits for `/health`, replays the bundled trace with AIPerf on its original timestamps, shuts the server down, and exits. Results land in `./out/` on the host (see **Output layout** below).

If you received the image as an exported archive (`llm-infer-simulator_v001.tar.gz`, ~9.3 GB) instead of pulling from Docker Hub, load it first — note the loaded image is named `llm-infer-simulator:v001`, without the `biyaozhang/` prefix:

```bash
docker load -i llm-infer-simulator_v001.tar.gz
docker run --rm -v "$PWD/out":/out llm-infer-simulator:v001 \
    --resource-path /workspace/simulator_v001/demos/cardinal_PowerMoE-3b_azure_code \
    --sim-output-dir /out
```

## Run the demo on an HPC cluster (Slurm + Podman)

On HPC clusters without Docker, rootless Podman works as a drop-in. The Slurm script below loads the exported archive and runs the demo on a compute node — note the Podman storage must live on the node-local disk (`$TMPDIR`), because rootless overlayfs does not work on NFS/GPFS homes, and Slurm jobs have no systemd user session, hence `--cgroup-manager cgroupfs`:

```bash
#!/bin/bash
#SBATCH --job-name=sim_v001_demo_from_tar
#SBATCH --account=<your_account>
#SBATCH --partition=<your_partition>
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=32
#SBATCH --mem=64G
#SBATCH --time=1:00:00
#
# Demo run from the exported image tar. Submit from the folder holding the
# tar.gz:
#   sbatch run_demo_from_tar.slurm
# Results: ./out/   Job log: ./slurm-<jobid>.out

set -euo pipefail
cd "$SLURM_SUBMIT_DIR"

# podman on a compute node: image layers on the node-local disk ($TMPDIR),
# cgroupfs because slurm jobs have no systemd user session.
mkdir -p "$TMPDIR/containers/storage" "$TMPDIR/containers/run" out
PODMAN=(podman --root "$TMPDIR/containers/storage" --runroot "$TMPDIR/containers/run"
        --cgroup-manager cgroupfs --events-backend file)

"${PODMAN[@]}" load --input llm-infer-simulator_v001.tar.gz

"${PODMAN[@]}" run --rm --volume "$PWD/out":/out llm-infer-simulator:v001 \
    --resource-path /workspace/simulator_v001/demos/cardinal_PowerMoE-3b_azure_code \
    --sim-output-dir /out
```

## Run the demo from source

Requires a Python environment with vLLM 0.19.1, xgboost, scikit-learn, pandas, joblib, treelite, and aiperf (see the `pip install` line in `simulator_v001/Dockerfile` for exact versions). The simulator is CPU-only — single-thread the math libraries:

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1

cd simulator_v001
python run.py --resource-path demos/cardinal_PowerMoE-3b_azure_code --sim-output-dir <out>
```
