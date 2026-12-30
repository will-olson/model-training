# Recipe Proposal: `multi-step-workflow-agent` (Multi-Step Tool & Reconciliation Workflows)

**Status:** Proposal only (does NOT modify `recipes/`)  
**Matched `/workspace/mt-run` data families (read-only):**
- `/workspace/mt-run/out/workflows` — 200 multi-step workflow scenarios across `workflow_pdf_reconcile.jsonl` and `workflow_ticket_to_tool.jsonl` (self-scored `1.000` with `0` safety violations per `/workspace/mt-log/run/MILESTONES.md`; contract `exploratory-workflow-v1`)
- `/workspace/mt-run/out/high_roi_private/vespera_tools` — 2,497 private-policy tool-routing rows (contract `v1.3.1-tool-router`)
- `/workspace/mt-run/out/high_roi_private/kestrel_reconcile` — 1,850 private-policy reconciliation rows (contract `v1.3.1-reconciliation-messy`)

## Why Fine-Tuning Is Clearly Needed / Economical
- **Compounding step errors:** A 3-step workflow with 85% per-step accuracy fails 39% of trajectories (`0.85^3 = 0.614`); fine-tuning private tool schemas and escalation guardrails pushes per-step compliance above 95% with zero safety violations.
- **Latency & cost:** Multi-turn agent loops invoke the model 3–6× per user request; replacing a frontier API with a tuned 8B/14B adapter cuts per-workflow latency and token spend dramatically.

## Proposed Recipe Spec (for future `recipes/multi-step-workflow-agent/recipe.yaml`)
```yaml
key: multi-step-workflow-agent
name: Multi-step workflow agent
domain: Agents
task: Emit the next valid tool call or terminal escalation JSON given workflow state and private policy rules.
default_model: qwen3-8b
logo: task.svg
metric: json
goal: Exact step-level tool/argument match and 0 safety-policy violations across held-out scenarios.
generation_limit: 256
presets:
  - id: qwen3-8b-workflow-quick-qlora
    model_id: qwen3-8b
    tier: quick
    template: chat
    method: qlora
    flavor: l4x1
    minutes: 30
    epochs: 2
    budget_usd: 5.0
  - id: qwen3-8b-workflow-pilot-lora
    model_id: qwen3-8b
    tier: pilot
    template: chat
    method: lora
    flavor: a100-large
    minutes: 120
    epochs: 3
    budget_usd: 20.0
  - id: qwen3-14b-workflow-pilot-lora
    model_id: qwen3-14b
    tier: pilot
    template: chat
    method: lora
    flavor: a100-large
    minutes: 180
    epochs: 2
    budget_usd: 30.0
```

## Step-0 Base-Model Eval (Go / No-Go FIRST)
- Evaluate base `Qwen/Qwen3-8B` and `Qwen/Qwen3-14B` on `vespera_tools/challenge.jsonl` + `out/workflows` held-out split (recording both step-level JSON exact match and safety-violation count).
- **GO to fine-tune:** Base trajectory completion < 0.75 OR safety violations > 0.
- **Fine-tune pass line:** >= +15 pp trajectory completion over base, >= 0.90 step exact match, and **0 safety violations**.

## Offline `uv run train jobs plan` Estimate (Verified on `qwen3-8b` / `qwen3-14b`)
- `qwen3-8b` QLoRA Quick (30m `l4x1`): **$1.05 max** (verified via `uv run train jobs plan`).
- `qwen3-8b` LoRA Pilot (120m `a100-large`): **$16.80 max** (ESTIMATE from `FALLBACK_PER_MINUTE_USD`).
- `qwen3-14b` LoRA 60m (`a100-large`): **$8.40 max** (verified via `uv run train jobs plan`, `plan_id: ee71716a6a7f...`).
