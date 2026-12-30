---
name: Scalable Model Training Platform
overview: Evolve the vendored Agent Practicum artifacts into a modular, single-runtime Python platform with a minimalist localhost UI, a 1:1 agent-friendly CLI, cross-agent integrations (Claude Code, Codex, Antigravity, Cursor), and a comprehensive README with fine-grained Hugging Face token setup instructions.
todos:
  - id: scaffold-and-migrate-recipes
    content: Scaffold root pyproject.toml and src/model_training/ package, migrate & deduplicate kits from importArtifacts into declarative recipes/, and migrate evaluation/validator modules.
    status: completed
  - id: auth-and-run-store
    content: Implement core/auth.py (env/.env/HF cache precedence, live permission & gated-model preflight, secret redaction) and state/store.py (SQLite run registry, immutable receipts, idempotency keys).
    status: completed
  - id: pluggable-backends
    content: Build pluggable compute & training backends (hf_jobs.py with quote/submit/list/logs/cancel/export, clean PEFT + TRL worker bundling, local_smoke.py, and refactored course runner).
    status: completed
  - id: service-and-cli
    content: Implement shared TrainingService and agent-native Typer CLI (uv run train ...) with --json, --stdin, layered --help examples, and full lifecycle parity.
    status: completed
  - id: localhost-api-and-ui
    content: Build loopback-only FastAPI REST + SSE server and minimalist zero-build localhost UI (Token Unlock with 1-click prefilled HF link, Launch/Presets catalog, live Runs monitor, Evaluate viewer, Data & Smoke).
    status: completed
  - id: cross-agent-and-mcp
    content: "Add cross-agent integration layer: AGENTS.md, CLAUDE.md, portable skills/model-training/SKILL.md, JSON schemas in schemas/, and stdio MCP server (uv run train mcp)."
    status: completed
  - id: tests-and-cleanup
    content: Migrate and expand automated test suite covering auth/redaction, idempotency, mocked HF Jobs lifecycle, FastAPI/SSE endpoints, CLI --json contracts, MCP tools, and offline CPU smoke test; clean up duplicated importArtifacts subsets.
    status: completed
  - id: readme-and-hf-token-guide
    content: Rewrite root README.md with quickstart, detailed fine-grained Hugging Face access token creation guide (1-click prefilled link + manual permission breakdown + gated repos), model catalog, CLI reference, and Claude Code/Codex/Antigravity/Cursor agent guides.
    status: completed
isProject: false
---

# Scalable Open-Source Model Training Platform Plan

## 1. Review of Current `importArtifacts` Baseline

Commit `a522975` vendored Hugging Face's Agent Practicum preview across [importArtifacts/agent-practicum/](importArtifacts/agent-practicum/), plus two redundant subsets ([importArtifacts/starter-kits/](importArtifacts/starter-kits/) and [importArtifacts/evaluation-suite/](importArtifacts/evaluation-suite/)).

**Strengths to preserve and promote:**
- Four trainable text kits plus one eval-only vision kit in [importArtifacts/agent-practicum/kits/](importArtifacts/agent-practicum/kits/): Qwen3-1.7B (`qwen`, Python AST), Nemotron Nano 4B (`nemotron`, CRM JSON tool-calling), Llama 3.2 3B Instruct (`llama`, support ticket routing), LFM2.5 1.2B (`liquid`, action-item extraction), and Inkling 2 Small (`inkling`, chart extraction eval-only).
- Strong safety and reproducibility primitives in [importArtifacts/agent-practicum/practicum/cloud.py](importArtifacts/agent-practicum/practicum/cloud.py) and [importArtifacts/agent-practicum/practicum/evaluation.py](importArtifacts/agent-practicum/practicum/evaluation.py): live HF Jobs per-minute budget admission check (`quote()`), private-by-default Hub dataset/model repos, SHA-256 receipts (`receipt.json`), dataset duplicate/secret validation, 1,000-draw paired bootstrap grading, and an offline CPU miniature smoke test in [importArtifacts/agent-practicum/practicum/worker.py](importArtifacts/agent-practicum/practicum/worker.py).
- Multi-step course pipeline orchestration in [importArtifacts/agent-practicum/course.py](importArtifacts/agent-practicum/course.py) with compare-and-swap checkpoints.

