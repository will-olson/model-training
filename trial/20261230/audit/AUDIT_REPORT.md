# Independent Audit Report — `will-olson/model-training` (2026-12-30)

**Roadmap:** `N5 | KR1.3`  
**Auditor:** NZChiefy (independent)  
**Target:** PR #1 committed HEAD **`452cb30`** (`452cb301c85b6a158bbced9b1640cc0e12504ddb`), which includes `e567209` and `52de96c`. Working tree was clean.  
**Audit branch:** `bots/audit-20261230` (PR #2)  
**VERDICT AT `452cb30`: DO NOT SHIP**

> The **>= 70%** spec-parser bar is pending William's decision and **stays in force meanwhile**.

## Data identity
`out/` challenge/train files are gitignored. Disk SHA-256 matches the committed `452cb30` manifests for every audited family, including support challenge, shipping, and tool_router. Exception: `out/workflows/sample_20.jsonl` disk and committed file are `9be314567072`, while `manifest.json` records `53c3607e57d7` (non-blocking stale sample hash; workflow scenario files themselves match the manifest).

## OPEN BLOCKERS at `452cb30`

1. **BLOCKER-002 `kestrel_reconcile`: STILL OPEN.** Strong spec solver **300/300 = 100.0%** challenge. API agreement 1800/1800 train and 300/300 challenge. `nn3 = 0.0%`. Data unchanged from the `3ce5867` audit (`challenge a95ed644b3c5`). Example: `syn-kch-rec-challenge-00000`. Fix: strong spec solver on challenge < 70%, or William waives the spec-parser bar.

2. **BLOCKER-003 `vespera_doc_to_json`: STILL OPEN.** Strong spec regex **300/300 = 100.0%** challenge. API agreement 1800/1800 and 300/300. `nn3 = 0.0%`. Challenge hash `46434fad2246`, unchanged. Example: `syn-vsp-doc-challenge-00000`.

3. **BLOCKER-004 `vespera_tools`: STILL OPEN.** Strong spec phrase table **300/300 = 100.0%** challenge (train 1591/1800 = 88.4%). API agreement 1800/1800 and 300/300. `nn3 = 34.3%` (103/300), under 70%. Challenge hash `35d1fc51ee42`, unchanged. Example: `syn-vsp-tool-challenge-00000`.

4. **NEW-B Wave-3 docs: STILL OPEN.** Regex extraction on challenge: `purchase_orders` **60/60**, `payroll_stubs` **60/60**, `insurance_claims` **60/60**, `medical_billing` **60/60**. Examples: `po-00540`, and the corresponding first challenge ids `pay-00540`, `clm-00540`, `eob-00540`.

## RESOLVED at `452cb30`

5. **NEW-A support keyword: RESOLVED on challenge.** Unadapted keyword baseline, built from spec/train cues only (not refit on challenge):
   - `vespera_support` challenge **64/400 = 16.0%**; train remains **2216/2250 = 98.5%**.
   - `support_escalation` challenge **60/400 = 15.0%**; train remains **2209/2250 = 98.2%**.
   - `nn3`: vespera_support **26.2%** (105/400), support_escalation **26.0%** (104/400).
   - Challenge paraphrases replaced keyword symptoms. Grammar fix in `452cb30` removed `reported that please` (0/400 on both challenge splits; it was 28/400 and 21/400 at `e567209`). Labels still match provenance `rule_id` 400/400 challenge and 2250/2250 train. `api.py` support check only validates the policy enum, so provenance plus hand review were used for prompt-to-label consistency.
   - Examples: `syn-vespera_-challenge-00375` (MFA paraphrase -> access/identity-ops), `syn-support_-challenge-00234` (takeover paraphrase -> security P0).
   - No baseline adaptation was made. Using challenge paraphrases to rebuild the keyword list would not be a fair train-only baseline.

6. **NEW-C `shipping_manifests` truncation: RESOLVED.** Truncation check: **0/540** train, **0/60** challenge, **0/60** gold anchor missing container rows. Container count, weight, customs cents, and hazmat count re-derived from prompt rows match the label on every row. `Totals:` present on 60/60 challenge. Example: `bol-00540`. Generator change removed `it["text"][:3200]`.

7. **DEFECT-01 `tool_router`: RESOLVED at `452cb30`.** `52de96c` set `apply_typo(..., rate=0.0)` and refreshed the manifest. Double regeneration from committed `452cb30` generator, seed `20261230`, scale `large`: `r1 == r2 == manifest`. train_eval `2d79ce0b9bdc`, challenge `752888cfac53`. At `e567209` this was still open: generator reproduced `d42eabdb5ca5` / `6197dab01203` while the manifest recorded `efd2b419c47a` / `5f7998a59238`.

## gold_gate hardening (`3ce5867` -> `452cb30`)
They **do import** our checkers: `generators/gold_core/independent.py` loads `/workspace/mt-audit/generators/audit_independent/api.py` and `baselines.py`. The gate reports the strong-baseline score, but the report text says those scores **are not used to flip the first-party verdict**. Pass/fail still uses schema, spec lint, the first-party shortcut suite < 70%, independent agreement >= 98%, and anchor >= 50. So the gate **would not fail** BLOCKER-002/003/004 or NEW-B even though it can display the 100% strong-baseline scores. NEW-A challenge and NEW-C are fixed in the data, not merely hidden by the gate.

## Leakage
Locked/eval leakage on train and challenge: **0** for the text, private, and Wave-3 families checked. Auditor-authored gold (`kestrel`, `doc`, `tools`, `vespera_support`) has **0** exact challenge overlap. Audited-from-run gold was sampled from challenge earlier, so exact overlap remains for those families (`lecture_advisor`, `reconciliation_messy`, `api_snippets`, `sql_challenge`; `tool_router` 56/60). That is selection overlap, not a locked-set leak.

## Hand review (seed 20261230, 10 challenge rows each)
Changed families: `vespera_support`, `support_escalation`, `shipping_manifests`, `tool_router`. Support paraphrases in the sample match the provenance rule and the policy output, including the grammar-fixed quote/payment/invoice lines. Shipping samples keep BOL id and vessel in the prompt; full-split sum check found 0 mismatches. tool_router samples match call/clarify/refuse contracts; `direvtory` typo count is 0.

## Determinism at `452cb30`
Regenerated twice from the committed `452cb30` source exported with `git archive`, compared with committed manifests, then deleted regen output. Disk stayed at 82%.

| Family | r1 == r2 | r1 == manifest | SHA-256 [:12] train / challenge |
|---|:---:|:---:|---|
| `vespera_support` | True | True | `bd856a8a5071` / `397584bc5f3b` |
| `support_escalation` | True | True | `5d2e7a216021` / `fd93839891ee` |
| `tool_router` | True | True | `2d79ce0b9bdc` / `752888cfac53` |
| `shipping_manifests` | True | True | `b4886eee46bf` / `2fb1d1f7e2d0` |

## Per-family table at `452cb30`

| Family | Challenge strong baseline | <70% bar | API / grounding | Verdict |
|---|---:|:---:|---|:---:|
| `kestrel_reconcile` | 100.0% | FAIL | 300/300 | STILL OPEN (002) |
| `vespera_doc_to_json` | 100.0% | FAIL | 300/300 | STILL OPEN (003) |
| `vespera_tools` | 100.0% | FAIL | 300/300 | STILL OPEN (004) |
| `vespera_support` | 16.0% keyword | PASS | provenance 400/400 | NEW-A RESOLVED |
| `support_escalation` | 15.0% keyword | PASS | provenance 400/400 | NEW-A RESOLVED |
| `purchase_orders` | 100.0% regex | FAIL | — | STILL OPEN (NEW-B) |
| `payroll_stubs` | 100.0% regex | FAIL | — | STILL OPEN (NEW-B) |
| `insurance_claims` | 100.0% regex | FAIL | — | STILL OPEN (NEW-B) |
| `medical_billing` | 100.0% regex | FAIL | — | STILL OPEN (NEW-B) |
| `shipping_manifests` | 0 truncated | PASS | sums grounded 60/60 | NEW-C RESOLVED |
| `tool_router` | nn3 55.2% | PASS | 500/500 | DEFECT-01 RESOLVED |

## Non-blocking
- Gold anchors are now challenge copies (60 rows; `vespera_tools` anchor is 60, fixing the old 24-row count).
- `workflows/sample_20.jsonl` committed content `9be314567072` disagrees with manifest `53c3607e57d7`.
- Support train keyword baseline remains about 98%, while challenge is below 70%.
