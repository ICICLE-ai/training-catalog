---
tags:
  - CI4AI
  - Digital-Agriculture
  - Software
title: "No-Code Workflow Studio: How-To Guides"
sidebar_label: "How-To Guides"
pagination_label: "How-To Guides"
description: "How-To Guides for No-Code Workflow Studio. A browser-based workflow builder for the full ML lifecycle: wire up a pipeline in a drag-and-drop canvas — data…"
---
# How-To Guides

## Sign in to Tapis

| Situation | What happens |
| --- | --- |
| Standalone app | **Login with Tapis** → OAuth2 redirect → session cookie. **Logout** clears it. |
| Embedded in TapisUI | The host's Tapis token is picked up automatically; no login/logout is offered. |
| Local dev, no Tapis client | Set `TAPIS_USE_MOCK=true` in `backend/.env` and `/login` gives you a mock session so the app stays runnable. |

Your token is what the engine submits jobs *as*, so runs are owned by, and
charged to, the person who launched them.

## Point a step at files on Tapis

Any path field rendered by the generic form (schema type `tapis_path`) gives you
a **system** dropdown plus a path box with a **Browse** button that opens the
Tapis file explorer scoped to the selected system. Pick a file or a directory
depending on what the field wants; the chosen system is stored alongside the
path, and downstream steps receive the full `tapis://system/path` URI rather than
a bare path.

Available systems: `pitzer-tapis`, `pitzer-tapis-static`, `cardinal-tapis`,
`ascend-tapis`, `expanse-tapis`, `expanse-tapis-static`, `aws-tapis`.
`pitzer-tapis-static` has two queues: `cpu` (its default) and `gpu`.

