# Recipe Proposal: `internal-sdk-code` (Versioned Internal SDK Request Builder)

**Status:** Proposal only (does NOT modify `recipes/`)  
**Matched `/workspace/mt-run` data families (read-only):**
- `/workspace/mt-run/out/text/api_snippets` — 5,900 rows across 64 train / 32 selection / 32 challenge disjoint families (`cursor_paginated`, etc.; contract `v1.3.1-real`, `python` sandbox metric)

## Why Fine-Tuning Is Clearly Needed / Economical
- **Internal SDK drift:** Pretrained LLMs hallucinate deprecated method names, wrong pagination parameter names, or missing validation checks on private SDK versions.
- **Code-specialized Apache 2.0 base:** `qwen25-coder-7b` (`Qwen/Qwen2.5-Coder-7B-Instruct`) is pretrained on code and fits `l4x1` with QLoRA ($1.05 Quick / $6.30 Pilot) or `a100-large` with BF16 LoRA, giving a direct accuracy upgrade over general-purpose 7B models (`mistral`) on executable Python unit-test grading.

## Proposed Recipe Spec (for future `recipes/internal-sdk-code/recipe.yaml`)
```yaml
key: internal-sdk-code
name: Internal SDK code generation
domain: Engineering
task: Generate valid, self-contained Python functions conforming to a versioned internal SDK request contract.
default_model: qwen25-coder-7b
logo: task.svg
metric: python
goal: Pass sandboxed Python contract unit tests on held-out SDK resource/pattern families.
generation_limit: 256
presets:
  - id: qwen25-coder-7b-sdk-quick-qlora
    model_id: qwen25-coder-7b
    tier: quick
    template: chat
    method: qlora
    flavor: l4x1
    minutes: 30
    epochs: 2
    budget_usd: 5.0
  - id: qwen25-coder-7b-sdk-pilot-qlora
    model_id: qwen25-coder-7b
    tier: pilot
    template: chat
    method: qlora
    flavor: l4x1
    minutes: 180
    epochs: 2
    budget_usd: 15.0
  - id: qwen25-coder-7b-sdk-pilot-lora
    model_id: qwen25-coder-7b
    tier: pilot
    template: chat
    method: lora
    flavor: a100-large
    minutes: 120
    epochs: 2
    budget_usd: 20.0
```

## Step-0 Base-Model Eval (Go / No-Go FIRST)
- Evaluate base `Qwen/Qwen2.5-Coder-7B-Instruct` on `/workspace/mt-run/out/text/api_snippets/challenge.jsonl` using the repo's `python` code-sandbox grader.
- **GO to fine-tune:** Base unit-test pass rate < 0.85 on held-out SDK contract families.
- **Fine-tune pass line:** >= +10 pp pass-rate gain over base and >= 0.90 pass rate on held-out families with 0 syntax/import errors.

## Offline `uv run train jobs plan` Estimate (Verified)
```bash
uv run train jobs plan --recipe api-snippets --dataset recipes/api-snippets/data.jsonl --model qwen25-coder-7b --method qlora --flavor l4x1 --minutes 30 --budget 5.0 --json
```
- Verified offline quote: **$1.05 max** (`l4x1` @ $0.035/min × 30m, `plan_id: c07ead00ef7b...`). Pilot QLoRA (180m `l4x1`): **$6.30 max**; Pilot BF16 LoRA (120m `a100-large`): **$16.80 max** (ESTIMATEs from `FALLBACK_PER_MINUTE_USD`).
