---
tags:
  - AI4CI
  - CI4AI
  - Foundation-AI
  - Visual-Analytics
title: "Smart Curriculum Designer: Tutorials"
sidebar_label: "Tutorials"
pagination_label: "Tutorials"
description: "Tutorials for Smart Curriculum Designer. An AI-driven educational framework that integrates automated curriculum generation with an end-to-end computer vision…"
---
# Tutorials

This guide is taken from the project's [Step-by-Step User Guide](https://github.com/ICICLE-ai/curriculum-generator/blob/main/documentation/HOW_TO_USE.md).

This guide shows how to use the **Smart Curriculum Designer**, the machine learning and AI curriculum generator. Educators use it to generate models, lessons, exercises and solutions built around the domain and dataset they choose.

---

## What You Need

- **An ACCESS / CILogon account** to log in to ICICLE's Tapis platform (steps below).
- **Nothing else for the AI.** The lessons, code and slides are written by AI models on the National Research Platform's managed LLM service. The project provides access: you do not need your own key.
- **A labeled image dataset**: one folder per category (for example `pizza/`, `pasta/`), or one of the built-in presets. The Assistant can also find one for you.
- **Time**: a 4-week course takes about 3.5–4.5 hours to run once it starts, and the cluster queue can add anywhere from a few minutes to a few hours before it starts.

## Getting Started