**Architectural gaps to fix:**
- **Offline-only UI:** [importArtifacts/agent-practicum/app.template.html](importArtifacts/agent-practicum/app.template.html) only generates terminal strings; it cannot accept `HF_TOKEN`, verify permissions or gated model access, launch/cancel jobs, stream logs, or manage runs.
- **Flat, brittle layout:** Root scripts ([importArtifacts/agent-practicum/lab.py](importArtifacts/agent-practicum/lab.py), [importArtifacts/agent-practicum/course.py](importArtifacts/agent-practicum/course.py)), string-replacement worker bundling (`code.replace(...)` in `cloud.py`), single-example PyTorch loop (no batching/TRL/Trackio option), and kit files duplicated 3x under `importArtifacts/`.
- **Not agent-native:** No `--json` machine-readable output, no `list`/`logs`/`wait`/`cancel` commands, no idempotency keys against duplicate paid retries, and no shared agent contract for Claude Code, Codex, Antigravity, or Cursor.

---

## 2. Target Architecture

Use a **single-runtime `uv` Python package** (`pyproject.toml` at repo root, exposing CLI entrypoint `train`) so anyone can clone and run `uv run train ui` or `uv run train ...` with zero Node.js setup. Every surface—Localhost UI, CLI, and optional MCP server—calls the exact same `TrainingService` layer, guaranteeing 1:1 parity.

```mermaid
flowchart TB
    subgraph surfaces [User and Agent Surfaces]
        WebUI["Localhost UI (127.0.0.1:8420)"]
        CLI["CLI (uv run train ...)"]
        MCP["MCP Server (uv run train mcp)"]
        AgentDocs["AGENTS.md / CLAUDE.md / Skills"]
    end

    subgraph app [Shared Application Core]
        API["FastAPI REST + SSE (/api/v1)"]
        Service["TrainingService"]
        Auth["Auth & Preflight (env / .env / hf cache)"]
        Registry["Recipe Registry (recipes/*.yaml)"]
        State["Run Store (runs/registry.db + receipt.json)"]
        Eval["Evaluation & Validator"]
    end

    subgraph backends [Pluggable Backends]
        HFJobs["HFJobsProvider (huggingface_hub)"]
        LocalSmoke["LocalSmokeProvider (CPU Qwen3)"]
        PEFTWorker["Auditable PEFT Worker (LoRA/QLoRA/DPO)"]
        TRLWorker["TRL Worker (SFT/DPO + Trackio)"]
    end

    WebUI --> API
    API --> Service
    CLI --> Service
    MCP --> Service
    AgentDocs -.-> CLI
    AgentDocs -.-> MCP

    Service --> Auth
    Service --> Registry
    Service --> State
    Service --> Eval
    Service --> HFJobs
    Service --> LocalSmoke
    HFJobs --> PEFTWorker
    HFJobs --> TRLWorker
```

**Proposed repository layout:**
- [pyproject.toml](pyproject.toml) — root `uv` project defining `train` CLI entrypoint, core deps (`huggingface_hub`, `fastapi`, `uvicorn`, `typer`, `pydantic`, `pyyaml`), and optional `[mcp]` / `[train-local]` extras.
- `src/model_training/core/` — `config.py`, `auth.py` (token resolution, permission/gated-model preflight, secret redaction), `models.py` (Pydantic schemas for recipes, quotes, receipts, reports).
- `src/model_training/recipes/` — declarative loader reading `recipes/<id>/recipe.yaml` + bundled datasets (`data.jsonl`, `preferences.jsonl`, `oracle.json`).
- `src/model_training/eval/` — modular grader registry (`python`, `crm`, `json`, `exact`), dataset validator, paired bootstrap scorer (migrated & cleaned from `practicum/evaluation.py`).
- `src/model_training/backends/` — `base.py` (protocols for `ComputeProvider` and `TrainingBackend`), `hf_jobs.py` (quote, submit, inspect, list, stream logs, cancel, export), `local_smoke.py`, `course.py` (refactored multi-step course runner), and `workers/` (`peft_worker.py`, `trl_worker.py`, clean AST/template bundler replacing string `replace()`).
- `src/model_training/state/` — `store.py` (SQLite index at `runs/registry.db` synced with immutable per-run `runs/<run_id>/receipt.json`, `report.json`, and `adapter/`, plus idempotency-key deduplication).
- `src/model_training/service/` — `training_service.py` (unified business logic for auth, recipes, data validation, cost quotes, job lifecycle, log streaming, export, and comparison).
- `src/model_training/api/` — FastAPI app (`app.py`, `routes.py`) bound strictly to `127.0.0.1` with Origin/Host checks, REST endpoints, and SSE (`/api/v1/jobs/{run_id}/logs/stream`).
- `src/model_training/web/` — zero-build minimalist SPA (`index.html`, `styles.css`, `app.js`, `api.js`, and modular view components) served directly by FastAPI.
- `src/model_training/cli/` — Typer CLI mirroring every UI action with `--json`, `--stdin`, layered `--help` + copy-pasteable `Examples:`.
- `src/model_training/mcp/` — thin stdio MCP server exposing `TrainingService` tools directly to MCP-capable agents.
- `recipes/` — single deduplicated source of truth for the 4 trainable starter models (+ `inkling` eval reference), migrated from `importArtifacts/agent-practicum/kits/`.
- `schemas/` — exported JSON Schemas (`recipe.schema.json`, `receipt.schema.json`, `report.schema.json`) for agent/CI contract validation.
- `tests/` — migrated & expanded pytest/unittest suite covering mocked HF Jobs lifecycle, API endpoints, CLI `--json` contracts, auth/redaction, idempotency, and CPU smoke tests.
- `importArtifacts/` — archive or remove duplicates once migrated (keep a brief `NOTICE` / attribution preserving Apache 2.0 provenance from Agent Practicum).

