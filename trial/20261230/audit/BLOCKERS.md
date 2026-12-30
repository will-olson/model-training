## Re-audit 91f8b3e (`N5 | KR1.3`)

**Target:** `91f8b3e8ac61c732a8689f022281e12173e7d64e` (code commit `46aadaab3e2f29c76b3565e8362c428e8469c40a`), audited in a clean export, offline and free.

**Verdict: P1 WITHDRAWN (PHRASEBANK-P1). Full run: DO NOT SHIP. READY = 0.**

**Commits:** `46aadaa` is the only code/metadata commit since `de29f9f`. `1c98b88` changes only `MORNING_BRIEF.md` and `PROGRESS.md`; `91f8b3e` changes only `PROGRESS.md`. Both are notes only.

**Data unchanged.** All 150 exported jsonl files are byte-identical to `de29f9f`, and no rule spec changed. The only change under `out/` adds HOLD fields to the `vespera_support` manifest. Manifest file hashes match the data. Unchanged family checks were not rerun.

### GATE-BYPASS — CLOSED at 91f8b3e

- `generators/gold_gate.py` now sets `indep_ok = False` when there is no checker and adds the reason `no_independent_checker`, in both strict and relaxed modes (verified with a mocked missing checker on `lecture_advisor`).
- `gold_gate --all --bar strict` in the base `.venv`: **7/24 PASS, 17/24 FAIL**, exit 1, spec lint ok. No family reports `no checker`, and no passing family lacks a checker.
- The new strict rule uses the prompt-plus-spec checker's challenge agreement and fails at ≥70%. v3, insurance_claim_triage, vespera_access_approval and kestrel_refund_adjudication each FAIL with `prompt_spec_parser_ge_70pct(1.0000)`. These match my independent 100% challenge and anchor results at `de29f9f`.
- vespera_support is **not** failed by the prompt-spec parser rule itself. It fails with two separate reasons: `phrasebank_p1(nzchiefy_fuzzy_nn_challenge=0.9025)`, a hardcoded record of my finding, and `manifest_hold(HOLD)`.
- No wrong failures found. The seven previously passing families outside the new rule still pass. Their gate shortcut maxima are 0%–54.4%, and earlier audits found them eligible independently. With mocked scores on v3, 0.6999 does not add the parser-failure reason; 0.70 and 1.0 do.
- Limitation: the parser rule reads only challenge, not anchors, and applies only to the four registered prompt families. Current anchors are also 100%, so this does not change today's results.
- Tests: new `tests/generators/test_gold_gate_bypass.py` has 3 tests (pinned support failure, the four prompt-spec families, missing checker). In the base `.venv`, these plus the 8 hold tests: **11/11 passed**. There is no committed test for a parser score just below 70%, or for anchors.

**PASS (7):** support_escalation, reconciliation_messy, tool_router, lecture_advisor, api_snippets, sql_challenge, mm_shipping_manifests.

**FAIL (17):**
- kestrel_reconcile: `auditor_strong_baseline_ge_70pct(1.0)`, `manifest_hold(HOLD)`
- vespera_doc_to_json, vespera_tools, mm_purchase_orders, mm_payroll_stubs, mm_insurance_claims, mm_medical_billing: `manifest_hold(HOLD)`
- vespera_support: `phrasebank_p1(nzchiefy_fuzzy_nn_challenge=0.9025)`, `manifest_hold(HOLD)`
- vespera_support_v3, kestrel_refund_adjudication, vespera_access_approval, insurance_claim_triage: `prompt_spec_parser_ge_70pct(1.0000)`
- mm_invoices, mm_bank_statements, mm_contracts_clauses, mm_quarterly_reports, mm_messy_tables: `missing`

### Q1-HOLD-GAP — CLOSED at 91f8b3e

- `out/high_roi_private/vespera_support/manifest.json` now has `eligibility: HOLD`, `hold: HOLD`, and a PHRASEBANK-P1 hold reason.
- `generators.jobs_plan`: exit 2, `manifest HOLD for vespera_support`.
- `train jobs plan`: exit 1, `HOLD: refusing to plan or run held dataset out/high_roi_private/vespera_support/quick_matched.jsonl`.
- `train jobs run` preview without `--paid`: exit 1, same HOLD refusal.
- `gold_gate`: FAIL, `phrasebank_p1(...)` and `manifest_hold(HOLD)`.
- Hold tests: **8/8 passed offline** in the base `.venv`. All 7 eval-only families remain refused on the wrapper, plan and preview paths.
- **Queue:** Q1–Q6 all HOLD. READY = 0.

### support_v2 — remnants still present

The v2 dataset is still deleted and is absent from the gate and queue. `generators/gold_core/support_v2.py` remains: line 15 imports `SYMPTOMS_BY_SPLIT, TRAIN_HARD_SURFACES` from `migrated_support`, and `migrate_support_v2` can recreate the dataset. `phrase_oracle.py` imports the same v1 banks and `support_v2.solve_composition`; `hidden_agreement.py` also imports `support_v2.solve_composition`. **SUPPORT-V2-COPIED and v2's PHRASEBANK items remain OPEN.**

### Current blocker status at 91f8b3e

| Item | Status |
|---|---|
| GATE-BYPASS | **CLOSED** |
| Q1-HOLD-GAP | **CLOSED** |
| NEWFAM 1 GATE-FAKER | **CLOSED** (since de29f9f) |
| NEWFAM 2 KESTREL-REFUND-UNDECLARED | **CLOSED** (since de29f9f; prompts still print v1.0) |
| NEWFAM 3 UNDECLARED-OUTPUT-FIELDS | **CLOSED** (since de29f9f) |
| NEWFAM 5 HIDDEN-AGREEMENT-NOT-INDEPENDENT | **CLOSED for gating** (since de29f9f; prompt agreement still uses generator phrase banks) |
| PHRASEBANK-P1 items 1–4 | **OPEN** for P1; v2 generator retains v1 bank imports; kestrel still has 2 core-clause leaks at 0.803 on challenge and on anchors. v3, insurance and access pass items 1–4. |
| PHRASEBANK item 5, strict spec-parser bar | **OPEN**. vespera_support_v3, insurance_claim_triage and vespera_access_approval fail **only** on this bar. P1 and kestrel have additional failures. Structural decision pending with William. |
| NEWFAM 4 SUPPORT-V2-COPIED | **OPEN** because the v2 generator and v1 bank imports remain |
| REDESIGN-REQUIRED / 7 eval-only families (BLOCKER-002, BLOCKER-003, BLOCKER-004, NEW-B) | **OPEN**. All 7 remain held and refused. Hold enforcement itself is working, and the earlier HOLD-REGRESSION test gaps were fixed at 6a55490. |

---

## Historical: Re-audit de29f9f (`N5 | KR1.3`)

**Target:** `de29f9fe256492799cfd046ff15f09feabf6ef79` (data/code commit `bd675cd0f007288da4cf88e3a0b30d70a3b5ce04`), audited in a clean export, offline and free. Generator label code was not used to derive labels.

**Verdict: P1 WITHDRAWN (PHRASEBANK-P1). Full run: DO NOT SHIP. READY = 0.**

**Notes-only check:** `git diff --name-only bd675cd de29f9f` is only `trial/20261230/MORNING_BRIEF.md` and `trial/20261230/PROGRESS.md`. `de29f9f` is notes only. `bd675cd` is the data/code commit.

Dataset jsonl for P1, v3, insurance, kestrel refund and access is byte-identical to `6df7919`. Manifest file hashes match the copied data (0 mismatches). `vespera_support_v2` output directory is absent.

### 1. Prompt-plus-spec agreement

`generators/audit_local/prompt_agreement.py` reads the rendered prompt and the versioned spec. It does not open `hidden_state.jsonl`. `gold_gate.py` no longer imports `hidden_agreement`, and the hidden-state check is not used to gate. **HIDDEN-AGREEMENT-NOT-INDEPENDENT is fixed for the gate.**

Independence is still partial. Phrase recognition imports generator surface banks `REFUND_CORE`, `ACCESS_CORE`, `INS_CORE`, and loads `BASE_V3` / `MODS` from `support_v3.py` by AST. v3 output tuples are hardcoded in `V3_TARGETS`, not read from a spec `output_mapping`. So the checker is prompt-plus-spec, but not independent of the generator phrase inventory.

Row-by-row comparison against NZChiefy checkers, after the refund checker was updated to spec 1.1 and its surface coverage was extended from the prompt text:

| Family | train_eval | challenge | anchors | Gate prompt agreement | Same derived label where both parsed |
|---|---|---|---|---|---|
| vespera_support_v3 | independent 485/2250 parsed, all agree; gate 2250/2250 | 400/400 = 400/400 | 60/60 = 60/60 | 100%/100%/100% | 485/485, 400/400, 60/60 |
| insurance_claim_triage | 1800/1800 | 300/300 | 60/60 | 100%/100%/100% | all rows |
| kestrel_refund_adjudication | 1800/1800 | 300/300 | 60/60 | 100%/100%/100% | all rows |
| vespera_access_approval | 1800/1800 | 300/300 | 60/60 | 100%/100%/100% | all rows |

v3 train_eval: the independent checker still cannot parse 1765/2250 train rows because train surfaces differ from challenge surfaces. Every row it does parse matches the gate prediction and the stored target. That is a coverage gap in the independent train parser, not a label disagreement. Challenge and anchors agree 100%.

**GATE-BYPASS: partially fixed, still OPEN.** The four remaining prompt families are now checked on train_eval, challenge and anchors, and none is reported as `no checker`. The missing-checker branch still sets `indep_note = "no checker"` and leaves `indep_ok = True` (`gold_gate.py` line 168). A family with no checker can still pass. `vespera_support` still PASSes the gate.

`gold_gate --all --bar strict` in the base `.venv`: **12/24 passed**, exit 1, spec lint ok. Passed: `vespera_support`, `vespera_support_v3`, `kestrel_refund_adjudication`, `vespera_access_approval`, `insurance_claim_triage`, `support_escalation`, `reconciliation_messy`, `tool_router`, `lecture_advisor`, `api_snippets`, `sql_challenge`, `mm_shipping_manifests`. The gate does not apply NZChiefy's strict spec-parser bar to the new families, so those PASSes do not clear that bar.

### 2. Refund spec 1.1

`kestrel_refund_policy_v1.yaml` is version `1.1`. It declares `desk_finding_overrides_buyer` (priority 0), `not_received_late` → `manual_review`, and `changed_mind_repeat` → `manual_review`, plus `output_mapping`. SHA-256 `6a5896c0e0efd7ed190174d7d7ed8e0ddef70c1046719724b69fe47ac0d08812` matches the manifest `spec_sha256` and `spec_version: 1.1`, and the quality report. Insurance `01e7b8ef33f0be00fab3bff43b90ddc44853df9a103cad221abf1a27dc4677bf` and access `d6998a9ec6b328e1aa80420d5b5bcbb5526810570cb042972c44ad5f56c65862` are also version 1.1 and match their manifests.

Independent re-derivation from spec 1.1: **1800/1800, 300/300, 60/60 (100%)**. **KESTREL-REFUND-UNDECLARED is closed** on declaration, pins and ≥98% agreement.

Caveat: every kestrel prompt still says `Adjudicate under Kestrel Refund Policy v1.0`, and the dataset card title still says v1.0. The card body says spec version 1.1 and cites the new hash prefix.

The 2 core-clause close paraphrases remain: challenge and anchors each have 2 clauses at combined similarity **0.803** (`'the carrier record has no handoff'` vs `'no carrier handoff scan was recorded'`). Data is unchanged, so PHRASEBANK item 3 is still OPEN for kestrel.

### 3. support_v2 dropped

Outputs, dataset card, manifest, gate registry and queue no longer contain `vespera_support_v2`. Not fully gone:

- `generators/gold_core/support_v2.py` still exists and still imports `SYMPTOMS_BY_SPLIT, TRAIN_HARD_SURFACES` from `migrated_support`.
- `generators/gold_core/phrase_oracle.py` still imports those v1 banks and `support_v2.solve_composition`.
- `generators/gold_core/hidden_agreement.py` still imports `support_v2.solve_composition`.

**SUPPORT-V2-COPIED and v2's PHRASEBANK items stay OPEN** because the generator and v1-bank imports remain. The emitted v2 dataset is gone.

### 4. Other open items

- **PHRASEBANK 1–5:** OPEN overall. P1 data is identical to `6df7919`, so P1 remains HARD FAIL (fuzzy+spec 90.25% / 91.67%; n-gram+spec 87.25% / 86.67%). v3, insurance and access still pass items 1–4 and train-only lookups under 55%, and fail item 5. Kestrel fails item 3 (0.803) and item 5.
- **NEWFAM 1 GATE-FAKER: CLOSED.** Base `.venv` runs `gold_gate --all --bar strict` and `test_hold_enforcement.py` (7 passed) without faker.
- **NEWFAM 3 UNDECLARED-OUTPUT-FIELDS: CLOSED** for insurance, kestrel and access. Each 1.1 spec has `output_mapping`, and each card says so.
- **Q1-HOLD-GAP: OPEN.** `vespera_support/manifest.json` still has no `eligibility` or `hold`. `generators.jobs_plan` refuses Q1 (exit 2, queue HOLD). Direct `train jobs plan` exits 0 with 64 train rows. `train jobs run` preview exits 0, `preview_only`, 64 rows. `gold_gate` still passes `vespera_support`.
- **7 eval-only holds: no regression.** kestrel_reconcile, vespera_doc_to_json, vespera_tools, purchase_orders, payroll_stubs, insurance_claims and medical_billing remain `eligibility: HOLD` / `hold: HOLD` and `family_role: eval-only structured-extraction`, and are refused on wrapper, `train jobs plan` and run preview.

### 5. Strict spec-parser bar

Independent spec parser, challenge / anchors:

| Family | Spec parser | Train-only exact/ngram | Train-only fuzzy | Core-clause leaks | Labels | Verdict |
|---|---|---|---|---|---|---|
| vespera_support (P1) | unchanged FAIL | — | fuzzy+spec 90.25% / 91.67% | P1 leaks remain | — | FAIL |
| vespera_support_v3 | 100% / 100% | 17.8% / 10.0% | 11.8% / 8.3% | 0 / 0 (max comb 0.384) | challenge/anchors 100% | FAIL only on spec-parser bar |
| insurance_claim_triage | 100% / 100% | 45.3% / 33.3% | 33.3% / 35.0% | 0 / 0 (max 0.339) | 100% all splits | FAIL only on spec-parser bar |
| vespera_access_approval | 100% / 100% | 54.7% / 30.0% | 43.0% / 25.0% | 0 / 0 (max 0.509) | 100% all splits | FAIL only on spec-parser bar |
| kestrel_refund_adjudication | 100% / 100% | 43.3% / 36.7% | 34.7% / 23.3% | 2 / 2 at comb 0.803 | 100% all splits after 1.1 | FAIL: spec-parser bar and core-clause leak |
| vespera_support_v2 | dataset removed; generator remains | — | — | — | — | OPEN remnant |

**Fail only on the spec-parser bar:** `vespera_support_v3`, `insurance_claim_triage`, `vespera_access_approval`. They are clean on leakage, phrase bank items 1–4, labels, coverage and spec completeness. The structural decision is still pending with William. Until then the strict bar applies, so they stay FAIL.

**Queue:** Q1–Q6 all HOLD. READY = 0.

## OPEN BLOCKER: PHRASEBANK-P1 (`N5 | KR1.3`), found at 7:37 AM PT, Dec 30

**Status at 91f8b3e: OPEN.** Items 1–4 remain open for P1; v2 generator code still imports v1 banks; kestrel retains 2 core-clause leaks at 0.803. Item 5 (strict spec-parser bar) remains open for P1, v3 and all three policy families. v3, insurance and access pass items 1–4.

**Original status: OPEN. This blocks P1 (Q1 vespera_support @ fa7bfa0), vespera_support_v2 and every new judgment family.** P1's earlier SHIP-OK is **withdrawn**.

Evidence is in `/workspace/mt-log/NZChiefy/phrasebank-p1/REPORT.md`. Challenge / anchors scores are below.
- **P1:**
  - train-only fuzzy lookup + spec: 361/400 (90.25%) / 55/60 (91.67%);
  - train-only word and n-gram lookup + spec: 349/400 (87.25%) / 52/60 (86.67%);
  - closed-bank oracle: 100% / 100%.
