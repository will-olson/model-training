# Morning Brief — William's review packet

**Updated:** 2026-12-30 07:27 PT  
**Branch / PR:** `bots/data-run-20261230` — PR #1 https://github.com/will-olson/model-training/pull/1  
**Head:** `00f7420`  
**Paid jobs submitted:** 0. No merges. No force pushes.

## One-screen summary

**P1 is the only launchable job.** Q1, Vespera support on Llama 3.2 3B, is READY on Feldy's `fa7bfa0` pin (`/workspace/mt-jobs/pinned-fa7bfa0`). It is waiting on your paid GO for the base eval, about $1.05. No paid command has been run.

**Full run: DO NOT SHIP.** The seven held families are eval-only structured-extraction families. They stay HOLD. Their targets have to be re-derivable from the prompt, and under the strict bar a fixed computation from the prompt must not produce them.

**Full run: DO NOT SHIP.** Q2–Q5 and the seven families below remain HOLD. No hold was lifted. Only NZChiefy's re-audit can lift a hold.

NZChiefy's re-audit of `6a55490` confirms the test gaps and spec declarations are fixed, and that no targets changed. The earlier re-audit of `bd3a9eb` says a shortcut that recomputes from stated components counts against the strict 70% bar, and that targets must change so that computation cannot recover them. The four document targets are still those component totals, so they stay held even though the older conflict-pattern drop scores 0%.

| Family | Hold | NZChiefy on bd3a9eb | Local conflict-pattern drop | Local component recompute | Why it stays held |
|---|---|---:|---:|---:|---|
| kestrel_reconcile | HOLD | 300/300 = 100% | 300/300 = 100% | n/a | Target is still the quoted controlling advice. Changing that target breaks the independent prompt checker. |
| vespera_doc_to_json | HOLD | 300/300 = 100% | 300/300 = 100% | n/a | The later draft is stripped by both the checker and the shortcut. |
| vespera_tools | HOLD | alias baseline on 6a55490: 300/300 = 100% | 200/300 = 66.7% before alias resolution | n/a | Challenge US requests name an alias, and a directory maps it to the account id. NZChiefy's alias baseline resolves that directory, and a suffix variant also recovers the id. Both score 300/300. Targets are unchanged. HOLD remains. |
| purchase_orders | HOLD | component shortcut 60/60 = 100% | 0/60 = 0% | 60/60 = 100% | Target is still the sum of line extensions plus carriage and levy. |
| payroll_stubs | HOLD | component shortcut 60/60 = 100% | 0/60 = 0% | 60/60 = 100% | Target gross is still hours times rate. |
| insurance_claims | HOLD | component shortcut 60/60 = 100% | 0/60 = 0% | 60/60 = 100% | Target is still the unique line items. |
| medical_billing | HOLD | component shortcut 60/60 = 100% | 0/60 = 0% | 60/60 = 100% | Target insurer owed is still allowed minus copay. |

Q6 is HOLD because there is no vision recipe.

## Enforcement and specs

Hold tests call the `train` CLI in-process, so they do not need `uv run`. They cover `train jobs plan` and the unpaid `train jobs run` preview. 7 passed.

Spec-lint passes. Kestrel's versioned spec declares that quoted controlling advice overrides a later Advice: line, and the kestrel dataset card repeats that. `generators/rule_specs/multimodal_document_totals_v1.yaml` and the four document dataset cards declare that the printed $1.00 summary is superseded and that totals come from the components.

`pinned_p1_snapshot` is `fa7bfa05154ad6d0cf1f222a155cf958a904784e`.

Non-blocking items already in place: `wave3_mountain.py --out`, workflows sample hash matches its manifest, vespera_tools has 60 anchors, sql anchors carry context fixtures, and the gate checks anchor content.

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
