# AGENTS.md — Cross-Agent Operating Manual

This repository is an out-of-the-box open-source model training platform with a minimalist localhost UI (`uv run train ui`), an agent-native CLI (`uv run train ...`), and an optional stdio MCP server (`uv run train mcp`).

It is designed to be operated reliably by **Claude Code**, **OpenAI Codex**, **Antigravity**, **Cursor**, and any shell- or MCP-capable coding agent.

## Non-Negotiable Safety Rules

1. **Never read, echo, print, or commit `HF_TOKEN` or `.env`.** Authentication is handled automatically by `train` (precedence: process-memory override -> `HF_TOKEN` env var -> gitignored `.env` (`0600`) -> `~/.cache/huggingface/token`). `train auth set` defaults to memory only: a standalone command's token disappears when it exits. For a credential explicitly saved for later processes, use `train auth set --persist env` in a private terminal, or inject a secret through the environment.
2. **Never submit paid GPU compute without explicit user approval.** Always run `uv run train jobs plan ... --json` first and report the quoted max USD cost, hardware flavor, timeout, and model repo to the user before passing `--paid`.
3. **Always pass `--idempotency-key <unique-slug>` on `jobs run --paid`** so retries never spawn duplicate paid Hugging Face Jobs.
4. **Keep artifacts private by default.** The platform verifies private dataset and model Hub repos before uploading data or launching training.

## Standard Agent Workflow (CLI-First with `--json`)

Every CLI command supports `--json` for structured machine output on `stdout` and actionable diagnostics on `stderr`.

```bash
# 1. Verify authentication, HF Jobs reachability, and gated model consent
uv run train auth status --json

# 2. Discover pre-built models and job presets
uv run train recipes list --trainable-only --json
uv run train recipes list --model qwen-small --size quick --json

# 3. Validate bundled or custom JSONL/CSV dataset before spending GPU time
uv run train data validate --recipe nemotron --method lora --json
uv run train data validate --recipe llama --dataset path/to/data.jsonl --method dpo --json

# 4. Preview cost quote and exact job plan (zero spend)
uv run train jobs plan --preset nemotron-lora-crm --budget 5 --json

# 5. Submit paid job (ONLY after user confirms budget & scope)
uv run train jobs run --preset nemotron-lora-crm --budget 5 --paid --plan-id PLAN_ID --idempotency-key crm-pilot-01 --json

# 6. Monitor asynchronously (prefer status/logs over tight polling loops)
uv run train jobs status <run_id> --json
uv run train jobs logs <run_id> --tail 100 --json
uv run train jobs wait <run_id> --poll 30 --json

# 7. Cancel immediately if misconfigured or user requests stop
uv run train jobs cancel <run_id> --yes --json

# 8. Export SHA-verified adapter & paired evaluation report
uv run train jobs export <run_id> --json

# 9. Run offline evaluation or free local CPU smoke check
uv run train eval score nemotron examples/after.json --baseline examples/before.json --json
uv run train smoke --json

# FineTune v1.3 seven-task catalog (CLI/UI/API/MCP share one contract)
uv run finetune list --json
uv run finetune show lecture-advisor --model mistral --json
uv run finetune quote lecture-advisor --model mistral --tier quick --json
uv run finetune evaluate lecture-advisor --model ergo --json

# Warm-start lecture-advisor from a compatible private LoRA adapter
uv run finetune run lecture-advisor --model mistral \
  --init-adapter will-olson/mt-clause-extract-461826afde --tier quick

# Stanford lecture jobs (AI-drafted until locked cards are reviewed)
uv run train stanford import --json
uv run train stanford build --json
uv run train stanford check --json
uv run train stanford review --json
```

## Optional MCP Mode

If your harness supports MCP, register the local stdio server:
- Command: `uv`
- Args: `["run", "train", "mcp"]`
- Working directory: repository root

MCP tools include `auth_status`, `list_recipes`, `validate_dataset`, `plan_job`, `submit_job`, `list_jobs`, `job_status`, `job_logs`, `cancel_job`, `export_job`, `score_predictions`, `task_select_baseline`, `task_locked_score`, and `run_smoke`. The seven-task tools use a separately frozen manifest hash and supplied prediction files. A pilot pass also needs the selection report from `task_select_baseline`; supplied predictions still do not verify provenance.

## Repository Map

- `recipes/<key>/recipe.yaml` — Declarative model and workflow presets, including Quick and Pilot tiers; Inkling is evaluation-only. Model profiles can also live in `catalog/models/`. Stanford lecture jobs use `collection: stanford` and stay out of Quick mode.
- `recipes/stanford-cards/` — AI-drafted lecture cards, correction list, licence and data card. The full transcript corpus stays in gitignored `data/stanford/`.
- `src/model_training/service/training_service.py` — Shared business logic backing CLI, FastAPI UI, and MCP.
- `src/model_training/backends/` — `hf_jobs.py`, `course.py`, `local_smoke.py`, and PEP 723 workers (`peft_worker.py`, `trl_worker.py`).
- `src/model_training/eval/` — Reference graders, bounded SQL/formula execution, dataset validation, and paired scoring.
- `schemas/` — JSON Schemas for recipes, receipts, and paired reports.
- `runs/` — Gitignored local SQLite registry (`runs/registry.db`) and per-run receipts, exported adapters, and reports.

## Testing

```bash
uv run --extra dev pytest -v
```
