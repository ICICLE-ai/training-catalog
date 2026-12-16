---
tags:
  - AI4CI
  - Release 2026-12
---
# FNAS-LCD

Fast Neural Architecture Synthesizer for Latency-constrained Deployment. Give it an image
dataset and a speed target for the device your model will run on, such as 20 ms per image on
a Jetson GPU. It finds an architecture that meets the target, trains it on your data on SDSC
Expanse's GPUs, and gives you the trained model.

<div align="center">

[![GitHub Repo](https://img.shields.io/badge/GitHub-Repository-black?logo=github&style=flat-square)](https://github.com/ICICLE-ai/FNAS-LCD)
[![License: GPLv3](https://img.shields.io/badge/License-GPLv3-yellow.svg)](https://www.gnu.org/licenses/gpl-3.0)

</div>


- **Input:** an image classification dataset (a folder of images per class), a target device
  and budget (Jetson GPU latency in ms, or FLOPs per image), and the number of epochs.
- **Output:** the trained model (a TorchScript file), its accuracy on your validation images,
  and its architecture.

Use it at https://fnaslcd.pods.icicleai.tapis.io with your ICICLE account. Your account
needs access to SDSC Expanse, which ICICLE gives on request: ask Brijesh Brunda Yogananda
(brundayogananda.1@osu.edu).


## References
- [Diátaxis](https://diataxis.fr/) — the documentation framework this README follows
- Precomputed per-block latency/analytic-score lookup table (`data/block_lookup/`), measured on a Jetson GPU target

## Acknowledgements

<!-- Please include other funding sources above this line. -->

*National Science Foundation (NSF) funded AI institute for Intelligent Cyberinfrastructure with Computational Learning in the Environment (ICICLE) (OAC 2112606)*

## Issue reporting

<!-- TODO -->
[GitHub Issues](https://github.com/ICICLE-ai/FNAS-LCD/issues)
