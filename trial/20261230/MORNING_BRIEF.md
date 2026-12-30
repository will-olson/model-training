# Morning Brief — William's review packet

**Updated:** 2026-12-30 08:17 PT
**Branch / PR:** `bots/data-run-20261230` — PR #1 https://github.com/will-olson/model-training/pull/1  
**Data snapshot:** `46aadaa` (see `git log -1` for docs head)  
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

## PHRASEBANK-P1 audit and rebuilt multi-factor families (`93d58fe`)

**READY = 0.** P1/Q1 (`vespera_support` @ `fa7bfa0`) is **HOLD** in `queue.json` after NZChiefy withdrew SHIP-OK at 07:37 PT (`PHRASEBANK-P1`). Pinned P1 files are untouched (quick `be4649ca97e1`, pilot `493e5694b2cf`, full `705012c2e69d`, challenge `397584bc5f3b`).

`generators/audit_local/phrase_audit.py` mirrors NZChiefy's three train-only lookups (exact, fuzzy-NN with no threshold, and 1..7-gram, each followed by spec priority tie-break) plus the sentence-leak check (word 5-gram Jaccard >= 0.70 or combined IDF word cosine / char-4gram cosine mean >= 0.80, checked against both own train and P1 train). On P1 it reproduces NZChiefy's fuzzy-NN score exactly (**90.25%** challenge / **91.67%** anchors).

`vespera_support_v3` is rebuilt from scratch with **zero v1/P1 imports** and five interacting hidden factors (`support_policy_v3.yaml`) so no single phrase maps to a label. The three policy families (`kestrel_refund_adjudication`, `vespera_access_approval`, `insurance_claim_triage`) were regenerated with lexically disjoint wrapper/surface banks so challenge and anchor leak counts are **0**. All four pass local `audit_local` and `gold_gate` (100% hidden-state agreement) and are **pending NZChiefy re-audit (not READY)**.

| Family | Exact (ch / anc) | Fuzzy-NN (ch / anc) | N-gram (ch / anc) | Leaks (ch / anc) | Oracle (ch / anc) | Local bar |
|---|---:|---:|---:|---:|---:|---|
| `vespera_support` (pinned P1) | 29.5% / 25.0% | 90.2% / 91.7% | 84.0% / 83.3% | 7 / 6 | 100.0% / 100.0% | **FAIL (HOLD)** |
| `vespera_support_v2` (superseded) | 0.0% / 16.7% | 68.2% / 25.0% | 100.0% / 65.0% | 7 / 5 | 74.5% / 88.3% | **FAIL (superseded)** |
| `vespera_support_v3` (new) | 17.8% / 10.0% | 6.5% / 16.7% | 17.8% / 10.0% | **0 / 0** | 100.0% / 100.0% | **PASS (pending NZChiefy)** |
| `kestrel_refund_adjudication` | 43.3% / 36.7% | 20.0% / 13.3% | 43.3% / 36.7% | **0 / 0** | 90.3% / 93.3% | **PASS (pending NZChiefy)** |
| `vespera_access_approval` | 54.7% / 30.0% | 54.7% / 30.0% | 54.7% / 30.0% | **0 / 0** | 100.0% / 100.0% | **PASS (pending NZChiefy)** |
| `insurance_claim_triage` | 45.3% / 33.3% | 36.7% / 31.7% | 45.3% / 33.3% | **0 / 0** | 100.0% / 100.0% | **PASS (pending NZChiefy)** |

Oracle (generator access) is expected to be high and does not block. Hold tests: 7/7 passed. Spec-lint: 9/9 passed.


## NZChiefy audit of 6632f0e: gate, refund spec, independent agreement (`bd675cd`)

**READY = 0. NO LAUNCHABLE JOBS.**

**Pending William decision:** NZChiefy's audit of `6632f0e` (PR #2 @ `5ad2389`) found that a spec parser reading the fixed templates scores 100% on all 3 judgment families. That is a structural issue. William is deciding it. This run did not try to solve it. Until he rules, the strict bar applies, and these families stay not READY.

Fixes in `bd675cd`:

