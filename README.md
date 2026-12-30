# model-training

Fine-tune an open-weight language model from a local web UI, CLI or MCP server. Quick mode pairs seven text models with 21 LoRA presets across eight tasks. Full studio includes DPO, QLoRA, TRL SFT, course jobs and run history. Paid training uses [Hugging Face Jobs](https://huggingface.co/docs/huggingface_hub/guides/jobs) with private datasets and adapters.

## Quick mode

Run `uv run train ui` and open [Quick mode](http://127.0.0.1:8420/?mode=quick). Explore offline or connect a fine-grained token for live pricing. Tokens entered here stay in server memory. Choose a model and task, inspect a sample, and optionally upload your own CSV or JSONL. The **Full studio** toggle remembers your view.

The price estimates compute at the full timeout. Queue time, actual runtime and billing can vary. Review the live amount and confirm the paid run. You can leave the tab and return in the same browser to resume tracking. After completion, Quick mode checks the export, compares predictions on identical held-out IDs and offers a JSON evidence download. Review another seed for a separately approved repeat. Use independent domain examples before making a deployment decision.

| Model | Curated tasks |
|---|---|
| Qwen3 0.6B | Device commands, repair dispatch, Python boundary tests |
| Qwen3 1.7B | Invoice fields, Python transforms, Python boundary tests |
| Llama 3.2 3B Instruct (gated) | Repair dispatch, travel tool routing, reminders |
| Liquid LFM2.5 1.2B Instruct | Reminders, repair dispatch, device commands |
| NVIDIA Llama 3.1 Nemotron Nano 4B | Invoice fields, JSON order calls, travel tool routing |
| NVIDIA Nemotron Orchestrator 8B | Travel tool routing, JSON order calls, reminders |
| Mistral 7B Instruct v0.3 | Invoice fields, JSON order calls, Python transforms |

Each preset uses 64 training and 32 test examples. These synthetic tasks test output contracts. Model pairings are suggestions, with [validation coverage and replication steps](codex/README.md) and [two CPU pilot runs](recipes/intent/pilot.json). They do not establish a model ranking.

**Thinking Machines Inkling 2 Mini and Small** appear as external options. The pinned causal LM worker cannot train their multimodal architecture. Download a chart or invoice pack, tune externally on the training split, and import the completed predictions file for paired scoring. The app labels these as user-supplied results.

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

## 60-Second Quickstart

### Prerequisites
- **[uv](https://docs.astral.sh/uv/getting-started/installation/)** (`brew install uv` on macOS, or `curl -LsSf https://astral.sh/uv/install.sh | sh`)
- No Node.js, Docker, or local GPU required.

### 1. Launch the Minimalist Localhost UI

```bash
uv run train ui
```

This starts a loopback-only FastAPI server at `http://127.0.0.1:8420`. You can browse all pre-built models, inspect datasets, validate custom JSONL/CSV files, and copy CLI commands immediately with **zero spend**. Use **Connect** in Quick mode for live GPU quotes and paid job review.

### 2. Or Run the Free Offline CPU Smoke Test (No Token Required)

Verify worker bundling, LoRA weight updates, adapter save/reload, and generation locally on CPU using a miniature random-weight Qwen3:

```bash
uv run train smoke
```

---

## Hugging Face Fine-Grained Access Token Setup

Never use a broad classic account token when a **fine-grained** least-privilege token works. All training artifacts (staged datasets, trained LoRA adapters, evaluation reports, and optional course Spaces) are created as **private** repositories under your namespace by default.

### Account Prerequisites

1. **Plan & Billing:** Hugging Face Jobs requires a paid Hugging Face plan (**Pro**, **Team**, or **Enterprise**) with a payment method or prepaid credits configured at [huggingface.co/settings/billing](https://huggingface.co/settings/billing).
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

### Connecting Your Token (UI, CLI, or Shell)

Choose any one of these methods—the UI, CLI, and MCP server share the exact same resolver (`HF_TOKEN` env var → gitignored `.env` (`0600`) → `~/.cache/huggingface/token`):

- **Localhost UI (easiest):** Run `uv run train ui`, click **Connect HF Token**, paste your token, choose a persistence mode (`.env` `0600`, `.env` + `~/.cache/huggingface/token`, or session memory only), and click **Verify & Unlock**. The modal immediately verifies your username, HF Jobs hardware access, and gated-model consent.
- **CLI (non-interactive, safe against shell history):**
  ```zsh
  read -rs "HF_TOKEN?HF token: "
  printf '%s' "$HF_TOKEN" | uv run train auth set --stdin
  unset HF_TOKEN
  ```
- **Ephemeral environment variable:**
  ```bash
  export HF_TOKEN="hf_..."
  uv run train auth status
  ```

### Token Hygiene & Revocation
- `.env` is written atomically with `0600` (owner read/write only) permissions and is listed in `.gitignore`.
- All logs and error responses automatically redact `hf_...` strings.
- Disconnect locally anytime with `uv run train auth clear` (or **Disconnect** in the UI) and revoke/rotate unused tokens at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens).

---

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
| Save token | **Verify & Unlock** modal | `printf '%s' "$HF_TOKEN" \| uv run train auth set --stdin` |
| Browse models & presets | **Launch** catalog cards | `uv run train recipes list --trainable-only --json` |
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
