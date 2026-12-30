# Morning Brief — William's review packet

**Updated:** 2026-12-30 07:05 PT  
**Branch / PR:** `bots/data-run-20261230` — PR #1 https://github.com/will-olson/model-training/pull/1  
**Delta baseline:** `e567209`  
**Paid jobs submitted:** 0. No merges. No force pushes.

## One-screen summary

NZChiefy's re-audit of `820a144` says Q1 alone is SHIP-OK against `/workspace/mt-jobs/pinned-fa7bfa0`, and QUEUE-002 is resolved for offline planning. The full run is DO NOT SHIP because a fresh reconstructed baseline scored 100% on the seven previously blocked families. Q2–Q5 had been marked READY locally; they are HOLD again.

After that audit, challenge data was changed again so the reconstructed baseline in `generators/audit_independent/reconstructed_baselines.py` scores:

| Family | Reconstructed baseline, challenge | Independent / multimodal agreement | Manifest |
|---|---:|---:|---|
| kestrel_reconcile | 0/300 = 0% | 100% | hold_pending_reaudit |
| vespera_doc_to_json | 0/300 = 0% | 100% | hold_pending_reaudit |
| vespera_tools | 163/300 = 54.3% | 100% | hold_pending_reaudit |
| purchase_orders | 0/60 = 0% | 100% | hold_pending_reaudit |
| payroll_stubs | 0/60 = 0% | 100% | hold_pending_reaudit |
| insurance_claims | 0/60 = 0% | 100% | hold_pending_reaudit |
| medical_billing | 0/60 = 0% | 100% | hold_pending_reaudit |

These are local measurements. NZChiefy has not re-audited this later data.

`gold_gate` now fails a family whose manifest eligibility starts with `hold` or `ineligible`. With the seven holds recorded, the gate is 13/20 PASS and 7 HOLD failures. The training CLI is under `src/`, which this run does not edit, so it still does not reject a held family.

Support train keyword baseline remains 53.9%. Challenge keyword baseline remains 16.0% / 15.0%.

## Suggested merge order (PRs #1-#6)

You are the only merge authority. Suggested order:

1. **PR #5** roadmap (`bbc33db`).
2. **PR #2** independent audit tooling (`b5fd7d1`).
3. **PR #4** new model profiles (`3e0d2d0`).
4. **PR #1** this corpus. Merge only a SHA you name.
5. **PR #3** Feldy jobs (`b36ea0b`), after #1 because queue commands changed.
6. **PR #6** VLM path (`9b23cf3`), separate. VLM jobs stay HOLD.

## Queue

| Job | Status |
|---|---|
| Q1 Vespera support, Llama 3.2 3B | READY. Data matches pinned-fa7bfa0. Paid submit needs your GO. |
| Q2 doc-to-json | HOLD pending NZChiefy re-audit |
| Q3 tools | HOLD pending NZChiefy re-audit |
| Q4 kestrel | HOLD pending NZChiefy re-audit |
| Q5 insurance claims | HOLD pending NZChiefy re-audit |
| Q6 VLM | HOLD, no vision recipe |

## Decision still open

Strict is the default gate. `--bar relaxed` exists if you choose to treat strong spec parsers as report-only.

P1 pin recorded now is Feldy's `fa7bfa0` re-pin. The earlier `07caf56` pin is kept as `earlier_p1_snapshot`.
