# Recipe Proposal: `private-policy-support` (Internal Policy Support Routing & Escalation)

**Status:** Proposal only (does NOT modify `recipes/`)  
**Matched `/workspace/mt-run` data families (read-only):**
- `/workspace/mt-run/out/high_roi_private/vespera_support` — 2,500 synthetic internal-policy rows (`Vespera Support Policy v2.0`, `Account`, `Compliance`, `EventCode` → strict JSON `{queue, escalation, reason_code}`; contract `v1.3.1-support-escalation`)
- `/workspace/mt-run/out/text/support_escalation` — 5,900 base support-escalation rows (contract `v1.3.1-real`)

## Why Fine-Tuning Is Clearly Needed / Economical
- **Private non-public rules:** `Vespera Support Policy v2.0` maps internal event codes (`EVT_KEY_ROT`, compliance tiers, account prefixes) to mandatory escalation queues that no pretrained model knows from pretraining.
- **Eliminates prompt bloat & gating:** Unlike the current `support-escalation` default (`llama`, gated Llama 3.2 3B with Meta Community License), `qwen3-4b` and `qwen3-8b` are **Apache 2.0 and ungated**, fitting `l4x1` at $1.05 Quick / $6.30 Pilot.

## Proposed Recipe Spec (for future `recipes/private-policy-support/recipe.yaml`)
```yaml
key: private-policy-support
name: Private-policy support routing
domain: Customer support
task: Route and escalate tickets under an internal versioned policy spec into strict JSON {queue, escalation, reason_code}.
default_model: qwen3-8b
logo: task.svg
metric: json
goal: Exact queue + escalation + reason_code match with 0 critical-miss escalations.
generation_limit: 128
presets:
  - id: qwen3-4b-private-support-quick
    model_id: qwen3-4b
    tier: quick
    template: chat
    method: lora
    flavor: l4x1
    minutes: 30
    epochs: 2
    budget_usd: 5.0
  - id: qwen3-8b-private-support-quick-qlora
    model_id: qwen3-8b
    tier: quick
    template: chat
    method: qlora
    flavor: l4x1
    minutes: 30
    epochs: 2
    budget_usd: 5.0
  - id: qwen3-8b-private-support-pilot-qlora
    model_id: qwen3-8b
    tier: pilot
    template: chat
    method: qlora
    flavor: l4x1
    minutes: 180
    epochs: 2
    budget_usd: 15.0
```

## Step-0 Base-Model Eval (Go / No-Go FIRST)
- Evaluate base `Qwen/Qwen3-4B` and `Qwen/Qwen3-8B` on `vespera_support/challenge.jsonl` WITHOUT stuffing the full policy manual into the prompt (and optionally compare against a prompted baseline for economics).
- **GO to fine-tune:** Base exact JSON < 0.70 OR critical-miss escalation rate > 0.02.
- **Fine-tune pass line:** >= 0.90 joint `{queue, escalation, reason_code}` exact match AND **0 critical-miss escalations** on held-out challenge set.

## Offline `uv run train jobs plan` Estimate (Verified)
```bash
uv run train jobs plan --recipe support-escalation --dataset recipes/support-escalation/data.jsonl --model qwen3-8b --method qlora --flavor l4x1 --minutes 30 --budget 5.0 --json
```
- Verified offline quote: **$1.05 max** (`l4x1` @ $0.035/min × 30m, `plan_id: 6978a196b35b...`). Pilot (180m `l4x1` QLoRA): **$6.30 max** (ESTIMATE from `FALLBACK_PER_MINUTE_USD`).
