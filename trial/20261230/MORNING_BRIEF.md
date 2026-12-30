# Morning Brief — William's review packet

**Updated:** 2026-12-30 06:40 PT  
**Branch / PR:** `bots/data-run-20261230` — PR #1 https://github.com/will-olson/model-training/pull/1  
**Delta baseline:** `e567209`  
**Paid jobs submitted:** 0. No merges. No force pushes.

## One-screen summary

Strict gold gate is the default: `uv run --with-requirements generators/requirements.txt python -m generators.gold_gate --all`. NZChiefy strong baselines at or above 70% now fail the family. `--bar relaxed` reports those scores without failing. **20/20 PASS on the strict bar against the original strong baselines.** NZChiefy's re-audit at `fa7bfa0` says that pass is not a ship verdict: simple surface normalization restores 100% on the seven previously blocked families. Those families are HOLD again. Verdict at `fa7bfa0`: DO NOT SHIP.

| Family | Strong baseline on challenge now | At e567209 |
|---|---:|---:|
| kestrel_reconcile | 0.0% | 100% |
| vespera_doc_to_json | 0.0% | 100% |
| vespera_tools | 66.7% | 100% |
| purchase_orders | 0.0% | 100% |
| payroll_stubs | 0.0% | 100% |
| insurance_claims | 0.0% | 100% |
| medical_billing | 0.0% | 100% |
| vespera_support keyword, challenge | 16.0% | 99.2% at 3ce5867; already 16% by 452cb30 |
| support_escalation keyword, challenge | 15.0% | 99.5% at 3ce5867; already 15% by 452cb30 |
| support train keyword | 53.9% / 53.9% | about 98% |

Grounding and uniqueness remain 100%. Independent agreement remains 100%. Two regenerations matched challenge SHA-256s.

QUEUE-001 is fixed with `generators.base_eval`. NZChiefy re-verified that scorer at `07caf56`. The scorer now also treats JSON `true` and `1` as different.

The challenge changes are held-out surface changes: unquoted `Remittance:` labels, `dd/mm/yyyy` dates, week and word-number audit horizons, and relabeled multimodal total fields. They defeat the current strong parsers. They are not a claim that every future parser will stay below 70%. Multimodal PDFs were not re-rendered; the scored prompt text carries the relabeled fields.

## Suggested merge order (PRs #1-#6)

You are the only merge authority. Suggested order:

1. **PR #5** roadmap (`bbc33db`).
2. **PR #2** independent audit tooling (`b5fd7d1`).
3. **PR #4** new model profiles (`3e0d2d0`).
4. **PR #1** this corpus. Current pushed head before this milestone is `07caf56`. Merge only a SHA you name.
5. **PR #3** Feldy jobs (`b36ea0b`), after #1 because queue commands changed.
6. **PR #6** VLM path (`9b23cf3`), separate. VLM jobs stay HOLD.

## READY jobs

Pass line: strict gold gate, including strong baseline < 70%, independent agreement >= 98%, grounding/uniqueness 100%. Dry-run scores oracle targets and does not run the base model. Paid submit still needs your GO.

### Q1 — Vespera support, Llama 3.2 3B, $1.05
- Dry-run: `uv run --with-requirements generators/requirements.txt python -m generators.base_eval --task support-escalation --dataset out/high_roi_private/vespera_support/challenge.jsonl --model meta-llama/Llama-3.2-3B-Instruct --dry-run --json`
- Validate: `uv run train data validate --recipe support-escalation --dataset out/high_roi_private/vespera_support/quick_matched.jsonl --method lora --json`
- Offline plan: `uv run train jobs plan --preset llama-support-escalation-quick --dataset out/high_roi_private/vespera_support/quick_matched.jsonl --json`

Q2–Q5 were READY in `fa7bfa0` and are HOLD after the `fa7bfa0` re-audit. Their commands remain listed for offline validation only.

### Q2 — Vespera doc-to-json, Qwen3-0.6B, $1.05 — HOLD
- Dry-run: `uv run --with-requirements generators/requirements.txt python -m generators.base_eval --task doc-to-json --dataset out/high_roi_private/vespera_doc_to_json/challenge.jsonl --model Qwen/Qwen3-0.6B --dry-run --json`
- Validate: `uv run train data validate --recipe doc-to-json --dataset out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --method lora --json`
- Offline plan: `uv run train jobs plan --preset qwen-small-doc-to-json-quick --dataset out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl --json`

### Q3 — HOLD — Vespera tools, Nemotron Nano 4B, $6.30
- Model id: `nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1`
- Dry-run: `uv run --with-requirements generators/requirements.txt python -m generators.base_eval --task tool-router --dataset out/high_roi_private/vespera_tools/challenge.jsonl --model nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1 --dry-run --json`
- Validate: `uv run train data validate --recipe tool-router --dataset out/high_roi_private/vespera_tools/quick_matched.jsonl --method lora --json`
- Offline plan: `uv run train jobs plan --preset nemotron-tool-router-quick --dataset out/high_roi_private/vespera_tools/quick_matched.jsonl --json`

### Q4 — HOLD — Kestrel reconcile, Mistral 7B, $6.30
- Dry-run: `uv run --with-requirements generators/requirements.txt python -m generators.base_eval --task reconciliation-messy --dataset out/high_roi_private/kestrel_reconcile/challenge.jsonl --model mistralai/Mistral-7B-Instruct-v0.3 --dry-run --json`
- Validate: `uv run train data validate --recipe reconciliation-messy --dataset out/high_roi_private/kestrel_reconcile/quick_matched.jsonl --method lora --json`
- Offline plan: `uv run train jobs plan --preset mistral-reconciliation-messy-quick --dataset out/high_roi_private/kestrel_reconcile/quick_matched.jsonl --json`

### Q5 — HOLD — Insurance claims, Qwen3-0.6B, $1.05
- Dry-run: `uv run --with-requirements generators/requirements.txt python -m generators.base_eval --task doc-to-json --dataset out/multimodal/insurance_claims/challenge.jsonl --model Qwen/Qwen3-0.6B --dry-run --json`
- Validate: `uv run train data validate --recipe doc-to-json --dataset out/multimodal/insurance_claims/train_eval.jsonl --method lora --json`
- Offline plan: `uv run train jobs plan --preset qwen-small-doc-to-json-quick --dataset out/multimodal/insurance_claims/train_eval.jsonl --json`

## HOLD

| Job | Why |
|---|---|
| Q2 doc-to-json | Surface-normalized strong regex is 100% at `fa7bfa0`. |
| Q3 tools | Surface-normalized strong phrase baseline is 100% at `fa7bfa0`. |
| Q4 kestrel | Surface-normalized strong solver is 100% at `fa7bfa0`. |
| Q5 insurance claims | Surface-normalized regex extraction is 100% at `fa7bfa0`. |
| Q6 VLM scanned docs | No VLM recipe in v1.3.1; causal_lm only. |
| QUEUE-002 | Base inference is planned offline by `generators.base_infer`; no predictions are generated and no job is submitted. |

## Decision still open

Strict is the default gate. `--bar relaxed` exists if you choose to treat strong spec parsers as report-only.