This application uses Tapis. If you already have a Tapis account and an authenticated system, you can skip to the [End-to-End Example](#end-to-end-example).

1. Go to [https://icicleai.tapis.io/#/login](https://icicleai.tapis.io/#/login) and select **University Accounts (CILogon)**. If you do not have an ACCESS account, create one at [https://account.access-ci.org/register](https://account.access-ci.org/register).

   ![Tapis login page](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_1.png)

2. Select the university you are affiliated with and log in.

   ![Select your institution](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_2.png)

3. After logging in, you will see the main page of ICICLE's Tapis.

   ![Tapis main page](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_3.png)

---

## End-to-End Example

Open [https://smartcurriculumdesigner.pods.icicleai.tapis.io/](https://smartcurriculumdesigner.pods.icicleai.tapis.io/) and [https://icicleai.tapis.io/#/home](https://icicleai.tapis.io/#/home). You need your JWT token to log in to the Smart Curriculum Designer portal. To get it, log in to Tapis, click the **Gear icon**, and click **Copy Token**.

![Tapis gear menu](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_4.png)

![Copy Token](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_5.png)

Back on [https://smartcurriculumdesigner.pods.icicleai.tapis.io/](https://smartcurriculumdesigner.pods.icicleai.tapis.io/), you will see a screen asking for your JWT token. Paste it into **Tapis Access Token** and click **Connect to Portal**.

You can also click **Sign in with ICICLE Credentials** and enter your Tapis username and password instead. If the portal finds an active Tapis session in your browser, it signs you in without showing this screen.

![Portal token login](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_6.png)

![Token pasted](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_7.png)

After logging in, you will see a tutorial screen. Follow along: it walks you through how to use the application. If you ever need more information about a page, click **Tour this page**.

![Tour this page button](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_8.png)

There are two ways to create a curriculum: through the **Assistant** or through **Curriculum Config**. Both are covered below.

### Assistant

The Assistant lets you create a curriculum by describing it in plain language. The walkthrough below is one example; the exact messages you see will differ. Go to **Assistant**.

![Assistant navigation](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_9.png)

![Assistant start](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_10.png)

In this example we are an 8th grade biology teacher. Describe the course you plan to teach.

![Describing the course](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_11.png)

![Assistant follow-up questions](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_12.png)

When the Assistant has enough details, it shows the suggested weekly labs and modules for your curriculum. You can review them, add your own modules, or ask the Assistant for changes.

![Suggested weekly plan](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_13.png)

Once the plan is done, the Assistant asks whether you want it to find a dataset or provide your own. Searching for one can take 15–20+ minutes; you can come back later, and the Assistant tells you when the dataset has finished downloading.

![Dataset choice](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_14.png)

![Dataset search](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_15.png)

![Dataset search in progress](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_16.png)

You can go back or cancel the search at any time. In this example we use a dataset that was already downloaded.

![Choosing a downloaded dataset](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_17.png)

![Dataset selected](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_18.png)

When everything is ready, the Assistant opens the job confirmation window. Check that everything is what you want, then click **Submit Run**.

![Job confirmation](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_19.png)

![Run submitted](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_20.png)

### Curriculum Config

Go to **Curriculum Config**. The first page, **Course & Data**, covers the subject area, the goals of the curriculum and the dataset the run uses. You can also turn on computer vision tools to add extra artifacts to your curriculum. If you have a question about a field, click the **?** button next to it, or click **Tour this page**.

![Course & Data](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_21.png)

On the **Syllabus** page you give the course a title and set the grade level you teach. You can also set a core focus for the whole curriculum, describe what the syllabus should look like, and add resource links for students.

![Syllabus](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_22.png)

On the **Weekly Labs** page you define the modules for each week: a name, a description, how long it should take, and which week it is taught. You can also set learning objectives for each module; if you are unsure what to add, click **Generate Ideas**.

![Weekly Labs](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_23.png)

:::note

If you leave **Weekly Labs** empty along with **Core Topic Focus** and **Topic Description**, the AI plans a 6-week course for you from your subject, problem statement and dataset, and saves the plan as `course_syllabus.md`. If you leave **Weekly Labs** empty but fill in **Core Topic Focus**, the course is a single week about that topic. See the [Curriculum Modules Guide](https://github.com/ICICLE-ai/curriculum-generator/blob/main/documentation/TEMPLATES_GUIDE.md) for what each week contains.

:::
**Lab Settings** holds more technical settings that affect the run itself. For example, you can lower the maximum number of samples to generate artifacts faster.

![Lab Settings](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_24.png)

When you are done, click **Export To Tapis**, name your YAML configuration, and click **Save To Tapis**.

Then go to **Submit Job**, click **Browse** next to the **Path on Cluster** field, and choose the YAML configuration you just saved. Click **Submit Run**.

![Submit Job](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_25.png)

![Choosing the configuration](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_26.png)

![Submit Run](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_27.png)

---

## Understanding the Outputs

### Tracking a run

Check the status of your runs in **Live Monitor**. It shows each stage of the pipeline as it runs, along with the live log.

![Live Monitor](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_28.png)

**What to expect while it runs** (measured on a 4-week plant disease course):
- **Waiting in the queue:** from minutes to a couple of hours, depending on how busy the cluster is.
- **Vision pipeline (DINOv2, SAM, Grad-CAM):** about 40 minutes.
- **Planning each week's lesson:** about 15 minutes.
- **Building the weeks:** about 2–3.5 hours for a 4-week course. Up to four weeks are built at the same time, so the slowest week sets the pace. Speed also depends on how busy the shared AI service is.

If one week fails, the other weeks still finish, and the log says which week failed.

### Getting your course

When a run finishes, open **Courses**. Every run is listed with its status; click **View** to browse and download its files.

The **Student packs** card at the bottom gives each week as a ready-made zip:
- **Student pack:** the week's handout, starter code, tests and slides.
- **Teacher pack:** the same, plus the solution.

Use **All student packs** or **All teacher packs** to download every week at once.

![Courses and student packs](https://raw.githubusercontent.com/ICICLE-ai/curriculum-generator/main/documentation/images/guide_29.png)

:::warning

Download your results soon after the job finishes. Jobs run on a shared, community-managed Expanse system whose storage may be cleared to free space.

:::
### What's in a run

You will mostly need the files in each week's folder; the rest is for checking how the run went.

#### Each week: `{output_directory_name}/exercises/Week_{xx}/{module}/`
- **`{module}_overview.md`:** The week's student handout: the problem, the concepts behind it, how it connects to your dataset, and what students build in each milestone.
- **`{module}_exercise.py`:** Starter code for students, with `# TODO` steps. It is meant to be incomplete, so its tests fail until the student finishes it.
- **`{module}_solution.py`:** The complete solution, for instructors. It passed every test before anything else was built from it.
- **`{module}_test.py`:** Tests students run to check their work, also usable for autograding. See [Using a Week in Class](https://github.com/ICICLE-ai/curriculum-generator/blob/main/documentation/TEMPLATES_GUIDE.md#using-a-week-in-class).
- **`{module}_presentation.pptx`:** The week's lecture slides, built from your run's real results and data.

Supporting files in the same folder:
- **`{module}_verification.json`:** Whether the solution passed its tests, and which repairs were needed.
- **`{module}_manifest.json`:** Which pipeline outputs the week is based on.
- **`{module}_generation_trace.json`** and **`trace/`:** A full record of how the week was made: every AI request and reply, code version, test run and repair.
- **`{module}_phase2.log`:** The week's build log, useful if something went wrong.
- **`presentation_assets/`:** Charts and images used in the slides.

#### The whole course: `{output_directory_name}/exercises/`
- **`requirements.txt`:** The Python packages students need to run the exercises.
- **`course_syllabus.md`** and **`syllabus_plan.json`:** The planned course, only when the AI planned the weeks for you.

#### The vision pipeline: `{output_directory_name}/`
- **`curriculum_{level}.md`** and **`curriculum.json`:** The curriculum for your grade level, as a readable document and as data.
- **`run_summary.json`:** Overall accuracy, AUC-ROC, class balance and per-class metrics.
- **`confusion_matrix.png`** and **`eval_confusion_matrix.png`:** Confusion matrices across the cross-validation folds and for the final model.
- **`cv_report.json`:** Model performance per fold.
- **`results.csv`:** One row per image: its prediction, true label and confidence.
- **`class_mapping.json`:** Which number stands for which class.
- **`validation_report.json`:** Checks that each pipeline output is complete and well-formed.
- **`provenance.json`:** Which results and data each week was built from, with integrity checks.
- **`parallel_telemetry.json`:** Timing and GPU use across parallel workers, when the run used more than one.
- **`images/masks/`** and **`images/segmented/`:** Segmentation masks and the segmented images produced by SAM.

#### `models/`
- The trained DINOv2 classifier weights (`.pth`) and the SAM segmentation weights (`sam_vit_b_.pth`).

---

## Known Limitations

- **The project's AI access is shared** by everyone using the portal, with a limit on how many requests run at once. When many courses are being built at the same time, each one takes longer.
