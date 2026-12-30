# Open & Resolved Blockers — `will-olson/model-training` (at `3ce5867`)

**Roadmap:** `N5 | KR1.3`  
**VERDICT:** **DO NOT SHIP**  
> **Policy Note:** The **>= 70%** spec-parser shortcut bar is pending William's decision and **stays in force meanwhile**.

## OPEN BLOCKERS
1. **BLOCKER-002 (`kestrel_reconcile` — STILL OPEN on 70% bar):** Strong spec-solver baseline = **300/300 (100.0%)** on challenge (grounding & labels fixed; 7 fixed advice templates map 1:1 to dispositions). Example: `syn-kch-rec-challenge-00000`. Fix: strong spec-solver < 70% (or waiver). Repro: `/workspace/mt-log/NZChiefy/reaudit-b501a7c/run_baselines_3ce5867.py`.
2. **BLOCKER-003 (`vespera_doc_to_json` — STILL OPEN on 70% bar):** Strong spec-regex baseline = **300/300 (100.0%)** on challenge (rounding declared & labels fixed). Example: `syn-vsp-doc-challenge-00000`. Fix: strong spec-regex < 70% (or waiver). Repro: `/workspace/mt-log/NZChiefy/reaudit-b501a7c/run_baselines_3ce5867.py`.
3. **BLOCKER-004 (`vespera_tools` — STILL OPEN on 70% bar):** Strong spec-derived phrase/horizon heuristic = **300/300 (100.0%)** on challenge (`account_id` fixed; naive literal-only regex = 50.0%). Example: `syn-vsp-tool-challenge-00000`. Fix: strong spec heuristic < 70% (or waiver). Repro: `/workspace/mt-log/NZChiefy/reaudit-b501a7c/run_baselines_3ce5867.py`.
4. **NEW-A (`vespera_support` & `support_escalation` — OPEN on 70% bar):** Spec-keyword baseline = **397/400 (99.2%)** on `vespera_support` challenge and **398/400 (99.5%)** on `support_escalation` challenge. Examples: `syn-vespera_-challenge-00000`, `syn-support_-challenge-00000`. Fix: spec-keyword baseline < 70% on both (or waiver). Repro: `/workspace/mt-log/NZChiefy/reaudit-b501a7c/support_check.py`.
5. **NEW-B (Wave-3 Multimodal Docs: `purchase_orders`, `payroll_stubs`, `insurance_claims`, `medical_billing` — OPEN on 70% bar):** Regex extraction = **60/60 (100.0%)** on challenge for all 4 families. Examples: `po-00540`, `pay-00540`, `clm-00540`, `eob-00540`. Fix: regex extraction < 70% (or waiver). Repro: `/workspace/mt-log/NZChiefy/reaudit-b501a7c/mm_new_audit.py`.
6. **NEW-C (`multimodal/shipping_manifests` — HARD DATA DEFECT):** Prompt text truncated at ~3,299 chars, dropping container rows on **45/60 (75.0%)** challenge, **401/540 (74.3%)** train_eval, and **48/60 (80.0%)** gold_anchor_60 rows; labels are ungrounded in prompt (match full PDF 600/600; PNGs are page 1 only). Example: `bol-00540`. Fix: emit full untruncated manifest text in prompt so 100% of labels are prompt-grounded. Repro: `/workspace/mt-log/NZChiefy/reaudit-b501a7c/mm_trunc2.py`.

## NON-BLOCKING DEFECTS
- **DEFECT-01:** `tool_router` stale manifest SHA-256s (`challenge: 6197dab01203` vs disk `5f7998a59238`; `train_eval: d42eabdb5ca5` vs disk `efd2b419c47a`).
- **DEFECT-02:** 5 new multimodal manifests omit SHA-256 hashes.
- **DEFECT-03:** `vespera_tools/gold_anchor_60.jsonl` has 24 rows instead of 60.
- **DEFECT-04:** PR #1 gold anchors are verbatim dataset copies (all train for 5 families); `sql_challenge` anchor omits `context.fixtures`.
- **DEFECT-05:** First-party `kestrel` regex emits `evidence: ""` and only 3 families have regex baselines in first-party gate.

## RESOLVED
- **BLOCKER-001 (`vespera_support` `nn3` >= 95%):** RESOLVED (`nn3 = 32.3%`).