---

## 3. Pre-Built Models, Use Cases, and Job Presets

Promote 4 distinct open-source models (exceeding the 3-model target) into declarative `recipes/<key>/recipe.yaml` manifests, each offering selectable pre-built job presets out of the box:

- **Qwen3-1.7B (`Qwen/Qwen3-1.7B`) — Code Synthesis & Agentic Course:**
  - Use case: Python function generation graded by AST equivalence.
  - Presets: `qwen-lora-quick` (LoRA on `l4x1`, 2 epochs, default $5 cap), `qwen-dpo-align` (DPO on bundled preference pairs), `qwen-course-u02` (Units 0–2 trace collection + SFT), `qwen-course-full` (full Units 0–7 course pipeline).
- **Nemotron Nano 4B (`nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1`) — Enterprise CRM Tool-Calling:**
  - Use case: Sales follow-up extraction into structured `log_note` JSON calls graded against an in-memory CRM state machine.
  - Presets: `nemotron-lora-crm` (LoRA on `a100-large`), `nemotron-dpo-crm` (DPO preference alignment).
- **Llama 3.2 3B Instruct (`meta-llama/Llama-3.2-3B-Instruct`) — Support Ticket Triage:**
  - Use case: Multi-class queue routing (`access`, `bug`, `billing`, `sales`) graded by exact label match; demonstrates gated-model access verification in UI & CLI.
  - Presets: `llama-lora-triage` (LoRA on `l4x1`), `llama-dpo-triage` (DPO on preference pairs).
- **LFM2.5 1.2B (`LiquidAI/LFM2.5-1.2B-Instruct`) — Edge / Local Action Extraction:**
  - Use case: Concise `Owner - action` extraction from meeting notes for low-latency/local deployment.
  - Presets: `liquid-lora-notes` (LoRA on `l4x1`), `liquid-qlora-4bit` (4-bit NF4 QLoRA pilot on CUDA GPU).
- **Optional 5th reference — Inkling 2 Small (`thinkingmachines/Inkling-2-Small`)**: Retained as an offline chart-extraction evaluation recipe (`mode: eval_only`).

Every recipe also supports uploading/passing a custom JSONL/CSV dataset and toggling between the **auditable PEFT worker** (fast, self-contained, paired before/after report) and the **TRL worker** (scalable batching, gradient checkpointing, optional Trackio live charts).

---

## 4. Token Unlock & Minimalist Localhost UI

Design a calm, high-contrast minimalist interface (dark/light theme toggle, clean typography, generous whitespace, zero clutter) served at `http://127.0.0.1:8420`:

- **Token Unlock Flow (First-Class Onboarding):**
  - Precedence chain in `core/auth.py`: `HF_TOKEN` env var -> local gitignored `.env` (`0600` file permissions) -> `~/.cache/huggingface/token`.
  - Without a token, the UI opens cleanly in **Explore / Offline Mode** (browse models, inspect datasets, run free local CPU smoke tests) with a subtle top-bar status pill and focused **Connect Hugging Face** drawer/modal.
  - The Connect panel includes: a **1-click prefilled fine-grained token button** linking directly to `huggingface.co/settings/tokens/new` with required permissions pre-checked, a masked token input, a persistence selector (*Save to local `.env` (Recommended)*, *Also sync to `~/.cache/huggingface/token`*, or *Session memory only*), and a live **Verify & Unlock** action.
  - Verification returns instant structured capability badges: authenticated username/namespace, Jobs API & hardware pricing reachable, private repo write capability, and per-model gated access status (e.g., green check or direct consent link for Meta Llama 3.2).
