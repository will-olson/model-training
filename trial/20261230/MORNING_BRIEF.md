# Morning Brief — William's review packet

**Updated:** 2026-12-30 07:15 PT  
**Branch / PR:** `bots/data-run-20261230` — PR #1 https://github.com/will-olson/model-training/pull/1  
**Paid jobs submitted:** 0. No merges. No force pushes.

## One-screen summary

**P1 is the only launchable job.** Q1, Vespera support on Llama 3.2 3B, is READY on Feldy's `fa7bfa0` pin (`/workspace/mt-jobs/pinned-fa7bfa0`). It is waiting on your paid GO for the base eval, about $1.05. No paid command has been run.

**Full run: DO NOT SHIP.** The seven families below remain HOLD. A hold is not lifted by prompt rewording.

| Family | Hold | NZChiefy wording-normalized baseline on challenge | Notes |
|---|---|---:|---|
| kestrel_reconcile | HOLD | 0/300 = 0% locally | Challenge now has a quoted controlling advice and a later conflicting Advice line. Independent agreement 100%. Not lifted: auditor has not rechecked, and the change is still a prompt-level conflict. |
| vespera_doc_to_json | HOLD | 0/300 = 0% locally | Challenge keeps a conflicting earlier worksheet in a parenthetical the independent checker discards. Independent agreement 100%. Not lifted pending re-audit. |
| vespera_tools | HOLD | 300/300 = 100% | No redesign beat the normalized baseline without breaking independent agreement. Remains HOLD. |
| purchase_orders | HOLD | 0/60 = 0% locally | Challenge PDF and prompt print a superseded $1.00 total; payable total is merchandise + carriage + levy. Not lifted pending re-audit. |
| payroll_stubs | HOLD | 0/60 = 0% locally | Challenge prints a superseded net. Not lifted pending re-audit. |
| insurance_claims | HOLD | 0/60 = 0% locally | Challenge prints a superseded adjustment summary. Not lifted pending re-audit. |
| medical_billing | HOLD | 0/60 = 0% locally | Challenge prints a superseded totals line. Not lifted pending re-audit. |

Q2–Q5 are HOLD. Q6 is HOLD because there is no vision recipe.

`gold_gate --all` fails the seven held families. `QUALITY_REPORT.md` shows those seven as FAIL, not 20/20.

Direct `uv run train jobs plan` now refuses a dataset whose manifest is HOLD, because the shared planner checks the manifest. Q1 still plans. `generators.jobs_plan` does the same check before delegating.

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
