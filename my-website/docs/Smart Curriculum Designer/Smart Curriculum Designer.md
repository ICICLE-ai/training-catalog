---
tags:
  - AI4CI
  - CI4AI
  - Foundation-AI
  - Visual-Analytics
  - Release 2026-08
  - Release 2026-12
---
# Smart Curriculum Designer

An AI-driven educational framework that integrates automated curriculum generation with an end-to-end computer vision pipeline, enabling learning for high school and undergraduate students combining domain agnostic datasets with machine learning and AI concepts.

<div align="center">

[![GitHub Repo](https://img.shields.io/badge/GitHub-Repository-black?logo=github&style=flat-square)](https://github.com/ICICLE-ai/curriculum-generator)
[![License: BSD_3-Clause](https://img.shields.io/badge/License-BSD_3--Clause-yellow.svg)](https://github.com/ICICLE-ai/curriculum-generator/blob/main/LICENSE)

</div>


## References

- [Tapis v3 — HPC job execution framework](https://tapis-project.org)
- [DINOv2 — Learning Robust Visual Features without Supervision](https://github.com/facebookresearch/dinov2)
- [Segment Anything (SAM) — Meta AI Foundation Model](https://github.com/facebookresearch/segment-anything)
- [San Diego Supercomputer Center (SDSC Expanse)](https://www.sdsc.edu/support/user_guides/expanse.html)
- [Ohio Supercomputer Center (OSC)](https://www.osc.edu/)
- [ICICLE AI Institute](https://icicle.ai/)

## Acknowledgements

*Developed at The Ohio State University (Systems and AI Lab, advised by Dr. Hari Subramoni), subsequently submitted to and implemented as part of the AI Presidential Challenge, with domain expertise and educator feedback from Dr. Scott Shearer and Dr. Lisa Abrams, and pilot deployment support from the Columbus School for Girls.*

## Issue reporting

Please open an issue at [github.com/ICICLE-ai/curriculum-generator/issues](https://github.com/ICICLE-ai/curriculum-generator/issues) with a description of the problem, steps to reproduce, and any relevant logs from pipeline runs or cluster jobs.

## Tutorials

- **Step-by-Step Tutorials & Deployment:** [HOW_TO_USE.md](https://github.com/ICICLE-ai/curriculum-generator/blob/main/documentation/HOW_TO_USE.md)
- **YAML Configuration Guide & Reference:** [YAML_CONFIG_GUIDE.md](https://github.com/ICICLE-ai/curriculum-generator/blob/main/documentation/YAML_CONFIG_GUIDE.md)
- **Curriculum Modules Guide (what each week contains):** [TEMPLATES_GUIDE.md](https://github.com/ICICLE-ai/curriculum-generator/blob/main/documentation/TEMPLATES_GUIDE.md)

---

### Project Philosophy: The Pipeline is the Curriculum

Traditional AI education frequently treats machine learning as a simplified black box using sterile datasets that mask real-world data science challenges. DigitalAgEdu adheres to the principle that **the pipeline itself is the curriculum**.

Rather than working on generic toy examples, learners execute an end-to-end foundation model pipeline on authentic domain datasets (agriculture, dermatology, disaster response, etc.). The metrics, class imbalances, confusion matrices, and segmentation masks generated during execution are dynamically injected into scaffolded Python exercises. Students dissect, recreate, optimize, and explain the exact stages they just witnessed.

```
       Image Dataset (Any Domain / Kaggle / Tapis)
                          │
                          ▼
    [1] Dataset Ingestion         (Class discovery, validation, sample audits)
                          │
                          ▼
    [2] DINOv2 Classification     (Transfer learning & robust visual representation)
                          │
                          ▼
    [3] SAM Segmentation          (Promptable region-of-interest mask extraction)
                          │
                          ▼
    [4] Grad-CAM Explainability   (Class activation heatmaps & visual evidence)
                          │
                          ▼
    [5] Artifact Packaging        (curriculum.json, syllabus markdown, results.csv, assets)
                          │
                          ▼
    [6] Multi-Agent Synthesis     (Multi-week syllabus & widescreen lecture slides)
                          │
                          ▼
    [7] Exercise Scaffolding      (Scaffolded starter code & PyTorch solutions)
                          │
                          ▼
    [8] Sandboxed Verification    (Unit tests, self-healing repairs & an independent Arbiter)
```

### End-to-End Architecture

The DigitalAgEdu architecture consists of decoupled modular systems:

- **Orchestrator & Scanner (`digitalagedu/core/`):** Ingests YAML configurations, parses image directories, computes class distributions, and validates execution readiness.
- **Foundation Vision Pipeline (`curriculum_resources/`):** Houses execution stages for DINOv2 classification (`curriculum_resources/classification/`), SAM segmentation (`curriculum_resources/segmentation/`), and Grad-CAM visual explainability (`curriculum_resources/xai/`).
- **Autonomous Multi-Agent Curriculum Engine (`digitalagedu/core/llm/`):** Cooperating AI agents (Syllabus Architect, Problem Formulation, QA, Coder, an independent Arbiter, and a Presentation Designer) authoring lesson overviews, scaffolded coding exercises, reference solutions, sandboxed unit tests, and lecture slides.
- **Smart Curriculum Designer Web Portal (`frontend/`):** Visual web application delivering interactive pipeline design, 1-click HPC cluster job submission via Tapis v3, and live pipeline stage monitoring.
- **Supercomputing Infrastructure:** Managed job execution on SDSC Expanse with Lustre high-performance scratch storage and Slurm GPU allocation.

### Computer Vision Foundation Models

- **DINOv2 (Vision Transformer Backbone):** Utilizes self-supervised Vision Transformers (ViT) to extract domain-invariant image representations. Enables high classification precision without requiring massive labeled training sets.
- **Segment Anything Model (SAM):** Generates zero-shot promptable segmentation masks to isolate regions of interest (e.g. lesion borders, leaf foliage, flood zones).
- **Grad-CAM (Visual Explainability):** Generates gradient-weighted class activation mapping (CAM) heatmaps to highlight exact visual regions influencing classification decisions, teaching students interpretability and saliency analysis.

### Autonomous Curriculum Generation Process

The generation engine in `digitalagedu/core/llm/` operates via a multi-agent, Test-Driven Development (TDD) workflow that grounds educational content directly in empirical pipeline telemetry:

1. **Telemetry & Provenance Ingestion:** Loads execution telemetry from the computer vision stages (`results.csv`, confusion matrix heatmaps, segmented mask fixtures, class distributions, and runtime performance).
2. **Syllabus Architecture:** When explicit modules are not pre-defined in YAML, the Syllabus Architect agent reviews dataset metadata and performance characteristics to formulate a multi-week academic syllabus (`syllabus_plan.json`, `course_syllabus.md`) with progressive difficulty.
3. **Agent 0 (Problem Formulation & Subsystem Contracts):** Deconstructs each weekly topic into concrete student learning objectives, domain context, and formal subsystem component contracts (`[topic]_overview.md`), linking each topic to verified workflow artifact IDs (`[topic]_manifest.json`).
4. **Agent 2 (Test-First QA Specification):** In accordance with TDD principles, Agent 2 writes unit tests *before* code implementation. The test suite asserts tensor shapes, return types, and algorithmic behavior based on the subsystem contracts (`[topic]_test.py`).
5. **Agent 1 (Reference Solution Synthesis):** Implements the complete PyTorch reference solution designed to pass the unit tests authored by Agent 2 (`[topic]_solution.py`).
6. **Execution Sandbox Verification & Self-Healing:** The synthesized solution and unit tests are executed inside an isolated runtime sandbox (`run_in_sandbox`). If a test fails, the failure is traced to either the tests or the solution and sent back to the agent that wrote it (Agent 2 or Agent 1). A failure that survives a repair goes to an independent Arbiter, an AI model from a different family than the one writing the code, which rules whether the tests, the solution or the week's contract is wrong. If the contract is at fault, Agent 0 rewrites it and the week is rebuilt. Only a week that passes every test goes on to starter code and slides (`[topic]_verification.json`).
7. **Exercise Scaffolding:** From the verified reference solution, student starter code is generated with guided docstrings, `# TODO` implementation milestones, and structural type hints (`[topic]_exercise.py`).
8. **Automated 16:9 Presentation Synthesis:** The Presentation Designer synthesizes structured presentation schemas incorporating pipeline diagrams, evaluation metrics, and theoretical concepts into formatted widescreen PowerPoint slide decks (`[topic]_presentation.pptx`). Each slide plots only this run's real data, and a vision-capable AI reviewer checks a screenshot of every slide for readability before it is kept.
9. **Cumulative Memory Ledger:** Updates a state ledger across academic weeks, ensuring subsequent modules build upon concepts introduced in earlier weeks without redundant backtracking.
10. **Packaging & Lineage Reconciliation:** Packages student dependencies (`requirements.txt`), master curriculum syllabi (`curriculum.json`, `curriculum_[level].md`), and reconciles bidirectional artifact lineage into `provenance.json`. Every week also gets a W3C PROV generation trace (`[topic]_generation_trace.json`) recording each AI request, code version, test run and repair, so instructors can see exactly how its materials were produced.
11. **Lesson Review:** After the run, a separate job scores every finished week against a teaching rubric with an AI judge from a third model family, checks objective coverage and step-by-step scaffolding, and turns the results into plain-English findings (`exercises/evaluation/`). It only reports, and never changes the materials.

### Smart Curriculum Designer Web Portal

The framework includes a modern web portal providing visual workflows for educators and students:

- **Assistant:** A chat assistant that plans a course with you in plain language, finds or downloads a dataset, submits the run, re-runs the lesson-building phase, and walks you through the Lesson Review's findings.
- **Config Studio:** Visual curriculum designer with 4-step segmented navigation (`Course & Data`, `Syllabus`, `Weekly Labs`, `Lab Settings`), pre-configured domain presets (Crop Leaf Disease Detection, Skin Lesion Diagnostics, Food & Nutrition Image AI), dynamic cluster dataset scanning via Tapis Files API, and a live YAML preview with export capabilities.
- **HPC Job Submission:** 1-click job submission to SDSC Expanse using the Tapis v3 Jobs API. Automatically synchronizes cluster scratch roots, config file locations, Slurm GPU allocation (`--gpus=1`), and Slurm project accounts (`-A uot260`).
- **Live Pipeline Monitor:** Real-time stage stepper telemetry tracking active pipeline progression (`dataset_ingestion` → `classification` → `segmentation` → `curriculum_synthesis` → `exercise_generation` → `packaging`), cluster heartbeat monitoring and stdout log inspection.
- **Courses:** Every finished run with its files, plus ready-to-run **student packs** for each module (starter code, tests, slides, and the run data the exercise reads) and **teacher packs** that add the solution.
- **Token & Identity Management (navbar token menu):** Inspects CILogon / ICICLE Tapis JWTs, provides 1-click 30-day refresh token generation, and handles +4-hour access token renewals.

### Supercomputing Infrastructure (SDSC Expanse & Tapis v3)

- **Cluster Computing:** Scalable compute executed on San Diego Supercomputer Center's (SDSC) Expanse supercomputer utilizing NVIDIA V100 GPU nodes.
- **I/O Scratch Storage:** Jobs execute within dedicated Lustre scratch storage (`/expanse/lustre/scratch/harvest/temp_project/`) for rapid dataset throughput.
- **Tapis v3 Distributed Framework:** Secure job submission, file transfers, and system management using standard Tapis v3 APIs (`/v3/jobs`, `/v3/files`, `/v3/systems`, `/v3/tokens`).