- **Core UI Views (4 focused screens, not 8 cluttered tabs):**
  - **1. Launch (Catalog & Presets):** Card grid of the 4 models + use cases with hardware flavor, live USD max-timeout quote from HF Jobs API, preset selector (LoRA / DPO / QLoRA / Course), optional custom JSONL/CSV drag-and-drop with instant validation, budget slider, and a clear **Preview Plan** -> **Launch Paid Job** two-step confirmation. Also displays the exact equivalent `uv run train ...` CLI command for any configured run (1-click copy).
  - **2. Runs (Live Monitor & Management):** Unified table of active and historical runs (local registry + synced remote HF Jobs) with status badges, elapsed time, estimated max cost, private Hub repo links, **live SSE log drawer**, **Cancel Job** button, and **Export Adapter** action.
  - **3. Evaluate (Before/After Proof):** Interactive paired comparison viewer for any completed run (`report.json`) showing baseline vs. candidate bar charts, 95% bootstrap interval, improved/tied/declined counts, training loss sparkline, per-row regression inspector (`[1, 0]` cases), and a live local **Compare Prompt** runner when exported.
  - **4. Data & Smoke:** Inspect/download recipe datasets, validate custom JSONL/CSV files against secret/duplicate/schema rules, and trigger the free offline CPU miniature smoke test with live output.

---

## 5. Paired Agent-Native CLI & Cross-Agent Integration

### 5.1 Unified CLI (`uv run train`)
Following `cli-for-agents` principles—non-interactive first, predictable `resource verb` grammar, layered `--help` with real examples, `--json` structured stdout, actionable error messages with fix commands, and idempotent retries:

- `train ui [--port 8420] [--no-open]` — launch the localhost FastAPI + minimalist web UI.
- `train auth status [--json]` — report active token source, HF username, permissions, and gated-model access.
- `train auth set [--stdin] [--persist env|hf|memory]` — validate and store `HF_TOKEN` non-interactively (never echoes secret).
- `train auth clear` — remove stored local token.
- `train recipes list [--json]` / `train recipes show <key> [--json]` — inspect models, presets, hardware flavors, and metrics.
- `train data validate --recipe <key> [--dataset path] [--method lora|dpo|qlora] [--json]` — run schema, duplicate, reference-grader, and secret-pattern checks.
- `train jobs plan --recipe <key> [--preset <id>] [--dataset path] [--method ...] [--epochs N] [--minutes M] [--budget USD] [--json]` — dry-run plan + live cost quote (zero spend).
- `train jobs run ... --paid [--idempotency-key <key>] [--json]` — stage private dataset/model repos, submit HF Job, write receipt, return `run_id`, `job_id`, `job_url`, `repo_url`.
- `train jobs list [--sync] [--status ...] [--json]` — list local + remote HF Jobs.
- `train jobs status <run_id> [--json]` — inspect live stage, elapsed duration, and URLs.
- `train jobs logs <run_id> [--follow] [--tail N]` — stream or tail remote HF Job logs.
- `train jobs wait <run_id> [--poll 30] [--json]` — block cleanly until terminal state (for agent/CI pipelines).
- `train jobs cancel <run_id> [--yes] [--json]` — cancel running HF Job (and course controller before child jobs).
- `train jobs export <run_id> [--json]` — download and SHA-verify `adapter/` + `report.json`.
- `train eval score <recipe> <predictions.json> [--baseline <before.json>] [--json]` — offline paired bootstrap scoring.
- `train eval compare <run_id_or_adapter_dir> --prompt "..." [--json]` — run local base vs. adapter inference.
- `train smoke [--out runs/smoke] [--json]` — offline CPU miniature Qwen3 end-to-end verification.
- `train mcp` — start the local stdio MCP server wrapping `TrainingService`.

### 5.2 Multi-Agent Compatibility (Claude Code, Codex, Antigravity, Cursor)
Design the agent layer around open standards so every coding agent gets first-class programmatic control without vendor lock-in:

