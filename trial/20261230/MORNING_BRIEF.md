# Morning Brief — William's review packet

**Updated:** 2026-12-30 07:10 PT  
**Branch / PR:** `bots/data-run-20261230` — PR #1 https://github.com/will-olson/model-training/pull/1  
**Delta baseline:** `e567209`  
**Paid jobs submitted:** 0. No merges. No force pushes.

## One-screen summary

**P1 is the only launchable job.** Q1, Vespera support on Llama 3.2 3B, is READY on the `fa7bfa0` pin (`/workspace/mt-jobs/pinned-fa7bfa0`). It is waiting on your paid GO for the base eval, about $1.05. QUEUE-002 is resolved for offline planning. No paid command has been run.

**Full run: DO NOT SHIP.** Seven families stay HOLD because NZChiefy's prompt-only reconstruction still derives the challenge targets. Wording-only baseline drops do not count.

| Family | Queue | Manifest | NZChiefy fresh normalized baseline at b9f6f25 | Gate |
|---|---|---|---:|---|
| vespera_support | Q1 READY | not held | n/a | PASS |
| kestrel_reconcile | Q4 HOLD | HOLD | 300/300 = 100% | FAIL (HOLD) |
| vespera_doc_to_json | Q2 HOLD | HOLD | 300/300 = 100% | FAIL (HOLD) |
| vespera_tools | Q3 HOLD | HOLD | 300/300 = 100% | FAIL (HOLD) |
| insurance_claims | Q5 HOLD | HOLD | 60/60 = 100% | FAIL (HOLD) |
| purchase_orders | not queued | HOLD | 60/60 = 100% | FAIL (HOLD) |
| payroll_stubs | not queued | HOLD | 60/60 = 100% | FAIL (HOLD) |
| medical_billing | not queued | HOLD | 60/60 = 100% | FAIL (HOLD) |
| Q6 VLM | HOLD | — | — | no vision recipe |

`gold_gate --all` fails the seven held families, and `QUALITY_REPORT.md` shows them as FAIL. The queue step-2 planner is `python -m generators.jobs_plan`, which refuses HOLD datasets with exit 2 and still plans Q1. The underlying `train jobs plan` CLI lives in `src/`, which this run does not modify, so calling that CLI directly still plans a held dataset.

`pinned_p1_snapshot` is `fa7bfa05154ad6d0cf1f222a155cf958a904784e`.

## Suggested merge order (PRs #1-#6)

You are the only merge authority. Suggested order:

1. **PR #5** roadmap.
2. **PR #2** independent audit tooling.
3. **PR #4** new model profiles.
4. **PR #1** this corpus. Merge only a SHA you name.
5. **PR #3** Feldy jobs, after #1.
6. **PR #6** VLM path, separate. Q6 stays HOLD.

## Decision still open

Strict remains the default strong-baseline bar. `--bar relaxed` is report-only. Holds on the seven families stay until NZChiefy's wording-normalized baselines are under 70% because the targets require inference, not because the prompt wording changed.
