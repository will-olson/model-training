# model-training

**Train a private adapter for one specific job and measure whether it helps.** Start with an open-weight model, examples of the output you want and a rule for grading it. Hugging Face Jobs rents the GPU. The adapter lands in your own private Hugging Face account alongside a report comparing the original and tuned model on the same held-out examples.

For example, a sales team can teach NVIDIA Nemotron to turn a follow-up email into a CRM `log_note`. A support team can train Meta Llama to return one of its queue names. An engineer can train Mistral to turn “Invoice A1000 total USD 10.00” into `{"invoice":"A1000","total_cents":1000}`. The report shows which examples improved and which broke, so you can decide whether to keep the adapter.

## Launch a training job · v1.3.1

```bash
uv run finetune
```

Choose a job, inspect a real example, review a live quote and explicitly approve a private Hugging Face training run. Start with **Meta SQL** and **Mistral contract extraction** to test different labs and different skills. Browsing is offline.

| Key | Model | What the adapter must get right |
|---|---|---|
| `sql` | Meta Llama 3.2 3B Instruct | Generate a read-only query that returns the expected result on test fixtures |
| `tools` | NVIDIA Nemotron Nano 4B | Call a permitted tool, clarify missing information or refuse a write |
| `clauses` | Mistral 7B Instruct v0.3 | Extract verbatim contract language and recognize when it is absent |
| `support` | Meta Llama 3.2 3B Instruct | Route a ticket and escalation under a supplied company policy |
| `reconcile` | Mistral 7B Instruct v0.3 | Compare structured invoice and payment fields |
| `reconcile-evidence` | Mistral 7B Instruct v0.3 | Extract remittance evidence and a review disposition on synthetic examples |
| `sdk` | Mistral 7B Instruct v0.3 | Generate Python request code. Functional Pilot proof remains unavailable. |
| `lecture-advisor` | Mistral 7B Instruct v0.3 (default) | Correct false premises, explain plainly, quote the lecture verbatim and cite course/lecture |

The current synthetic `support` Pilot selection set repeats 16 training ticket texts. Train-only retrieval also matches all 160 selection answers in both `support` and `reconcile-evidence`. These sets are useful for testing the workflow, but cannot receive a qualifying Pilot pass until their selection data is replaced. See the [bot work audit and five product priorities](codex/artifacts/grok-roadmap/README.md).

**Quick** checks delivery and scores 32 examples. **Pilot** requires a local model readiness check before spending. After training, run `uv run finetune verify RUN_ID` to compare against a selected base prompt on locked cases. Record actual costs and measured benefits with `uv run finetune value RUN_ID`. Only qualifying Pilot results unlock projections.

### Lecture advisor · test transfer before buying a longer run

The three private adapters cover NVIDIA tool routing, Mistral clause extraction and Qwen lecture advising. Their Quick scores answer different questions. The Qwen adapter improved from 0 to 26 correct on 32 automated checks in 535 seconds. All 64 training rows came from one introductory programming course. Across the larger corpus, **all 615 missing-evidence examples share the same answer about a superconducting qubit**. Test a more realistic follow-up first.

From the checkout that exported the Qwen adapter, preview three CS229 questions about deterministic simulation. Add `--local` to the last command for a prompted local comparison and private blinded review packet. On a fresh checkout, import the source with `uv run train stanford import --json` first. The prior run also requires its original local receipt and export.

```bash
uv run finetune study matrix
uv run finetune study probe mt-lecture-advisor-4ecd53f5cd --course cs229
```

The new **study** commands support 27 follow-ups across nine courses and controlled comparisons using the existing Pilot launcher. Each Pilot uses 1,170 training rows, 225 selection checks and a separate 450-case locked evaluation. Compare each adapter with its own prompted base. Keep the same cases when changing model families. Start with a Qwen control and test a reviewed UltraChat mixture only if the follow-ups show a need.

```bash
uv run finetune study preflight --model qwen
uv run finetune quote lecture-advisor --model qwen --tier pilot --seed 42 --budget 7
```

Preflight checks the actual tokenizer without loading weights. The quote spends nothing. The L4 Pilot has a 180-minute timeout and an offline $6.30 estimate. The example $7 admission threshold controls launch eligibility. Actual billing is separate. Paid launch requires a separate `finetune run`, local model readiness and explicit approval.

| Optional training source | Intended test |
| --- | --- |
| `ultrachat` · OpenBMB | Explain a follow-up in context |
| `openhermes` · Teknium | Follow technical instructions from one reviewed upstream |
| `alpaca` · Stanford Tatsu Lab | Measure the effect of single-turn instruction rehearsal |
| `infinity` · BAAI | Explore a labeled subset after gated access and schema checks |

