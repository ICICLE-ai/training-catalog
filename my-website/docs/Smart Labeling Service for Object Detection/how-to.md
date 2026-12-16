---
tags:
  - CI4AI
  - AI4CI
  - Software
title: "Smart Labeling Service for Object Detection: How-To Guides"
sidebar_label: "How-To Guides"
pagination_label: "How-To Guides"
description: "How-To Guides for Smart Labeling Service for Object Detection. An HPC-backed pipeline for object detection with two workflows: the 7-step Class supports…"
---
# How-To Guides

### How to Import Existing Annotations

1. In the **Image Annotator** (Step 1), click **Import Annotations**.
2. Choose **Browse** to upload a local file, or enter a remote Tapis filesystem path.
3. Select the file format (**COCO JSON** or **Default JSON**) using the Format Switch.

![Import Annotations](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/annotator/import_annotations.png)

After the import, a summary dialog reports how many images, annotations and labels the file contains, and how many of them landed on the images currently loaded:

- **Annotations imported** — the file matched your loaded images.
- If some entries belong to folders you have not opened yet, the dialog lists those folders' full paths. Paste one into **Source Image Directory** in the File Explorer and its annotations are applied.
- **Nothing to import** or **Import failed** — the dialog explains why, including when the file looks like the other format, with sample image paths from the file and from the explorer so a path mismatch is easy to spot.

You can import several files in one session. Each import is layered on top of the previous ones (later files win for the same image), and saving keeps the annotations for folders you never opened. The format of the pipeline's own annotation file is detected from its contents when the annotator opens, so a file saved in a different format still loads. An import you start yourself is never overwritten by the pipeline's annotation file loading late.

### How to Run a ProtoRCD Pipeline

ProtoRCD is a separate detection workflow. It first creates candidate object proposals with SAM3, computes image embeddings for those proposals, then asks you to label a calibration batch and any proposals the triage service cannot decide confidently. When creating the pipeline, choose **ProtoRCD (human-in-the-loop)** under **Detection approach**. Enter **your own Slurm account**: that is the allocation charged for the pipeline’s HPC jobs, and jobs can be rejected if you do not have access to it. The detection approach is fixed after pipeline creation.

![Create a ProtoRCD pipeline and enter your own Slurm account](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/protorcd/new_pipeline_proto_rcd_public.png)

1. **Configure proposal generation.** On **Configure ProtoRCD jobs**, use the **Proposal generation** card. Choose the HPC system, the directory containing your images, and an output directory for the proposals file. Enter one-word SAM3 text prompts for the objects to find. The other detection settings control how proposals are produced: detector confidence filters SAM3 boxes, the export score threshold filters proposals passed to triage, and NMS IoU merges overlapping boxes. If you enable tiling for large images, set the batch size; segmentation masks can also be exported when the embedding configuration needs mask regions. The job writes a COCO proposals file named **proposals.coco.json** in the selected output directory.