- **`AGENTS.md` (repo root):** Canonical cross-agent operating manual automatically loaded by Codex, Antigravity, Cursor, and other harnesses. Documents the non-interactive CLI workflow (`--json`), mandatory pre-flight sequence (`auth status` -> `data validate` -> `jobs plan` -> user budget confirmation -> `jobs run --paid --idempotency-key`), async monitoring (`jobs status` / `jobs logs` / `jobs wait`), and strict secret/cost guardrails.
- **`CLAUDE.md` (repo root):** Concise Claude Code entrypoint referencing `AGENTS.md` plus Claude-specific conventions (prefer `train ... --json` or the bundled MCP server, never print `.env` or `HF_TOKEN`).
- **Portable Agent Skill (`skills/model-training/SKILL.md`):** Follows the cross-harness `SKILL.md` standard (installable/symlinkable into `.claude/skills/`, `.cursor/skills/`, `.codex/skills/`, and Antigravity skill directories) providing step-by-step workflows for dataset curation, job submission, monitoring, failure recovery, and paired evaluation.
- **Local MCP Server (`uv run train mcp`):** Optional stdio MCP server exposing typed tools (`auth_status`, `list_recipes`, `validate_dataset`, `plan_job`, `submit_job`, `list_jobs`, `job_status`, `job_logs`, `cancel_job`, `export_job`, `score_predictions`). Works identically in Claude Code (`claude mcp add`), Codex (`~/.codex/config.toml`), Antigravity MCP config, and Cursor (`.cursor/mcp.json`).
- **Machine-Readable Contracts (`schemas/*.schema.json`):** Stable JSON schemas for `receipt.json`, `report.json`, and CLI `--json` responses so agents can parse and chain runs reliably.

---

## 6. Phased Implementation Plan

1. **Phase 1 — Package Scaffolding & Core Migration:** Create root [pyproject.toml](pyproject.toml) and `src/model_training/` layout; migrate and deduplicate the 5 kits from [importArtifacts/agent-practicum/kits/](importArtifacts/agent-practicum/kits/) into `recipes/` with declarative `recipe.yaml` manifests; migrate `evaluation.py` into `src/model_training/eval/`.
2. **Phase 2 — Auth, Run Store & Pluggable Backends:** Implement `core/auth.py` (env / `.env` `0600` / HF cache resolver + live permission & gated-model preflight), `state/store.py` (SQLite run index + atomic `receipt.json` + idempotency keys), `backends/hf_jobs.py` (quote, submit, list, inspect, logs, cancel, export), clean worker packaging (`peft_worker.py` + `trl_worker.py` option), `backends/local_smoke.py`, and refactored `backends/course.py`.
3. **Phase 3 — Unified Service Layer & Agent-Native CLI:** Build `service/training_service.py` and the full `typer` CLI (`src/model_training/cli/`) with `--json`, `--stdin`, layered `--help` examples, and exit codes. Verify with unit/integration tests against mocked `HfApi` and real offline `train smoke`.
4. **Phase 4 — FastAPI Server & Minimalist Localhost UI:** Implement loopback-only FastAPI REST + SSE API (`src/model_training/api/`) and the minimalist SPA (`src/model_training/web/`): Token Unlock flow with 1-click prefilled HF token link & live verification badges, Launch/Presets catalog with live cost quotes & CLI mirror snippet, Runs monitor with SSE live logs & cancel/export, Evaluate paired-report viewer, and Data/Smoke tab.
5. **Phase 5 — Cross-Agent Layer (Claude Code, Codex, Antigravity, Cursor):** Author `AGENTS.md`, `CLAUDE.md`, `skills/model-training/SKILL.md`, JSON schemas in `schemas/`, and the stdio MCP server (`src/model_training/mcp/`). Update [.gitignore](.gitignore) if needed for `runs/registry.db` and preserve clean Apache 2.0 `NOTICE` attribution while retiring duplicate `importArtifacts/` bundles.
6. **Phase 6 — Verification & End-to-End Tests:** Migrate and expand tests from [importArtifacts/agent-practicum/tests/test_v2.py](importArtifacts/agent-practicum/tests/test_v2.py) and [importArtifacts/agent-practicum/test_lab.py](importArtifacts/agent-practicum/test_lab.py) to cover auth precedence/redaction, idempotency, FastAPI endpoints + SSE, CLI `--json` contracts, MCP tool calls, and offline CPU smoke test.
7. **Phase 7 (Final Step) — Comprehensive `README.md` Overhaul:** Replace the 1-line root [README.md](README.md) with a complete, polished guide (detailed below).

---