Use `uv run finetune study sources --json` for pins and constraints. Staging is opt-in. Review rights and individual examples before using `--mix`. Only training rows can change. Source citations and answer keys remain lecture-derived. The current research packs are noncommercial and AI-drafted. No multi-model teaching win has been established.

[Research plan and call graph](codex/lecture-advisor/studies/README.md) · [Copy-paste commands for Qwen, Llama and public sources](codex/lecture-advisor/studies/commands.md) · [What was tested](codex/lecture-advisor/studies/validation.md)

### Lecture advisor and model choice

For the direct Qwen Quick flow, run `uv run finetune lecture`. It checks the
corpus and presents a live quote before asking you to confirm. The third
end-to-end training run produced the [private Qwen3 1.7B lecture adapter](https://huggingface.co/will-olson/mt-lecture-advisor-4ecd53f5cd)
and a 0/32 → 26/32 Quick diagnostic result; this is a workflow check, not
teaching-accuracy evidence. See the
[three-run validation record](codex/lecture-advisor/README.md#field-validation--third-private-training-run)
and [lecture audit and evaluation guide](codex/lecture-advisor/README.md) for
the source checks, human-review status and current benchmark limitations.

```bash
uv run finetune show lecture-advisor --model mistral
uv run finetune run lecture-advisor --model mistral --tier quick
uv run finetune run lecture-advisor --model mistral \
  --init-adapter will-olson/mt-clause-extract-461826afde --tier quick
uv run finetune evaluate lecture-advisor --model ergo
```

`lecture-advisor` reads a real lecture excerpt, corrects false premises, returns a verbatim quote, and cites the course/lecture. The default Mistral path trains a private LoRA adapter in your Hugging Face account using the env/dotenv/HF-cache token. `--init-adapter` warm-starts from your existing private clause-extraction adapter; `specialize` remains the no-training replay path.

Ergo is offered for `sdk` and `lecture-advisor` as an **evaluation-only** frontier comparator. Download a pack, run it externally, and import predictions. No training quote or local weight download is offered. Inkling remains evaluation-only as well.

The lecture corpus gate verifies the pinned source, 615 cards, frozen manifest, exact quote offsets, correction spans, and derived rows before quoting or training. Results remain **AI-drafted, not human-verified** until the 150 locked cards are reviewed. Lecture data is CC BY-NC-SA 4.0.

[Commands, pricing assumptions, verification rules and ROI examples](codex/finetune/README.md) · [Implementation and validation record](codex/finetune/validation.md)

## See the evidence first

With [uv](https://docs.astral.sh/uv/getting-started/installation/) installed, run the following commands. Skip the first two lines if you’re already in the project. The first run installs the CLI dependencies.

```bash
git clone https://github.com/will-olson/model-training.git
cd model-training
uv run train demo
```

This recomputes the scores and paired intervals from [recorded CPU runs](recipes/intent/pilot.json). It checks the dataset hash and test IDs. No token, weight download, new training or GPU charge is involved.

**Alibaba Qwen3-0.6B · device commands · LoRA · 64 training examples · 32 held out**

| Correct action codes | Original | Seed 42 | Seed 43 |
|---|---:|---:|---:|
| All commands | 0/32 | 23/32 (71.9%) | 20/32 (62.5%) |
| ON and OFF | 0/16 | 16/16 | 16/16 |
| UP | 0/8 | 4/8 | 4/8 |
| DOWN | 0/8 | 3/8 | 0/8 |

The grader accepted only the requested action code within six generated tokens. Extra explanation failed. The original model scored zero under that prompt and decoding rule. Both adapters learned the on/off format, but one missed every volume-down request. **Do not deploy this pilot as a device controller.** The two seeds reuse the same synthetic templates. Compare against a strong prompted baseline on independently written requests before judging real-world value. [Repeat the actual CPU training](codex/README.md#repeat-the-qwen3-device-command-pilot).

## Field test · private adapter delivered

A local `uv run train test` session launched an **NVIDIA Nemotron Orchestrator 8B** tool-routing job on a Hugging Face A100. The CLI reported completion after **5m 36s** and exported three files. The operator confirmed a **private 15.4 MB model repository** and a **private 5.28 kB dataset repository** in Hugging Face. Use the adapter with the matching base model.

Exact JSON matches rose from **0/32 to 32/32** on this Quick set. The bundled examples repeat four request patterns. No live tools were called. The next step is to reload the exported adapter and compare it with the base on unfamiliar inputs before training again. This pairing is for R&D only.

[Review the field test and try a changed account ID](codex/specialize/field-test.md) · [Follow the Specialize CLI plan](codex/specialize/README.md)

## Inspect and challenge your own adapter

Run **`uv run specialize`** from the checkout that exported your adapter. Press Enter to review the latest result or R for other runs. Choose **1** to inspect changed cases, **2** to compare a new request, or **3** on a routing run to preview the challenge. This CLI never submits a training job. For a first training run use `uv run train test`.

For direct access, set `RUN_ID` to an ID from `uv run specialize runs`.

```bash
uv run specialize runs
RUN_ID='your-local-run-id'
uv run specialize result "$RUN_ID"
uv run specialize cases "$RUN_ID" --filter regressed
uv run specialize challenge "$RUN_ID" --preview
```

Review and preview read local files. Add `--json` to these commands for agent use. The original Quick report stores correctness flags. To see actual generations, run a fresh local comparison.

```bash
uv run specialize try "$RUN_ID"
uv run specialize challenge "$RUN_ID" --local
```

Both inference commands require interactive approval. They may download dependencies and the full base model. **On a Mac the current worker uses CPU float32. An 8B model can require over 32 GB of memory.** Check resources before confirming. The router challenge compares the base, a prompted control and your adapter on 24 synthetic cases. It executes no tools. [Interpret the results and locate the private report](codex/specialize/usage.md).

## Train your own adapter

Choose either path. Both default to `qwen-small-intent`. You need [Hugging Face Jobs access, billing and a fine-grained token](#hugging-face-fine-grained-access-token-setup). No local GPU is needed.

**Browser** — Run `uv run train ui`, open [Quick mode](http://127.0.0.1:8420/?mode=quick), connect your token and pick a model and task. Try the bundled data or upload your own JSONL or CSV. Review the quote, confirm the paid run and wait for the scores, private Hub links and downloadable evidence. Switch to **Stanford** for lecture search, lecture-check and lecture-advisor jobs, and locked-card review, or to **Full studio** for additional methods, logs and run history.

**Stanford mode** — Open [Stanford mode](http://127.0.0.1:8420/?mode=stanford). Search returns cited lecture passages with no model required. The lecture jobs read the excerpt at answer time and are scored with the grounded metric. Cards are AI-drafted, not human-verified, until the 150 locked cards are reviewed. Lecture excerpts are CC BY-NC-SA 4.0; see [the data card](recipes/stanford-cards/DATA_CARD.md). Import and check locally with `uv run train stanford import --json` and `uv run train stanford check --json`.

**Full studio** — Choose a base model, then one of its training jobs. For example, [Nemotron Nano with invoice extraction](http://127.0.0.1:8420/?mode=studio&model=nemotron&job=nemotron-invoice) shows an invoice prompt and the expected JSON. Switching to Mistral keeps invoice extraction selected and loads the Mistral preset. Review the hardware, time limit, scoring rule and price before confirming. **Custom pairing** lets you explore a task without a curated preset for that model.

**Terminal** — Run `uv run train` in a terminal for the numbered menu, or pick one command below. The hidden prompt keeps the token in this process. Use `--connect` to override an existing credential.

```bash
uv run train test                              # pick one Quick job, quote, then train
uv run train quick                             # live quote only
uv run train quick --paid                      # quote, confirm, train, wait, export and score
uv run train quick --preset mistral-invoice --dataset invoices.jsonl --budget 8 --paid
```

`uv run train test` lists three Quick jobs. Put `HF_TOKEN` in the gitignored `.env` file and the launch command validates that token automatically, so a live quote does not need a pasted token. Choose one job, review a live quote, and approve at most one paid run. Closing the terminal leaves a remote job running. Resume with `uv run train test`, then `r`. Cancel separately with `uv run train jobs cancel RUN_ID --yes`.

**With a chat agent** — Configure `HF_TOKEN` through the agent environment's secret settings or use `uv run train auth set --persist env` privately in your terminal for a saved local credential. Keep tokens out of chat, command arguments, screenshots and Git. A Quick UI session token stays in the server process and cannot authenticate a separate CLI process.

> Plan `qwen-small-intent` with a $3 admission budget. Show me the account, model revision, GPU, timeout, live estimate and split counts. Wait for my approval. Then use the approved command once, track the job, export it and show the private adapter URL, before/after scores and regression IDs.

For MCP agents, use `replay_demo` offline or `job_evidence` after `export_job`.

The CLI and UI check the live compute rate times the timeout against the admission budget. **This is an estimate, not a provider billing cap or completion time.** Queueing, setup, runtime and billing can vary. Closing the terminal or browser leaves a remote job running. Use the cancel button or `uv run train jobs cancel RUN_ID --yes` and verify provider status.

## Pick a model and a measurable job

These are the original 21 Quick preset IDs. The [training job portfolio](#training-job-portfolio) adds nine more across four tasks; seven further synthetic tasks add 14 model pairings with Quick and Pilot presets. Each Quick preset uses two LoRA epochs, 64 synthetic training rows and 32 held-out rows. Substitute an ID after `--preset` in `uv run train quick --preset nemotron-tools`. The model names link to the labs' Hub cards and license terms.

| Lab and base checkpoint | Training jobs and expected outputs | Offline compute at timeout |
|---|---|---|
| Alibaba · [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) | `qwen-small-intent` device code · `qwen-small-dispatch` repair trade · `qwen-small-unit-tests` Python boundary assertion | L4 · 30 min · $1.05 |
| Alibaba · [Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) | `qwen-invoice` invoice JSON · `qwen-python-maps` field transform · `qwen-unit-tests` Python assertion | L4 · 30 min · $1.05 |
| Meta · [Llama 3.2 3B Instruct](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct) (gated) | `llama-calendar` reminder JSON · `llama-dispatch` repair trade · `llama-tools` travel tool selection | L4 · 30 min · $1.05 |
| Liquid AI · [LFM2.5 1.2B Instruct](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct) | `liquid-calendar` reminder JSON · `liquid-dispatch` repair trade · `liquid-intent` device code | L4 · 30 min · $1.05 |
| NVIDIA · [Llama 3.1 Nemotron Nano 4B v1.1](https://huggingface.co/nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1) | `nemotron-invoice` invoice JSON · `nemotron-orders` typed order call · `nemotron-tools` travel tool selection | A100 Large · 45 min · $6.30 |
| NVIDIA · [Nemotron Orchestrator 8B](https://huggingface.co/nvidia/Nemotron-Orchestrator-8B) | `orchestrator-tools` travel tool selection · `orchestrator-orders` typed order call · `orchestrator-calendar` reminder JSON | A100 Large · 45 min · $6.30 |
| Mistral AI · [Mistral 7B Instruct v0.3](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3) | `mistral-invoice` invoice JSON · `mistral-orders` typed order call · `mistral-python-maps` Python field transform | A100 Large · 45 min · $6.30 |

**Thinking Machines** [Inkling 2 Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) and [Inkling 2 Small](https://huggingface.co/thinkingmachines/Inkling-2-Small) support external chart and invoice packs. Use a compatible multimodal trainer elsewhere and import predictions for scoring. The text worker cannot launch these models.

**Validation coverage** — All 21 original pairings and nine portfolio pairings passed miniature training checks. Of the original pairings, [18 passed real configuration and tokenizer checks](codex/artifacts/domain-preflight.txt). The gated Meta checkpoint needs authorized verification. The device-command pilot above is the only real-weight result in the original set. Portfolio pairings do not inherit those results and require their own tokenizer and real-weight checks. Automated hosted workflow tests use a simulated Hub. The separate [operator field test](codex/specialize/field-test.md) covers one live Orchestrator Quick job. Treat the other pairings as starting points for experiments. [Paid rollout checklist](codex/paid-rollout.md).

## Where the adapter lives

| Location | What you get |
|---|---|
| `https://huggingface.co/USERNAME/RUN_ID` | Private model repo with `adapter_model.safetensors`, `adapter_config.json` and `report.json` |
| `https://huggingface.co/datasets/USERNAME/RUN_ID` | Private copy of the staged `data.jsonl`, including evaluation labels |
| `runs/RUN_ID/receipt.json` | Local job ID, model revision, GPU, timeout, quote, plan, dataset and worker hashes |
| `runs/RUN_ID/adapter/` | Local export with the three Hub files and a hidden record of the downloaded commit and report digest for new exports |

Quick mode exports automatically. For agent runs, use `uv run train jobs export RUN_ID`, then `uv run train jobs evidence RUN_ID --json`. Look for `[0,1]` improvements and `[1,0]` regressions in `by_id`. The adapter requires the original checkpoint and its license. Load it together with the recorded base revision, or try `uv run train eval compare RUN_ID --prompt "Your task"` locally with enough memory to load the base weights.

The private Hub assets survive deleting the checkout. Git ignores `runs/`. Keep the local receipts and registry for recovery and retry protection. Remove private data separately on the Hub when your retention policy requires it.

## Paid job approval

Authenticate, review the live plan, then use its generated command with the same inputs, `--plan-id` and a stable `--idempotency-key`. API and MCP clients pass `plan_id` and `idempotency_key`. The UI supplies both. A changed price, account, dataset, worker or model revision requires another review. Course admission includes controller and child timeouts. No quote is a billing cap.

See the [engineering record](codex/README.md) for verification, recovery, limitations and how to add models or tasks. The following commands spend no cloud compute.

```bash
uv run train catalog
uv run train jobs plan --recipe llama --model qwen-small --method lora --json
uv run train data profile llama
uv run train experiments sweep codex/artifacts/sweep.yaml
uv run train eval metric llama recipes/llama/oracle.json macro_f1
```

Use `train jobs local RECIPE REVISION --model MODEL_ID` for local training with an exact Hub model commit. It downloads weights and uses local compute. Optional `--python` selects an existing worker environment. Use `train data fetch REPOSITORY FILENAME REVISION` for a pinned dataset file. For Parquet install pyarrow with `uv run --with pyarrow train data profile RECIPE --dataset FILE`. For the default PEFT task template, supply `--tokenizer tokenizer.json` with `uv run --with tokenizers train data profile` to estimate token overflow.

Use `train experiments replan RUN_ID` to inspect configuration drift or preview a fork with `--model` or `--epochs`. Compare exported runs with `train experiments compare RUN_A RUN_B`. A sweep preview returns a total maximum estimate and an approval digest. Only after reviewing the live estimate and approving all candidates, repeat the same sweep command with `--paid --approval DIGEST`. An identical retry resumes through the local run registry. The sample gate requires 30 held-out rows, so small starter sets deliberately yield inconclusive results.

## Hugging Face Fine-Grained Access Token Setup

Never use a broad classic account token when a **fine-grained** least-privilege token works. All training artifacts (staged datasets, trained LoRA adapters, evaluation reports, and optional course Spaces) are created as **private** repositories under your namespace by default.

### Account Prerequisites

1. **Plan & Billing:** Check your account’s current Hugging Face Jobs eligibility and payment method or prepaid credits at [huggingface.co/settings/billing](https://huggingface.co/settings/billing).
2. **Spending Controls:** Set a monthly account spending limit in Hugging Face Billing settings before launching GPU jobs. The platform's `--budget` flag performs a pre-launch admission check (`per_minute_rate × timeout <= budget`), which prevents accidental expensive launches, but it is **not** a provider-enforced billing cap.
3. **Gated Models (e.g., Meta Llama 3.2):** Visit the model card on Hugging Face (for example, [meta-llama/Llama-3.2-3B-Instruct](https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct)) while signed into your account and accept the model license terms **before** launching jobs for that model.

### Option A — 1-Click Prefilled Fine-Grained Token (Recommended)

Open the prefilled link below while signed into Hugging Face. It pre-selects the exact least-privilege permissions needed—**nothing is created until you review the form and click Create token**:

> **[Create prefilled fine-grained token on Hugging Face ↗](https://huggingface.co/settings/tokens/new?tokenType=fineGrained&displayName=model-training-local&ownUserPermissions=repo.content.read&ownUserPermissions=repo.write&ownUserPermissions=job.read&ownUserPermissions=job.write&ownUserPermissions=user.billing.read&canReadGatedRepos=true)**

Parameters included in the link:
- `tokenType=fineGrained` — Scoped fine-grained token instead of a classic account-wide token.
- `displayName=model-training-local` — Clear label so you can audit or revoke it later.
- `ownUserPermissions=repo.content.read` & `ownUserPermissions=repo.write` — Create and write private dataset, model, and Space repositories under your namespace, and stage local UV scripts into your `jobs-artifacts` storage bucket.
- `ownUserPermissions=job.read` & `ownUserPermissions=job.write` — Launch, inspect, stream logs from, and cancel Hugging Face Jobs.
- `ownUserPermissions=user.billing.read` — Read billing/hardware context for preflight checks.
- `canReadGatedRepos=true` — Download public gated base models you have already accepted terms for (such as Llama 3.2).

### Option B — Manual Step-by-Step Creation

If you prefer configuring the token manually:

1. Open [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) and click **+ Create new token**.
2. Select the **Fine-grained** tab and give it a dedicated name (e.g., `model-training-local`).
3. Under **User permissions → Repositories**, enable:
   - **Read access to contents of all repos under your personal namespace** (`repo.content.read`)
   - **Write access to contents/settings of all repos under your personal namespace** (`repo.write`) — required to create private `dataset` and `model` repos per run, stage UV scripts into your `jobs-artifacts` Storage Bucket, and create private static `space` repos if running the Course pipeline.
   - **Read access to contents of all public gated repos you can access** (`canReadGatedRepos`) — required for gated models like `meta-llama/Llama-3.2-3B-Instruct`.
4. Under **User permissions → Jobs** (Compute), enable:
   - **Read Jobs** (`job.read`) — inspect job status and fetch logs.
   - **Write / Manage Jobs** (`job.write`) — submit new UV jobs and cancel active jobs.
5. Under **User permissions → Billing** (optional, recommended), enable:
   - **Read billing** (`user.billing.read`).
6. **What NOT to enable (least privilege):**
   - Leave **Organization admin**, **Discussions / Community posts** (`discussion.write`, `post.write`), **Webhooks**, and **Inference Endpoints** unchecked unless your workflow explicitly uses them.
7. **Using an Organization namespace (Team / Enterprise):**
   - Add your target organization under **Organizations** and grant `repo.content.read`, `repo.write`, `job.read`, and `job.write` for that organization.
8. Click **Create token** and copy the `hf_...` string once (Hugging Face will not show it again).

### Credential storage

Quick mode and the hidden prompt in `train quick` use memory only. `uv run train auth set` also defaults to memory: its token is lost when that command exits and cannot authenticate a later CLI process. For reuse across processes, `uv run train auth set --persist env` prompts privately and writes a local `.env` only when explicitly selected. The resolver checks a session override, the environment, the project's saved token, then the local Hugging Face cache. For noninteractive use, inject the credential through a secret manager.

### Token Hygiene & Revocation
- `.env` is written atomically with `0600` (owner read/write only) permissions and is listed in `.gitignore`.
- Job logs filter common Hugging Face token patterns. Review logs and evidence before sharing them.
- Disconnect locally anytime with `uv run train auth clear` (or **Disconnect** in the UI) and revoke/rotate unused tokens at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens).

---

## Training job portfolio

The [paid testing guide](paid-testing/README.md) lists additional proposed
model/task pairings, safety checks and offline cost estimates. Their synthetic
datasets are wiring fixtures, not proof of independently measured gains.

The [job portfolio](codex/artifacts/job-portfolio/README.md) develops four
measurable workflows across the available text models:

- **Stripe invoice reads:** propose a read-only retrieve/list action or ask for
  missing information. No API call or payment action is performed.
- **Reconciliation:** classify matching, mismatched and incomplete invoice and
  payment facts for human review.
- **Contract renewals:** extract dates, terms and notice periods from text,
  explicitly identifying missing fields.
- **Python API integration:** generate small request-building functions for a
  mocked contract, including pagination or input handling.

Each recipe separates the task and reference answers from the chosen base model.
Jobs train a small LoRA adapter on examples, then score the original and adapted
model on the same held-out cases. The result is a task-specific adapter, not
retrained base weights; the original checkpoint and its license remain required.
Multiple model presets let operators compare absolute performance and the
before/after change, rather than assuming that a larger gain means a better
model. Additional tasks can reuse these recipe, validation, planning, training
and evaluation primitives.

The 64/32 Quick fixtures check the workflow, not production quality. The Stripe
pilot also defines larger synthetic selection and locked-test splits. Keep
scenarios independent, evaluate both the adapted model and a strong prompted
baseline, and inspect subgroup regressions before considering deployment.
Python AST matches are not functional tests. Any generated-code execution must
use a separately configured isolated evaluator, never the main app process.

For the seven synthetic task packs, select from predeclared baseline predictions
on the pilot selection split and score paired predictions on locked rows:

```bash
uv run train eval task-select-baseline --pack recipes/sql-query --manifest-sha256 FROZEN_SHA256 --predictions selection.json --json
uv run train eval task-locked-score --pack recipes/sql-query --manifest-sha256 FROZEN_SHA256 --baseline before.json --candidate after.json --json
```

Obtain and freeze the manifest hash independently before evaluation. Selection
is only among the supplied predictions, whose provenance is unverified.
Locked scores are descriptive and inconclusive: declared groups are not proven
independent and training and locked graders may differ. These commands do not
verify that locked baseline predictions came from the selected prompt or prove
a training gain. MCP provides `task_select_baseline` and `task_locked_score`
with the same inputs and outputs.

The portfolio records **hypothesized**, not proven, benefits: faster support
lookups, reduced reconciliation review, easier renewal tracking and less
repetitive integration work. The forecasts are not measured model scores or
guarantees of business value. Validate with authorized data, human review,
cost/latency measurements and relevant operational controls. Private datasets,
receipts, predictions and adapters stay in ignored `runs/`; public evidence
summaries must be sanitized.

## Pre-Built Models & Demonstrative Use Cases

All recipes are defined declaratively under `recipes/<key>/recipe.yaml`. Add supported text models under `catalog/models/` and reference them from task presets via `model_id`. The original studio examples are listed below.

| Recipe | Base Model | Demonstrative Use Case | Grader | Default GPU | Pre-Built Job Presets |
|---|---|---|---|---|---|
| `qwen` | `Qwen/Qwen3-1.7B` | Python function synthesis | `python` (AST) | `l4x1` | `qwen-lora-quick`, `qwen-dpo-align`, `qwen-trl-sft`, `qwen-course-u02`, `qwen-course-full` |
| `nemotron` | `nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1` | Enterprise sales CRM `log_note` tool-calling | `crm` (in-memory state) | `a100-large` | `nemotron-lora-crm`, `nemotron-dpo-crm`, `nemotron-trl-sft` |
| `llama` | `meta-llama/Llama-3.2-3B-Instruct` *(gated)* | Customer support ticket queue routing | `exact` | `l4x1` | `llama-lora-triage`, `llama-dpo-triage`, `llama-trl-sft` |
| `liquid` | `LiquidAI/LFM2.5-1.2B-Instruct` | Edge/local meeting-note action extraction | `exact` | `l4x1` | `liquid-lora-notes`, `liquid-qlora-4bit`, `liquid-dpo-notes` |
| `inkling` | `thinkingmachines/Inkling-2-Small` | Multimodal chart value extraction *(eval-only)* | `json` | — | Offline grading via `uv run train eval score inkling <preds.json>` |

### Training Backends
- **`peft` (default):** Fast, auditable, completion-only LoRA / 4-bit QLoRA / DPO worker with deterministic seed, before/after held-out grading, and 1,000-draw paired bootstrap confidence intervals.
- **`trl`:** Scalable batched `SFTTrainer` / `DPOTrainer` worker with gradient accumulation and optional [Trackio](https://huggingface.co/docs/trackio) live tracking (`--trackio-project <name>`).

### Bringing Your Own Dataset
Supply any UTF-8 `.jsonl` or `.csv` file with columns `id`, `split` (`train` or `eval`), `prompt`, and `target` (plus `rejected` on every training row for `dpo`). Validate locally before spending compute:

```bash
uv run train data validate --recipe nemotron --dataset path/to/my.jsonl --method lora --json
uv run train jobs plan --recipe nemotron --dataset path/to/my.jsonl --budget 5
```

---

## Localhost UI & Mirrored CLI Reference

Every screen in the localhost UI calls the exact same `TrainingService` as the CLI, and the **Launch** view displays the exact mirrored `uv run train ...` command for one-click copy.

| Action | Localhost UI (`uv run train ui`) | Mirrored CLI (`uv run train ...`) |
|---|---|---|
| Verify token & model access | Top-right **Connect HF Token** pill | `uv run train auth status --json` |
| Save token | **Verify & Unlock** modal | `uv run train auth set --persist env` |
| Browse models & presets | **Launch** model and job lists | `uv run train recipes list --trainable-only --json` |
| Validate custom dataset | **Data & Smoke** file validator | `uv run train data validate --recipe llama --dataset my.jsonl --json` |
| Preview plan & live USD quote | **Launch** live quote panel | `uv run train jobs plan --preset nemotron-lora-crm --json` |
| Launch paid GPU job | **Confirm & Submit Paid Job** | `uv run train jobs run --preset nemotron-lora-crm --paid --plan-id PLAN_ID --idempotency-key run-1 --json` |
| List & sync runs | **Runs** → **Sync with HF Jobs** | `uv run train jobs list --sync --json` |
| Stream redacted live logs | **Runs** → **Logs** SSE drawer | `uv run train jobs logs <run_id> --follow` |
| Wait for completion (CI/agents) | Auto-sync in **Runs** | `uv run train jobs wait <run_id> --poll 30 --json` |
| Cancel running job | **Runs** → **Cancel** | `uv run train jobs cancel <run_id> --yes --json` |
| Export SHA-verified adapter | **Runs** → **Export** | `uv run train jobs export <run_id> --json` |
| Inspect paired report | **Evaluate** tab | `uv run train eval score nemotron examples/after.json --baseline examples/before.json` |
| Local base vs. adapter prompt | **Evaluate** → **Compare** | `uv run train eval compare <run_id> --prompt "Your task"` |
| Free offline CPU smoke test | **Data & Smoke** → **Run CPU Smoke** | `uv run train smoke --json` |

---

## Agentic Training Guide (Claude Code, Codex, Antigravity, Cursor)

This repo is built from the ground up so coding agents can programmatically validate datasets, quote costs, submit idempotent training runs, monitor logs, export adapters, and analyze regressions—via either the **`--json` CLI** or the bundled **stdio MCP server** (`uv run train mcp`).

### Shared Agent Files Included
- [`AGENTS.md`](AGENTS.md) — Canonical operating manual automatically discovered by Codex, Antigravity, Cursor, and other harnesses.
- [`CLAUDE.md`](CLAUDE.md) — Claude Code entrypoint referencing `AGENTS.md` and safety conventions.
- [`skills/model-training/SKILL.md`](skills/model-training/SKILL.md) — Portable Agent Skill following the cross-harness `SKILL.md` standard.
- [`schemas/`](schemas/) — JSON Schemas (`recipe.schema.json`, `job_plan.schema.json`, `receipt.schema.json`, `report.schema.json`) for deterministic parsing.

### Setup Per Agent Harness

#### Claude Code
- `CLAUDE.md` is loaded automatically at the repo root.
- Optionally install the portable skill and register the local MCP server:
  ```bash
  mkdir -p .claude/skills && ln -s ../../skills/model-training .claude/skills/model-training
  claude mcp add model-training -- uv run train mcp
  ```

#### OpenAI Codex
- `AGENTS.md` is loaded automatically at the repo root.
- To enable MCP tools in `~/.codex/config.toml`:
  ```toml
  [mcp_servers.model-training]
  command = "uv"
  args = ["run", "train", "mcp"]
  cwd = "/absolute/path/to/model-training"
  ```

#### Antigravity
- `AGENTS.md` and `skills/model-training/SKILL.md` provide full CLI `--json` workflows out of the box.
- To register the stdio MCP server in your Antigravity MCP config (`mcp_config.json`):
  ```json
  {
    "mcpServers": {
      "model-training": {
        "command": "uv",
        "args": ["run", "train", "mcp"],
        "cwd": "/absolute/path/to/model-training"
      }
    }
  }
  ```

#### Cursor
- `AGENTS.md` is read automatically; optionally link the skill into `.cursor/skills/model-training` and add `.cursor/mcp.json`:
  ```json
  {
    "mcpServers": {
      "model-training": {
        "command": "uv",
        "args": ["run", "train", "mcp"]
      }
    }
  }
  ```

### Example Agent Prompt
> *"Check `train auth status --json`, validate `my_tickets.jsonl` against the `llama` recipe, quote a 30-minute LoRA run under a $5 budget, wait for my confirmation before passing `--paid`, then monitor the run and summarize any `[1, 0]` regressions once exported."*

---

## Architecture & Development

```text
model-training/
├── recipes/                  # Declarative YAML manifests + starter JSONL/preference/oracle kits
├── schemas/                  # Exported JSON Schemas for agent/CI contracts
├── skills/model-training/    # Portable cross-agent SKILL.md
├── src/model_training/
│   ├── core/                 # Config, token resolver (.env 0600 / env / HF cache), Pydantic models
│   ├── recipes/              # YAML recipe & preset registry
│   ├── eval/                 # Pluggable graders (python/crm/json/exact), validator, bootstrap
│   ├── state/                # SQLite run registry (runs/registry.db) + receipt.json snapshots
│   ├── backends/             # HFJobsProvider, Course orchestrator, local smoke, PEFT & TRL workers
│   ├── service/              # Shared TrainingService (single source of truth)
│   ├── cli/                  # Typer agent-native CLI (`uv run train`)
│   ├── api/                  # Loopback-only FastAPI REST + SSE server
│   ├── web/                  # Minimalist zero-build SPA (dark/light)
│   └── mcp/                  # Stdio MCP server (`uv run train mcp`)
└── tests/                    # Automated pytest suite (mocked HF Jobs, FastAPI/SSE, CLI, MCP)
```

### Running Tests

```bash
uv run --extra dev pytest -v
```

---

## Cost Safety, Security & Troubleshooting

- **Loopback-only UI:** `train ui` binds strictly to `127.0.0.1` and rejects non-loopback `Host` headers and cross-origin mutating requests (`POST`/`DELETE`).
- **Private artifacts by default:** Every submitted run creates private dataset and model repos and verifies `.private is True` before uploading data or running training.
- **Idempotency:** Use the approved plan ID and pass `--idempotency-key <key>` on `train jobs run --paid --plan-id PLAN_ID` (required in MCP `submit_job`) so agent retries return the existing run instead of spawning duplicate paid jobs.
- **Request cancellation:** Run `uv run train jobs cancel <run_id> --yes`, click **Cancel** in the UI **Runs** tab, or cancel directly at [huggingface.co/jobs](https://huggingface.co/jobs). For course runs, check and cancel active child jobs separately. Closing your browser or terminal does **not** stop a remote HF Job.
- **Common errors:**
  - `401 Unauthorized` / `403 Forbidden`: Re-check fine-grained token scopes (`repo.write`, `job.write`, `canReadGatedRepos`) with `uv run train auth status`.
  - `Gated model access required`: Accept the license on the model's Hugging Face page (e.g., `meta-llama/Llama-3.2-3B-Instruct`), then re-run `uv run train auth status`.
  - `Timeout estimate exceeds admission budget`: Lower `--minutes`, switch to a smaller GPU flavor (`l4x1`), or raise `--budget`.
  - `Out of memory (OOM)`: Switch to `method=qlora` or upgrade `--flavor` (e.g., `l4x1` → `a100-large`).

---

## License & Attribution

Licensed under the **Apache License 2.0** (see [LICENSE](LICENSE) and [NOTICE](NOTICE)). Starter kits, reference graders, and course orchestration foundations are evolved from the Apache-2.0 Agent Practicum educational project and Hugging Face's [Training Agents Course](https://github.com/huggingface/training-agents-course). Model weights and third-party brand marks remain subject to their respective licenses.