1. gold_gate.py no longer imports hidden_agreement (and therefore faker) at module load. Base venv import of generators.gold_gate succeeds. test_hold_enforcement: 7 passed. gold_gate --all --bar strict completes in the base venv.
2. kestrel_refund_policy_v1.yaml is version 1.1 and now declares not_received_late (not_received + unfulfilled + days > 30 -> manual_review), changed_mind_repeat (changed_mind in window with prior_refunds >= 1 -> manual_review), and desk_finding_overrides_buyer. It also declares duplicate_late, defective_late, and changed_mind_late.
3. The three judgment specs declare output_mapping from each decision to category, priority, queue, sla_hours, and needs_human.
4. Label agreement is re-derived from the rendered prompt plus the spec by generators/audit_local/prompt_agreement.py. It does not read generator hidden state. Hidden-state agreement is no longer the gate.

| Family | Prompt+spec train_eval | Prompt+spec challenge | Prompt+spec anchors |
|---|---:|---:|---:|
| kestrel_refund_adjudication | 1800/1800 = 100% | 300/300 = 100% | 60/60 = 100% |
| vespera_access_approval | 1800/1800 = 100% | 300/300 = 100% | 60/60 = 100% |
| insurance_claim_triage | 1800/1800 = 100% | 300/300 = 100% | 60/60 = 100% |
| vespera_support_v3 | 2250/2250 = 100% | 400/400 = 100% | 60/60 = 100% |

Refund agreement against the strict spec is 100% on train_eval, challenge, and anchors. The 100% prompt-plus-spec score is also the structural finding William is deciding: a parser of the rendered prompt plus the spec recovers the label. It is reported, not treated as a clearance.

5. vespera_support_v2 is deleted and removed from the gold-gate registry and the local phrase audit. vespera_support_v3 challenge covers all 11 classes (400 rows): bug/P3/tier2-eng 71, access/P2/identity-ops 67, bug/P2/tier2-eng 56, billing/P2/billing-ops 45, compliance/P1/fed-compliance 36, sales/P2/enterprise-sales 32, sales/P2/account-exec 30, security/P0/secops-incident 20, billing/P3/billing-ops 20, billing/P1/vip-finance 20, bug/P1/tier2-vip-eng 3.

Pinned P1 files are untouched. No paid jobs. No merge.


## NZChiefy 5f3b8e8 re-audit: gate bypass and Q1 hold gap (`46aadaa`)

**READY = 0. NO LAUNCHABLE JOBS.**

Waiting on William's choice of paraphrase pass, relaxed bar, real benchmarks, or all three. Until then the strict bar applies.

The strict gold gate now FAILs every candidate:

| Family | Strict verdict | Reason |
|---|---|---|
| vespera_support (pinned P1) | FAIL | phrasebank_p1 (NZChiefy fuzzy-NN 90.25% challenge) and manifest_hold(HOLD) |
| vespera_support_v3 | FAIL | prompt_spec_parser_ge_70pct(1.0000) |
| kestrel_refund_adjudication | FAIL | prompt_spec_parser_ge_70pct(1.0000) |
| vespera_access_approval | FAIL | prompt_spec_parser_ge_70pct(1.0000) |
| insurance_claim_triage | FAIL | prompt_spec_parser_ge_70pct(1.0000) |

A family with no independent checker is a hard FAIL (`no_independent_checker`), never a PASS.

`vespera_support` manifest is HOLD. `train jobs plan` and the `train jobs run` preview both refuse Q1 with exit 1 and `HOLD: refusing to plan or run held dataset`. Pinned P1 data files are unchanged (quick `be4649ca97e1`, pilot `493e5694b2cf`, full `705012c2e69d`, challenge `397584bc5f3b`).

`generators/audit_local/phrase_audit.py` is advisory only. It must never stand in for NZChiefy's tools and must never weaken them. A local pass there is not an NZChiefy clearance.

Tests: hold enforcement plus gate bypass, 11 passed.

## 2026-12-30 — support_escalation hold (READY = 0)

- The current `out/text/support_escalation` training and challenge data are byte-identical to the data on which Feldy reproduced PHRASEBANK-P1. The auditor's training-only fuzzy lookup plus spec scores 354/400 (88.50%) on challenge and 56/60 (93.33%) on anchors.
- The strict gold gate now fails `support_escalation`, and its manifest is on HOLD, so `generators.jobs_plan`, `train jobs plan`, and the `train jobs run` preview refuse it.
- Added `tests/generators/test_support_escalation_hold.py`. Offline run with the existing hold and gate tests: 16 passed.
- Dataset files and pinned P1 files are unchanged. No paid jobs. No merge.
- READY = 0. Still waiting on William's choice of paraphrase pass, relaxed bar, real benchmarks, or all three.