## 7. Final Step: Proposed `README.md` Structure & Detailed HF Token Guide

The root [README.md](README.md) will be rewritten as an out-of-the-box onboarding and operations handbook containing:

- **Hero & 60-Second Quickstart:**
  - Prerequisites (`uv` installation on macOS/Linux/Windows, Python 3.10–3.12).
  - Free zero-spend offline check: `uv run train smoke`.
  - Launch the minimalist localhost UI: `uv run train ui` (opens `http://127.0.0.1:8420`).
- **Detailed Hugging Face Fine-Grained Access Token Guide:**
  - **Account prerequisites:** Explain that Hugging Face Jobs requires a paid HF plan (Pro, Team, or Enterprise) with billing/credits configured, and recommend setting an account spending limit in Hugging Face Billing settings before launching GPUs.
  - **Option A — 1-Click Prefilled Fine-Grained Token Link:** Provide the exact prefilled URL (users inspect the checkboxes and click *Create token*):
    `https://huggingface.co/settings/tokens/new?tokenType=fineGrained&displayName=model-training-local&ownUserPermissions=repo.content.read&ownUserPermissions=repo.write&ownUserPermissions=job.read&ownUserPermissions=job.write&ownUserPermissions=user.billing.read&canReadGatedRepos=true`
  - **Option B — Step-by-Step Manual Creation (Least Privilege):**
    - Navigate to `https://huggingface.co/settings/tokens` -> **+ Create new token** -> select **Fine-grained**.
    - Name the token (e.g., `model-training-local`).
    - Under **Repositories (User permissions)**: enable **Read access to contents of all repos under your personal namespace** (`repo.content.read`) and **Write access to contents/settings of all repos under your personal namespace** (`repo.write`) so jobs can create private datasets/models, stage UV scripts into your `jobs-artifacts` storage bucket, and push trained adapters (plus create private Spaces if running the Course workflow).
    - Under **Repositories (Public gated repos)**: enable **Read access to contents of all public gated repos you can access** (`canReadGatedRepos=true`), and explain how to visit gated model cards (e.g., `meta-llama/Llama-3.2-3B-Instruct`) to accept terms once on the Hub.
    - Under **Jobs / Compute**: enable **Read Jobs** (`job.read`) and **Write / Manage Jobs** (`job.write`) to launch, inspect, stream logs from, and cancel HF Jobs.
    - Under **Billing (Optional, recommended)**: enable **Read billing** (`user.billing.read`) for balance/status checks.
    - **What NOT to enable:** Explicitly note to leave Organization admin, Discussions/Posts (`discussion.write`, `post.write`), and Inference Endpoints unchecked unless needed.
    - **Org namespace note:** Explain how to add `orgs` + org-level `repo`/`job` permissions if running under a Team/Enterprise organization instead of a personal namespace.
  - **Connecting the token:** Paste once into the Localhost UI **Connect Hugging Face** modal (saved to gitignored `.env` with `0600` permissions), or run `uv run train auth set --stdin`, or export `HF_TOKEN` in your shell. Include rotation/revocation guidance.
- **Pre-Built Models & Demonstrative Use Cases:** Clear breakdown of Qwen3-1.7B (code AST), Nemotron Nano 4B (CRM tool-calling), Llama 3.2 3B (support routing), and LFM2.5 1.2B (local action extraction), including methods (LoRA / DPO / QLoRA / Course), default GPU flavors, typical cost/time ranges, and how to plug in custom JSONL/CSV datasets.
- **Localhost UI & Mirrored CLI Reference:** Side-by-side mapping of UI actions to exact `uv run train ...` commands (including `--json` mode).
- **Agentic Model Training Guide (Claude Code, Codex, Antigravity, Cursor):**
  - How each agent discovers `AGENTS.md` / `CLAUDE.md` and `skills/model-training/SKILL.md`.
  - Copy-pasteable MCP registration snippets (`uv run train mcp`) for Claude Code, Codex, Antigravity, and Cursor.
  - Example end-to-end agent prompts (e.g., validate dataset -> quote cost -> launch with budget cap & idempotency key -> wait/poll -> export & summarize paired gains/regressions).
- **Cost Safety, Security, Troubleshooting & Attribution:** Explain budget admission thresholds vs. hard billing caps, how to cancel jobs immediately (`train jobs cancel`), private-by-default artifact guarantees, common error fixes (401/403 token scope, gated model consent, OOM, timeout), and Apache 2.0 attribution to the Agent Practicum upstream artifacts.
