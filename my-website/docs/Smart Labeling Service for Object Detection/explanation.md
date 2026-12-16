---
tags:
  - CI4AI
  - AI4CI
  - Software
title: "Smart Labeling Service for Object Detection: Explanation"
sidebar_label: "Explanation"
pagination_label: "Explanation"
description: "Explanation for Smart Labeling Service for Object Detection. An HPC-backed pipeline for object detection with two workflows: the 7-step Class supports…"
---
# Explanation

### Pipeline Architecture

The **Class supports** detection workflow is a linear seven-step pipeline. **ProtoRCD** uses a separate workflow: configure proposal and embedding jobs, label triage batches, then review or export. Pipeline state is persisted in a PostgreSQL database, and files are stored on Tapis-connected HPC filesystems.

```
Step 1: Annotate          → ground-truth bounding boxes (COCO JSON)
Step 2: Class Supports    → embedding tensors per object class (.npz)
Step 3: Patch Optimizer   → optimal crop size for the dataset
Step 4: Detection Config  → detection job configuration snapshot
Step 5: Proposals         → raw object proposals + optimal objectness threshold
Step 6: Classification    → maps proposals to class supports, submits job
Step 7: Results           → final labeled detections, ready to export

ProtoRCD: Configure jobs   → proposals and model embeddings on HPC
         Human in the loop → calibration, triage batches, spot-checks
         Review            → annotator review or COCO export
```

### Few-Shot Detection Approach

Rather than fine-tuning a model from scratch, Smart Labeler uses a **few-shot, embedding-based** approach:

1. **Class supports** are embedding vectors extracted from annotated examples of each object class.
2. A **proposer model** (e.g., SAM3, OWLv2) generates candidate bounding boxes across the query images.
3. An **embedder model** (e.g., DINOv3, BioClip) embeds each proposal crop.
4. Proposals are **matched against class supports** by cosine similarity — no per-dataset retraining required.

This makes the pipeline domain-agnostic: the same workflow applies to wildlife camera traps, satellite imagery, microscopy slides, or any other image dataset.

### Tapis Integration

ProtoRCD supports two ways to run its HPC jobs. **Submit with Tapis** sends the configured job to the HPC system selected in the Tapis-connected service. **Run it yourself** generates commands and scripts for you to run on the target system’s login node. In both cases, select an HPC system and use a Slurm account you are authorized to use there. The job forms also expose HPC resource settings such as nodes, cores, memory, and run time.

For Tapis-submitted workflows, Smart Labeler handles:

- Job definition and submission via the Tapis API
- Real-time status polling surfaced in the pipeline status bar
- Secure credential injection (Hugging Face tokens via Tapis Vault)
- File I/O through the Tapis Files API, keeping all data on the user's allocated storage

### Job Submission Checks

HPC jobs fail minutes after submission, long after you have moved on, so Smart Labeler catches the common problems before anything is sent:

- **Paths are checked first.** Each input path must exist and be accessible to you. An output directory may be missing (the job creates it), but one that exists must be accessible. The message says, for each path, whether it *does not exist* or *you do not have access*, and suggests the **Browse** button to pick a valid one.
- **A failed submission is reported as one.** A job is only shown as submitted when Tapis returns a job ID. Otherwise you see the reason from Tapis (bad path, no allocation, expired sign-in) and stay on the current step.
- **Checks never block on an outage.** If Tapis itself cannot be reached during the check, the submission goes ahead rather than being blocked by a problem on our side.

### SAM3 Inference Service

SAM3 (Segment Anything Model 3) runs as an **external microservice** separate from the HPC jobs. It is called synchronously during interactive annotation in Step 1. Two modes are supported:

- **Single Click** — user clicks a point on an object; SAM3 returns a bounding box.
- **Text Prompt** — user provides class names; SAM3 runs open-vocabulary detection across the full image.

Both modes optionally apply **SAHI tiling**, which partitions the image into overlapping crops before inference and merges the results — significantly improving recall for small or dense objects.

### Patra Model Registry

Proposer and embedder models are selected from the live **ICICLE AI Patra** model catalog. This means new models can be added to the catalog without any changes to Smart Labeler itself. Full model cards are accessible in-app via the info icon next to each model entry.

Calls to Patra and to the Tapis Vault (for Hugging Face tokens) go through the Smart Labeler backend rather than straight from the browser, so they are not affected by those services' CORS settings.
