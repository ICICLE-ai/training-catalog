---
tags:
  - AI4CI
title: "FNAS-LCD: Tutorials"
sidebar_label: "Tutorials"
pagination_label: "Tutorials"
description: "Tutorials for FNAS-LCD. Fast Neural Architecture Synthesizer for Latency-constrained Deployment."
---
# Tutorials

## Train your first model

1. Open https://fnaslcd.pods.icicleai.tapis.io and log in with your ICICLE account.
2. Pack your dataset as described in [Prepare a dataset](#prepare-a-dataset).
3. Go to **Datasets → Upload Dataset**, name the dataset and choose the archive. Keep the page
   open until the upload finishes. FNAS-LCD then checks the dataset and copies it to Expanse
   (status **copying**, which can include a wait in Expanse's queue). When it is **ready**, you
   can use it.
4. Go to **Search**, choose the dataset, the target device, a budget (for example `20` for
   20 ms on a Jetson GPU) and the epochs (keep 100 unless you have a reason to change it), and
   select **Search**.
5. The first time, FNAS-LCD sends you through ICICLE's login page to keep your login while
   your training runs (see [Your login](#your-login)). You then land on **Jobs**.
6. Open your job to follow it: the search takes seconds to minutes, the training hours to days
   (see [How long training takes](#how-long-training-takes)). You can close the page; the job
   keeps going.
7. When the job is **available for download**, select **Download Model (.pt)**, and see
   [Use the trained model](#use-the-trained-model).

# How-To Guides

## Prepare a dataset

Make a `.zip`, `.tar`, `.tar.gz` or `.tgz` archive (at most 10 GB) with one folder of images
per class:

```
train/
    cats/
    dogs/
val/
    cats/
    dogs/
test/      (optional)
```

- `train/`, `val/` and `test/` (if any) need the same class folders, each with at least one
  image.
- The folders can be at the top of the archive or inside one top-level folder.
- Hidden files, such as macOS's `._*` files, `.DS_Store` and `__MACOSX/`, are skipped.
- Training learns from `train/`; the reported accuracy is measured on `val/`.

## Upload a dataset

- If the upload stops, choose the same file again in the same browser within a day to continue.
- If the dataset is refused, its page says what to fix. Failed uploads are removed after 2 days.
- Only you and the site's admins see your datasets.
- SDSC deletes datasets from Expanse 90 days after the upload; the dataset's page shows the
  date.

## Choose the budget and epochs

- **Budget.** For *Jetson GPU (latency ms)*, the most milliseconds per image on a Jetson GPU;
  for *FLOPs-constrained*, the most floating-point operations per image. A larger budget
  allows a bigger model: usually more accurate, but slower to train and to run.
- **Epochs** are how many times training goes through your dataset (default 100). More epochs
  usually give a more accurate model, up to a point, and take proportionally longer.
- **The 7-day limit.** After the search, FNAS-LCD estimates the training time. A training
  expected to take more than 7 days on Expanse is refused, and the job's page says how many
  epochs would fit.

## Follow or cancel a job

**Jobs** lists your jobs. A job's page shows its progress and estimated training time, and has
a **Cancel Job** button until the model is exported. Cancelling loses the training done so far.

## Use the trained model

The model takes 224 x 224 RGB images, prepared like training's validation images:

```python
import torch
from PIL import Image
from torchvision import transforms

model = torch.jit.load("model.pt", map_location="cpu").eval()
prepare = transforms.Compose([
    transforms.Resize(256, interpolation=transforms.InterpolationMode.BICUBIC),
    transforms.CenterCrop(224),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])
image = prepare(Image.open("photo.jpg").convert("RGB")).unsqueeze(0)
with torch.no_grad():
    scores = model(image)  # one score per class
print(scores.argmax(1).item())  # the predicted class
```

Classes are numbered in the alphabetical order of their folder names.

# Explanation

## What happens to a job

1. **Search.** FNAS-LCD picks the architecture that scores best within your budget, using
   scores and costs of building blocks computed in advance, without training any candidate
   (see [How the search works](#how-the-search-works)).
2. **Training** on one GPU of SDSC Expanse, with a fixed recipe (SGD, a cosine learning rate
   with a 5-epoch warm-up, AutoAugment, mixup, random erasing and label smoothing). An Expanse
   job runs at most 800 minutes, so a longer training continues in a new job from its last
   finished epoch; each new job waits in Expanse's queue again.
3. **Export.** The model from the epoch with the best accuracy on `val/` (among the last 10)
   is saved as a TorchScript file.

## How long training takes

It depends on the dataset's size, the architecture (a larger budget means a slower model) and
the epochs. For example, 100 epochs on 488,000 images with a 17 ms Jetson budget take about 2.5
days (about 35 minutes per epoch, over 5 Expanse jobs), plus queue waits of minutes to hours.

## Your login

Jobs run on Expanse with your own ICICLE login. Since ICICLE logins last only a few hours and
training can take days, FNAS-LCD asks once to keep your login while your training runs. It
keeps it in memory only, never on disk, and forgets it when your last job ends. If it isn't
holding your login (for example after a restart), your training continues the next time you
open FNAS-LCD, and the job's page offers to keep your login again.

## Your data

Only you and the site's admins see your datasets on the site, and only you see your jobs. On
Expanse, datasets and models are stored under an account shared by ICICLE's services, so other
ICICLE users can access them there.

## Limits

| What | Limit |
|---|---|
| Dataset archive | 10 GB |
| Continuing an interrupted upload | within 1 day |
| One Expanse job | 800 minutes (longer trainings continue in new jobs) |
| Training time | 7 days on Expanse (estimated before it starts) |
| Your jobs running on Expanse at once | 10 per queue (more wait their turn) |
| Datasets on Expanse | deleted 90 days after upload |

## How the search works

Rather than training candidate networks to compare them, FNAS-LCD scores each building block
with an analytic, zero-shot proxy (a stable-rank-based signal, computed without running the
network). These scores, with each block's measured latency on a Jetson GPU and its FLOPs and
parameters, are precomputed in `data/block_lookup/`, so the search is a fast
dynamic-programming enumeration over this table.

# For developers

- [docs/development.md](https://github.com/ICICLE-ai/FNAS-LCD/blob/main/docs/development.md): running FNAS-LCD yourself, its command-line
  pipeline, configuration and code layout.
- [docs/architecture.md](https://github.com/ICICLE-ai/FNAS-LCD/blob/main/docs/architecture.md): how the service is put together.
- [docs/deployment.md](https://github.com/ICICLE-ai/FNAS-LCD/blob/main/docs/deployment.md): running it as an ICICLE pod.
- [tapis/README.md](https://github.com/ICICLE-ai/FNAS-LCD/blob/main/tapis/README.md): its Tapis apps and login client.
