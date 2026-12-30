# Morning Brief — William's review packet

**Updated:** 2026-12-30 07:28 PT  
**Branch / PR:** `bots/data-run-20261230` — PR #1 https://github.com/will-olson/model-training/pull/1  
**Paid jobs submitted:** 0. No merges. No force pushes.

## One-screen summary

**P1 is the only launchable job.** Q1, Vespera support on Llama 3.2 3B, is READY on Feldy's `fa7bfa0` pin (`/workspace/mt-jobs/pinned-fa7bfa0`). It is waiting on your paid GO for the base eval, about $1.05. No paid command has been run.

**Full run: DO NOT SHIP.** Q2–Q5 and the seven families below remain HOLD. No hold was lifted. Only NZChiefy's re-audit can lift a hold.

NZChiefy's latest re-audit is still of `66bbd7f`. Fresh wording-normalized and conflict-pattern shortcuts were **100%** on all seven held families there.

| Family | Hold | NZChiefy audit of 66bbd7f | Local wording-normalized + conflict-pattern shortcut now | Why it stays held |
|---|---|---:|---:|---|
| kestrel_reconcile | HOLD | 300/300 = 100% | 300/300 = 100% | Target is still the quoted controlling advice. A join or conversion that changes that target breaks NZChiefy's prompt checker. |
| vespera_doc_to_json | HOLD | 300/300 = 100% | 300/300 = 100% | Later draft parentheticals are stripped by both the checker and the shortcut. |
| vespera_tools | HOLD | 300/300 = 100% | 200/300 = 66.7% | Challenge US requests now use an alias, and an account directory maps that alias to the account id. A distractor EU id is listed first. Independent agreement 100%. Local score is under 70%, but the hold stays until NZChiefy re-audits. |
| purchase_orders | HOLD | 60/60 = 100% | 0/60 = 0% | Merchandise disagrees with consistent line extensions. Spec says the printed $1.00 summary is superseded. Pending NZChiefy recheck. |
| payroll_stubs | HOLD | 60/60 = 100% | 0/60 = 0% | Printed wages disagree with hours times rate. Same spec precedence. Pending NZChiefy recheck. |
| insurance_claims | HOLD | 60/60 = 100% | 0/60 = 0% | A repeated ITEM row conflicts with counting each item once. Pending NZChiefy recheck. |
| medical_billing | HOLD | 60/60 = 100% | 0/60 = 0% | Printed insurer-owed column is $1.00 and disagrees with allowed minus copay. Pending NZChiefy recheck. |

Q6 is HOLD because there is no vision recipe.

`gold_gate --all` fails the seven held families. `QUALITY_REPORT.md` shows those seven as FAIL.

Hold tests now call the `train` CLI in-process. They cover `train jobs plan` and the unpaid `train jobs run` preview. Both refuse HOLD. 7 tests passed.

Spec-lint passes, including the new `generators/rule_specs/multimodal_document_totals_v1.yaml`. Kestrel's versioned spec now declares that quoted controlling advice overrides a later Advice: line. The four document dataset cards and that new spec declare that the printed $1.00 summary is superseded.

`pinned_p1_snapshot` is `fa7bfa05154ad6d0cf1f222a155cf958a904784e`.

## Suggested merge order (PRs #1-#6)

You are the only merge authority. Suggested order:

1. **PR #5** roadmap.
2. **PR #2** independent audit tooling.
3. **PR #4** new model profiles.
4. **PR #1** this corpus. Merge only a SHA you name.
5. **PR #3** Feldy jobs, after #1.
6. **PR #6** VLM path. Q6 stays HOLD. Pillow note: missing Pillow fails before model loading, and Pillow still needs to be added to `requirements-train.txt`.

## Decision still open

Strict remains the default strong-baseline bar. `--bar relaxed` is report-only.