2. **Choose a run method for each job.** The two choices appear on both the proposal and embedding cards. You can submit one job with Tapis and run the other yourself, or use the same method for both.

   **Submit with Tapis** submits the configured job through Smart Labeler to the HPC system selected on the card. After the required fields are valid, submit the job in the card and follow its reported status in Smart Labeler. See [How to Check Job Status and Logs](#how-to-check-job-status-and-logs) for checking progress and logs.

   ![Proposal generation card with Submit with Tapis selected](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/protorcd/submit_with_tapis.png)

   **Run it yourself** prepares batch and interactive scripts from the settings you entered. Use the generated-scripts panel to choose the batch or interactive option, then run it yourself on a login node of the selected HPC system. In this mode, Smart Labeler prepares the scripts but does not submit the job for you; you are responsible for launching it and checking that it finishes. The panel also shows where the job writes its output.

   ![Run it yourself panel showing batch and interactive script options](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/protorcd/run_it_yourself_commands_compact.png)

3. **Configure embedding generation after proposals are ready.** In the **Embedding generation** card, select **DINOv3**, **BioCLIP**, or both. Point it to the same image directory as the proposal job, select that job’s proposals file, and choose an output directory. DINOv3 and BioCLIP must embed the same proposals file. If you select both models for one job, they run one after another; separate jobs let you run models in parallel. The output is one NPZ embedding file per model, keyed to the proposals.

   Use **Crop region** to choose which proposal area is embedded, and set the batch size for crops processed per forward pass. The remaining model fields select stored precision, DINOv3 size and input size, and the DINOv3 weights file on the HPC system. Choose weights that match the selected DINOv3 size. The job writes one NPZ file per model, keyed by annotation ID, with a name based on the model and crop region.

   ![Embedding generation settings for DINOv3 and BioCLIP](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/protorcd/embedding_job_form.png)

4. **Review resource and advanced settings.** Expand **HPC resources** on the job card to set nodes, cores per node, memory, and maximum run time for that job. The defaults are shown in the form; adjust them to fit your allocation and workload. In the proposal card, **More options** also exposes minimum and maximum box sizes, an optional ProtoRCD SAM3 YAML config, log level, model compilation, and checkpoint controls such as restarting or keeping a partial checkpoint. The values entered in the form override the optional YAML configuration.

   ![Advanced proposal settings and HPC resource fields](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/protorcd/advanced_hpc_resources.png)

5. **Skip job generation when you already have the files.** Expand **Already have proposals and embeddings?** instead of running the two jobs. Select the HPC system and provide the image directory, COCO proposals file, and DINOv3 and BioCLIP embedding files. Choose **Update files** to validate the paths, then continue to human-in-the-loop triage. The embeddings must correspond to the proposals file and image set you provide.

6. **Label the calibration proposals.** Open **Human in the loop** and label the random calibration batch before triage starts making automatic decisions. Select a class, then label each proposal with that class or **Background** if it is not an object of interest. Use the image/crop controls to inspect proposals at different crop widths and with image context when needed. You can add a class while labeling. Submit the batch when every proposal has a label; these human labels calibrate how confident triage must be before it decides on its own.

   ![Calibration batch showing proposal crop cards and label controls](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/protorcd/calibration_crops.png)

   The single-image calibration view also lets you move through the image list, jump to the next unlabelled image, label individual boxes, or mark the remaining proposals on that image as background.

7. **Work through deferred batches.** After calibration, triage automatically labels proposals it considers sufficiently certain and sends uncertain proposals to you in batches. Label each batch and submit it to let triage reassess the remaining proposals. The **Round**, **Labelled by you**, **Auto-decided**, and **Still deferred** cards summarize progress. The rounds table below records how many proposals you labelled, how many were auto-labelled or cleared as background, and how many remained deferred after each round. Continue until the page reports **Nothing left to review**; that means every proposal has been labelled by you, decided automatically, or cleared.

   ![Human-in-the-loop status showing that nothing is left to review](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/protorcd/human_loop_complete.png)

8. **Spot-check the automatic decisions.** When triage is done, set a sample size and select **Draw a sample** to label a random sample of auto-decided proposals. Smart Labeler compares your labels with triage’s decisions and reports the agreement and a 95% range for the estimated accuracy. If the result is not accurate enough for your use, add more rounds above and check another sample. Corrections made during spot-checking are included in the COCO export.

   ![Spot-check result with agreement and accuracy range](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/protorcd/spot_check_accuracy.png)

9. **Choose a final review or export path.**

   - **Open in the annotator** opens the full images so you can confirm boxes, fix labels or outlines, flag boxes for review, or delete them. By default, triage’s automatic decisions are flagged **Auto-Decided** and undecided proposals labelled **unknown** are included and flagged **Needs Review**; change these checkboxes before opening if you want different review content. Use the existing [Step 1 — Annotate Images](./tutorials.md#step-1--annotate-images) instructions for the annotator controls. Edits are saved to a review file on the HPC system, which you can export from the annotator.
   - **Download COCO** downloads the current triage annotations as a COCO file. The export uses your labels first, then spot-check corrections, then triage decisions; proposals still deferred for human review are left out. Select **Include proposals labelled background** if you want background proposals in the export.
   - **Save next to the embeddings on HPC** writes the COCO export to the HPC filesystem near the embedding files, instead of downloading it to your computer.

   ![Human-in-the-loop review options, including opening the annotator](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/protorcd/human_loop_review_options.png)

   ![Download the COCO annotations or save them on HPC, and review per-round totals](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/protorcd/human_loop_export_rounds.png)

The screenshots show example settings and run results. Counts, accuracy, and the number of rounds depend on your images, prompts, and labels.

### How to Save and Download Annotations

Click **Save Annotations** to write to a remote Tapis path, or **Download** to export to your local machine. For ProtoRCD triage results, use **Download COCO** in [How to Run a ProtoRCD Pipeline](#how-to-run-a-protorcd-pipeline) or save the COCO file to HPC next to the embeddings.

![Save Annotations](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/annotator/save_annotations.png)

![Download Annotations](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/annotator/download_annotations.png)

Both options support **COCO JSON** and **Default JSON** formats via the Format Switch.

In **Save As**, click **Browse** to pick a folder on the system. The filename is filled in as `annotation_<YYYYMMDD-HHMMSS>.json` (or `.coco.json` in COCO mode). Switching the format updates the extension of a generated name but leaves a name you typed yourself alone. The annotation file can be on a different system from the images; Smart Labeler reads it back from the system it was saved to.

If a save fails, the message says why and names the folder and system — most often a **403**, meaning you do not have write access to that folder, so pick another one. The Save As dialog stays open on a failed save, and the pipeline is not pointed at a file that was never created.

### How to Resume a Pipeline

From the **Dashboard**, use the search or filter controls to locate your pipeline. Click **Goto** to re-enter at the last completed step.

![Existing Pipelines](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images2/dashboard_existing_pipeline_sl.png)

### How to Delete a Pipeline

From the **Dashboard**, click the delete icon on the pipeline card. The pipeline is deleted immediately — there is no confirmation step. If the pipeline cannot be deleted, a **Pipeline not deleted** message explains why (with the error code, or that the server could not be reached) and the pipeline stays in the list.

### How to Check Job Status and Logs

The **pipeline status bar** appears at the top of every step. Right-click any step chip to open the context menu.

![Status Bar](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/status_bar/status_bar.png)

![Status Bar Options](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/status_bar/status_bar_options.png)

- Select **Get Status** to poll the Tapis job and view status, condition, and last message.

![Get Status Modal](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/status_bar/status_bar_get_status.png)

- Select **Get Tapis Logs** to fetch and display `tapisjob.out` from the HPC run.

![Application Logs](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images/status_bar/status_bar_application_logs.png)

### How to Use SAHI Tiling for Small Objects

Enable SAHI when your images are large and objects are small (e.g., aerial imagery, microscopy).

1. In **Step 2** or **Step 4**, toggle the **SAHI** switch.
2. Set a **Tile Size** (pixels) — a good starting point is `960`.
3. Set an **Overlap Ratio** (e.g. `0.25`) so adjacent tiles share context.
4. Submit as normal. Inference runs on each tile and results are merged with NMS.

### How to Set Up Hugging Face Access

Some models used by Smart Labeler (SAM3, DINOv3) are gated on Hugging Face and require an account, approved access, and a personal token. Complete all four steps in order.

#### Step 1 — Create a Hugging Face Account

Go to [huggingface.co](https://huggingface.co) and click **Sign Up**. Enter your email, choose a username and password, and verify your email address. Complete your profile (name, organization if applicable).

> **Tip:** Use a professional or institutional email address — it improves your chances of approval for gated models. If you already have an account, skip to Step 2.

#### Step 2 — Request Access to SAM3 and DINOv3

SAM3 and DINOv3 are gated models hosted by Meta. You must agree to their usage terms before you can use them. Approval for one model does **not** grant access to the other — request each separately.

**SAM3**

1. Open the SAM3 model page: [huggingface.co/facebook/sam3](https://huggingface.co/facebook/sam3)
2. Click **Request Access** and fill in your details (first name, last name, date of birth, country, affiliation, job title).
3. Accept the Meta Privacy Policy terms and click **Submit**.
4. You will see a confirmation that your request is pending review.
5. Once approved, the model page shows: *"Gated model — You have been granted access to this model."*

**DINOv3**

1. Open the DINOv3 model page: [huggingface.co/facebook/dinov3-vitl16-pretrain-lvd1689m](https://huggingface.co/facebook/dinov3-vitl16-pretrain-lvd1689m)
2. Repeat the same access request process as for SAM3.

> **Tip:** You will receive an email when approved. Check your spam folder if you don't see it after 24 hours.

#### Step 3 — Generate a Hugging Face Access Token

Once your access requests are approved, generate an API token so Smart Labeler can authenticate model downloads on your behalf.

1. Navigate to your token settings: [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
2. Click **+ Create new token**.
3. Set the **Token Type** to **Read** and give it a descriptive name (e.g., `ICICLE-TapisAccess`).
4. Click **Create token** and copy the value immediately — it is only shown once.

> **Warning:** Treat your token like a password. Do not share it or commit it to a repository. If you lose it, revoke it and generate a new one from the same settings page.

#### Step 4 — Add the Token in ICICLE / Tapis

With your token ready, add it to your ICICLE/Tapis credentials so it can be injected securely into HPC jobs.

1. Log in to your ICICLE/Tapis account.
2. Navigate to the **Settings** section indicated by 3 dots on the dashboard.
![Settings](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images2/hf/dashboard_settings.png)
3. Click on Access Key.
4. Paste your token and save.
5. Click on Revoke token to permanently delete the token.
![Add or revoke token](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images2/hf/add_or_revoke_hf.png)

---

### How to Use a Gated Hugging Face Model

Some models (e.g. DinoV3, certain SAM variants) require a Hugging Face token.

![Add token](https://raw.githubusercontent.com/ICICLE-ai/smart_labeler/main/docs/images2/hf/gated_model_support.png)

1. When selecting a model in the Patra catalog, a prompt appears asking for your HF token.
2. Enter the token — it is stored securely in **Tapis Vault** and never exposed in logs.
3. On subsequent submissions the token is retrieved automatically from Vault and injected as `HF_TOKEN`.
4. Click **How to create one** to know how to create a Hugging Face token.
5. Click on the Request access link to be redirected to the exact model link.

### How to Export Results

1. In **Step 7**, click the **Download** icon in the results panel.
2. Choose **COCO JSON** for compatibility with tools like CVAT, Roboflow, or MMDetection.
3. Choose **Default JSON** for re-importing into a Smart Labeler pipeline.
4. Optionally save directly to a remote Tapis path instead of a local download.
