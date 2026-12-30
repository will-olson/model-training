---
name: model-training
description: Plan, validate, launch, monitor, cancel, export, and evaluate open-source LLM fine-tuning jobs (LoRA, DPO, QLoRA, TRL SFT, and HF Training Agents Course) on Hugging Face Jobs using the `uv run train` CLI or `model-training` MCP server. Use whenever the user asks to train a model, fine-tune an adapter, validate a training dataset, inspect HF job logs/status, or score before/after model predictions.
---

# Model Training Skill

Operate this repository headlessly and safely across Claude Code, OpenAI Codex, Antigravity, and Cursor.

## Pre-Flight Checklist (Always Run First)

1. Check authentication and gated model access:
   ```bash
   uv run train auth status --json
   ```
   If `authenticated` is `false`, do NOT ask the user to paste their token into chat. Instruct them to either:
   - Run `uv run train ui` and paste the token into the **Connect HF Token** modal (which includes a 1-click prefilled fine-grained token link), or
   - Run `uv run train auth set --persist env` in a private terminal to save it for later processes. Without `--persist env`, `auth set` defaults to memory and its token disappears when the standalone command exits.
2. Inspect available pre-built models and presets:
   ```bash
   uv run train recipes list --trainable-only --json
   ```
3. Validate the dataset (bundled or user-supplied JSONL/CSV):
   ```bash
   uv run train data validate --recipe <key> [--dataset <path>] [--method lora|dpo|qlora] --json
   ```
   Fix any schema, split, duplicate, reference-target, or secret-pattern errors before quoting compute.

## Planning & Launching Paid Jobs

1. Always dry-run and quote first (zero spend):
   ```bash
   uv run train jobs plan --preset <preset_id> [--budget <usd>] [--minutes <m>] --json
   ```
2. Report to the user: `model_repo`, `flavor`, `minutes`, `quote.estimated_max_usd`, `quote.within_budget`, and any `warnings`.
3. Only after explicit user confirmation, submit with `--paid` and a unique `--idempotency-key`:
   ```bash
   uv run train jobs run --preset <preset_id> --paid --plan-id PLAN_ID --idempotency-key <unique-slug> --json
   ```
4. Return `run_id`, `job_id`, `job_url`, `output_url`, and `receipt_path`.

## Monitoring, Recovery & Export

- Check live status: `uv run train jobs status <run_id> --json`
- Tail redacted logs: `uv run train jobs logs <run_id> --tail 100 --json`
- Cancel immediately: `uv run train jobs cancel <run_id> --yes --json`
- Export completed run (verifies SHA/config integrity): `uv run train jobs export <run_id> --json`
- Inspect `runs/<run_id>/adapter/report.json` and report baseline vs. candidate score, 95% bootstrap interval, improved/tied/regressed counts, and any regressed (`[1, 0]`) row IDs.

## Zero-Spend Local Verification

Run the offline miniature Qwen3 CPU smoke test to verify dependencies and worker bundling without a token:
```bash
uv run train smoke --json
```

## Stanford lecture jobs

Stanford mode is separate from Quick mode. Import the pinned lectures, check the drafted cards, and treat results as AI-drafted until the locked cards are reviewed:
```bash
uv run train stanford import --json
uv run train stanford build --json
uv run train stanford check --json
uv run train stanford review --json
```
Do not submit a paid Stanford job without a live quote and explicit approval. Adapters trained on the lecture excerpts are labelled non-commercial.
