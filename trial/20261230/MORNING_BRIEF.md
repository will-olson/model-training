# Morning Brief — William's review packet

**Updated:** 2026-12-30 06:00 PT  
**Branch / PR:** `bots/data-run-20261230` — PR #1 https://github.com/will-olson/model-training/pull/1  
**Baseline for this continuation:** `3ce5867`  
**Paid jobs submitted:** 0. No merges. No force pushes.

## One-screen summary

First-party gold gate `uv run --with-requirements generators/requirements.txt python -m generators.gold_gate --all` passes **20/20** families, including NZChiefy independent re-derivation at **100%** where a checker is registered, and multimodal grounding/uniqueness at **100%**.

That PASS is not the same as NZChiefy's ship verdict. At `3ce5867` the auditor verdict is **DO NOT SHIP**, and the >=70% bar on strong spec-derived parsers stays in force until you decide otherwise.

On the current uncommitted data:

| Auditor item | At 3ce5867 | Now | Status |
|---|---:|---:|---|
| BLOCKER-002 kestrel strong spec solver | 100% | 100% | OPEN |
| BLOCKER-003 doc strong spec regex | 100% | 100% | OPEN |
| BLOCKER-004 tools strong spec heuristic | 100% | 100% (naive regex now 16.7%) | OPEN |
| NEW-A support keyword, vespera_support | 99.2% | **16.0%** | auditor confirmed RESOLVED at `452cb30` |
| NEW-A support keyword, support_escalation | 99.5% | **15.0%** | auditor confirmed RESOLVED at `452cb30` |
| NEW-B regex extraction, 4 new doc types | 100% | 100% | OPEN |
| NEW-C shipping prompt truncation | 45/60 challenge | **0/60**, anchors 0/60 | auditor confirmed RESOLVED at `452cb30` |

The remaining 100% scores are correct spec solvers or field extractors. Driving them under 70% would mean making the label unrecoverable from the spec, which conflicts with the >=98% independent re-derivation requirement and with keeping labels true. Those families stay **HOLD** pending your decision on the spec-parser bar.

Scaling (Pilot x2-3) was **not** started. Determinism was checked by regenerating the migrated private/support families and wave-3 docs twice: train_eval and challenge SHA-256s matched across both regenerations.

Support caveat: NZChiefy's independent support checker only checks that the target tuple is in the policy enum. It does not re-read the prompt. Prompt-to-label consistency was checked against provenance `rule_id`: 0 mismatches on train_eval and challenge for both support families.

## Suggested merge order (PRs #1-#5)

You are the only merge authority. Suggested order:

1. **PR #5** roadmap (`bots/roadmap-20261230`, `bbc33db`) — planning doc, review first.
2. **PR #2** independent audit tooling (`bots/audit-20261230`, `9f412f4`) — so the checker/baseline API is on main before judging data.
3. **PR #4** new model profiles (`bots/models-growth-20261230`, `3e0d2d0`) — roadmap says merge #4 before new-model trios.
4. **PR #1** this corpus (`bots/data-run-20261230`, currently pushed `3ce5867`; later milestone commits will move the SHA). Do not merge until you decide the spec-parser bar and name the exact SHA.
5. **PR #3** Feldy job candidates (`bots/jobs-20261230`, `342c12c`) — after #1, because the queue statuses changed.

PR #6 (VLM path, `9b23cf3`) is outside #1-#5 and stays separate. VLM jobs remain HOLD.

## READY jobs

Only one queued job is READY under both the first-party gate and the auditor bar currently in force. Submitting it is still a paid command and needs your GO.

### Q1 — Vespera private support, Llama 3.2 3B

- Preset: `llama-support-escalation-quick`
- Offline estimated max: **$1.05**
- Dataset: `out/high_roi_private/vespera_support/quick_matched.jsonl`
- Challenge: `out/high_roi_private/vespera_support/challenge.jsonl`
- Pass line: first-party shortcuts <70%, independent agreement >=98%, auditor keyword baseline <70%. Current keyword baseline **16.0%**.
- Validate: `uv run train data validate --recipe support-escalation --dataset out/high_roi_private/vespera_support/quick_matched.jsonl --method lora --json`
- Offline plan: `uv run train jobs plan --preset llama-support-escalation-quick --dataset out/high_roi_private/vespera_support/quick_matched.jsonl --json`
- Offline score after local base inference: `uv run train eval score llama <base_predictions.json> --dataset out/high_roi_private/vespera_support/challenge.jsonl --json`
- Submit, only with your GO: `uv run train jobs run --preset llama-support-escalation-quick --dataset out/high_roi_private/vespera_support/quick_matched.jsonl`

## HOLD

| Job | Cost if later approved | Why HOLD |
|---|---:|---|
| Q2 vespera_doc_to_json, Qwen3-0.6B, `qwen-small-doc-to-json-quick` | $1.05 | BLOCKER-003 strong spec regex 100% |
| Q3 vespera_tools, Nemotron Nano 4B, `nemotron-tool-router-quick` | $6.30 | BLOCKER-004 strong spec heuristic 100% |
| Q4 kestrel_reconcile, Mistral 7B, `mistral-reconciliation-messy-quick` | $6.30 | BLOCKER-002 strong spec solver 100% |
| Q5 insurance claims, Qwen3-0.6B, `qwen-small-doc-to-json-quick` | $1.05 | NEW-B regex extraction 100% |
| Q6 VLM scanned docs | n/a | No VLM recipe in v1.3.1; causal_lm only |

Also HOLD for scaling: purchase_orders, payroll_stubs, medical_billing, for the same NEW-B reason. support_escalation is not a queued paid job; its keyword baseline is now 15.0%.

## Decision needed

Please say whether a correct spec-derived solver or regex extractor is subject to the same >=70% shortcut bar as retrieval and naive baselines. Until then those families stay HOLD, and volume is not scaled.

## Inventory and tool_router

- `INVENTORY.csv` PDF/PNG counts now match files on disk. Workflow scenarios are listed as 1,200.
- `tool_router` typo noise is disabled in `generators/tools/generate.py`. Regenerating twice reproduced the same train_eval and challenge SHA-256s, and the manifest hashes match disk. Family gate still PASS (nn-3g 54.4%).

## Auditor re-audit at `452cb30`

NZChiefy confirmed NEW-A, NEW-C, and DEFECT-01 resolved. Verdict remains DO NOT SHIP because BLOCKER-002, BLOCKER-003, BLOCKER-004, and NEW-B are still 100% on the strong spec/regex baselines. The workflows sample hash mismatch noted by the auditor is corrected in this commit.
