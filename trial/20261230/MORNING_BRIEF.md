# Morning Brief — William's review packet

**Updated:** 2026-12-30 07:17 PT  
**Branch / PR:** `bots/data-run-20261230` — PR #1 https://github.com/will-olson/model-training/pull/1  
**Paid jobs submitted:** 0. No merges. No force pushes.

## One-screen summary

**P1 is the only launchable job.** Q1, Vespera support on Llama 3.2 3B, is READY on Feldy's `fa7bfa0` pin (`/workspace/mt-jobs/pinned-fa7bfa0`). It is waiting on your paid GO for the base eval, about $1.05. No paid command has been run.

**Full run: DO NOT SHIP.** Q2–Q5 and the seven families below remain HOLD. No hold was lifted.

NZChiefy's re-audit of `66bbd7f` is authoritative. It scored the earlier conflict redesign at **100%** with fresh wording normalization and a conflict-pattern shortcut. The earlier local `normalized_b9f6f25.py` 0% did not count, because that script had not been updated for the conflict wording.

| Family | Hold | NZChiefy audit of 66bbd7f | Local conflict-pattern shortcut now | Notes |
|---|---|---:|---:|---|
| kestrel_reconcile | HOLD | 300/300 = 100% | 300/300 = 100% | Quoted "controlling advice" still states which span wins. Not redesigned further. |
| vespera_doc_to_json | HOLD | 300/300 = 100% | 300/300 = 100% | Later worksheet is still marked "ignore closed prior batch". Not redesigned further. |
| vespera_tools | HOLD | 300/300 = 100% | 300/300 = 100% | No redesign kept independent agreement and got under 70%. |
| purchase_orders | HOLD | 60/60 = 100% | 0/60 = 0% | Challenge merchandise now disagrees with qty × unit price line extensions. The stated "superseded quote" sentence was removed. Grounding 100%. Hold stays until NZChiefy rechecks. |
| payroll_stubs | HOLD | 60/60 = 100% | 0/60 = 0% | Printed wages disagree with hours × rate. The stated resolution sentence was removed. Grounding 100%. Hold stays until NZChiefy rechecks. |
| insurance_claims | HOLD | 60/60 = 100% | 0/60 = 0% | A repeated ITEM row conflicts with counting each item once. The stated resolution sentence was removed. Grounding 100%. Hold stays until NZChiefy rechecks. |
| medical_billing | HOLD | 60/60 = 100% | 0/60 = 0% | Printed insurer-owed column is $1.00 and disagrees with allowed minus copay. The stated resolution sentence was removed. Grounding 100%. Hold stays until NZChiefy rechecks. |

Q6 is HOLD because there is no vision recipe.

`gold_gate --all` fails the seven held families: 13/20 PASS. `QUALITY_REPORT.md` shows those seven as FAIL.

Direct `uv run train jobs plan` and the unpaid `train jobs run` preview refuse a dataset whose manifest is HOLD. Q1 still plans. `generators.jobs_plan` does the same check.

`pinned_p1_snapshot` is `fa7bfa05154ad6d0cf1f222a155cf958a904784e`.

## Suggested merge order (PRs #1-#6)

You are the only merge authority. Suggested order:

1. **PR #5** roadmap.
2. **PR #2** independent audit tooling.
3. **PR #4** new model profiles.
4. **PR #1** this corpus. Merge only a SHA you name.
5. **PR #3** Feldy jobs, after #1.
6. **PR #6** VLM path. Q6 stays HOLD.

## Decision still open

Strict remains the default strong-baseline bar. `--bar relaxed` is report-only.
