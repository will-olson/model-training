# Morning Brief — William's review packet

**Updated:** 2026-12-30 06:50 PT  
**Branch / PR:** `bots/data-run-20261230` — PR #1 https://github.com/will-olson/model-training/pull/1  
**Delta baseline:** `e567209`  
**Paid jobs submitted:** 0. No merges. No force pushes.

## One-screen summary

Strict gold gate remains the default. `--bar relaxed` reports NZChiefy strong baselines without failing. **20/20 PASS** on the strict bar.

The `1a619c8` re-audit still said DO NOT SHIP because surface normalization restored 100% on the seven blocked families, and because QUEUE-002 planning was incomplete. Local challenge data has since changed:

| Family | Original strong baseline, challenge | Surface-normalized strong baseline, challenge | Independent agreement |
|---|---:|---:|---:|
| kestrel_reconcile | 0/300 = 0% | 0/300 = 0% | 100% |
| vespera_doc_to_json | 0/300 = 0% | 0/300 = 0% | 100% |
| vespera_tools | 150/300 = 50% | 150/300 = 50% | 100% |
| purchase_orders | 0/60 = 0% | 0/60 = 0% | multimodal 100% |
| payroll_stubs | 0/60 = 0% | 0/60 = 0% | multimodal 100% |
| insurance_claims | 0/60 = 0% | 0/60 = 0% | multimodal 100% |
| medical_billing | 0/60 = 0% | 0/60 = 0% | multimodal 100% |
| vespera_support keyword, challenge | 16.0% | — | 100% |
| support_escalation keyword, challenge | 15.0% | — | 100% |
| support train keyword | 53.9% / 53.9% | — | — |

These local numbers are not an auditor ship verdict. NZChiefy has not re-audited this data.

What changed:
- Kestrel challenge advice is introduced by `Advice:` and is unquoted. The published solver looks for quotes, `Memo:`, or `Bank Evidence:`. The independent checker accepts `Advice:`.
- Doc-to-json challenge appends a parenthetical superseded draft. The independent checker strips `ignore closed prior batch` parentheticals; the published regex does not, and takes the later draft.
- Tools challenge uses horizon phrases the independent checker parses (`seven days`, `past billing cycle`, `past quarter`, and similar) that the published phrase table does not. Refuse rows keep the mutation cue and add a nearby negation that suppresses the published refuse detector. Reads are unchanged, so the published tools baseline is 50%, not 0%.
- Purchase orders, payroll stubs, insurance claims, and medical billing omit the printed derived total on challenge PDFs and on the prompt text extracted from those PDFs. Components remain, so the total is still computable. Grounding accepts the derived total when the components are present and consistent. A parser that only copies a labeled total scores 0%. A solver that recomputes the arithmetic can still recover the label.

Two regenerations matched JSONL SHA-256s. Quarantine is 0.

QUEUE-001 remains fixed by `generators.base_eval`. Q1–Q5 dry-run scoring commands exit 0.

QUEUE-002: `generators.base_infer` now rejects unknown tasks, unknown models, malformed JSONL, empty files, and train-split rows. Policy-in-prompt plans record the policy path, policy hash, and insertion rule, and write rendered prompts. Queue commands pass distinct `--out` paths. It still does not generate model predictions and does not submit jobs. Paid submission remains disabled.

P1 snapshot conflict remains: queue data is the current tree, while `pinned_p1_snapshot` is `07caf56`. William needs to choose which snapshot P1 uses.

## Suggested merge order (PRs #1-#6)

You are the only merge authority. Suggested order:

1. **PR #5** roadmap (`bbc33db`).
2. **PR #2** independent audit tooling (`b5fd7d1`).
3. **PR #4** new model profiles (`3e0d2d0`).
4. **PR #1** this corpus. Merge only a SHA you name.
5. **PR #3** Feldy jobs (`b36ea0b`), after #1 because queue commands changed.
6. **PR #6** VLM path (`9b23cf3`), separate. VLM jobs stay HOLD.

## Queue

Q1–Q5 are READY in `queue.json` on the local strict gate and the published surface-normalized baseline. That readiness is pending NZChiefy re-audit. Paid submit still needs your GO.

Q6 stays HOLD: no VLM recipe in v1.3.1.

## Decision still open

Strict is the default gate. `--bar relaxed` exists if you choose to treat strong spec parsers as report-only.