A field with no system chosen yet shows the system from your
[run defaults](./tutorials.md#set-your-run-defaults-once). Once you pick a path, the system
shown is saved with it, so the step keeps pointing at the same place even if you
change your defaults later.

With **File staging** off (the default), inputs on the same filesystem as the step's job are
mounted into its container, not copied, so large image folders don't slow the
job's start. See [How inputs reach a job](./explanation.md#how-inputs-reach-a-job).

![Path field](https://raw.githubusercontent.com/ICICLE-ai/workflow-orchestrator/main/docs/images/path_field.png)

**Shortcuts**

| Where | Press | Does |
| --- | --- | --- |
| In a path box | **Enter** | Opens Browse at the typed path. |
| In the file browser | **Enter** | Selects the folder you're in (or the highlighted file, for a file field). |

If you Tab to a folder in the browser and press **Enter**, it opens that folder
instead, so keyboard navigation still works.

**Typos and missing folders.** If the typed path doesn't exist, Browse opens the
nearest folder that does and tells you so. When a folder name is close to one
that exists, it offers a fix, such as *Did you mean /fs/ess/PAS2699/agriculture?*
A path ending in `/` always opens that folder, even in a file field.

![Did you mean suggestion](https://raw.githubusercontent.com/ICICLE-ai/workflow-orchestrator/main/docs/images/path_did_you_mean.png)

**Folders in the run settings.** The same field, with **Browse**, **Enter** and
the *Did you mean* fix, is used for the folders you set when running:

| Where | Field | Browses on |
| --- | --- | --- |
| **Run workflow** drawer → Storage & archive | Work dir, Archive dir | The archive system |
| | Containers dir | The CPU steps' system (the GPU steps' system when every step needs a GPU) |
| 🖥 **Run Configuration** of a step | Job working directory | The system the step is pinned to (a plain, disabled box while it follows the run's target) |
| **Run defaults** | Work dir, Containers dir | The system chosen above them |

These fields have no system dropdown of their own: the system is the one shown
next to them. Whatever you pick is stored exactly as the browser shows it.

**Data that's only on your own machine.** Choose **My node (not on Tapis)** in the
system dropdown and type the path as it is on your machine. Browse is off for
these. A workflow using one can only run with
[Deploy to my node](./tutorials.md#run-the-workflow-on-your-own-machine); launching it on Tapis
explains this instead of starting a run that can't reach your data.

## Find a template or run

Both lists have a search box, a filter and a sort order:

| List | Search by | Filter by | Sort by |
| --- | --- | --- | --- |
| **Templates** | name or description | category; All / Mine / Shared with me / Public | name (A–Z, Z–A), newest or oldest |
| **Past Runs** | workflow name or run number | status | newest or oldest, name (A–Z, Z–A) |

![Templates search, filter and sort](https://raw.githubusercontent.com/ICICLE-ai/workflow-orchestrator/main/docs/images/templates_search_filter.png)

## Duplicate or delete a template

Both are in the **⋯** menu on a template's card in the Templates list.

![Duplicate and Delete in the template menu](https://raw.githubusercontent.com/ICICLE-ai/workflow-orchestrator/main/docs/images/template_actions_menu.png)

- **Duplicate** works on any template you can see, including ones shared with
  you. Give the copy a name (it defaults to *name* (copy)) and click
  **Duplicate**. The copy is a new private template you own, made from the latest
  version with every step and setting. Runs and sharing are not copied.
- **Delete** appears only on templates you own. It deletes the template and all
  its versions, and can't be undone. If the template has runs, the dialog says
  how many and the button becomes **Delete template and N runs**. Those runs
  are deleted too, with their step history, logs and imported files. Outputs on
  Tapis storage are not touched.

## Share a workflow

A new workflow is **private**: only you can see it. To share it:

1. Save the workflow. Only a saved workflow can be shared.
2. Click **Share** in the canvas header, or the share icon on the workflow's card
   in the Templates list.

   ![Share button](https://raw.githubusercontent.com/ICICLE-ai/workflow-orchestrator/main/docs/images/share_button.png)

3. Choose who can see it:

   | Option | Who can see it |
   | --- | --- |
   | **Private** | Only you. |
   | **Specific people** | The groups and people you pick. |
   | **Public** | Every signed-in user. |

4. For **Specific people**, pick from **Groups** (only groups you belong to are
   listed) and add people by username under **People**. Remove someone with the
   ✕ on their name.
5. Click **Save**.

![Share dialog](https://raw.githubusercontent.com/ICICLE-ai/workflow-orchestrator/main/docs/images/share_dialog.png)

Good to know:

- **Every version is shared,** including the versions you save later. You don't
  need to share again after editing.
- **People appear in the picker once they've signed in** to the Studio at least
  once. Ask a colleague to sign in first if you can't find them.
- **Switching to Public keeps your list.** The groups and people you picked are
  kept, so switching back to **Specific people** restores them.
- **Only you can change the sharing.** People you share with can't re-share it.
- **To stop sharing,** open **Share** again and choose **Private**, or remove the
  person or group. They lose access straight away. Copies they already made stay
  theirs.

### What people you share with can do

| Action | Owner (you) | Shared with them / Public |
| --- | --- | --- |
| Open it and look at every step's settings | ✓ | ✓ |
| Run it | ✓ | ✓, as themselves |
| Set up a webhook for it | ✓ | ✓, their own webhook, firing as them |
| Save a new version | ✓ | ✗, they use **Save as my copy** |
| Change who it's shared with | ✓ | ✗ |
| See the other person's runs | ✗ | ✗ |

A run always belongs to the person who launched it. It uses **their** Tapis
login, **their** charge account and **their** [run
defaults](./tutorials.md#set-your-run-defaults-once), and appears only in **their** *Past
Runs*. Sharing a workflow never shares your allocation or your runs.

### Use a workflow shared with you

Open **Templates** and filter by **Shared with me** (or **Public**). Each card
shows who shared it.

![Shared with me filter](https://raw.githubusercontent.com/ICICLE-ai/workflow-orchestrator/main/docs/images/templates_shared_with_me.png)

When you open it, a banner says it was shared with you and that you can view and
run it.


- **Run it as it is:** click **Run Workflow**. If you changed something on the
  canvas, you're asked to either **Run the published version as-is** (your
  changes are ignored) or cancel and make a copy.
- **Change it:** click **Save as my copy**. You get version 1 of a new workflow
  that you own, copied from the last saved version. Your copy starts **private**,
  whatever the original was, and later changes to the original don't affect it.

### Badges in the Templates list

| Badge | On | Means |
| --- | --- | --- |
| **Private** | Your workflow | Only you can see it. |
| **Shared** | Your workflow | Shared with specific people or groups. |
| **Public** | Any workflow | Every signed-in user can see it. |
| **Shared with you** | Someone else's | Someone shared it with you, or with a group you're in. Hover to see who. |

## Create a user group

Groups let you share with a whole team at once. Click **Groups** in the top
navigation, then **New Group**. You become the group's first admin.

![Groups page](https://raw.githubusercontent.com/ICICLE-ai/workflow-orchestrator/main/docs/images/groups_page.png)

- **Admins** can rename or delete the group, add and remove members, and make
  other members admins.
- **Members** can see who's in the group, share their own workflows with it,
  and leave it.

A group always keeps at least one admin, so the last admin has to promote
someone else before leaving. Deleting a group, or leaving it, removes access to
workflows that were shared only through that group.

## Switch between light and dark mode

Click the sun/moon icon in the header. Your choice applies everywhere in the
Studio, including the canvas and dialogs.

![Light/dark toggle](https://raw.githubusercontent.com/ICICLE-ai/workflow-orchestrator/main/docs/images/theme_toggle.png)

## Store an API token as a secret

Some steps need a credential (Weights & Biases, Hugging Face, …). Never type it
into a config field — put it in the vault instead:

1. Click the ⚙ **Secrets** icon on the dashboard header.
2. Enter a **key** (e.g. `WANDB_API_KEY`), the **value**, and an optional
   description, then **Add secret**.

<img width="1919" height="1025" alt="Screenshot 2026-08-14 201113" src="https://github.com/user-attachments/assets/5652e8d3-ee19-4e1d-8d9b-88988258d85a" />

Secrets are shared across your team and **write-only** — the list never returns a
value again. A step field of type `secret` then offers a dropdown of keys, and
only the *key* is stored on the node, in the saved template, and in the run's
frozen config. The real value is resolved server-side and substituted into the
job spec at submission time only.

Steps that always need one specific secret can reference it directly in their job
template as `${secrets.KEY}`, with no per-node field at all — see
[docs/adding-a-step-form.md](https://github.com/ICICLE-ai/workflow-orchestrator/blob/main/docs/adding-a-step-form.md).

## Send GPU and CPU steps to different systems

1. In the **Run workflow** drawer, set the **CPU steps** system and queue — every step
   with no GPU requirement follows it.
2. Set the **GPU steps** system and queue — every step whose definition declares
   `"resources": {"gpu": true}` follows this one instead. The card lists which
   steps on your canvas that currently applies to.
3. To take one specific node off both, open its 🖥 **Run Configuration** and pick
   an **Execution system** there. That pins the step to its own system and queue,
   ignoring the run's targets. Clearing it returns the step to inheriting.

Archiving stays run-level regardless: a run whose GPU steps are on Expanse and
CPU steps on OSC still writes all its artifacts to one place.

## Plan a precision spray mission

The spraying steps turn detections into a drone flight plan. A typical pipeline:

```
detections (JSON) + images ─► 🌐 Geospatial (GeoPackage) ─► 🚁 Flight Plan Generator ─► Mission Export Adapter
                                       │
                                       └─► 🗺️ Geospatial Map Viewer   (check the zones)
```

The work is split in two. The **GeoPackage step decides where to spray**: it
lays a grid over the field and gives every cell a **spray level**. The **Flight
Plan step decides how much**: it sets the rate for each level and plans the
flight.

### 1. Set the spray levels (GeoPackage step)

Under *When should a grid cell be sprayed?*:

- **Spray or don't**: a cell is sprayed (level `Yes`) or not (`No`).
- **Spray levels**: list levels from lowest to highest, e.g. `Low`,
  `Medium`, `High`, each with the value it **starts at**. A cell gets the
  highest level it reaches; below the first, it isn't sprayed (`No`).

The starting values are counted as **detections in the cell** (*Count
detections*), or as **% of the cell covered by weed** (*Measure weed area*). Weed area needs outlines
(segmentation polygons) in the results; with boxes only, the job stops, so use
*Count detections* instead. Starting values should increase from the first
level to the last; the form and the pre-launch check warn when they don't.

Leave **Don't cut the grid to the field** off unless you mean it. When it's on,
the grid covers a box around all detections, including ground between fields,
and the pre-launch check warns about it.

### 2. Set the rate per level (Flight Plan step)

The **Rate per spray level** table lists the levels of the GeoPackage step wired
into the Flight Plan step, with the value each one starts at. Enter a rate for
each:

| You enter | What happens |
| --- | --- |
| A rate, e.g. `5` | Cells at that level are sprayed at that rate. |
| Nothing | The level uses the **Dispersion rate** above. |
| `0` | The level isn't flown. |
| Nothing for any level | The whole plan uses the dispersion rate, as before. |

- **Rate unit:** `gal/acre` or `L/ha`. The total volume is reported in gallons
  or litres to match.
- **Deliver each level's rate by:**
  - **Ground speed** (default): the nozzles run at a fixed flow, and the drone
    flies slower where the rate is higher.
  - **Flow rate:** the drone flies at one speed, and the flow changes per level.
- **Minimum rate**, **Maximum speed** and **Maximum flow** are optional. The
  plan warns when a level's rate is below the minimum, or needs more speed or
  flow than the drone can deliver.

If you rename or remove a level in the GeoPackage step, the table shows rates
for levels that no longer exist, with a button to remove them. The pre-launch
check warns about the same mismatch. When the GeoPackage doesn't come straight
from a GeoPackage step, type the rates as `LEVEL=RATE` pairs instead, e.g.
`Low=1 Medium=3 High=5`.

### 3. Pick the home position

The home position is where the drone takes off and returns to refill. To find
it:

- **Search** for a place, road or address and press **Enter**, then pick a
  result. Search results come from OpenStreetMap.
- Or **paste coordinates**, e.g. `40.0130, -83.0430` or `40.0130° N, 83.0430° W`.
- **Go to field** zooms to the farm boundary; **My location** uses your
  browser's location, which is handy at the field.

The map opens in **Satellite** view, so you can see field edges, tracks and
roads. Click the exact spot, or drag the marker. Left unset, the drone starts
from the **field centre**. A home point more than 2 km from the field is flagged
in the form and in the plan's warnings.

### 4. Read the results

The Flight Plan step's log and `flight_plan.json` (`meta`) report:

- the **total spray volume**, the sum of rate × area over every sprayed cell;
- the **tank loads and refills** that volume needs;
- each level's rate, with the ground speed and flow that deliver it;
- **warnings**: levels with no rate, rates below the minimum, a far home point,
  and more.

The **Geospatial Map Viewer** shows the zones with a legend built from the
GeoPackage (each level and the value it starts at). Its colours stay distinct in
grayscale. It also has a scale bar, a north arrow, the grid's coordinate system
and cell size, and a swatch for every visible layer.

**Known limitation:** the Mission Export Adapter still flies the whole mission
at one cruise speed. With several rates and *Ground speed* control, the speeds
per level are in `flight_plan.json` but not in the exported mission files. Use
*Flow rate* control for graded rates until this is fixed.

### Optional: estimate the camera from the images

Some datasets don't record the camera's focal length or which way each image
points. The **📷 Camera Estimation** step measures both from the overlap between
consecutive images:

1. Wire a CSV Dataset (columns `filename`, `latitude`, `longitude`, `agl`) to
   its `metadata` input, and the images to `images`.
2. Wire its `camera_csv` output to the GeoPackage step's `metadata_csv` input.
3. In the GeoPackage step, set **geolocation** to `auto` or `ray`. The default
   footprint model doesn't use the estimated focal length.

It suits straight-down mapping flights over flat ground. See
[jobs/estimate_camera/README.md](https://github.com/ICICLE-ai/workflow-orchestrator/blob/main/jobs/estimate_camera/README.md).

## Run settings reference

| Section | Field | Meaning |
| --- | --- | --- |
| 1. Run type | **One job per step / Single job** | One Tapis job per step (default), or the whole pipeline as one job sized from the pipeline-wide maximum. See [Run a whole pipeline as one Tapis job](#run-a-whole-pipeline-as-one-tapis-job). |
| 2. Where each step runs | **CPU steps: System, Queue** | Where steps with no GPU requirement run. Queues are loaded live from the system, with each queue's limits shown. The system also becomes the default archive system. |
| | **GPU steps: System, Queue** | Where steps declaring a GPU requirement run. Only shown when the canvas has one. |
| 3. Charge account | **Charge account** | The allocation to charge (e.g. `PAS2699`). Prefilled from the template's allocation account. |
| Storage & archive | **Work dir** | Base dir on the system. Taken from your run defaults; otherwise derived from the CPU system, charge account and your Tapis username. Editable. |
| | **Archive system** | Where step outputs are archived, unless a sink node says otherwise. |
| | **Archive dir (optional)** | Base directory on the archive system. Blank derives it from *Work dir*. |
| | **Containers dir (optional)** | Folder on the exec system holding the step container images. A step that ships its image as an input uses the copy found here instead of downloading it each run. |
| | **File staging** | Off by default: same-filesystem inputs are mounted. Turn it on to have Tapis copy every input into the job. |

Work dir, Archive dir and Containers dir can be picked with **Browse**; see
[Folders in the run settings](#point-a-step-at-files-on-tapis).

Whatever you choose, each step archives under
`.../{run_id}/{step_type_key}/{node_id}`, so one run's artifacts never collide
with another's.

Every field starts from your [run defaults](./tutorials.md#set-your-run-defaults-once). The
settings you launch with are remembered for this workflow, and used the next time
you open its drawer.

## Run a whole pipeline as one Tapis job

By default each step is its own Tapis job. That gets every step exactly the
resources it asks for and lets independent branches run at the same time — but it
also means a five-step workflow queues five times, and on a busy allocation the
queue wait is usually longer than the compute.

**Run workflow → Run type → Single job** submits the entire pipeline as ONE Tapis
job instead. The steps run one after another inside a single allocation, so there
is one queue wait for the whole workflow.

![Single job run type](https://raw.githubusercontent.com/ICICLE-ai/workflow-orchestrator/main/docs/images/single_job_panel.png)

### How the one job is sized

One job makes one resource request, so the per-step requests are merged into an
envelope that fits every step. The panel shows the arithmetic, and hovering a row
lists what each step asked for:

| Field | Merged by | Why |
| --- | --- | --- |
| Nodes, Cores / node, Memory | **max** across steps | The job has to be able to host the hungriest step. |
| GPUs | **max** across steps | As above — and only when a step actually wants one. |
| Max runtime | **sum** across steps | They run one after another in this one allocation. A wall clock of only the longest step would have the scheduler kill the job partway through the pipeline. |

Each number is taken from what the step would really have used on its own: the
node's own **Run Configuration** if it has one, otherwise the step's own job
definition. Sources, sinks and panel steps request no compute and are ignored.

### GPUs

GPU resources are requested **only when some step actually needs one**. A pipeline
whose steps are all CPU-only goes to the run's CPU target with no `-G` request at
all, so it is never queued behind GPU availability it has no use for. As soon as
one step declares a GPU requirement, the whole job goes to the run's **GPU** target
and asks for the largest GPU count any step wanted. The panel's badge says which
target was chosen, and names the steps responsible.

### What you give up

- **Concurrency.** Independent branches that would have overlapped now run in
  sequence. That is why runtime is summed.
- **Per-step checkpoints.** *Resume* on a single-job run re-runs the whole
  pipeline: the allocation it ran in is gone, so there is no mid-job state to pick
  up from. Resuming from a specific step is refused rather than silently ignored.
  Per-step mode still gives you checkpoints (see [Stop, resume, and recover](#stop-resume-and-recover)).
- **Per-step exec systems.** One job has one exec system, so a node pinned to its
  own is ignored — with a warning naming it.
- **Steps that run inside the platform.** A step like *Annotation Format Adapter*
  executes Python in the backend, not in a container, so there is nothing for the
  one job to run. Those pipelines are refused up front, naming the step, and
  **Verify & launch** is disabled rather than offering a run that would fail.

Everything else is unchanged: the same run page, the same per-step statuses and
artifact paths, the same archive layout. The job's own report is read back out of
the archive when it finishes, so a single job still fills in each step's outputs
individually instead of showing one opaque bar.

### Operator setup (required once)

This mode submits one job of a **`wf-runner`** Tapis app — the same runner that
powers *Deploy to my node*, registered as a ZIP-runtime app so it can invoke
`apptainer` per step on the compute node. Until that app exists in your tenant,
the panel will still show the merged job it *would* submit, but nothing can be
launched.

[`runner/tapis-app/README.md`](https://github.com/ICICLE-ai/workflow-orchestrator/blob/main/runner/tapis-app/README.md) has the app definition
and the registration steps. Two backend settings matter:

| Variable | Meaning |
| --- | --- |
| `WF_RUNNER_APP_ID` / `WF_RUNNER_APP_VERSION` | The registered app (defaults `wf-runner` / `1.0`). |
| `WF_RUNNER_IMAGES_DIR` | Directory on the exec system holding the step `.sif` images. Strongly recommended: without it, images with a known URL are staged into the job on every run, and a pipeline using an image with no known source is refused. |

## Trigger a workflow from outside (webhook)

A webhook is a secret URL that starts your workflow from outside the Studio: a
field sensor, a cron job on your own machine, or another pipeline can launch it
with no browser and no login.

1. Open a saved template and click **Run Workflow**.
2. Set up the run as usual (run type, where steps run, charge account).
3. Open **Trigger with a webhook** at the bottom of the drawer. The webhook is
   created the first time you open it.
4. Use **Copy URL** or **Copy curl**. Calling it starts a run:

```bash
curl -X POST "https://<backend>/api/webhooks/<token>"
```

![Webhook trigger](https://raw.githubusercontent.com/ICICLE-ai/workflow-orchestrator/main/docs/images/webhook_trigger.png)

The panel also shows how many runs the webhook has started, when it last fired,
a link to its last run, and which version a call would run.

What a call runs, and as whom:

- **Your run.** It fires as *you* — your Tapis token, your allocation, your entry
  in *Past Runs* — whoever calls the URL.
- **The latest saved version.** A webhook belongs to the workflow, not to the
  version you happened to create it on, so saving a new version changes what the
  URL runs. The panel names the version a call would execute. Drafts (from *run
  without saving*) are skipped.
- **The run settings in the drawer.** The webhook uses the run type, systems,
  queues, charge account and archive paths shown in the drawer. Change any of
  them and the webhook is updated automatically. If saving fails, the panel says
  so in red, shows the settings the webhook still uses, and offers to retry.
- **Nothing from the request.** Any JSON body you POST is read and discarded: an
  unauthenticated caller must not be able to redirect a charge account or an
  archive path.

The URL is the only credential involved, so treat it like a password:

| Control | Effect |
| --- | --- |
| **Enabled** switch | Turns the URL off and on. Copies already handed out work again once re-enabled. |
| **Regenerate** (↻) | Issues a new URL and kills the old one — what to press if a URL leaks. |
| **Delete** (🗑) | Removes the webhook. Runs it already started are untouched. |

Unknown, deleted and disabled tokens all answer `404 No such webhook`, with
nothing to tell them apart, so the endpoint can't be used to hunt for live URLs.
Two fires of the same webhook less than `WEBHOOK_MIN_INTERVAL_SECONDS` apart
(default 5) are refused with `429`, so a retry loop on the caller's end can't
spend an allocation queueing one run per request.

Backend configuration: set `WEBHOOK_BASE_URL` when the backend is reachable from
outside on a different host than `APP_BASE_URL` (a tunnel, a reverse proxy) — the
URL handed to the user is built from it.

A *trigger* is the entity behind all of this, and webhook is its first kind. The
API is shaped for the ones that follow (a schedule, a file arriving, an upstream
run finishing): they are new `trigger_type` values on
`POST /api/workflow-templates/{template_version_id}/triggers`, not new endpoints.
See `WorkflowTrigger` in `backend/models.py` for the model and its security
notes, and the `triggers` tag in [docs/openapi.yaml](https://github.com/ICICLE-ai/workflow-orchestrator/blob/main/docs/openapi.yaml) for the
full surface.

## Run configuration reference (per step)

| Field | Default | Meaning |
| --- | --- | --- |
| **Execution system** | Your run defaults' system, else `expanse-tapis-static` | Pin this step to its own system. Clear it to follow the run's CPU or GPU target. |
| **Queue** | Your default CPU or GPU queue, else `tapisShared` (GPU steps: `tapisGPUShared`) | Only selectable once a system is pinned. Picking `aws-tapis` selects `cpu-partition`, or `a10g-partition` for a GPU step. |
| **Job working directory** | Your run defaults' work dir, else the system's own | Where the job runs on that system. Each job gets its own subfolder. Once the step is pinned to a system, **Browse** picks the folder on it. |
| **Node count** | 1 | Nodes requested. |
| **Cores per node** | 8 | Cores per node requested. |
| **Memory (MB)** | 16000 | Memory requested. |
| **Max runtime (minutes)** | 45 | Wall-clock limit. |
| **GPUs** | 0 (GPU steps: 1) | Becomes a `-G <n>` scheduler request. `0` on a GPU step removes it. |

Defaults apply only to a step whose Run Configuration has never been saved. Once
you save it, the step keeps those values.

![Run Configuration dialog](https://raw.githubusercontent.com/ICICLE-ai/workflow-orchestrator/main/docs/images/run_configuration_modal.png)

These override whatever the step type's own job template specifies. When a queue
is pinned, over-requesting against its published limits is flagged here rather
than by a Tapis rejection minutes into the run.

## Fix a workflow that won't save

| Message | Fix |
| --- | --- |
| *"X" is missing required input "y"* | Connect that input to an upstream output or a data source. Optional inputs are never flagged. |
| *"X" output "y" is not saved to a sink* | Add a sink node (e.g. **💾 Write Results (JSON)**) and wire the output into it — or press **Save Anyway** if leaving it unconsumed is deliberate. |
| *Cannot connect: … is incompatible with …* | The two ports' data types don't match. Insert an adapter step, or use a port of the right type. |

## Stop, resume, and recover

- **Stop** a running run from the *Past Runs* list. This cancels the durable
  workflow, its child step workflows, and any in-flight Tapis job. Stopping is
  not the end of the run — a stopped run can be resumed.
- **Resume** picks the run back up without repeating work it already did. Steps
  that completed keep their outputs; only what never finished runs again. It's
  on the run's page, and on any `FAILED` or `CANCELLED` run in the *Past Runs*
  list for the one-click case.
- **Start over** appears on a `FAILED` or `CANCELLED` run's page and launches the
  same template version with the same Tapis options as a *separate* run, leaving
  this one's record intact — no re-entering settings.

### Resuming from a checkpoint

The run page's **Resume** button opens a picker with two kinds of choice:

- *Continue where it stopped* — every completed step is kept, and the steps that
  failed, were cancelled, or never started run again.
- *Redo `<step>` and everything after it* — re-runs that step even if it already
  succeeded, along with everything downstream of it, because redoing a step
  invalidates the inputs its dependents consumed. Steps upstream are untouched.

Either way the modal lists exactly which steps will re-run and which are
preserved before you commit.

When you name a step, you can also edit **that step's configuration** right in
the modal. The change applies to this resume only — the saved template is not
touched — which is the quick path for a run that broke on a bad parameter: fix
the value, resume from that step, and the hours of completed work before it are
not repeated. To change the workflow itself instead, use **Edit Template** on the
run page; it opens the exact version that ran, and saving creates a new version
to launch fresh.

Resuming continues the *same* run rather than creating a new one, so a run's
history stays one thread no matter how many attempts it took.

## Add or update a container image link (developers)

When a workflow runs on someone's own machine, each step's container image
(`.sif`) is downloaded from a link. All of these links are kept in one file:
**`backend/image_sources.json`**.

1. Create a download link for the image, e.g. a Tapis postit. Give it plenty of
   allowed uses and a long expiry, because every download uses one.
2. Add it to the `images` section. The key is the step's Tapis app id (or its
   step name); case and `-`/`_` don't matter:
   ```json
   "generate-flight-plan": "https://icicleai.tapis.io/v3/files/postits/redeem/…"
   ```
3. Check it:
   ```bash
   cd backend && uv run python scripts/check_image_sources.py
   ```
   It lists every step and its link, and flags keys that don't match a step.
4. Add the link's ID (the part after `/redeem/`) to the allowlist in
   `.gitleaks.toml`, next to the other image links. The PR's secret scan treats
   every Tapis postit link as a secret until it's listed there, so skipping
   this fails CI.

No restart is needed. From then on, any workflow using that step includes the
image in its deployment zip and shows the link in the Deploy dialog and the zip's
README.

For training, inference and preprocessing, a link here replaces the one in the
step's own `step.json` when deploying. Platform runs still use `step.json`, so
update both when the link changes.

## Build and publish the job images (developers)

Every job step runs in an Apptainer image (`.sif`) built from a `.def` file in
`jobs/<job>/`. When a job's script changes, rebuild its image, publish it, and
point the step's Tapis app at the new version.

**Build.** Builds need Linux with Apptainer, e.g. an HPC login node (add
`--fakeroot` when you can't build as root). Build from the job's own folder, as
some `.def` files copy files by relative path:

```bash
cd jobs/generate_geopackage
apptainer build --force generate_geopackage.sif generate_geopackage.def
```

**Publish to GHCR.** Apptainer pushes a SIF to the GitHub Container Registry as
an ORAS artifact; it stays a SIF and isn't converted to a Docker image. The
token needs the `write:packages` scope:

```bash
echo $GITHUB_TOKEN | apptainer registry login -u <github-user> --password-stdin oras://ghcr.io
apptainer push generate_geopackage.sif oras://ghcr.io/icicle-ai/generate-geopackage:1.0.0
```

To build and push every job image in one go, from the repo root:

```bash
VERSION=1.0.0
REG=oras://ghcr.io/icicle-ai

# folder:def file name:image name
for entry in \
  class_histogram:class_histogram:class-histogram \
  estimate_camera:estimate_camera:estimate-camera \
  extract_frames:extract_frames:extract-frames \
  flight_mission_adaptar:export_flight_mission:export-flight-mission \
  flight_plan_generator:generate_flight_plan:generate-flight-plan \
  generate_geopackage:generate_geopackage:generate-geopackage \
  hf_inference:infer_main:hf-inference \
  scouting_mission_generator:scouting_mission:scouting-mission \
  wf_utils:wf_utils:wf-utils \
  yolo_inference:yolo_infer:yolo-infer \
  zero_shot_annotation:zero_shot_annotation:zero-shot-annotation
do
  IFS=: read dir def name <<< "$entry"
  ( cd "jobs/$dir" \
    && apptainer build --force "$def.sif" "$def.def" \
    && apptainer push "$def.sif" "$REG/$name:$VERSION" ) \
    || echo "FAILED: $dir"
done
```

Pull one with `apptainer pull x.sif oras://ghcr.io/icicle-ai/<name>:<version>`
(`oras://`, not `docker://`).

Good to know:

- A new GHCR package is **private**. Make it public (Package settings → Change
  visibility) or link it to this repository; otherwise every machine has to log
  in before it can pull.
- A SIF is pushed as one layer, and GHCR limits a layer to 10 GB.
- Push a **new tag** when an image changes rather than overwriting one, so
  earlier runs stay reproducible.
- **Where the images are used from:**
  - A Tapis app's container image is set where the app is registered, outside
    this repository. Test one app with an `oras://` image before switching the
    rest.
  - Steps that download their image as a job input (training, inference,
    preprocessing) and [`backend/image_sources.json`](#add-or-update-a-container-image-link-developers)
    need plain HTTPS links. Tapis can't stage an `oras://` reference, so for
    those, pull the images into the run's **Containers dir** instead.

The workflow runner image (`ghcr.io/icicle-ai/workflow-runner`) only needs
rebuilding when `runner/wf_runner/` changes; see [docs/local-deployment.md](https://github.com/ICICLE-ai/workflow-orchestrator/blob/main/docs/local-deployment.md).

## Add a new step type

Steps are registered from `backend/steps/<key>/step.json` — no frontend code is
needed for a step whose settings are ordinary fields.

- Form-rendered settings: [docs/adding-a-step-form.md](https://github.com/ICICLE-ai/workflow-orchestrator/blob/main/docs/adding-a-step-form.md)
- Custom interactive panel: [docs/adding-a-step-custom-ui.md](https://github.com/ICICLE-ai/workflow-orchestrator/blob/main/docs/adding-a-step-custom-ui.md)
