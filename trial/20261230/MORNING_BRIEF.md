# Morning Brief — William's review packet

**Updated:** 2026-12-30 07:42 PT  
**Branch / PR:** `bots/data-run-20261230` — PR #1 https://github.com/will-olson/model-training/pull/1  
**Head:** `77fc8ba`  
**Paid jobs submitted:** 0. No merges. No force pushes.

## One-screen summary

**READY = 0. NO LAUNCHABLE JOBS.** P1/Q1 (`vespera_support` on Llama 3.2 3B, `fa7bfa0` pin) is now **HOLD**. NZChiefy withdrew P1's SHIP-OK at 07:37 PT (`PHRASEBANK-P1`): its train-only fuzzy lookup + spec scores **90.25%** on challenge and **91.67%** on anchors, and its word/n-gram lookup scores **87.25%** / **86.67%**. Pinned P1 files are left untouched. No paid command has been run.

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

## Policy-judgment candidates

The seven held families stay HOLD and remain labeled eval-only structured-extraction families. They were not reworded again.

Three new families use the support pattern: labels come from interacting policy clauses applied to free-text situations, and gold agreement uses hidden world state.

| Family | Gold gate | Hidden-state agreement | Keyword | Retrieval | Wording-normalized | Status |
|---|---|---:|---:|---:|---:|---|
| kestrel_refund_adjudication | PASS | 100% | 42.7% | 35.3% | 52.0% | pending NZChiefy, not READY |
| vespera_access_approval | PASS | 100% | 54.7% | 30.3% | 54.7% | pending NZChiefy, not READY |
| insurance_claim_triage | PASS | 100% | 45.3% | 18.0% | 45.3% | pending NZChiefy, not READY |
| vespera_support_v2 | PASS | 100% | 25.3% spec keyword | 25.0% | 25.0% normalized retrieval | pending NZChiefy, not READY |

`vespera_support` P1 retrieval on the gate suite is 56.8%. The v2 challenge retrieval is 25.0%. Pinned P1 hashes are unchanged: quick `be4649ca97e1`, pilot `493e5694b2cf`, full `705012c2e69d`, challenge `397584bc5f3b`.

Caveat: a lookup built from the generator's challenge phrase bank, then the spec solver, scores 300/300 on each of the three new families. That is disclosed for NZChiefy. It is the same kind of closed paraphrase set that support uses. These families are not queued as READY.

**READY = 0. P1/Q1 is HOLD (`PHRASEBANK-P1`). No job is READY until NZChiefy clears a rebuilt family.**

Milestone SHAs: policy-judgment families `9d577a4`; support v2 `6632f0e`.

## Disjoint phrase banks and lookup baselines

Challenge surfaces for the three new families and `vespera_support_v2` now use paraphrase templates, slot fillers, distractor narratives, and personas that do not appear in train or selection. Each prompt is built from nested templates with at least five slots and at least ten options per slot. The only shared sentence across splits is the policy instruction line, which does not carry the label.

`phrase_bank_lookup_train_only` builds a phrase bank only from train prompts and train targets, then predicts from matched train phrases or the train majority. The oracle lookup has generator access to every split bank and then runs the spec solver. The oracle is expected to be high and does not block.

| Family | Keyword | Retrieval | Wording-normalized | Train-only lookup | Oracle (generator access) |
|---|---:|---:|---:|---:|---:|
| kestrel_refund_adjudication | 40.3% | 32.0% | 50.7% | 44.0% | 90.3% |
| vespera_access_approval | 54.7% | 40.7% | 54.7% | 54.7% | 100% |
| insurance_claim_triage | 45.3% | 36.0% | 45.3% | 45.3% | 100% |
| vespera_support_v2 | 25.0% | 15.5% | 15.5% | 50.0% | 74.5% |
| vespera_support (pinned P1) | 16.0% | 56.8% | 60.3% | 43.3% | 100% |

Pinned P1 `vespera_support` was not edited. Its challenge split is not fully disjoint from train. Five challenge symptom strings also appear in the train hard-surface bank, and 109/400 challenge rows contain a train symptom string. The train-only lookup on P1 challenge is 43.3%, under 70%. That does not show a train-only phrase lookup memorizing the challenge labels, but the shared symptom strings mean P1 is not a fully closed split-disjoint phrase bank. A model could still benefit from those shared strings. The oracle with generator access scores 100% on P1 challenge.

NZChiefy prompt checkers, run from the audit package, agree 100% on access, insurance, and support v2 challenge rows, and 47% on refund challenge rows. Gold agreement for these candidates uses hidden world state and is 100%. Local gold gate passes. They remain pending NZChiefy and not READY.

**READY = 0. P1/Q1 is HOLD (`PHRASEBANK-P1`). No job is READY until NZChiefy clears a rebuilt family.**

Data milestone: `ced2c5b`.