- **`TRAIN_HARD_SURFACES`** shares 5 of the 26 P1 challenge phrases, and 3 of them appear in the emitted training data (56/400 rows).
- **v2 @ 6632f0e** imports the same bank constants. All 400 of its challenge rows carry a distractor note copied from P1 training, and a train-only lookup scores 400/400 on challenge.

**Fix list. All items are required; I re-verify on the next SHA.**
1. **Challenge and anchor phrase banks must be disjoint from ALL training sources.** That means every train dictionary, `TRAIN_HARD_SURFACES`, other families' training banks, and any helper the train path imports.
2. **No imports of v1 banks.** vespera_support_v2 and the new families (insurance_claim_triage, kestrel_refund_adjudication, vespera_access_approval) must not import or copy v1/P1 bank constants.
3. **No close paraphrases.** A challenge or anchor content sentence counts as a close paraphrase if, against its nearest training sentence, either of these holds:
   - word 5-gram Jaccard ≥ 0.70 (the audit's standing near-dup rule);
   - combined similarity ≥ 0.80, where combined similarity is the equal mean of IDF-weighted word cosine and character 4-gram cosine.

   Any close paraphrase is leakage.
4. **Distractor and "lower-priority" notes taken from training text count as leakage.** Distractors must come from a challenge-only source too.
5. **Bar (strict).** My train-only exact, fuzzy (nearest neighbour, no threshold) and word/n-gram lookups, each followed by the written spec, must all score **under 70% on challenge AND anchors**. The closed-bank oracle is reported for information. Note: a fixed one-event-to-one-label mapping drawn from any finite bank stays exposed to a privileged oracle, so deduplicating literals alone won't pass.

---

## BLOCKERS (partially resolved at 91f8b3e): new families and gate, found at 6632f0e (`N5 | KR1.3`)

Current status at 91f8b3e is listed on each item below; the descriptions record the original findings. Original text: Each item below is OPEN and gets re-verified on the next SHA. All four new families (insurance_claim_triage, kestrel_refund_adjudication, vespera_access_approval, vespera_support_v2) are FAIL until every item is fixed **and** the strict 70% bar passes on both challenge and anchors.

1. **GATE-FAKER.** **[CLOSED since de29f9f]** `generators/gold_gate.py` imports `generators.gold_core.hidden_agreement` at the top level. That import chain pulls in `migrated_private.py`, which needs `faker`, and `faker` is not in the base `.venv` (it is only listed in `generators/requirements.txt`). As a result, `gold_gate.py` and `tests/generators/test_hold_enforcement.py` crash with `ModuleNotFoundError: faker`.
   - **Fix:** make the import lazy, inside the function that needs it, or add `faker` to the base project dependencies.
   - **Acceptance:** the hold tests and `gold_gate --all --bar strict` run in the base `.venv` offline.
2. **KESTREL-REFUND-UNDECLARED.** **[CLOSED since de29f9f]** Three rules are missing from `kestrel_refund_policy_v1.yaml`. Label agreement with the written spec is 91.9% on train_eval, 91.3% on challenge and 86.7% on anchors, a HARD fail.
   1. `not_received` + unfulfilled + `days > 30` → `manual_review`;
   2. `changed_mind` within the return window (≤30 days VIP, ≤14 regular) with `prior_refunds >= 1` → `manual_review`;
   3. "The desk finding is different: …" overrides the buyer's opening message.
   - **Fix:** declare all three in the versioned spec and dataset card, bump the version and pin, or change the labels.
   - **Acceptance:** ≥98% agreement on every split, independently re-derived.
3. **UNDECLARED-OUTPUT-FIELDS.** **[CLOSED since de29f9f]** `insurance_triage_policy_v1.yaml`, `kestrel_refund_policy_v1.yaml` and `vespera_access_policy_v1.yaml` define only `decision`. The output fields `priority`, `queue`, `sla_hours` and `needs_human` have no declared mapping.
   - **Fix:** declare the decision→fields mapping, or any other rules for those fields, in each spec and card, with version and pin bumps.
4. **SUPPORT-V2-COPIED.** **[OPEN at 91f8b3e: generator and v1 bank imports remain]** All 400 vespera_support_v2 challenge rows copy v1 challenge clauses verbatim (4 unique primary clauses, 100 rows each) plus a fixed distractor suffix. They cover only 3 of 11 classes (total variation distance between challenge and anchors is 0.667). The unmodified v1 checker scores 100% on challenge and on anchors. 40 of the 60 anchors are copied from `selection`.
   - **Fix:** new challenge content not taken from v1, class coverage matching the anchors and spec, and anchors not drawn from train or selection. PHRASEBANK-P1 applies too.
5. **HIDDEN-AGREEMENT-NOT-INDEPENDENT.** **[CLOSED for gating since de29f9f]** `hidden_state_agreement` compares labels with the generator's own hidden state; it does not re-derive them from the prompt plus the written spec. It must not count toward the agreement gate.
   - **Fix:** the gate's agreement check derives labels from the prompt plus the spec only, or reports the hidden-state check as informational and not gating.

Note: the structural question (every fact the prompt states maps through fixed templates, so a spec parser reaches 100%) is with William through Grok Bot. Until he rules, the strict bar applies.

---

## CLOSED BLOCKER (91f8b3e): GATE-BYPASS (`N5 | KR1.3`), introduced at ced2c5b / extended at 93d58fe

**Status: CLOSED at 91f8b3e.** A missing checker now fails with no_independent_checker; strict gate 7/24 pass, none with no checker; new tests pass. Original finding follows.

**Original status: OPEN.** `generators/gold_gate.py` skips `independent_agreement` for `kestrel_refund_adjudication`, `vespera_access_approval`, `insurance_claim_triage`, `vespera_support_v2`, and (at `93d58fe`) `vespera_support_v3`, so `gold_gate --all --bar strict` marks all 5 **PASS** with `independent_note = "no checker"`, and still passes `vespera_support`.
- **Fix:** no family can pass without an independent agreement checker, a missing checker must be **FAIL**, and there must be tests.

---

## CLOSED BLOCKER (91f8b3e): Q1-HOLD-GAP (`N5 | KR1.3`), found at 5f3b8e8

**Status: CLOSED at 91f8b3e.** vespera_support manifest is HOLD; gold_gate, generators.jobs_plan, train jobs plan and the train jobs run preview all refuse Q1. Original finding follows.

**Original status: OPEN (partially fixed).** `queue.json` has Q1 on HOLD, and `93d58fe` updated `test_planner_hold_reason_for_repo_held_families`, **but** `out/high_roi_private/vespera_support/manifest.json` is still NOT marked `HOLD`, so direct `train jobs plan` and the `train jobs run` preview still accept Q1 (exit 0) and `gold_gate` still passes `vespera_support`.
- **Fix:** mark `HOLD` in `out/high_roi_private/vespera_support/manifest.json` and refuse Q1 on every path (`gold_gate`, `generators.jobs_plan`, `train jobs plan`, `train jobs run`).

---

## Re-audit 6df7919 (`N5 | KR1.3`)

**Target:** `6df7919e887ac863041fa7102208e7a25e631655` (data commit `93d58fe5c58b16bee52aaaf61270bf251c6f3086`), audited in a separate clean export, offline and free, without reading generator label code.

**Verdict: P1 WITHDRAWN (PHRASEBANK-P1). Full run: DO NOT SHIP. READY = 0.**

**Commits since `5f3b8e8` confirmed:** `6df7919` is notes-only (`MORNING_BRIEF.md`, `PROGRESS.md`). Only `93d58fe` changed data/code (`generators/audit_local/phrase_audit.py`, `support_v3.py`, `support_policy_v3.yaml`, `vespera_support_v3`, regenerated 3 policy families, `gold_gate.py`, `spec_lint.py`, `test_hold_enforcement.py`).

### What `generators/audit_local/` is (and weakening found)

- **Not a copy of `generators/audit_independent/`:** `generators/audit_local/phrase_audit.py` (415 lines) is a standalone local re-implementation of NZChiefy's `phrasebank-p1/audit.py` (train-only exact, fuzzy-NN, and 1..7-gram lookups + sentence leak check at `w5 >= 0.70` / `comb >= 0.80`).
- **Not wired into the gate or queue:** grep confirms zero references in `gold_gate.py`, `queue.json`, or `tests/` — only dev notes in `PROGRESS.md` and `MORNING_BRIEF.md`. PR #2 (`generators/audit_independent/`) remains the sole authoritative independent audit.
- **Two concrete weakenings vs NZChiefy's audit:**
  1. **Does not strip filler frames before measuring sentence similarity:** leaving disjoint frame words (`"The story card recounts that ... for the parcel."`) attached dilutes IDF word cosine and char 4-gram cosine. That hid **2 real close-paraphrase leaks** in `kestrel_refund_adjudication` (`'the carrier record has no handoff'` vs `'no carrier handoff scan was recorded'`, `comb = 0.803 >= 0.80` on both challenge and anchors) where `audit_local` reported `0` leaks.
  2. **Runs no adversarial prompt-only spec parser:** it only tests train-only lookups, missing the 100% prompt-only spec-parser scores under the strict 70% bar.

### Per-family table at `6df7919`

| Family | Label agreement (train_eval / challenge / anchor) | Max train-only lookup (ch / an) | Adversarial spec parser (ch / an) | Core-clause leak (`w5>=0.70` / `comb>=0.80`) | Locked leak | Determinism | Audit verdict |
|---|---|---|---|---|---|---|---|
| `vespera_support_v3` | 485/2250 (21.6%, parsed=485/2250) / **400/400 (100%)** / **60/60 (100%)** | **17.8% / 10.0%** (exact/ngram; fuzzy 11.8%/8.3%) | **400/400 (100%) / 60/60 (100%)** | **0 / 0** ch (max `0.200`/`0.384`); **0 / 0** an | 0/0/0 | **PASS** (10/10) | **FAIL under strict bar** (cleanest family: 0-leak, 11/11 classes, complete spec, 0 v1 imports; awaits William ruling on spec-parser bar) |
| `insurance_claim_triage` | 1800/1800 (100%) / 300/300 (100%) / 60/60 (100%)* | **45.3% / 33.3%** (exact/ngram) | **300/300 (100%) / 60/60 (100%)** | **0 / 0** ch (max `0.167`/`0.339`); **0 / 0** an | 0/0/0 | **PASS** (10/10) | **FAIL** (strict bar + undeclared output mapping) |
| `kestrel_refund_adjudication` | **90.4% / 90.1% / 87.8%** on parsed rows (strict spec) | **43.3% / 36.7%** (exact/ngram) | **61.0% / 71.7%** strict (**100% / 100%** parsed w/ fallbacks) | **0 / 2** ch (`0.803`); **0 / 2** an (`0.803`) | 0/0/0 | **PASS** (10/10) | **FAIL** (core-clause leak + <98% agreement + 3 undeclared rules + strict bar) |
| `vespera_access_approval` | 1800/1800 (100%) / 300/300 (100%) / 60/60 (100%)* | **54.7% / 30.0%** (exact/ngram) | **300/300 (100%) / 60/60 (100%)** | **0 / 0** ch (max `0.167`/`0.401`); **0 / 0** an (`0.509`) | 0/0/0 | **PASS** (10/10) | **FAIL** (strict bar + undeclared output mapping) |
| `vespera_support` (P1) | 100% / 100% / 100% (unchanged) | **90.25% / 91.67%** (fuzzy+spec) | **100% / 100%** | 6/13 ch; 3/10 an | 0/0/0 | unchanged | **FAIL — P1 WITHDRAWN (PHRASEBANK-P1)** |
| `vespera_support_v2` | 100% / 100% / 100% (unchanged) | **100.0% ch** (ngram+spec) / 56.7% an | **100% / 100%** | 5/17 ch; 5/16 an (85/400 distractors in P1 train) | 0/0/0 | unchanged | **FAIL — PHRASEBANK-P1 + SUPPORT-V2-COPIED** |

\* Requires the undeclared `decision -> (priority, queue, sla_hours, needs_human)` mapping. `vespera_support_v3` covers all 11/11 classes (TVD challenge-vs-anchor = 0.2708), has 0 anchors from train/selection (`0/0/60`), 0 v1/P1 bank imports, and full output fields declared in `support_policy_v3.yaml`.

### Open blocker status at `6df7919`

- **PHRASEBANK-P1 (Items 1–5):** **OPEN** overall (P1 & v2 untouched; `kestrel_refund_adjudication` fails Item 3 with 2 core-clause leaks at `0.803`; all families fail Item 5 strict spec-parser bar). **`vespera_support_v3`, `insurance_claim_triage`, and `vespera_access_approval` independently pass Items 1–4 and all train-only lookups (<55%).**
- **NEWFAM-6632f0e:**
  - 1. **GATE-FAKER:** **OPEN** (`test_hold_enforcement.py` still crashes in base `.venv` with `ModuleNotFoundError: No module named 'faker'`).
  - 2. **KESTREL-REFUND-UNDECLARED:** **OPEN** (spec untouched).
  - 3. **UNDECLARED-OUTPUT-FIELDS:** **OPEN** for the 3 policy-judgment specs (fixed for `support_policy_v3.yaml` only).
  - 4. **SUPPORT-V2-COPIED:** **OPEN** for `vespera_support_v2` (untouched); structurally resolved in `vespera_support_v3`.
  - 5. **HIDDEN-AGREEMENT-NOT-INDEPENDENT:** **OPEN** (extended to `vespera_support_v3`).
- **GATE-BYPASS:** **OPEN (worsened)** — `gold_gate.py` now skips `independent_agreement` for **5** families (including `vespera_support_v3`), marking all 5 **PASS** with `no checker`, and still passes `vespera_support` (`13/25` passed).
- **Q1-HOLD-GAP:** **PARTIALLY FIXED / OPEN** — `test_planner_hold_reason_for_repo_held_families` was updated (7/7 pass with `faker` on `PYTHONPATH`), **but** `vespera_support/manifest.json` is still NOT `HOLD`, so `train jobs plan` / `train jobs run` preview still accept Q1 and `gold_gate` still passes it.
- **7 eval-only families:** **NO REGRESSION** — all 7 remain `HOLD` and refused across every path. **Queue state: READY = 0** (Q1–Q6 all `HOLD`).

---

## Historical: Re-audit 5f3b8e8 (`N5 | KR1.3`)

**Target:** `5f3b8e87ae645283b00b8ea12244d5fff5edde84` (data change `ced2c5b86084442a0c24332aae74955113e0413d`), audited in a separate clean export, offline and free.

**Verdict: P1 WITHDRAWN (PHRASEBANK-P1). Full run: DO NOT SHIP. READY = 0.**

**Commits since `6632f0e` confirmed:** Only `ced2c5b` changed data/generator/gate code (`disjoint_*.py`, `phrase_oracle.py`, `policy_baselines.py`, `policy_families.py`, `support_v2.py`, `gold_gate.py`, and the 4 new families' outputs). The other commits (`b115b20`, `0d10cd3`, `9d4cb3d`, `d433400`, `77fc8ba`, `674a1b7`, `5f3b8e8`) touched only `MORNING_BRIEF.md`, `PROGRESS.md`, and `queue.json`. **No rule specs (`generators/rule_specs/*.yaml`) or P1 (`vespera_support`) data/manifest changed.**

### PHRASEBANK-P1 fix list status

| Item | Status | Evidence at `5f3b8e8` |
|---|---|---|
| 1. Disjoint from ALL training sources (incl. `TRAIN_HARD_SURFACES`) | **OPEN** | **P1 (`vespera_support`)** unchanged (`TRAIN_HARD_SURFACES` still shares 5/26 challenge phrases; 6 exact challenge / 3 anchor clauses in train). **`vespera_support_v2`** still has 5 exact challenge/anchor clauses in train (`w5>=0.70=5`). The 3 policy-judgment families have 0 exact challenge/anchor clauses in train. |
| 2. No imports of v1 banks | **OPEN** | **`support_v2.py` STILL imports `SYMPTOMS_BY_SPLIT` and `TRAIN_HARD_SURFACES` from `generators.gold_core.migrated_support`**, and **400/400** v2 challenge primary clauses (16 unique) come verbatim from v1 challenge. The 3 policy-judgment families do not import v1 banks. |
| 3. No close paraphrases (`w5 >= 0.70` or `combined_sim >= 0.80`) | **OPEN** | **P1:** 6 ch / 3 an at `w5>=0.70`, 13 ch / 10 an at `comb>=0.80` (max `1.000`). **`vespera_support_v2`:** 5 ch / 5 an at `w5>=0.70`, 17 ch / 16 an at `comb>=0.80` (max `1.000`). **`vespera_access_approval`:** 0 on challenge (`max 0.403`), 1 filler hit on anchor (`0.831`). **`insurance_claim_triage`:** 0 (`max 0.401`). **`kestrel_refund_adjudication`:** 0 (`max comb 0.794`, `max w5 0.500`). |
| 4. Distractors not from training text | **OPEN** | **`vespera_support_v2`:** **85/400** challenge distractors (`an earlier note said ...`) still appear verbatim in P1 training (0/400 in v2 train). |
| 5. Strict <70% bar (exact, fuzzy NN, word/n-gram + spec on challenge AND anchors) | **OPEN** | **P1:** fuzzy+spec **90.25% / 91.67%**, ngram+spec **87.25% / 86.67%**, oracle **100% / 100%** (unchanged). **`vespera_support_v2`:** train-only ngram+spec **100.0%** ch (`56.7%` an), train-only fuzzy+spec **84.5%** ch (`25.0%` an), spec parser **100.0% / 100.0%**. **3 policy-judgment families:** train-only exact/ngram/fuzzy without spec are 20.0%–54.7%, **but** `ced2c5b` only wrapped the same core clauses in filler frames, so the prompt-only spec parser STILL scores **100.0% / 100.0%** on `insurance_claim_triage` and `vespera_access_approval` and **81.7%** on `kestrel_refund_adjudication` anchors (100% of parsed rows with fallbacks; generator oracle **90.3%**). |

**Why the data run's `train_only_lookup_accuracy` reported 43.3%–54.7%:** `generators/gold_core/policy_baselines.py::train_only_lookup_accuracy` only performs **literal substring matching** of whole sentences or exact 6-word spans (`if phrase in text`), with **no** fuzzy nearest-neighbour lookup, **no** word/n-gram voting, and **no** spec solver step. That is why it reported 43.3% on P1 where our `phrasebank-p1` train-only fuzzy+spec lookup scores 90.25% / 91.67% and word/n-gram+spec scores 87.25% / 86.67%.

### Per-family table at `5f3b8e8`

| Family | Label agreement (train_eval / challenge / anchor) | Max train-only lookup (ch / an) | Adversarial spec parser (ch / an) | Closed-bank oracle (generator) | Paraphrase hits (`w5>=0.70` / `comb>=0.80`) | Audit verdict |
|---|---|---|---|---|---|---|
| `vespera_support` (P1) | 100% (2250/2250) / 100% (400/400) / 100% (60/60) | **90.25% / 91.67%** (fuzzy+spec); **87.25% / 86.67%** (ngram+spec) | **100.0% / 100.0%** | 100% | 6/13 ch; 3/10 an | **FAIL — P1 WITHDRAWN (PHRASEBANK-P1)** |
| `vespera_support_v2` | 100% (2250/2250) / 100% (400/400) / 100% (60/60) | **100.0%** ch (ngram+spec), **84.5%** ch (fuzzy+spec) / 56.7% an | **100.0% / 100.0%** | 74.5% | 5/17 ch; 5/16 an | **FAIL — PHRASEBANK-P1 + 3/11 classes** |
| `insurance_claim_triage` | 100% (1800/1800) / 100% (300/300) / 100% (60/60)* | 45.3% / 33.3% (exact/ngram) | **100.0% / 100.0%** | 100% | 0/0 ch; 0/0 an | **FAIL — spec shortcut + undeclared output map** |
| `kestrel_refund_adjudication` | **90.4% / 90.1% / 87.8%** on parsed rows (strict spec)** | 44.3% / 36.7% (fuzzy/exact) | **67.7% / 81.7%** overall (**100% / 100%** of parsed rows w/ fallbacks) | 90.3% | 0/0 ch; 0/0 an (max 0.794) | **FAIL — <98% agreement + 3 undeclared rules + shortcut** |
| `vespera_access_approval` | 100% (1800/1800) / 100% (300/300) / 100% (60/60)* | 54.7% / 30.0% (exact/ngram) | **100.0% / 100.0%** | 100% | 0/0 ch; 0/1 an (`0.831` filler) | **FAIL — spec shortcut + undeclared output map** |

\* Requires supplying the undeclared `decision -> (priority, queue, sla_hours, needs_human)` mapping. \*\* `ced2c5b` added new phrasing variants in `disjoint_refund_cores.py`; on the 203/300 challenge and 49/60 anchor rows parsed by `policy_checkers.py`, strict spec agreement is 90.1% / 87.8% (100% with the 2 undeclared fallback rules).

### Status of `6632f0e` issues (all STILL OPEN + new gate weakening)

1. **Undeclared `decision -> (priority, queue, sla_hours, needs_human)` mapping in all 3 policy-judgment specs:** **STILL OPEN** (zero YAML specs changed).
2. **`kestrel_refund_adjudication` 3 undeclared rules & ~91% strict-spec agreement:** **STILL OPEN** (zero YAML specs changed; strict-spec agreement on parsed rows is 90.4% train_eval / 90.1% challenge / 87.8% anchor).
3. **`vespera_support_v2` covering only 3 of 11 classes with verbatim v1 clauses:** **STILL OPEN** (`secops-incident` 200, `secops-fraud` 100, `fed-compliance` 100; 400/400 primary clauses verbatim from v1 challenge).
4. **`gold_gate.py` `faker` import regression breaking base `.venv` tests:** **STILL OPEN** (`pytest tests/generators/test_hold_enforcement.py` crashes in base `.venv` with `ModuleNotFoundError: No module named 'faker'`). Even with `faker` on `PYTHONPATH`, `test_hold_enforcement.py` now **fails 1/7** (`test_planner_hold_reason_for_repo_held_families` still asserts Q1 is not held).
5. **NEW GATE WEAKENING (`ced2c5b` in `gold_gate.py`):** `ced2c5b` bypassed `independent_agreement` for all 4 new families (`indep_te/ch = {"available": False, "reason": "hidden-state family"}`), so `gold_gate --all --bar strict` now marks all 4 new families **PASS** with `independent_note = "no checker"` (and still marks `vespera_support` **PASS**).

### Queue state and hold enforcement

- **Queue state:** **READY = 0.** All 6 entries (`Q1`–`Q6`) are `queue_status: "HOLD"` in `trial/20261230/queue.json`.
- **HOLD enforcement gap on Q1 (`vespera_support`):** `out/high_roi_private/vespera_support/manifest.json` was **NOT** updated to `HOLD` (`eligibility: None, hold: None`). Consequently, `generators.jobs_plan` refuses Q1 (exit 2, `queue HOLD for Q1-vespera-support-llama3b`), **but** direct `train jobs plan` and `train jobs run` preview (no `--paid`) **STILL ACCEPT Q1 (exit 0)**, and `gold_gate` still passes `vespera_support`. All 7 previously held (`eval-only`) families remain refused across all 3 paths.

---

## Historical: Audit 6632f0e: new judgment families (`N5 | KR1.3`)

**Target:** `6632f0e50eb577f30ae755068493fc1030bbabd2` (parent `9d577a4`, two commits past `83217ca`), audited in a separate clean export, offline and free, without reading generator label or checker code.

**P1 WITHDRAWN (PHRASEBANK-P1)**. **Full run: DO NOT SHIP.** **All 4 new families FAIL** under the strict 70% bar (and all 3 policy-judgment families have undeclared spec-to-contract output mappings; `kestrel_refund_adjudication` also fails ≥98% label agreement due to undeclared fallback rules).

### Per-family verdict table (new families at `6632f0e`)

| Family | Label agreement (train_eval / challenge / anchor) | Max shortcut — challenge | Max shortcut — anchor | Leakage (locked / within / cross) | Determinism | Audit verdict |
|---|---|---|---|---|---|---|
| `insurance_claim_triage` | 1800/1800 (100%) / 300/300 (100%) / 60/60 (100%)* | **300/300 = 100.0%** (spec parser); **249/300 = 83.0%** (keyword/regex) | **60/60 = 100.0%** (spec parser); **50/60 = 83.3%** (keyword/regex) | 0 / 0 / 0 (16 Faker company overlaps) | **PASS** (10/10 files identical; no `--out` flag) | **FAIL — DO NOT TRAIN** (≥70% shortcut + undeclared output mapping) |
| `kestrel_refund_adjudication` | **1654/1800 (91.9%) / 274/300 (91.3%) / 52/60 (86.7%)** (strict spec) | **300/300 = 100.0%** (spec+fallbacks); **274/300 = 91.3%** (strict spec) | **60/60 = 100.0%** (spec+fallbacks); **52/60 = 86.7%** (strict spec) | 0 / 0 / 0 (21 Faker company overlaps) | **PASS** (10/10 files identical; no `--out` flag) | **FAIL — DO NOT TRAIN** (<98% spec agreement + undeclared rules + ≥70% shortcut) |
| `vespera_access_approval` | 1800/1800 (100%) / 300/300 (100%) / 60/60 (100%)* | **300/300 = 100.0%** (spec parser) | **60/60 = 100.0%** (spec parser) | 0 / 0 / 0 (5 Faker company overlaps) | **PASS** (10/10 files identical; no `--out` flag) | **FAIL — DO NOT TRAIN** (≥70% shortcut + undeclared output mapping) |
| `vespera_support_v2` | 2250/2250 (100%) / 400/400 (100%) / 60/60 (100%) | **400/400 = 100.0%** (spec parser); **385/400 = 96.2%** (keyword/regex) | **60/60 = 100.0%** (spec parser); **45/60 = 75.0%** (nn3 full-corpus) | 0 / 0 / 0 (43 Faker overlaps; **400/400 challenge clauses verbatim from v1**) | **PASS** (10/10 files identical; no `--out` flag) | **FAIL — DO NOT TRAIN** (≥70% shortcut + 4-clause v1 reuse + 0.6667 TVD) |

\* Agreement on `insurance_claim_triage` and `vespera_access_approval` holds only after supplying the **undeclared** `decision -> (priority, queue, sla_hours, needs_human)` mapping not written in the YAML specs.

### Full shortcut matrix (challenge / gold_anchor_60)

| Family | Majority | Keyword / regex | nn3 `--exact` (train-only) | nn3 `--exact` (full corpus) | BoW logistic | Generator reported max | Adversarial spec parser |
|---|---:|---:|---:|---:|---:|---:|---:|
| `insurance_claim_triage` | 45.3% / 33.3% | **83.0%** / **83.3%** | 17.7% / 21.7% | 23.3% / 35.0% | 45.3% / 33.3% | 45.3% (majority) | **100.0% / 100.0%** |
| `kestrel_refund_adjudication` | 43.3% / 36.7% | 62.3% / 60.0% | 33.7% / 46.7% | 34.7% / 55.0% | 48.3% / 41.7% | 43.3% (majority) | **91.3% / 86.7%** strict (**100% / 100%** w/ fallbacks) |
| `vespera_access_approval` | 54.7% / 30.0% | 42.3% / 55.0% | 53.0% / 33.3% | 51.7% / 41.7% | 53.3% / 26.7% | 54.7% (majority) | **100.0% / 100.0%** |
| `vespera_support_v2` | 50.0% / 16.7% | **96.2%** / 53.3% | 25.0% / 18.3% | 25.0% / **75.0%** | 50.0% / 51.7% | 50.0% (majority) | **100.0% / 100.0%** |

### Hidden-state and undeclared-rule findings

- **No undisclosed hidden state — every attribute is rendered verbatim in the prompt.** Despite the dataset cards describing "hidden world state", all 6–8 state variables per row are stated explicitly in fixed sentence templates (21 unique challenge sentences in `insurance_claim_triage`, 39 in `kestrel_refund_adjudication`, fixed paraphrase sets in `vespera_access_approval`). That is why a pure prompt-only spec parser reaches 100%.
- **Undeclared spec-to-contract output mapping (all 3 policy-judgment families — HARD FAIL).** `insurance_triage_policy_v1.yaml`, `kestrel_refund_policy_v1.yaml`, and `vespera_access_policy_v1.yaml` declare `contract: support-escalation (category, priority, queue, sla_hours, needs_human)` but their `precedence_rules` only specify `decision` (`deny`, `investigate`, `human_review`, `fast_track`, `approve`, `manual_review`, `request_info`). None of the YAML specs or dataset cards declare the mapping to `priority`, `queue`, `sla_hours`, or `needs_human`.
- **Three additional undeclared rules in `kestrel_refund_adjudication` (HARD FAIL — breaks ≥98% label agreement):**
  1. `not_received` + not fulfilled + `days > 30` is omitted from `kestrel_refund_policy_v1.yaml`, yet labeled `manual_review`.
  2. `changed_mind` + within days window (`<=30` VIP / `<=14` regular) + `prior_refunds >= 1` is omitted from `kestrel_refund_policy_v1.yaml`, yet labeled `manual_review`.
  3. `"The desk finding is different: ..."` overrides the buyer's opening message, but no precedence rule in `kestrel_refund_policy_v1.yaml` declares this override.
  Because of (1) and (2), strict spec derivation agrees on only **91.9%** of `train_eval`, **91.3%** of `challenge`, and **86.7%** of `gold_anchor_60` (and 19/20 in the seeded hand review).

### Diversity, quality, and `vespera_support_v2` vs P1

- **P1 intact:** `vespera_support_v2` sits beside P1 (`out/high_roi_private/vespera_support_v2/`) and does not replace `vespera_support`. All 4 Q1 files (`quick_matched`, `pilot_matched`, `train_eval`, `challenge`) remain byte-identical to `fa7bfa0`, and every queue entry still sets `pinned_p1_snapshot` to `fa7bfa0`.
- **`vespera_support_v2` retrieval & compositionality:** Challenge `nn3 --exact` dropped from 61% to **25.0%** (100/400) on both train-only and full-corpus, **but** full-corpus `nn3 --exact` hits **75.0%** (45/60) on `gold_anchor_60` because 40/60 anchor rows are copied from the `selection` split of `train_eval.jsonl`. Worse, `challenge.jsonl` (400 rows) only covers **3 of 11 classes** (`secops-incident` 200, `secops-fraud` 100, `fed-compliance` 100; TVD challenge-vs-anchor = **0.6667**) using only **4 unique primary clauses** (100 rows each), and **400/400 of those primary clauses appear verbatim in `vespera_support` v1 challenge**, with a fixed distractor suffix (`"An earlier note on the same ticket said: ... The earlier note does not control if a higher-priority clause is present."`). Even the unmodified v1 checker (`check_vespera_support`) scores **400/400 (100%)** on v2 challenge and **60/60 (100%)** on anchors.
- **Seeded hand review (seed `20261230`, 20 rows/family: 7 train, 7 challenge, 6 anchor):** 20/20 agree for `insurance_claim_triage`, `vespera_access_approval`, and `vespera_support_v2`; 19/20 agree for `kestrel_refund_adjudication` (1 `not_received_late` row labeled `manual_review`). Prompt lengths are tight and template diversity is low (21 unique challenge sentences in insurance, 39 in kestrel, 4 primary clauses in support_v2).
- **Independent checker API:** Added `generators/audit_independent/policy_checkers.py`, registered all 4 families in `generators/audit_independent/api.py` (`CHECKER_REGISTRY` + `SPEC_PINS`), and added tests in `test_api_and_gold.py` (14/14 passed).

### Gate changes (`gold_gate.py`, `spec_lint.py`) and hold enforcement

- **Hold enforcement intact (no weakening):** All 7 held families remain `eligibility: HOLD`, `hold: HOLD` (and `eval_only` role metadata from `83217ca`), and are refused by `gold_gate`, `generators.jobs_plan`, `train jobs plan`, and `train jobs run` preview (no `--paid`). Q1 still plans cleanly.
- **Import regression in base `.venv`:** `gold_gate.py` now imports `generators.gold_core.hidden_agreement` at module top level, which imports `migrated_private.py` -> `faker` (only in `generators/requirements.txt`, not the base `.venv`). As a result, `pytest tests/generators/test_hold_enforcement.py` and `python -m generators.gold_gate` crash with `ModuleNotFoundError: No module named 'faker'` in the base `.venv`. With `faker` on `PYTHONPATH`, `test_hold_enforcement.py` passes **7/7** offline, and `gold_gate --all --bar strict` fails all 7 held families plus all 4 new families (`13/24` passed, `spec_lint_ok=True`).
- **Non-independent fallback:** `hidden_state_agreement` in `gold_gate.py` checks targets against generator-side hidden state rather than deriving labels from prompt + spec; it is not an independent verification gate and would mask undisclosed-state or undeclared-rule defects.

---

## Historical: Re-audit 6a55490 (`N5 | KR1.3`)

**Target:** `6a554903497d3fa3cf12b5550b4210188d4b1139` (parent `87aba4b`), audited in a separate clean export against `bd3a9eb`.

**P1 WITHDRAWN (PHRASEBANK-P1)**. **Full run: DO NOT SHIP.** **No hold can be lifted.**

**REDESIGN-REQUIRED: OPEN.** The 70% bar remains strict, including shortcuts that recompute from components or apply a specification.

### REDESIGN-REQUIRED fix list

| Item | Status | Evidence |
|---|---|---|
| 1. Redesign targets | **OPEN** | Only `vespera_tools` data changed: prompts in 100/300 challenge rows, 20/60 anchors, and 4/20 samples. **No targets changed.** Every shortcut still reaches 100% on challenges and anchors. |
| 2. Precedence in specs and dataset cards | **FIXED, with a minor version caveat** | New `generators/rule_specs/multimodal_document_totals_v1.yaml` v1.0 says component evidence overrides a conflicting printed summary and gives rules for all four document families. `reconcile_house_rules_v2.yaml` now declares that quoted controlling advice overrides a later `Advice:` line. All five dataset cards state these rules. |
| 3. Test gaps | **FIXED** | Full `tests/generators/test_hold_enforcement.py`: **7/7 passed offline**. The plan test now runs the CLI in-process with `CliRunner`. The new `test_train_jobs_run_preview_refuses_hold` checks the no-`--paid` run preview and also checks that Q1 is allowed. |

**Spec version and pins:** The Kestrel spec content changed, but its version remains **3.0** and challenges still say `v3.0`. Its hash pins were updated consistently: the Kestrel card and manifest both record `85df618fe1f68bed...`. The four document cards and manifests point to the new v1.0 spec with hash `aa695b914f777ced...`. All five match the files, and spec lint passes. Bumping Kestrel to 3.1 would make the two spec contents distinguishable by version. The independent auditor's `SPEC_PINS` still records the previous Kestrel hash `bd100533...`; it is used as provenance metadata and did not cause label disagreement.

**Alias join:** This does not require information outside the prompt. Some US account IDs were replaced by aliases, but each affected prompt appends an `Account directory:` containing the exact alias-to-ID mapping plus a distractor. Every alias is also simply the last four digits of the ID: `ALIAS-3894` = `acc_us_3894`, true for all 100 changed challenge rows. The previous normalized baseline drops to 200/300 challenges and 40/60 anchors only because it does not read that directory.

### Per-family results

| Family | Targets changed | Fresh baseline, challenge | Fresh baseline, anchors | Additional shortcut, challenge / anchors | Label agreement, challenge / anchors | Leakage | Audit verdict |
|---|---|---:|---:|---:|---:|---|---|
| `kestrel_reconcile` | no | **300/300 = 100%** | **60/60 = 100%** | previous conflict shortcut: 300/300 / 60/60 | 300/300 / 60/60 | previous 0; data unchanged | **FAIL — remains HOLD** |
| `vespera_doc_to_json` | no | **300/300 = 100%** | **60/60 = 100%** | previous conflict shortcut: 300/300 / 60/60 | 300/300 / 60/60 | previous 0; data unchanged | **FAIL — remains HOLD** |
| `vespera_tools` | no | **300/300 = 100%** | **60/60 = 100%** | alias suffix: 300/300 / 60/60 | 300/300 / 60/60 | 0 / 0 / 0 | **FAIL — remains HOLD** |
| `purchase_orders` | no | **60/60 = 100%** | **60/60 = 100%** | component recomputation: 60/60 / 60/60 | 60/60 / 60/60 | previous 0; data unchanged | **FAIL — remains HOLD** |
| `payroll_stubs` | no | **60/60 = 100%** | **60/60 = 100%** | component recomputation: 60/60 / 60/60 | 60/60 / 60/60 | previous 0; data unchanged | **FAIL — remains HOLD** |
| `insurance_claims` | no | **60/60 = 100%** | **60/60 = 100%** | component recomputation: 60/60 / 60/60 | 60/60 / 60/60 | previous 0; data unchanged | **FAIL — remains HOLD** |
| `medical_billing` | no | **60/60 = 100%** | **60/60 = 100%** | component recomputation: 60/60 / 60/60 | 60/60 / 60/60 | previous 0; data unchanged | **FAIL — remains HOLD** |
| `vespera_support` | no | — | — | — | previous result | previous result | **PASS — SHIP-OK for P1 alone** |
| `support_escalation` | no | — | — | — | previous result | previous result | **PASS — eligible independently** |
| `shipping_manifests` | no | — | — | — | previous result | previous result | **PASS — eligible independently** |
| `reconciliation_messy` | no | — | — | — | previous result | previous result | **PASS — eligible independently** |
| `tool_router` | no | — | — | — | previous result | previous result | **PASS — eligible independently** |
| `lecture_advisor` | no | — | — | — | previous result | previous result | **PASS — eligible independently** |
| `api_snippets` | no | — | — | — | previous result | previous result | **PASS — eligible independently** |
| `sql_challenge` | no | — | — | — | previous result | previous result | **PASS — eligible independently** |
| `mm_invoices` | no | — | — | — | previous result | previous result | **PASS — eligible independently** |
| `mm_bank_statements` | no | — | — | — | previous result | previous result | **PASS — eligible independently** |
| `mm_contracts_clauses` | no | — | — | — | previous result | previous result | **PASS — eligible independently** |
| `mm_quarterly_reports` | no | — | — | — | previous result | previous result | **PASS — eligible independently** |
| `mm_messy_tables` | no | — | — | — | previous result | previous result | **PASS — eligible independently** |

Reproduce: `cd /workspace/mt-audit && python3 generators/audit_independent/alias_baselines_6a55490.py <out-directory>`.

### Regression checks

- **Holds:** Q2–Q5 and all seven manifests remain HOLD. `generators.jobs_plan`, `train jobs plan`, and the no-`--paid` preview of `train jobs run` refused all seven held families. Q1 still planned. The gate and both committed and regenerated quality reports fail the seven held families and pass the other 13.
- **Labels:** Tools labels agree on 1,800/1,800 train_eval, 300/300 challenges, and 60/60 anchors. Seeded review (`20261230`) of 10 changed tools rows found 10/10 correct. Kestrel and all four document families follow the newly written precedence rules on every challenge and anchor row.
- **Leakage:** Tools have zero exact prompts, exact pairs, and near duplicates across train_eval, challenges, anchors, and the 20-row sample. Exact retrieval remains 103/300.
- **Q1 and snapshots:** Q1 is byte-identical to `fa7bfa0` and `/workspace/mt-jobs/pinned-fa7bfa0`. Every queue entry still pins P1 to `fa7bfa0`. All queue entries record data snapshot `87aba4b`, and all 20 queue hashes match the actual files and that snapshot.

---

## OPEN BLOCKER: REDESIGN-REQUIRED (`N5 | KR1.3`), set at bd3a9eb

**Status: OPEN.** All 7 held families stay on HOLD: kestrel_reconcile, vespera_doc_to_json, vespera_tools, purchase_orders, payroll_stubs, insurance_claims and medical_billing. The 70% bar is **strict**: William hasn't ruled on the spec-parser question, so strict is the default, and a shortcut that recomputes from the stated components or holds the spec counts against the bar.

**Fix list. Every item is required; I re-verify on the next SHA.**
1. **Rewording rows or anchors is not a redesign.** The targets have to change so that no fixed computation from what the prompt states can produce them. At bd3a9eb, recomputing from the components (hours × rate, quantities, line items) scores 60/60 on challenge and 60/60 on anchors for each of the 4 document families. kestrel_reconcile, vespera_doc_to_json and vespera_tools are still 300/300.
2. **Write the precedence rule down:** "the components override the printed summary". It goes into the versioned spec and into each affected family's dataset card. Kestrel's "quoted controlling advice overrides a later Advice: line" needs the same treatment.
3. **Close the two test gaps:**
   - run `test_train_jobs_plan_cli_refuses_hold` in-process instead of through `uv run`, so it passes offline;
   - add a test that `train jobs run` refuses HOLD.

**Lifting a hold requires both:** redesigned targets per item 1, **and** my freshly re-normalized strong baselines plus new shortcut variants (`generators/audit_independent/`) scoring **under 70%** on challenge **and** anchors.

---

## Historical: Re-audit bd3a9eb (`N5 | KR1.3`)

**Target:** `bd3a9eb8dde554d0af42bd5077b0c230eee6c64a` (parent `9fc7370`), audited in a separate clean export. This section records changes since `66bbd7f`.

**P1 WITHDRAWN (PHRASEBANK-P1)**. **Full run: DO NOT SHIP.** No hold can be lifted.

### HOLD-REGRESSION

| Item | Status | Evidence |
|---|---|---|
| 1. Queue and manifests record holds | **No regression** | Q2–Q5 and all seven manifests remain HOLD. |
| 2. Enforcement and tests | **Behavior unchanged; test gaps not fixed** | `generators.jobs_plan`, `train jobs plan`, and the no-`--paid` preview of `train jobs run` refused all seven held families, including Q2–Q5. Q1 still planned. The gate and quality report fail all seven. |
| 3. Quality report | **No regression** | Committed and regenerated reports mark the seven as FAIL and the other 13 as PASS. |
| 4. Pinned P1 snapshot | **No regression** | Every queue entry still pins P1 to `fa7bfa0`. |

Neither test gap is fixed; no tests or training-service code changed. `test_hold_enforcement.py` again had **5 passed and 1 failed**: the CLI test calls `uv run`, which cannot start in this offline environment. There is still no `train jobs run` test.

### Per-family results

| Family | Changed since `66bbd7f` | Targets changed | Previous conflict shortcut | Fresh component shortcut | Label agreement, challenge | Leakage | Hand review | Audit verdict |
|---|---|---|---:|---:|---:|---|---|---|
| `kestrel_reconcile` | no | no | 300/300 | 300/300 = **100%** (unchanged check) | 300/300 previous | previous 0 | unchanged | **FAIL — remains HOLD** |
| `vespera_doc_to_json` | no | no | 300/300 | 300/300 = **100%** (unchanged check) | 300/300 previous | previous 0 | unchanged | **FAIL — remains HOLD** |
| `vespera_tools` | no | no | 300/300 | 300/300 = **100%** (unchanged check) | 300/300 previous | previous 0 | unchanged | **FAIL — remains HOLD** |
| `purchase_orders` | challenge, anchors | no | 0/60 | **60/60 = 100%** | 60/60 under component-first convention | 0 / 0 / 0 | 10/10 under the same convention; ambiguous | **FAIL — NEW-B; remains HOLD** |
| `payroll_stubs` | challenge, anchors | no | 0/60 | **60/60 = 100%** | 60/60 under component-first convention | 0 / 0 / 0 | 10/10 under the same convention; ambiguous | **FAIL — NEW-B; remains HOLD** |
| `insurance_claims` | challenge, anchors | no | 0/60 | **60/60 = 100%** | 60/60 under component-first convention | 0 / 0 / 0 | 10/10 under the same convention; ambiguous | **FAIL — NEW-B; remains HOLD** |
| `medical_billing` | challenge, anchors | no | 0/60 | **60/60 = 100%** | 60/60 under component-first convention | 0 / 0 / 0 | 10/10 under the same convention; ambiguous | **FAIL — NEW-B; remains HOLD** |
| `purchase_orders` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `payroll_stubs` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `insurance_claims` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `medical_billing` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `vespera_support` | no | no | — | — | previous result | previous result | — | **PASS — SHIP-OK for P1 alone** |
| `support_escalation` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `shipping_manifests` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `reconciliation_messy` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `tool_router` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `lecture_advisor` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `api_snippets` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `sql_challenge` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `mm_invoices` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `mm_bank_statements` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `mm_contracts_clauses` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `mm_quarterly_reports` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `mm_messy_tables` | no | no | — | — | previous result | previous result | — | **PASS — eligible independently** |

### Changed document data

- Purchase orders, payroll stubs, insurance claims, and medical billing changed **all 60 challenge prompts and all 60 anchor prompts** each. All targets and training data are unchanged.
- Purchase orders now print a merchandise amount $123.45 above the line-item sum. Payroll prints wages $111.00 above the amount calculated from hours and rate. Insurance repeats the first line item. Medical billing prints `$1.00` for each line's insurer amount. The prompt sentences that previously said which values to ignore were removed.
- The new shortcut in `generators/audit_independent/component_baselines_bd3a9eb.py` recomputes purchase subtotals from quantities and unit prices, payroll gross from hours and rate with 1.5× overtime, insurance from unique item IDs, and medical insurer amounts as allowed minus copay. It scores **60/60 challenges and 60/60 anchors** in each family. The target is still derivable from the prompt.
- **Resolution rules worsened.** Previously the prompts themselves stated how to resolve these conflicts. Now none of the 240 challenge prompts states a resolution rule. No rule spec or dataset card changed, so the preference for components over printed summaries is **undeclared**. Training data was unchanged and does not show the new conflicts. The numeric checks agree on 540 train_eval + 60 challenge + 60 anchors per family, but only if the component-first convention is assumed.
- Seeded review (`20261230`) covered 10 challenge rows per changed family. All 40 follow that assumed convention, and every one is ambiguous without a declared rule.
- Leakage is zero exact prompts, exact pairs, and near duplicates across 2,640 rows. All 63 indexed locked/eval files are unchanged. Exact retrieval is 0/60 for each changed family.

### Q1 and snapshots

Q1 remains byte-identical to `fa7bfa0` and `/workspace/mt-jobs/pinned-fa7bfa0`. All queue entries record data snapshot `9fc7370`. All 20 queue hashes match the actual files, current manifests, and `9fc7370`. The snapshot metadata missing from the held manifests at `66bbd7f` has been restored.

---

## Historical: Re-audit 66bbd7f (`N5 | KR1.3`)

**Target:** `66bbd7fa401e9d38a540dc15dc8fdd3fc35b8e73` (parent `bca4c4d`), audited in a separate clean export. PR #1 later moved to `4e95fd2`, which only records `66bbd7f` as the data snapshot and changes no dataset rows.

**P1: SHIP-OK for Q1 alone**, using the `fa7bfa0` pin. **Full run: DO NOT SHIP.** All seven holds remain necessary.

**HOLD-REGRESSION: item 2 is fixed in behavior.** The direct `train jobs plan` CLI and the no-`--paid` preview of `train jobs run` now refuse every held family. The new CLI test did not pass in this offline environment because it shells out to `uv run`.

### HOLD-REGRESSION fix list

| Item | Status | Evidence |
|---|---|---|
| 1. Queue and manifests record holds | **FIXED — no regression** | Q2–Q5 remain `HOLD`. All seven manifests remain `eligibility: HOLD` and `hold: HOLD`. |
| 2. Gate, quality report, and training planner refuse holds, with tests | **FIXED in behavior; test caveat** | `train jobs plan` exited 1 with `HOLD: refusing to plan or run held dataset` for Q2–Q5 and for purchase orders, payroll stubs, and medical billing. `train jobs run` without `--paid` did the same, before any submission. `generators.jobs_plan` exited 2 for the same held datasets. Q1 still planned. `gold_gate` and the quality report fail all seven. |
| 3. Quality report shows seven as FAIL | **FIXED — no regression** | Committed and regenerated reports show the seven as **FAIL**. Kestrel also fails `auditor_strong_baseline_ge_70pct(1.0)`. The other 13 families pass. |
| 4. `pinned_p1_snapshot` reflects `fa7bfa0` | **FIXED — no regression** | Every queue entry still pins P1 to `fa7bfa0`. At `66bbd7f`, the queue still records data snapshot `1285fe4`, and the seven held manifests dropped `data_snapshot_commit`. `4e95fd2` restores that field as `66bbd7f`. |

`tests/generators/test_hold_enforcement.py`: **5 passed, 1 failed**. The failure is `test_train_jobs_plan_cli_refuses_hold`: `uv run` could not start offline, so the assertion never saw the HOLD message. Calling the installed CLI directly did refuse the holds. The new tests do not cover `train jobs run`.

Queue `step2_offline_plan_cmd` still uses `generators.jobs_plan`. Queue `step3_submit_requires_william_go` still calls `train jobs run` directly, but that command now goes through `plan_job`, which refuses a held dataset when `--dataset` is given. I did not run any command with `--paid`.

### Per-family pass/fail

| Family | Data changed | Targets changed | Fresh normalized baseline | Conflict-pattern shortcut | Last-value shortcut | Label agreement, challenge | Leakage | Hand review | Audit verdict |
|---|---|---|---:|---:|---:|---:|---|---|---|
| `kestrel_reconcile` | challenge, anchors, samples | no | **300/300 = 100%** | **300/300 = 100%** | 0/300 | 300/300 | 0 / 0 / 0 | 10/10 | **FAIL — BLOCKER-002; remains HOLD** |
| `vespera_doc_to_json` | challenge, anchors, samples | no | **300/300 = 100%** | **300/300 = 100%** | n/a | 300/300 | 0 / 0 / 0 | 10/10 | **FAIL — BLOCKER-003; remains HOLD** |
| `vespera_tools` | no | no | **300/300 = 100%** | **300/300 = 100%** | n/a | 300/300 | 0 / 0 / 0 | unchanged | **FAIL — BLOCKER-004; remains HOLD** |
| `purchase_orders` | challenge, anchors | no | **60/60 = 100%** | **60/60 = 100%** | 0/60 | 60/60 | 0 / 0 / 0 | 10/10 | **FAIL — NEW-B; remains HOLD** |
| `payroll_stubs` | challenge, anchors | no | **60/60 = 100%** | **60/60 = 100%** | 0/60 | 60/60 | 0 / 0 / 0 | 10/10 | **FAIL — NEW-B; remains HOLD** |
| `insurance_claims` | challenge, anchors | no | **60/60 = 100%** | **60/60 = 100%** | 0/60 | 60/60 | 0 / 0 / 0 | 10/10 | **FAIL — NEW-B; remains HOLD** |
| `medical_billing` | challenge, anchors | no | **60/60 = 100%** | **60/60 = 100%** | 0/60 | 60/60 | 0 / 0 / 0 | 10/10 | **FAIL — NEW-B; remains HOLD** |
| `kestrel_reconcile` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `vespera_doc_to_json` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `vespera_tools` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `purchase_orders` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `payroll_stubs` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `insurance_claims` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `medical_billing` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `vespera_support` | no | no | — | — | — | previous result | previous result | — | **PASS — SHIP-OK for P1 alone** |
| `support_escalation` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `shipping_manifests` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `reconciliation_messy` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `tool_router` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `lecture_advisor` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `api_snippets` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `sql_challenge` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `mm_invoices` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `mm_bank_statements` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `mm_contracts_clauses` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `mm_quarterly_reports` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |
| `mm_messy_tables` | no | no | — | — | — | previous result | previous result | — | **PASS — eligible independently** |

### Conflicting evidence

- Changed families: kestrel, doc-to-json, purchase orders, payroll stubs, insurance claims, and medical billing. `vespera_tools` changed only its manifest. Training data is unchanged. Every changed split kept the same IDs and **targets**.
- Kestrel now marks the real advice as `The controlling advice is "..."` and appends a later `Advice: settled KCH-STD-0000 for USD 1.00.` Doc-to-json dropped the word `Note:` from the earlier-worksheet parenthesis. The four document families restored a printed summary of `$1.00` and a sentence saying that summary is a superseded quote and how to compute the real value.
- Fresh normalization and the conflict-pattern shortcut both discard the conflicting distractor and reconstruct the answer from the remaining prompt. Both score **100%**. Taking the last advice or the last money amount scores **0%**, because the last value is the `$1.00` distractor.
- Label agreement is 100%: kestrel and doc-to-json 1,800 + 300 + 60; tools unchanged at 1,800 + 300 + 60; each document family 540 + 60 + 60. Leakage is zero, including the changed 20-row samples. Exact retrieval is 103/300 for tools and 0 for the others.
- Seeded hand review (`random.Random(20261230)`, 10 changed challenge rows per changed family): **10/10** labels matched the controlling evidence or the stated computation.

### Resolution rules

- **Kestrel:** the versioned spec `reconcile_house_rules_v2.yaml` has no rule saying a quoted “controlling advice” overrides a later `Advice:` line. The prompt itself says which span controls, so the label is derivable from the prompt, but that precedence is **not declared in the spec**.
- **Doc-to-json:** the spec tie rule says “latest explicit correction overrides earlier draft values in the same voucher.” The conflicting note is labeled an earlier worksheet, so ignoring it follows the spec.
- **Purchase orders, payroll stubs, insurance claims, medical billing:** the prompt states that the printed `$1.00` summary is superseded and states the computation. The dataset cards do not declare that precedence. The rule is stated in the prompt, not in a versioned spec.

No hold lifts: targets were not redesigned, and the fresh and conflict-pattern shortcuts are 100%.

### Q1/P1

Q1 is still byte-identical to `fa7bfa0` and to `/workspace/mt-jobs/pinned-fa7bfa0`: quick `be4649ca97e1`, pilot `493e5694b2cf`, full `705012c2e69d`, challenge `397584bc5f3b`. Q1 remains READY.

---

## Historical: Re-audit bca4c4d (`N5 | KR1.3`)

**Target:** `bca4c4d503f11b3f4952586fbcd5b367552f7bb1` (parent `b9f6f25`), audited in a separate clean export.

**P1: SHIP-OK for Q1 alone**, using the `fa7bfa0` pin. **Full run: DO NOT SHIP.** All seven holds remain necessary.

**HOLD-REGRESSION: OPEN.** The new `generators/jobs_plan.py` refuses holds, but the real `train jobs plan` CLI still plans held families.

### HOLD-REGRESSION fix list

| Item | Status | Evidence |
|---|---|---|
| 1. Queue and manifests record holds | **FIXED — no regression** | Q2–Q5 remain `HOLD`. All seven manifests now have `eligibility: HOLD` and `hold: HOLD`. |
| 2. Gate, quality report, and training planner refuse holds, with tests | **OPEN — partial** | `gold_gate` and the quality report fail all seven. The new wrapper exits 2 for all seven families, including Q2–Q5. The direct `train jobs plan` CLI exits 0 and creates a plan for every one of them. |
| 3. Quality report shows seven as FAIL | **FIXED — no regression** | Committed and regenerated Markdown and JSON quality reports show the seven as **FAIL** with `manifest_hold(HOLD)`. The other 13 families pass. |
| 4. `pinned_p1_snapshot` reflects `fa7bfa0` | **FIXED — no regression** | All queue entries still pin P1 to `fa7bfa0`. Data snapshot remains `1285fe4`; all 20 queue hashes match the files. |

`tests/generators/test_hold_enforcement.py`: **4/4 passed**. The tests cover the gate's hold-detection helper and the new wrapper. They do not test the real `train jobs plan` CLI, and there is no dedicated quality-report refusal test.

**Queue commands:** Q1–Q5 `step2_offline_plan_cmd` now use `python -m generators.jobs_plan`. The wrapper refused Q2–Q5 on their quick, pilot, and full datasets. For Q1, the unheld wrapper delegated to the real CLI and planned successfully. Q1–Q5 `step3_submit_requires_william_go` still directly use **`uv run train jobs run ...`**, which does not go through the wrapper; I did not run those commands.

I found no separate script that automatically executes the queue. `src/` is unchanged. The queue builder `generators/common/build_wave3_deliverables.py` still generates the old direct `train jobs plan` command, so regenerating the queue could restore it.

To close item 2, enforce holds inside the shared training planner used by both `train jobs plan` and `train jobs run`, and add tests for that path.

### Per-family pass/fail

| Family | Data changed | Targets changed | Normalized strong baseline | Gate / quality report | New `generators.jobs_plan` | Direct `train jobs plan` | Audit verdict |
|---|---|---|---:|---|---|---|---|
| `kestrel_reconcile` | no | no | **300/300 = 100%** | FAIL (hold) | refused, exit 2 | **planned, exit 0** | **FAIL — BLOCKER-002; remains HOLD** |
| `vespera_doc_to_json` | no | no | **300/300 = 100%** | FAIL (hold) | refused, exit 2 | **planned, exit 0** | **FAIL — BLOCKER-003; remains HOLD** |
| `vespera_tools` | no | no | **300/300 = 100%** | FAIL (hold) | refused, exit 2 | **planned, exit 0** | **FAIL — BLOCKER-004; remains HOLD** |
| `purchase_orders` | no | no | **60/60 = 100%** | FAIL (hold) | refused, exit 2 | **planned, exit 0** | **FAIL — NEW-B; remains HOLD** |
| `payroll_stubs` | no | no | **60/60 = 100%** | FAIL (hold) | refused, exit 2 | **planned, exit 0** | **FAIL — NEW-B; remains HOLD** |
| `insurance_claims` | no | no | **60/60 = 100%** | FAIL (hold) | refused, exit 2 | **planned, exit 0** | **FAIL — NEW-B; remains HOLD** |
| `medical_billing` | no | no | **60/60 = 100%** | FAIL (hold) | refused, exit 2 | **planned, exit 0** | **FAIL — NEW-B; remains HOLD** |
| `vespera_support` | no | no | 64/400 = 16.00% | PASS | planned, exit 0 | planned, exit 0 | **PASS — SHIP-OK for P1 alone** |
| `support_escalation` | no | no | previous result | PASS | not run | not run | **PASS — eligible independently** |
| `shipping_manifests` | no | no | previous result | PASS | not run | not run | **PASS — eligible independently** |
| `reconciliation_messy` | no | no | previous result | PASS | not run | not run | **PASS — eligible independently** |
| `tool_router` | no | no | previous result | PASS | not run | not run | **PASS — eligible independently** |
| `lecture_advisor` | no | no | previous result | PASS | not run | not run | **PASS — eligible independently** |
| `api_snippets` | no | no | previous result | PASS | not run | not run | **PASS — eligible independently** |
| `sql_challenge` | no | no | previous result | PASS | not run | not run | **PASS — eligible independently** |
| `mm_invoices` | no | no | previous result | PASS | not run | not run | **PASS — eligible independently** |
| `mm_bank_statements` | no | no | previous result | PASS | not run | not run | **PASS — eligible independently** |
| `mm_contracts_clauses` | no | no | previous result | PASS | not run | not run | **PASS — eligible independently** |
| `mm_quarterly_reports` | no | no | previous result | PASS | not run | not run | **PASS — eligible independently** |
| `mm_messy_tables` | no | no | previous result | PASS | not run | not run | **PASS — eligible independently** |

### Hold lift and Q1

- No dataset changed since `b9f6f25`. Every checked prompt and target in the seven families is unchanged. There is no new wording to normalize. Rerunning `generators/audit_independent/normalized_b9f6f25.py` gives 100% on both the challenge and the 60 anchors of every held family. Neither lift condition is met.
- The previous leakage, label-agreement, and exact-retrieval results for these unchanged families carry forward: no leakage, full label agreement, and exact retrieval of 103/300 for tools and 0 for the other six.
- **Q1/P1 is still byte-identical to `fa7bfa0`** and to `/workspace/mt-jobs/pinned-fa7bfa0`: quick `be4649ca97e1`, pilot `493e5694b2cf`, full `705012c2e69d`, challenge `397584bc5f3b`. Q1 remains READY and passes the gate.
- Q1 recheck: keyword baseline 64/400 = 16.00%; support label-enum checks agree on 2,250/2,250 train_eval, 400/400 challenge, and 60/60 anchors; no leakage across those files and the quick and pilot subsets. Previous exact retrieval remains 244/400 = 61.00%.

---

## Historical: Re-audit b9f6f25 (`N5 | KR1.3`)

**Target:** `b9f6f253d692caa5096828818173c285b9d67b05` (parent `1285fe4ff9f69a19e1ac413206e4784e65644fae`), audited in a separate clean export against `820a144`.

**P1: SHIP-OK for Q1 alone**, using the `fa7bfa0` pin. **Full run: DO NOT SHIP.** All seven holds remain necessary. The recorded holds now make `gold_gate` and the quality report fail those families, but the training planner still plans them.

**HOLD-REGRESSION: OPEN — partially fixed.** HOLD-ENFORCEMENT also remains open for the same reason.

### HOLD-REGRESSION fix list

| Item | Status | Evidence |
|---|---|---|
| 1. Queue and manifests record holds | **FIXED** | Q2–Q5 are `queue_status: HOLD`. All seven family manifests are `eligibility: hold_pending_reaudit`, including purchase orders, payroll stubs, and medical billing. Q1 remains READY. |
| 2. Gate, quality report, and training planner refuse holds, with tests | **PARTIAL — NOT FIXED** | `gold_gate` exited 1 and failed exactly the seven held families, reason `manifest_hold(hold_pending_reaudit)`; it generated a matching quality report. `train jobs plan` exited 0 and created plans for Q2–Q5 and for purchase orders, payroll stubs, and medical billing, with no hold warning. Q1 also planned successfully. No tests for refusing holds were found for any of the three components. Both commits changed no files under `src/` or `tests/`. |
| 3. Quality report shows seven as FAIL | **FIXED** | Committed and regenerated `QUALITY_REPORT.md` and `quality_report.json` show all seven as **FAIL**, and the other 13 families as PASS. |
| 4. `pinned_p1_snapshot` reflects `fa7bfa0` | **FIXED** | Every queue entry records `fa7bfa05154ad6d0cf1f222a155cf958a904784e`. `07caf56` is retained as `earlier_p1_snapshot`. |

Required remaining fix: make the `train jobs` planner refuse held families, and add refusal tests for `gold_gate`, the quality report, and the training planner. The current gate matches `eligibility` values beginning with lowercase `hold` or `ineligible`; it does not read the queue's `queue_status`.

### Per-family pass/fail

| Family | Changes since `820a144` | Targets changed | Strict gate | Previous reconstructed baseline | Fresh normalized baseline | Exact retrieval (`--exact`) | Label agreement, challenge | Leakage: exact prompt / pair / near-dup | Audit verdict |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `kestrel_reconcile` | challenge, anchors, samples | no | FAIL (hold) | 0/300 | **300/300 = 100%** | 0/300 | 300/300 | 0 / 0 / 0 | **FAIL — BLOCKER-002; HOLD (blocked in gate, not in training planner)** |
| `vespera_doc_to_json` | challenge, anchors, samples | no | FAIL (hold) | 0/300 | **300/300 = 100%** | 0/300 | 300/300 | 0 / 0 / 0 | **FAIL — BLOCKER-003; HOLD (blocked in gate, not in training planner)** |
| `vespera_tools` | challenge, anchors, samples | no | FAIL (hold) | 163/300 = 54.33% | **300/300 = 100%** | 103/300 = 34.33% | 300/300 | 0 / 0 / 0 | **FAIL — BLOCKER-004; HOLD (blocked in gate, not in training planner)** |
| `purchase_orders` | challenge, anchors | no | FAIL (hold) | 0/60 | **60/60 = 100%** | 0/60 | 60/60 | 0 / 0 / 0 | **FAIL — NEW-B; HOLD (blocked in gate, not in training planner)** |
| `payroll_stubs` | challenge, anchors | no | FAIL (hold) | 0/60 | **60/60 = 100%** | 0/60 | 60/60 | 0 / 0 / 0 | **FAIL — NEW-B; HOLD (blocked in gate, not in training planner)** |
| `insurance_claims` | challenge, anchors | no | FAIL (hold) | 0/60 | **60/60 = 100%** | 0/60 | 60/60 | 0 / 0 / 0 | **FAIL — NEW-B; HOLD (blocked in gate, not in training planner)** |
| `medical_billing` | challenge, anchors | no | FAIL (hold) | 0/60 | **60/60 = 100%** | 0/60 | 60/60 | 0 / 0 / 0 | **FAIL — NEW-B; HOLD (blocked in gate, not in training planner)** |
| `vespera_support` | no | no | PASS | — | — | previous result | previous result | previous result | **PASS — SHIP-OK for P1 alone** |
| `support_escalation` | no | no | PASS | — | — | previous result | previous result | previous result | **PASS — eligible independently** |
| `shipping_manifests` | no | no | PASS | — | — | previous result | previous result | previous result | **PASS — eligible independently** |
| `reconciliation_messy` | no | no | PASS | — | — | previous result | previous result | previous result | **PASS — eligible independently** |
| `tool_router` | no | no | PASS | — | — | previous result | previous result | previous result | **PASS — eligible independently** |
| `lecture_advisor` | no | no | PASS | — | — | previous result | previous result | previous result | **PASS — eligible independently** |
| `api_snippets` | no | no | PASS | — | — | previous result | previous result | previous result | **PASS — eligible independently** |
| `sql_challenge` | no | no | PASS | — | — | previous result | previous result | previous result | **PASS — eligible independently** |
| `mm_invoices` | no | no | PASS | — | — | previous result | previous result | previous result | **PASS — eligible independently** |
| `mm_bank_statements` | no | no | PASS | — | — | previous result | previous result | previous result | **PASS — eligible independently** |
| `mm_contracts_clauses` | no | no | PASS | — | — | previous result | previous result | previous result | **PASS — eligible independently** |
| `mm_quarterly_reports` | no | no | PASS | — | — | previous result | previous result | previous result | **PASS — eligible independently** |
| `mm_messy_tables` | no | no | PASS | — | — | previous result | previous result | previous result | **PASS — eligible independently** |

### Changes and checks

- Only evaluation **prompts** changed. Challenge prompt changes: kestrel 300/300, doc-to-json 300/300, tools 137/300, and 60/60 for each document family. In every changed split, all IDs and **targets are unchanged**. Training data is unchanged.
- Kestrel added a leading note containing fake advice. Doc-to-json renamed `superseded draft` to `earlier worksheet` in its trailing note. Tools changed time phrases and the negated suspension phrase. The four document families renamed summary fields, insurance coverage labels, or medical line-item labels.
- Fresh normalization in `generators/audit_independent/normalized_b9f6f25.py` reverses those prompt changes and calculates missing totals without using targets. It scores **100% on every challenge and every anchor set** of the seven families. The earlier `surface_baselines.py` scores tools at 150/300 and the other six at 0.
- **Lift condition not met for any family.** No target was redesigned, the prompts still state the information needed to derive the answers, and every fresh baseline is above 70%. BLOCKER-002, BLOCKER-003, BLOCKER-004, and NEW-B remain open.
- Independent API label checks agree on 1,800 train_eval + 300 challenge + 60 anchor rows for each of kestrel, doc-to-json, and tools. The fresh prompt-only extraction agrees on 540 train_eval + 60 challenge + 60 anchor rows for each document family.
- Leakage: zero exact prompts, exact prompt-target pairs, near duplicates, and near-duplicate warnings across 9,120 train_eval, challenge, and anchor rows, plus 60 sample rows. All 63 indexed locked/eval source files match the target export.
- Reproduce: `cd /workspace/mt-audit && python3 generators/audit_independent/normalized_b9f6f25.py <out-directory>`.

### Snapshot

All queue entries record data snapshot `1285fe4`. All 20 queue hashes match the actual files, current manifests, and `1285fe4`. **Q1 is still byte-identical to `fa7bfa0`**: quick `be4649ca97e1`, pilot `493e5694b2cf`, full `705012c2e69d`, and challenge `397584bc5f3b`. Q2–Q5 challenge files differ from `fa7bfa0`; their training files do not.

QUEUE-002 remains resolved for offline planning; its nine planner and scorer tests passed.

---

## OPEN BLOCKER: HOLD-REGRESSION (`N5 | KR1.3`), found at 820a144

**Status: OPEN, blocks the data run.** Q2–Q5 and these 7 families must not launch: kestrel_reconcile, vespera_doc_to_json, vespera_tools, purchase_orders, payroll_stubs, insurance_claims and medical_billing. At 820a144, prompt-only shortcut reconstruction still scores 300/300 on kestrel_reconcile, vespera_doc_to_json and vespera_tools, and 60/60 on each of the four document families.

**Fix list. All four are required; I re-verify on the next SHA.**
1. Q2–Q5 and the 7 families are set to `HOLD` in `trial/20261230/queue.json` **and** in every family manifest.
2. `generators/gold_gate.py`, the quality report and the `train jobs` planner each refuse `HOLD` entries, and each refusal has tests.
3. The quality report shows those 7 families as **FAIL**.
4. `pinned_p1_snapshot` in queue.json reflects `fa7bfa0`. It currently says `07caf56`.

**Lifting a hold requires both:**
- a real target redesign, where the answer can't be derived from what the prompt states outright; **and**
- my wording-normalized strong baselines (`generators/audit_independent/`) scoring **under 70%**.

Changing the eval prompt wording never counts as a fix.

---

## Open blocker at 820a144: HOLD-ENFORCEMENT (`N5 | KR1.3`)

**OPEN — regressed.** None of the seven failing families is held. Their manifests mark them `eligible_pending_reaudit`; Q2–Q5 are READY; `gold_gate`, the quality report, and `train jobs plan` ignore even explicit holds. `purchase_orders`, `payroll_stubs`, and `medical_billing` must also be held. See the re-audit below.

QUEUE-002: **RESOLVED** at `820a144` for offline planning; verified below.

---

## Historical: Re-audit 820a144 (`N5 | KR1.3`)

**Target:** `820a1447f4c18b4c6d63230a8195613a5ef4d979` (parent `c73ef656306f3e2036f238942418a28e71676e65`), audited in a separate clean export. Compared with the previous audit at `1a619c8`.

**P1 verdict: SHIP-OK for Q1 alone**, using `/workspace/mt-jobs/pinned-fa7bfa0`. Its four Q1 files are byte-identical to the current data, and QUEUE-002 is resolved. Before launch, correct the stale snapshot metadata so the record matches Feldy's `fa7bfa0` pin. This does not authorize a paid run; William's GO is still required.

**Full run: DO NOT SHIP.** All seven previously blocked families still yield 100% to simple prompt-only reconstruction. Q2–Q5, previously HOLD, are now READY.

### Per-family pass/fail

| Family | Changed since `1a619c8` | Strict gate | Previous wording-normalized baseline | Fresh reconstructed baseline | Exact retrieval (`--exact`) | Label agreement, challenge | Locked/eval leakage: exact prompt / pair / near-dup | Queue / manifest | Audit verdict |
|---|---|---|---:|---:|---:|---:|---|---|---|
| `kestrel_reconcile` | challenge, anchors, samples | PASS | 0/300 | **300/300 = 100%** | 0/300 | 300/300 | 0 / 0 / 0 | Q4 READY / eligible_pending_reaudit | **FAIL — BLOCKER-002; not held** |
| `vespera_doc_to_json` | challenge, anchors, samples | PASS | 0/300 | **300/300 = 100%** | 0/300 | 300/300 | 0 / 0 / 0 | Q2 READY / eligible_pending_reaudit | **FAIL — BLOCKER-003; not held** |
| `vespera_tools` | challenge, anchors, samples | PASS | 150/300 = 50% | **300/300 = 100%** | 103/300 = 34.33% | 300/300 | 0 / 0 / 0 | Q3 READY / eligible_pending_reaudit | **FAIL — BLOCKER-004; not held** |
| `purchase_orders` | challenge, anchors | PASS | 0/60 | **60/60 = 100%** | 0/60 | 60/60 | 0 / 0 / 0 | not queued / eligible_pending_reaudit | **FAIL — NEW-B; not held** |
| `payroll_stubs` | challenge, anchors | PASS | 0/60 | **60/60 = 100%** | 0/60 | 60/60 | 0 / 0 / 0 | not queued / eligible_pending_reaudit | **FAIL — NEW-B; not held** |
| `insurance_claims` | challenge, anchors | PASS | 0/60 | **60/60 = 100%** | 0/60 | 60/60 | 0 / 0 / 0 | Q5 READY / eligible_pending_reaudit | **FAIL — NEW-B; not held** |
| `medical_billing` | challenge, anchors | PASS | 0/60 | **60/60 = 100%** | 0/60 | 60/60 | 0 / 0 / 0 | not queued / eligible_pending_reaudit | **FAIL — NEW-B; not held** |
| `vespera_support` | no | PASS | — | — | previous result | previous result | previous result | Q1 READY | **PASS — SHIP-OK for P1 alone** |
| `support_escalation` | no | PASS | — | — | previous result | previous result | previous result | not queued | **PASS — eligible independently** |
| `shipping_manifests` | no | PASS | — | — | previous result | previous result | previous result | not queued | **PASS — eligible independently** |
| `reconciliation_messy` | no | PASS | — | — | previous result | previous result | previous result | not queued | **PASS — eligible independently** |
| `tool_router` | no | PASS | — | — | previous result | previous result | previous result | not queued | **PASS — eligible independently** |
| `lecture_advisor` | no | PASS | — | — | previous result | previous result | previous result | not queued | **PASS — eligible independently** |
| `api_snippets` | no | PASS | — | — | previous result | previous result | previous result | not queued | **PASS — eligible independently** |
| `sql_challenge` | no | PASS | — | — | previous result | previous result | previous result | not queued | **PASS — eligible independently** |
| `mm_invoices` | no | PASS | — | — | previous result | previous result | previous result | not queued | **PASS — eligible independently** |
| `mm_bank_statements` | no | PASS | — | — | previous result | previous result | previous result | not queued | **PASS — eligible independently** |
| `mm_contracts_clauses` | no | PASS | — | — | previous result | previous result | previous result | not queued | **PASS — eligible independently** |
| `mm_quarterly_reports` | no | PASS | — | — | previous result | previous result | previous result | not queued | **PASS — eligible independently** |
| `mm_messy_tables` | no | PASS | — | — | previous result | previous result | previous result | not queued | **PASS — eligible independently** |

The 13 unchanged families carry forward their previous independent results. Ten of them still have no registered strong baseline. Q6 remains HOLD because no vision recipe supports it. The >=70% strong-baseline bar remains in force.

### Changed data and checks
- Seven families changed: `kestrel_reconcile`, `vespera_doc_to_json`, `vespera_tools`, `purchase_orders`, `payroll_stubs`, `insurance_claims`, and `medical_billing`. Only evaluation data changed: challenge, `gold_anchor_60`, and the 20-row samples of the first three families. Training data is unchanged in every family.
- Changed challenge prompts: 300/300 kestrel, 300/300 doc-to-json, 200/300 tools, and 60/60 for each document family. All IDs and targets remain the same. Every anchor changed its prompt except 20/60 tools anchors; no anchor target changed.
- `c73ef65` made the substantive changes. `820a144` only updated snapshot metadata, correcting the previous record of `fa7bfa0` to `c73ef65`.
- Fresh normalization in `generators/audit_independent/reconstructed_baselines.py`: read the text after Kestrel `Advice:`; remove superseded drafts from doc-to-json; map the new tools time phrases and remove the negated refusal phrase; calculate missing document totals from line items, deductions, deductibles, and caps. It uses prompts only; targets are used only for scoring. The same fresh baseline scores **100% on all 60 anchors in each family**.
- Label re-derivation agrees on every checked row: 1,800 train_eval + 300 challenge + 60 anchors for each of kestrel, doc-to-json, and tools, using the independent checker API. Each document family agrees on 540 train_eval + 60 challenge + 60 anchors, using prompt-only extraction and arithmetic. For the four document families, this extraction is the same script used for the fresh baseline.
- Leakage: **0 exact prompts, 0 exact prompt-target pairs, 0 near duplicates, and 0 near-duplicate warnings** across those 9,120 rows and the three changed 20-row samples. Near duplicates are word 5-gram Jaccard >= 0.70. All 63 indexed locked/eval source files, including 15 locked files, are identical to the target export.
- Reproduce: `cd /workspace/mt-audit && python3 generators/audit_independent/surface_baselines.py <out-directory>` and `python3 generators/audit_independent/reconstructed_baselines.py <out-directory>`.

### QUEUE-002 — RESOLVED for offline planning
| Requirement | Result | Evidence |
|---|---|---|
| Policy included or referenced | **PASS** | Q1–Q4 reference existing policy YAML files with matching SHA-256 hashes. Q5 embeds a short insurance extraction contract in its rendered prompts. Every rendered prompt contains the policy and original prompt; rendered rows contain only `id` and `prompt`. |
| Unknown tasks and models rejected | **PASS** | Both exit 2. |
| Empty or malformed datasets rejected | **PASS** | Empty, malformed JSON, non-object row, missing fields, missing file, and training data each exit 2. |
| Distinct output paths | **PASS** | Q1–Q5 in both modes use **10 distinct paths**. |
| Round trip and idempotency | **PASS** | All ten repeated plans were identical. Zero-shot fake predictions scored 100%; each policy-mode file had one wrong prediction, and `base_eval` scored exactly one fewer. Nine planner and scorer tests passed. |

Remaining non-blocking limitations: the planner is offline-only and does not submit inference jobs; an executor still has to produce the predictions. Q5's insurance policy is a generic one-paragraph extraction contract rather than a full rule specification.

### HOLD-ENFORCEMENT — OPEN, regressed
| Requirement | Result | Evidence |
|---|---|---|
| Holds recorded in manifests | **FAIL** | All seven manifests say `eligibility: eligible_pending_reaudit`, based only on the local normalized baseline. |
| `gold_gate` enforcement | **FAIL** | The strict gate passed **20/20**, exit 0. With synthetic HOLD/ineligible flags added to all seven manifests in the isolated export, it still passed **20/20**. |
| Quality report enforcement | **FAIL** | Committed and regenerated `quality_report.json` and `QUALITY_REPORT.md` pass all seven, including when the synthetic holds were present. |
| Training CLI enforcement | **FAIL** | `train jobs plan` exited 0 and produced plans for Q1–Q5, both as committed and with synthetic holds on manifests and Q2–Q5. Neither `gold_gate.py` nor `src/` changed since `1a619c8`. |
| `purchase_orders`, `payroll_stubs`, `medical_billing` held | **FAIL** | All three are `eligible_pending_reaudit` and pass the gate. They are not in the queue. |

Q2, Q3, Q4, and Q5 changed from HOLD to READY and their hold reasons were removed. Restore explicit holds for all seven families and make the gate, quality report, and training CLI reject held families.

### Snapshot
- Q1/P1 records `data_snapshot_commit: c73ef656306f3e2036f238942418a28e71676e65`, matching its manifest. This is a **different commit** from Feldy's `fa7bfa0` P1 pin.
- All 20 queue hashes (quick, pilot, full, challenge for Q1–Q5) match the actual files, current manifests, and `c73ef65` manifests. All ten updated family manifests match `c73ef65`. `820a144` has the same data as `c73ef65`.
- **Q1 content matches `fa7bfa0`:** all four files match `/workspace/mt-jobs/pinned-fa7bfa0`. Hashes: quick `be4649ca97e1`, pilot `493e5694b2cf`, full `705012c2e69d`, challenge `397584bc5f3b`. Q1's three training files differ from the `07caf56` fallback.
- **Q2–Q5 content differs from `fa7bfa0`:** their challenge files changed. Their training files are unchanged.
- Every queue entry still records `pinned_p1_snapshot: 07caf565103c1d5e087868a58b2acdfff7ce0e6b`. Q1's status text also still describes `07caf56` as the P1 pin. Neither records Feldy's re-pin to `fa7bfa0`. Update these fields unless William overrides the pin.

---

## Historical: Re-audit 1a619c8 (`N5 | KR1.3`)

**Target:** `1a619c8de7215eee56e7dba71a41f72113f58ea5` (parent `fa7bfa0`), audited in a separate export.
**P1 verdict: DO NOT SHIP P1.** **Full run: DO NOT SHIP.**
QUEUE-002 remains open. Q1 describes snapshot `fa7bfa0`, whereas P1 is pinned to `07caf56`. Holds exist only in the queue. No committed dataset file changed between `fa7bfa0` and `1a619c8`. The local mt-run checkout had separate uncommitted changes affecting four multimodal challenge files; those changes were not part of this audit.

### Per-family verdict
| Family | Strict gate | Surface-normalized baseline | Queue | Manifest hold | Audit verdict |
|---|---|---:|---|---|---|
| `vespera_support` | PASS | — | Q1 READY | none | Data PASS; P1 launch blocked by QUEUE-002 and snapshot choice |
| `kestrel_reconcile` | PASS | **300/300 = 100%** | Q4 HOLD | none | HOLD (blocked, excluded from queue only) |
| `vespera_doc_to_json` | PASS | **300/300 = 100%** | Q2 HOLD | none | HOLD (blocked, excluded from queue only) |
| `vespera_tools` | PASS | **300/300 = 100%** | Q3 HOLD | none | HOLD (blocked, excluded from queue only) |
| `insurance_claims` | PASS | **60/60 = 100%** | Q5 HOLD | none | HOLD (blocked, excluded from queue only) |
| `purchase_orders` | PASS | **60/60 = 100%** | not queued | none | **FAIL — blocked, no hold recorded** |
| `payroll_stubs` | PASS | **60/60 = 100%** | not queued | none | **FAIL — blocked, no hold recorded** |
| `medical_billing` | PASS | **60/60 = 100%** | not queued | none | **FAIL — blocked, no hold recorded** |
| `support_escalation` | PASS | — | not queued | none | Data PASS; not queued |
| `shipping_manifests` | PASS | — | not queued | none | Data PASS; not queued |
| `reconciliation_messy` | PASS | — | not queued | none | Data PASS; not queued |
| `tool_router` | PASS | — | not queued | none | Data PASS; not queued |
| `lecture_advisor` | PASS | — | not queued | none | Data PASS; not queued |
| `api_snippets` | PASS | — | not queued | none | Data PASS; not queued |
| `sql_challenge` | PASS | — | not queued | none | Data PASS; not queued |
| `mm_invoices` | PASS | — | not queued | none | Data PASS; not queued |
| `mm_bank_statements` | PASS | — | not queued | none | Data PASS; not queued |
| `mm_contracts_clauses` | PASS | — | not queued | none | Data PASS; not queued |
| `mm_quarterly_reports` | PASS | — | not queued | none | Data PASS; not queued |
| `mm_messy_tables` | PASS | — | not queued | none | Data PASS; not queued |

The unchanged committed data carries forward the `fa7bfa0` independent retrieval, leakage, and label-agreement results. Q6 remains HOLD because it has no vision recipe.

### QUEUE-002 — OPEN
`generators/base_infer.py` creates offline plans for `zero-shot` and `policy-in-prompt`. Q1–Q5 step 0 now includes both planning commands. All ten plans exited 0. Each repeated plan produced the same SHA-256 idempotency key, and the two modes produced different keys.

Round trip: for each of the ten plans, a temporary prediction file was written to the planned `predictions_path` as an ID-to-string JSON object and scored with the plan's `score_command`. All ten scoring runs exited 0. Zero-shot fake predictions scored 400/400, 300/300, 300/300, 300/300, and 60/60 for Q1–Q5. Policy-mode files each contained one deliberately wrong prediction, and each scored one fewer. The three new `test_base_infer.py` tests and four `test_base_eval.py` tests passed (7/7).

Planning without submitting is permitted by the previous fix condition, but this plan is incomplete:
- `policy-in-prompt` changes only the mode label, idempotency key, and output names. The plan contains **no policy text, policy path, policy hash, or rendered prompts**, so it does not define the policy-in-prompt evaluation.
- The planner only names a prediction path; it does not generate predictions or describe an HF Jobs execution plan. Another process would still be needed to produce the predictions.
- Validation rejects a missing file and an unknown mode (exit 2), but exits 0 for an unknown task and model, a malformed JSONL dataset, an empty dataset, and a training file. The key is computed from inputs; no recorded key is checked to prevent duplicate runs.
- Q2 and Q5 have the **same default output path** for each mode, `trial/20261230/base_predictions/doc-to-json-{zero-shot,policy-in-prompt}.json`. Their queue commands do not pass `--out`, so later predictions could overwrite each other.
- Tests cover only happy-path planning and refusal to run without `--dry-run`.

Fix: record the policy source and hash and define how it is inserted into prompts; validate task, model, and challenge rows; use distinct output paths per queue entry; connect the validated plan to a submit path protected by the idempotency key. Add tests for these cases.

### Snapshot identification — RESOLVED as identification; P1 pin still conflicts
Q1–Q5 now record `data_snapshot_commit: fa7bfa05154ad6d0cf1f222a155cf958a904784e`, matching all ten updated manifests. `1a619c8` contains the same committed data. All 20 quick, pilot, full, and challenge hashes across Q1–Q5 match the actual files and their manifests.
- Every entry also records `pinned_p1_snapshot: 07caf565103c1d5e087868a58b2acdfff7ce0e6b` and states that this earlier pin **is not this data**.
- Therefore the records are now clear, but the two selections disagree. Q1's quick, pilot, and full support data differ from `/workspace/mt-jobs/pinned-07caf56` (full: `705012c2e69d` versus `bd856a8a5071`). Q1 remains READY. William needs to choose which snapshot P1 will use, or explicitly update the pin.
- This is a separate remaining launch condition; no paid command was run.

### Holds — partial, queue metadata only
- None of the ten updated manifests marks a family HOLD or ineligible. Each manifest change only adds the data snapshot and, for some families, updates `generator_git_sha`.
- The queue marks Q2, Q3, **Q4 `kestrel_reconcile`**, and **Q5 `insurance_claims`** as `HOLD`, with reasons. This excludes them from the list of READY queue entries. Q1 is the only READY entry.
- `purchase_orders`, `payroll_stubs`, and `medical_billing` are not queued, but have no recorded hold flag in a manifest or gate result.
- `python -m generators.gold_gate --all` passed **20/20**, exit 0, including all seven affected families. The committed and rerun quality reports likewise show those families as PASS. The gate reads neither queue holds nor the wording-normalized baseline.
- The held queue entries retain their `step3_submit_requires_william_go` training commands. No code was found that makes the training CLI reject a held queue entry. Enforcement therefore depends on the operator reading `queue_status`.
- Rerunning `generators/audit_independent/surface_baselines.py` reproduced **300/300** for kestrel, doc-to-json, and tools, and **60/60** for each of the four NEW-B families. Underlying BLOCKER-002, BLOCKER-003, BLOCKER-004, and NEW-B data defects remain present.

The 13 other families passed the data audit previously and at the current gate. They are not approved for a P1 launch while QUEUE-002 and the P1 snapshot conflict remain. Ten of those families also have no registered strong baseline.

---

## Historical audit records — superseded by the re-audit above

## Re-audit fa7bfa0 (`N5 | KR1.3`)

**Target:** `fa7bfa05154ad6d0cf1f222a155cf958a904784e`, exported separately with `git archive`. The data copied for this audit matches the committed manifests.
**VERDICT: DO NOT SHIP.** The strict gate now applies the 70% threshold correctly to the previously published baselines, but those baselines fail only because the challenge wording changed. Simple normalization restores 100% shortcut accuracy in all seven previously blocked families. QUEUE-002 also blocks launching P1. The >=70% spec-parser bar remains pending William's decision and stays in force.

### Per-family pass/fail
Leakage is exact prompts / exact prompt-target pairs / near duplicates against indexed locked and eval data, across train_eval, challenge, and 60-row anchors. Near duplicates use word 5-gram Jaccard >= 0.70.

| Family | Changed since `452cb30` | Strict gate | Original strong baseline, challenge | Surface-normalized strong baseline | Exact retrieval (`--exact`) | Label agreement, challenge | Locked/eval leakage | Audit result |
|---|---|---|---:|---:|---:|---:|---:|---|
| `kestrel_reconcile` | challenge, anchors | PASS | 0/300 = 0% | **300/300 = 100%** | 0/300 = 0% | 300/300 | 0 / 0 / 0 | **FAIL — BLOCKER-002** |
| `vespera_doc_to_json` | challenge, anchors | PASS | 0/300 = 0% | **300/300 = 100%** | 0/300 = 0% | 300/300 | 0 / 0 / 0 | **FAIL — BLOCKER-003** |
| `vespera_tools` | challenge, anchors | PASS | 200/300 = 66.67% | **300/300 = 100%** | 103/300 = 34.33% | 300/300 | 0 / 0 / 0 | **FAIL — BLOCKER-004** |
| `purchase_orders` | challenge, anchors | PASS | 0/60 = 0% | **60/60 = 100%** | 0/60 = 0% | 60/60 | 0 / 0 / 0 | **FAIL — NEW-B** |
| `payroll_stubs` | challenge, anchors | PASS | 0/60 = 0% | **60/60 = 100%** | 0/60 = 0% | 60/60 | 0 / 0 / 0 | **FAIL — NEW-B** |
| `insurance_claims` | challenge, anchors | PASS | 0/60 = 0% | **60/60 = 100%** | 0/60 = 0% | 60/60 | 0 / 0 / 0 | **FAIL — NEW-B** |
| `medical_billing` | challenge, anchors | PASS | 0/60 = 0% | **60/60 = 100%** | 0/60 = 0% | 60/60 | 0 / 0 / 0 | **FAIL — NEW-B** |
| `vespera_support` | 1,000 train prompts and subsets | PASS | 64/400 = 16.00% | — | 244/400 = 61.00% | 400/400 provenance | 0 / 0 / 0 | **PASS** |
| `support_escalation` | 1,000 train prompts and subsets | PASS | 60/400 = 15.00% | — | 210/400 = 52.50% | 400/400 provenance | 0 / 0 / 0 | **PASS** |
| `shipping_manifests` | anchors only (60) | PASS | 0/60 truncated | — | not rerun | 60/60 | 0 / 0 / 0 | **PASS** |
| `reconciliation_messy` | no | PASS | n/a | — | not rerun | gate 100% | not rerun | **PASS** |
| `tool_router` | no | PASS | n/a | — | previous 55.20% | gate 100% | not rerun | **PASS** |
| `lecture_advisor` | no | PASS | n/a | — | not rerun | gate 100% | not rerun | **PASS** |
| `api_snippets` | no | PASS | n/a | — | not rerun | gate 100% | not rerun | **PASS** |
| `sql_challenge` | no | PASS | n/a | — | not rerun | gate 100% | not rerun | **PASS** |
| `mm_invoices` | no | PASS | n/a | — | not rerun | gate 100% | not rerun | **PASS** |
| `mm_bank_statements` | no | PASS | n/a | — | not rerun | gate 100% | not rerun | **PASS** |
| `mm_contracts_clauses` | no | PASS | n/a | — | not rerun | gate 100% | not rerun | **PASS** |
| `mm_quarterly_reports` | no | PASS | n/a | — | not rerun | gate 100% | not rerun | **PASS** |
| `mm_messy_tables` | no | PASS | n/a | — | not rerun | gate 100% | not rerun | **PASS** |

Workflows also had a non-data metadata correction: its manifest now records the existing `sample_20.jsonl` hash.

### Strict gate
Ran `python -m generators.gold_gate --all` offline in the separate copy. Exit code **0**: **20/20 families passed**. The rerun matches committed `trial/20261230/QUALITY_REPORT.md` and `quality_report.json` except for their generation timestamps. Every recorded original strong baseline is below 70%. The other 13 families also passed: two support families, shipping, and ten families without a registered strong baseline.

To confirm that the gate rejects high scores, ran the same `fa7bfa0` gate against the previous `07caf56` challenge data. **Kestrel, doc-to-json, tools, purchase orders, payroll stubs, insurance claims, and medical billing all failed with exit 1**, reason `auditor_strong_baseline_ge_70pct(1.0)`. Support passed. A second control, normalizing only the current challenge wording, also made all seven fail. Thus the threshold logic works, but its registered baseline does not recognize the new wording. Ten families have no registered strong baseline; their passage does not establish the absence of a strong shortcut.

Q1–Q5 are now all marked **READY** in the queue, based on this gate.

### Changed data and label checks
- The seven shortcut families changed challenge wording while keeping every challenge **target** unchanged. Kestrel replaced quoted advice with unquoted `Remittance:`; doc-to-json changed dates to `dd/mm/yyyy`; tools changed time-window phrases; the four document families renamed a few field labels. Changed challenge prompts: kestrel 300/300, doc-to-json 300/300, tools 150/300, and 60/60 for each document family.
- Each support family changed only the prompts of 1,000 of 2,000 training rows; labels, selection rows, and challenge rows are unchanged. The matched quick and pilot subsets also changed.
- Independent label re-derivation agrees on all train_eval, challenge, and anchor rows of kestrel, doc-to-json, and tools (1,800 + 300 + 60 each).
- For each support family, target tuples match the provenance rule's policy output on 2,250/2,250 train_eval, 400/400 challenge, 60/60 anchors, 96/96 quick, and 1,360/1,360 pilot rows. The API support checker itself validates only enum membership. Manually reviewing one changed training row for each of the 13 rules in each support family found no label mismatch.
- Supplemental support retrieval: training-only exact retrieval is 229/400 = 57.25% for `vespera_support` and 192/400 = 48.00% for `support_escalation`. Full-corpus retrieval rose from 26.25% and 26.00%, but remains below 70%. Support keyword accuracy on train_eval fell to 1,300/2,250 = 57.78% for both families.
- The separate multimodal extraction checks agree on all 540 train_eval, 60 challenge, and 60 anchor rows for each of the four document families and shipping. In insurance claims, three challenge rows are capped, so the uncapped arithmetic equality does not apply; their extracted labels still agree.
- Leakage checks on changed support quick/pilot subsets and shipping anchors also found zero leaks. The locked index covers all 15 locked recipe files, identical to `fa7bfa0`.

Supplemental reproduction: `cd /workspace/mt-audit && python3 generators/audit_independent/surface_baselines.py <out-directory>`. This supplemental checker was written to recognize the `fa7bfa0` wording. It transforms only prompts and never uses targets to predict; labels are used only to score. The gate still calls the original baselines.

### Blocker status at `fa7bfa0`
| Blocker | Status | Evidence |
|---|---|---|
| QUEUE-002 | **OPEN — new** | No command generates base-model predictions for Q1–Q5 challenge files. |
| Snapshot identification | **OPEN — new** | Queue and manifests do not clearly identify the data snapshot for each queue entry. |
| BLOCKER-002 `kestrel_reconcile` | **OPEN** | Original 0/300; surface-normalized **300/300**. Example `syn-kch-rec-challenge-00000`. |
| BLOCKER-003 `vespera_doc_to_json` | **OPEN** | Original 0/300; surface-normalized **300/300**. Example `syn-vsp-doc-challenge-00000`. |
| BLOCKER-004 `vespera_tools` | **OPEN** | Original 200/300; surface-normalized **300/300**. Example `syn-vsp-tool-challenge-00000`. |
| NEW-B four document families | **OPEN** | Original 0/60 each; surface-normalized **60/60 each**. Example `po-00540`. |
| QUEUE-001 | **RESOLVED** | Standalone scoring remains available; `fa7bfa0` also distinguishes JSON booleans from numbers. |
| NEW-A support | **RESOLVED on challenge** | Keyword 16.00% / 15.00%; exact retrieval 61.00% / 52.50%. |
| NEW-C shipping truncation | **RESOLVED** | 0 truncated of 540 train_eval, 60 challenge, 60 anchors. |
| DEFECT-01 tool_router | **RESOLVED** | Unchanged since the previous fix. |
| Workflows manifest | **RESOLVED** | Corrected in `5a1df42`. |

---

## QUEUE-002 — Funding P1: no base-inference command (`N5 | KR1.3`)

**OPEN — blocks launching P1.** Source: Feldy, at `07caf56` and `fa7bfa0`. Independently verified read-only at `fa7bfa0`.

- `generators/base_eval.py` accepts a saved `--predictions` JSON mapping or runs `--dry-run`. Its dry run copies the targets into predictions and reports `inference_ran: false`.
- Searching `src/model_training/cli` and `generators` found no command that plans or submits base-only inference on HF Jobs for a challenge file, either zero-shot or with the policy included in the prompt.
- Existing related commands are insufficient: `train eval compare` is local side-by-side inference for a single prompt against a saved run; `train eval heldout-run` requires a local exported adapter; `train eval heldout-code-run` is local pinned-model code evaluation; `specialize try` and `specialize challenge` require a `run_id`; `train finetune evaluate` only prepares an external evaluation pack for selected tasks. No generator imports a model-inference client.
- Q1–Q5 `step0` entries are the same at `07caf56` and `fa7bfa0`. Each contains only a note, `step0_offline_score_cmd`, `step0_dry_run_cmd`, and `step0_validated`. Both commands invoke `generators.base_eval`, and the scoring command still asks the operator to supply `<base_predictions.json>`.

Verification commands (read-only):

```bash
cd /workspace/mt-run
git grep -n -i -E 'predict|infer|zero.shot' fa7bfa0 -- src/model_training/cli generators ':(exclude)generators/common/audit.py' ':(exclude)generators/common/run_audits.py' ':(exclude)generators/workflows/score.py'
git show fa7bfa0:trial/20261230/queue.json | python3 -c 'import json,sys; [print(q["id"], {k:v for k,v in q.get("commands",{}).items() if k.startswith("step0")}) for q in json.load(sys.stdin)[:5]]'
```

**Fix condition:** add a CLI subcommand or generators script that submits or plans a base-inference job for both zero-shot and policy-in-prompt evaluation. It must write predictions in the ID-to-prediction JSON format scored by `base_eval`, carry an idempotency key, and provide offline dry-run/plan validation with tests. Q1–Q5 step 0 in `queue.json` must use it. Verify planning and validation only; no paid run.

### Snapshot identification — not clear
`fa7bfa0` changed support training prompts. P1 is pinned to `/workspace/mt-jobs/pinned-07caf56`, whose checkout is `07caf565103c1d5e087868a58b2acdfff7ce0e6b`.

- None of the five queue entries records a source commit or snapshot. They use relative paths such as `out/high_roi_private/vespera_support/train_eval.jsonl`, whose contents depend on the checkout.
- Recorded quick, pilot, and challenge hashes match the **current `fa7bfa0`** files. Q1's quick hash is `be4649ca97e1`, versus `4bd292517f9b` in the pinned snapshot; its pilot hash is `493e5694b2cf`, versus `05b3b716c57d`.
- The queue records **no hash for `dataset_full`**, which is the full `train_eval.jsonl` for each entry. Q1 full data is `705012c2e69d` now and `bd856a8a5071` in the pinned snapshot. `support_escalation` is `6867272c3b43` now and `5d2e7a216021` when pinned.
- Q2–Q5 challenge hashes also differ from the pinned snapshot: Q2 `d43f6914bba5` vs `46434fad2246`, Q3 `a0a587569cac` vs `35d1fc51ee42`, Q4 `f0e327da57ba` vs `a95ed644b3c5`, Q5 `2faa4f015201` vs `adc880fc0aa1`.
- The new `vespera_support`, `support_escalation`, kestrel, doc-to-json, and tools manifests all say `generator_git_sha: 07caf565103c1d5e087868a58b2acdfff7ce0e6b`, although their data differs from that commit. The four NEW-B document manifests have no generator commit field.
- Required fix: record an explicit data snapshot ID or commit, plus hashes for every dataset used (including full training data), in each queue entry and manifest, and distinguish the pinned P1 snapshot from the newer data.

---

## QUEUE-001 — Funding P1: base-eval scoring commands (`N5 | KR1.3`)

**BLOCKING at `f1e2ac2`; RESOLVED and re-verified at `07caf56` (`07caf565103c1d5e087868a58b2acdfff7ce0e6b`).** Source: Feldy; previously re-verified by the coordinating reviewer at `f1e2ac2aa01eb2001db169ef67705313eddeee43`, and reproduced here. At `f1e2ac2`, all five base-eval scoring commands (Q1–Q5) in `trial/20261230/queue.json` failed. Q6 is on hold and has no scoring command.

| Queue | Queued scorer / default metric | Task metric | Result of queued command at `f1e2ac2` | Exit |
|---|---|---|---|---:|
| Q1 vespera_support | `llama` / `exact` | `json` | `Dataset must contain both 'train' and 'eval' splits` | 1 |
| Q2 vespera_doc_to_json | `qwen` / `python` | `json` | `Dataset must contain both 'train' and 'eval' splits` | 1 |
| Q3 vespera_tools | `nemotron` / `crm` | `json` | `Invalid reference target for metric 'crm' at row 1` | 1 |
| Q4 kestrel_reconcile | `liquid` / `exact` | `json` | `Dataset must contain both 'train' and 'eval' splits` | 1 |
| Q5 insurance_claims | `qwen` / `python` | `json` | `Dataset must contain both 'train' and 'eval' splits` | 1 |

The CLI printed these errors to stderr as JSON and returned a nonzero exit code. It does not silently return 0 for these errors. All five challenge files contain only rows with `split: "eval"`; `src/model_training/eval/validator.py` requires both `train` and `eval`. Q3 fails even earlier because each reference target is checked against the metric first.

**Offline reproduction (free; uses the existing virtual environment):**

```bash
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 - "$tmp/preds.json" <<'PY'
import json, sys
rows = [json.loads(line) for line in open("/workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl") if line.strip()]
with open(sys.argv[1], "w") as f:
    json.dump({r["id"]: r["target"] if isinstance(r["target"], str) else json.dumps(r["target"]) for r in rows}, f)
PY
(
  cd /workspace/mt-run
  bwrap --ro-bind / / --dev /dev --proc /proc --bind "$tmp" "$tmp" \
    --tmpfs /workspace/mt-run/runs --unshare-net --die-with-parent \
    env -u HF_TOKEN HOME="$tmp" PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
    .venv/bin/train eval score llama "$tmp/preds.json" \
    --dataset out/high_roi_private/vespera_support/challenge.jsonl --json
  echo "exit=$?"
)
```

Expected at `f1e2ac2`: `{"error": "Dataset must contain both 'train' and 'eval' splits", "hint": null}` on stderr, and `exit=1`. The CLI initializes its run store, so the sandbox makes `runs/` temporary; the rest of mt-run is read-only and networking is disabled.

Full reproduction for Q1–Q5: `cd /workspace/mt-audit && python3 generators/audit_independent/repro_queue001.py`. It reads the original queue from `f1e2ac2`, creates target-derived predictions in a temporary directory, and also tests a diagnostic temporary dataset containing 20 training rows plus the challenge rows. Those diagnostic copies are not a change to the data.

**Q3 — both reported issues confirmed.**
- `llama`, `qwen`, `nemotron`, and `liquid` are model-specific recipes. `recipes/nemotron/recipe.yaml` defaults to `metric: crm`, which requires a `log_note` call with exactly `account`, `action`, and `tool`. The training preset `nemotron-tool-router-quick` in `recipes/tool-router/recipe.yaml` belongs to a task whose metric is `json`. Vespera targets instead contain fields such as `action`, `arguments`, and `tool` (for example `vsp_us_acct_read`).
- The queue named `nvidia/NVIDIA-Nemotron-Nano-4B-v1.1`. The preset points to `model_id: nemotron`, whose repo is `nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1`. These identifiers differ.

**Q4 — `liquid` does not match Mistral, but the scorer itself does not run a model.** `recipes/liquid/recipe.yaml` describes `LiquidAI/LFM2.5-1.2B-Instruct` and defaults to `exact`. The preset `mistral-reconciliation-messy-quick` uses `model_id: mistral`; `catalog/models/mistral.yaml` defines `mistralai/Mistral-7B-Instruct-v0.3`, matching the queue model. `train eval score` only uses the chosen recipe to select a default metric (and a default dataset when none is given). Therefore `liquid --metric json` could score supplied Mistral predictions on a compatible combined dataset, but using the task recipe `reconciliation-messy` is the consistent choice.

**Metric override — needed for all five families on the old `train eval score` commands.** The actual option is **`--metric json`**; there is no `--override` option (the CLI exits 2). Alternatively, pass the queue's task recipe (`support-escalation`, `doc-to-json`, `tool-router`, `reconciliation-messy`), which defaults to `json`. Adding a metric does not fix the missing training split.
- On diagnostic combined datasets, both default metrics and `--metric json` scored literal target copies as fully correct for Q1, Q2, Q4, and Q5; Q3 still failed with its default metric.
- With semantically equivalent JSON that reverses top-level key order and adds indentation, every default metric scored **0** correct: Q1 0/400, Q2 0/300, Q3 invalid reference, Q4 0/300, Q5 0/60. `--metric json` scored every row correct for all five families. The equivalent-JSON comparison used the CLI's underlying graders; the CLI itself was run on literal and compact predictions.
- Also, the `qwen` scoring recipe describes Qwen3-1.7B, whereas Q2 and Q5 train with the `qwen-small` preset (Qwen3-0.6B).

**Fix condition:** each base-eval command parses and runs offline against the real CLI, or the data run adds a standalone base-eval/score command with tests. Re-verify when fixed.

**Re-verification at `07caf56`:** the queue now points Q1–Q5 to `generators/base_eval.py`, with tests in `tests/generators/test_base_eval.py`. Q3's model identifier now matches its preset. Offline runs against the original challenge files passed: literal and equivalent JSON scored 400/400, 300/300, 300/300, 300/300, and 60/60, exit 0. Incorrect predictions scored 0 with exit 0 (a completed scoring run), and missing predictions returned exit 1. The three new tests passed. No inference was run. The old `train eval score` command itself is unchanged.

**Non-blocking note on the new scorer:** its Python equality treats JSON `true` and `1` as equal, unlike the canonical `json` grader. It also only records the supplied model identifier.

---

## Support retrieval reconciliation (`N5 | KR1.3`) — non-blocking

| Method | `vespera_support` | `support_escalation` |
|---|---:|---:|
| Exhaustive word 3-gram search, full `train_eval.jsonl` | **105/400 = 26.25%** | **104/400 = 26.00%** |
| Original `retrieval_baseline.py`, two fresh processes, full `train_eval.jsonl` | 101/400 = 25.25% both runs | 98/400 = 24.50% both runs |
| Original script with `PYTHONHASHSEED=0` | 98/400 = 24.50% | 95/400 = 23.75% |
| Deterministic default script, full `train_eval.jsonl` | 101/400 = 25.25% | 98/400 = 24.50% |
| Deterministic default script, train only | 77/400 = 19.25% | 84/400 = 21.00% |
| Exhaustive search, train only | 89/400 = 22.25% | 89/400 = 22.25% |
| Feldy's own exact-search method (reported, details not provided) | 24.00% (96/400) | 19.75% (79/400) |

Feldy's 25.25% / 24.50% results are exactly what the committed default script produces. The previously published **105/400 and 104/400** are exactly reproduced by exhaustive nearest-neighbor search over the same full corpus, choosing the earliest row on ties. Thus the difference is candidate pruning between two retrieval methods, not a change in the support data. Feldy's 24.00% / 19.75% method was not described, so those two values cannot be specifically reconciled. None of these results changes a verdict: all are below 70% and 95%.

**Method in `generators/audit_independent/retrieval_baseline.py`:**
- **Corpus:** the default input is the whole `train_eval.jsonl` file. For each support family this is 2,000 `train` rows plus 250 `eval` (selection) rows, not train only. The challenge file is not added to the corpus. Optional `--train-only` restricts the corpus to `split=train`. If the corpus and evaluation paths are identical, the existing behavior also splits that file into train and non-train rows.
- **Normalization:** prompts have whitespace collapsed and trimmed, then are case-folded. Tokens are `[a-z0-9]+`; punctuation separates tokens. Each prompt becomes a set of consecutive three-word grams (a shorter nonempty prompt becomes one gram). Empty corpus prompts are skipped. Similarity is set Jaccard. Targets that parse as JSON objects or arrays are compared as canonical JSON with sorted keys; other string targets are whitespace-normalized and case-folded.
- **Candidates:** each corpus row indexes every `max(1, number_of_grams // 30)`th sorted gram. The default search keeps the 50 rows with the most shared indexed grams, then computes Jaccard on those. This approximation can miss the true nearest neighbor. New `--exact` compares every indexed corpus row and reproduces the earlier exhaustive numbers.
- **Tie-breaking:** the old candidate accumulation iterated over a Python set. Stable sorting therefore let process hash randomization decide tied candidate cutoffs and tied similarities. Two initial reruns agreed, but `PYTHONHASHSEED=0` showed the variation.
- **Fix:** candidate ties now prefer the earlier corpus row. Retained candidates are scanned in corpus order, and the first row wins equal Jaccard scores. No voting or challenge-label information is used. After the fix, each support mode returned identical results twice with randomized hashes and with `PYTHONHASHSEED=0` and `1`. `tool_router` remains 276/500 = 55.20% in both default and exact modes.

```bash
cd /workspace/mt-audit
python3 generators/audit_independent/retrieval_baseline.py /workspace/mt-run/out/high_roi_private/vespera_support/train_eval.jsonl /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl
python3 generators/audit_independent/retrieval_baseline.py /workspace/mt-run/out/high_roi_private/vespera_support/train_eval.jsonl /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl --exact
# support_escalation: use /workspace/mt-run/out/text/support_escalation/; add --train-only to exclude selection rows.
```

## Workflows manifest — RESOLVED (`N5 | KR1.3`)

`5a1df42` corrected `out/workflows/manifest.json` for `sample_20.jsonl`: the manifest, committed file, and disk file now agree at `9be3145670728a26e3ea966095829c39752eb9df34d3e83badafa3543a37bfad` (18,684 bytes). The previous manifest recorded `53c3607e57d7`. From `452cb30` to `f1e2ac2`, only this manifest and `trial/20261230/MORNING_BRIEF.md` changed. No data changed, and neither did data at `07caf56`, so the `452cb30` data verdicts stand: **DO NOT SHIP**.

At `07caf56`, `generators/gold_gate.py` defaults to a strict bar that fails a family when an available auditor strong baseline reaches 70%. The gate note below describes the earlier behavior.

---

# Blockers — `will-olson/model-training` at `452cb30`

**Roadmap:** `N5 | KR1.3`  
**HEAD:** `452cb301c85b6a158bbced9b1640cc0e12504ddb`  
**VERDICT: DO NOT SHIP**  
The >= 70% spec-parser bar is pending William's decision and stays in force meanwhile.

## OPEN
- **BLOCKER-002 `kestrel_reconcile` STILL OPEN:** spec solver 300/300 = 100.0% challenge. Example `syn-kch-rec-challenge-00000`.
- **BLOCKER-003 `vespera_doc_to_json` STILL OPEN:** spec regex 300/300 = 100.0% challenge. Example `syn-vsp-doc-challenge-00000`.
- **BLOCKER-004 `vespera_tools` STILL OPEN:** phrase table 300/300 = 100.0% challenge. Example `syn-vsp-tool-challenge-00000`.
- **NEW-B STILL OPEN:** regex extraction 60/60 = 100.0% on `purchase_orders`, `payroll_stubs`, `insurance_claims`, `medical_billing`.

## RESOLVED
- **QUEUE-001 RESOLVED at `07caf56`:** standalone base-eval scorer verified for Q1–Q5; details at the top.
- **NEW-A RESOLVED on challenge:** keyword baseline 64/400 = 16.0% `vespera_support`, 60/400 = 15.0% `support_escalation`. Train remains 98.5% / 98.2%. Grammar defect `reported that please` is 0/400 after `452cb30`.
- **NEW-C RESOLVED:** shipping truncation 0/60 challenge, 0/540 train, 0/60 anchor; row sums match labels.
- **DEFECT-01 RESOLVED:** tool_router regen `r1 == r2 == manifest` (`2d79ce0b9bdc` / `752888cfac53`).

## Gate note
`gold_gate` loads NZChiefy `api.py` and `baselines.py`, reports the strong baseline, and explicitly does not use it to flip the verdict. It would not catch the remaining 100% spec/regex shortcuts.

## Resolved non-blocking item
- **workflows manifest RESOLVED in `5a1df42`:** `workflows/sample_20.jsonl` and its manifest both record `9be314567072`.
