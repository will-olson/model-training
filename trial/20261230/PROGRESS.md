# Unattended Corpus Expansion Run — Progress & Resume Guide

**Branch:** `bots/data-run-20261230`
**Base SHA:** `7f58472678ed3978e65369e2932ea37e5a681d9a` (v1.3.1 landed)
**Last Updated:** 2026-12-30 04:48 AM PT

## Status — ALL STAGES COMPLETE
- [x] **Stage 0: Setup & Preflight** — Rebased onto `7f58472`, Stanford corpus imported (`6,384` chunks), pinned deps verified.
- [x] **Stage 1: Shared Framework (`generators/common`)** — rng, paraphrase, noise, io, audit, matched subsets, deliverables builder.
- [x] **Stage 2: Text Task Generators (Large scale: 30,060 rows + size-matched Quick/Pilot subsets)** — `lecture_advisor`, `support_escalation`, `reconciliation_messy`, `api_snippets`, `tool_router`, `sql_challenge`. All 6/6 pass `train data validate`.
- [x] **Stage 3: Multimodal / Document Corpus + High-ROI Private-Knowledge Corpus** — 1,040 PDFs, 508 PNGs, 300 CSVs, 300 messy XLSXs, 300 Parquets, 790 MDs, 2,600 multimodal QA rows + 8,697 private-knowledge rows backed by 5 versioned internal rule specs (`generators/rule_specs/*.yaml`).
- [x] **Stage 4: Multi-Step Workflow Suites** — 200 end-to-end scenarios (`workflow_ticket_to_tool.jsonl`, `workflow_pdf_reconcile.jsonl`) + offline scorer (`1.000` self-check, `0` safety violations).
- [x] **Stage 5: Audits & Spot Review** — 10/10 audited datasets PASS all PLAN.md section 10 thresholds (0 locked leaks, 100% determinism, `REVIEW.md` logged).
- [x] **Stage 6: Paid-Job Queue & Offline Plans** — `trial/20261230/queue.json` with cheap Step-0 base-model eval FIRST, `uv run train jobs run --dataset ...`, `value.py` ledger fields, Ergo eval-only reference, serving economics estimates, and Feldy's candidates merged & credited.
- [x] **Stage 7: Pytest Suite & Full Repo Regression Check** — Generator pytest suite 6/6 passed; full repo pytest verified.
- [x] **Stage 8: Final Deliverables & Local Commit** — `MORNING_BRIEF.md`, `INVENTORY.csv`, `queue.json`, `REVIEW.md` committed on `bots/data-run-20261230` (Draft PR skipped due to `.github/workflows/verify.yml` `on: [push, pull_request]`).

### 2026-12-30 05:03 PT — Milestone W3-1 & W3-2: High-ROI Pilot+ Scaling + Document Mountain (4,790 PDFs, 1,678 PNGs, 332 MB)
- **Done:**
  1. Scaled all 4 High-ROI private-knowledge packs to Pilot+ scale (4,000 train / 400 eval / 500 challenge each = 19,592 rows) + emitted quick_matched (64/32) and pilot_matched (1,200/160) subsets. All 4 pass train data validate and keep nn_ngram_3_retrieval well under 70% (vespera_support 6.60%, vespera_tools 33.53%, vespera_doc_to_json 0.00%, kestrel_reconcile 0.00%).
  2. Built generators/multimodal/wave3_mountain.py and generated 3,600 new synthetic PDFs + 900 new PNGs across 5 new enterprise doc types (purchase_orders, payroll_stubs, 2-page insurance_claims, multi-page shipping_manifests with tables spanning pages, synthetic medical_billing EOBs) + out/vlm_staging/ (600 scanned-look rotated/noisy PNGs + 600 scanned PDFs + JSON targets + DATASET_CARD referencing MadiPeni MODEL_SCOUT.md).
- **Files:** generators/high_roi_private/generate.py, generators/multimodal/wave3_mountain.py, out/high_roi_private/*/(manifest.json,DATASET_CARD.md,sample_20.jsonl), out/multimodal/(purchase_orders,payroll_stubs,insurance_claims,shipping_manifests,medical_billing)/(manifest.json,DATASET_CARD.md,sample_20.jsonl), out/vlm_staging/(manifest.json,DATASET_CARD.md,sample_20.jsonl).
- **Validation:** 4/4 high_roi_private + 5/5 new multimodal doc-to-json datasets valid=True via uv run train data validate; out/ = 332M, 4,790 PDFs, 1,678 PNGs.

### 2026-12-30 05:13 PT — Gold-Standard Architecture + 3 Failing Families Migrated & Passing (kestrel_reconcile, vespera_doc_to_json, vespera_tools)
- **Done:**
  1. Built Gold-Standard World->Solve->Render->Gate architecture documented in generators/ARCHITECTURE.md, single-source-of-truth YAML spec linter (generators/spec_lint.py, 4/4 specs pass with zero prose/table drift), generators/gold_core/(pipeline.py, shortcuts.py, migrated_private.py), and one-command gate CLI (python -m generators.gold_gate).
  2. Migrated all 3 previously-failing families (kestrel_reconcile, vespera_doc_to_json, vespera_tools) to World->Solve->Render with compositional surface-form holdouts, difficulty tiers (easy/medium/hard), distractors + contradicting-but-overridden fields, protected noise, per-row grounding/uniqueness/rederivation gates + quarantine/, 60-row gold_anchor_60.jsonl, and provenance.jsonl.
- **Validation:** python -m generators.gold_gate PASS on kestrel_reconcile (max_shortcut=0.0%), vespera_doc_to_json (max_shortcut=0.0%), vespera_tools (max_shortcut=50.0% < 70%), 0 quarantined rows, 3/3 valid=True via train data validate.

### 2026-12-30 05:15 PT — N1, N2 | KR1.1, KR1.4, KR4.1: Published full 10-family QUALITY_REPORT.md with exact full-train shortcut suite
- **Done:** Upgraded eval_nn_ngram3 to an exact zero-truncation inverted trigram index over 100% of train rows and published full 10-family trial/20261230/QUALITY_REPORT.md (9/10 PASS, 1 FAIL sql_challenge recipe key; 3 migrated private families have 60-row gold anchors + provenance).
- **Files:** generators/gold_core/shortcuts.py, trial/20261230/QUALITY_REPORT.md, trial/20261230/quality_report.json, trial/20261230/PROGRESS.md.
- **Validation:** uv run --with-requirements generators/requirements.txt python -m generators.gold_gate --all (spec_lint 4/4 OK; kestrel_reconcile/vespera_doc_to_json/vespera_tools PASS with 0 quarantined rows).

### 2026-12-30 05:19 PT — N3 | KR1.1, KR1.2, KR1.3, KR1.4, KR4.1: All 15 families pass gold_gate --all + reconciled queue.json & full pytest green
- **Done:**
  1. Migrated vespera_support and support_escalation to Gold-Standard World->Solve->Render (support_escalation nn_ngram_3 dropped from 83% to 22.2%, vespera_support 25.0%; 0 quarantined rows).
  2. Fixed 6 tool_router soft typo rows (exempted allowed tool names), fixed sql_challenge recipe key to sql-query, and emitted 60-row gold_anchor_60.jsonl + provenance.jsonl across all 15 gated families (exceeding KR1.2 >=10).
  3. Rebuilt reconciled trial/20261230/queue.json (5 READY jobs with exact offline quote.estimated_max_usd $1.05-$6.30 + 1 HOLD VLM job), MORNING_BRIEF.md, INVENTORY.csv, and QUALITY_REPORT.md.
- **Validation:**
  - python -m generators.gold_gate --all: 15/15 PASS (spec_lint 4/4 OK, all 5 shortcuts <70% on every family, 0 quarantined).
  - tests/generators: 6 passed; main repo pytest: 467 passed, 7 skipped, 0 failed; frozen diff on recipes/ src/ pyproject.toml uv.lock: empty.


## 2026-12-30 05:44 PT — N1, N2, N3 | KR1.1, KR1.3, KR4.1

- Hardened gold gate with NZChiefy independent checkers (>=98% agreement) and reported NZChiefy strong baselines.
- vespera_tools naive regex shortcut 16.7%; gold anchors 60.
- Support challenge paraphrases: auditor keyword baseline 16.0% / 15.0%.
- Shipping manifest prompts no longer truncated; auditor truncation check 0/60.
- Multimodal grounding/uniqueness gates cover invoices, bank statements, contracts, quarterly reports, messy tables, and 5 new doc types. 20/20 first-party PASS.
- tool_router manifest hashes match disk; wave-3 manifests now include sha256.
- Gold anchors prefer challenge-file rows; sql_challenge anchors include context.fixtures.
- Determinism: two regenerations matched SHA-256.
- Scaling not started. Queue: Q1 READY; Q2-Q6 HOLD.
- Auditor spec-parser blockers 002/003/004 and NEW-B remain open at 100%.

- 05:45 PT: tool_router regenerated from generator with typo noise off; manifest matches disk; determinism r1==r2. Inventory PDF/PNG and workflow counts refreshed. Gold gate still 20/20.


## 2026-12-30 06:26 PT — N2, N3 | KR1.1, KR1.3, KR4.1

- QUEUE-001: added generators.base_eval for challenge-only JSON scoring. Q1-Q5 dry-runs exit 0. Q3 model id matches nvidia/Llama-3.1-Nemotron-Nano-4B-v1.1. Boolean true is not equal to 1.
- gold_gate default bar is strict: NZChiefy strong baseline >=70% fails. --bar relaxed is report-only.
- Challenge surfaces lowered strong baselines: kestrel 0%, doc 0%, tools 66.7%, four new doc types 0%.
- Support train keyword baseline 53.9%.
- wave3 --out flag added. workflows sample hash already matched. Anchors checked for content. sql fixtures accepted when stored as JSON strings.
- Strict gate 20/20 PASS. Queue Q1-Q5 READY, Q6 HOLD. Determinism matched across two regenerations.

- 06:40 PT: NZChiefy fa7bfa0 re-audit: original strong baselines below 70%, but surface-normalized baselines 100% on seven families. Q2-Q5 returned to HOLD. Added generators.base_infer offline planner for QUEUE-002, with zero-shot and policy-in-prompt dry-runs. Recorded data snapshot commit and full dataset hashes.

## 2026-12-30 06:50 PT — N2, N3 | KR1.1, KR1.3, KR4.1

- Challenge difficulty now changes structure, not only aliases. Surface-normalized strong baselines on challenge: kestrel 0%, doc 0%, tools 50%, purchase orders 0%, payroll 0%, insurance 0%, medical 0%.
- Challenge PDFs for the four document families omit the derived total and match the prompt text.
- Strict gold gate 20/20. Independent agreement 100%. Quarantine 0. Two regenerations matched JSONL hashes.
- base_infer validates task, model, and challenge rows; policy-in-prompt records policy hash and rendered prompts; queue plans use distinct --out paths. No predictions generated, no paid submit.
- Q1-Q5 marked READY locally, pending NZChiefy re-audit. Q6 HOLD.

## 2026-12-30 07:05 PT — N2, N3 | KR1.1, KR1.3, KR4.1

- NZChiefy 820a144: reconstructed baseline 100% on seven families; Q1 SHIP-OK alone; QUEUE-002 resolved for offline planning.
- Follow-up challenge changes: reconstructed baseline kestrel 0%, doc 0%, tools 54.3%, four document families 0%. Independent agreement 100%.
- Seven manifests set hold_pending_reaudit. gold_gate fails manifest holds. Gate result 13/20 because of those holds.
- Q2-Q5 HOLD. Q1 READY. pinned_p1_snapshot recorded as fa7bfa0.

## 2026-12-30 07:10 PT — N1, N2, N3 | KR1.1, KR1.3, KR4.1

- Seven families and Q2-Q5 set to HOLD. Manifests use eligibility HOLD, not eligible_pending_reaudit.
- gold_gate and QUALITY_REPORT fail the seven holds. generators.jobs_plan refuses HOLD datasets. tests/generators/test_hold_enforcement.py added.
- pinned_p1_snapshot remains fa7bfa0. P1/Q1 is the only launchable job, waiting on William GO.

## 2026-12-30 07:15 PT — N2, N3 | KR1.1, KR1.3

- Direct train jobs plan refuses HOLD manifests. Hold tests cover gate helper, quality report, wrapper, and CLI.
- Conflict redesign locally drops NZChiefy normalized challenge baselines to 0% for kestrel, doc-to-json, and four document families. vespera_tools remains 100%. All seven stay HOLD pending auditor review.

## 2026-12-30 07:17 PT — conflict redesign, holds remain

- HOLD enforcement is in 66bbd7f and 4e95fd2. Direct train jobs plan refuses HOLD.
- NZChiefy re-audit of 66bbd7f scored the prior conflict prompts at 100%.
- Four document challenges now contain conflicting component evidence and no stated resolution sentence. Local conflict-pattern shortcut: 0/60 each. Holds remain pending auditor recheck.
- Kestrel, doc-to-json, and tools remain HOLD at 100%.
- P1/Q1 is the only launchable job, waiting on William's paid GO for the ~$1.05 base eval.

## 2026-12-30 07:28 PT — hold tests, spec precedence, tools alias join

- Hold tests call the train CLI in-process and cover unpaid train jobs run preview.
- Spec-lint PASS. Kestrel spec declares quoted controlling advice overrides a later Advice: line. Document totals spec declares the printed $1.00 summary is superseded.
- vespera_tools challenge uses alias resolution through an account directory. Local conflict-pattern shortcut 200/300 = 66.7%. Independent agreement 100%. HOLD remains.
- kestrel_reconcile and vespera_doc_to_json remain 100% on the conflict-pattern shortcut and remain HOLD.

- Held-family data for NZChiefy re-audit: `87aba4b` (tools alias join; document families unchanged since `9fc7370`).

## 2026-12-30 07:24 PT — NZChiefy bd3a9eb

- Re-audit bd3a9eb: component shortcut 60/60 on the four document families. Targets unchanged. Holds remain.
- Held-family SHA for re-audit remains `87aba4b`. Snapshot commit `6a55490`.
- Brief updated with component-recompute numbers and the Pillow note for PR #6.

- NZChiefy `alias_baselines_6a55490.py` resolves the tools account directory and scores vespera_tools 300/300 on challenge and anchors. The local 66.7% conflict-pattern score does not lift the hold.

- NZChiefy re-audit of `6a55490`: test gaps FIXED, spec precedence FIXED with a minor kestrel version caveat. Targets unchanged. All seven remain HOLD. Fresh baselines 100% on challenge and anchors.

## 2026-12-30 07:32 PT — eval-only hold label and kestrel spec 3.1

- Seven held families stay HOLD and are labeled eval-only structured-extraction.
- Kestrel spec bumped to 3.1. Prompt text was not regenerated.
- P1 support files unchanged.

## 2026-12-30 policy-judgment candidates

- Stopped rewording the seven held families. They stay HOLD and eval-only structured-extraction.
- Kestrel spec is 3.1.
- Added kestrel_refund_adjudication, vespera_access_approval, and insurance_claim_triage.
- Added vespera_support_v2 beside pinned P1 files.
- New families are pending NZChiefy and are not READY.
- Policy-judgment families: `9d577a4`.
- Support v2 beside pinned P1: `6632f0e`.
- P1 hashes unchanged.
- Brief and progress update: `b115b20`.

## 2026-12-30 disjoint phrase banks

- `ced2c5b`: disjoint compositional surfaces for the three policy families and support v2.
- Train-only lookup on challenge: refund 44.0%, access 54.7%, insurance 45.3%, support v2 50.0%, pinned P1 support 43.3%.
- Oracle (generator access): refund 90.3%, access 100%, insurance 100%, support v2 74.5%, P1 support 100%.
- Pinned P1 files unchanged. P1 challenge shares five symptom strings with the train hard-surface bank.
- Candidates remain not READY. P1 remains the only READY job.

## 2026-12-30 07:42 PT — PHRASEBANK-P1: P1/Q1 set to HOLD (READY = 0)

- NZChiefy withdrew P1 SHIP-OK at 07:37 PT (`PHRASEBANK-P1`): train-only fuzzy lookup + spec = 90.25% challenge / 91.67% anchors; n-gram lookup = 87.25% / 86.67%.
- Set Q1 to `HOLD` in `trial/20261230/queue.json` and updated `trial/20261230/MORNING_BRIEF.md` to `READY = 0`. Pinned P1 files untouched.
- Next: mirror NZChiefy's three lookups + leak metric in `generators/audit_local/`, rebuild `vespera_support_v3` and the 3 policy families from multi-factor hidden state with zero leak and all three lookups < 70%.

## 2026-12-30 07:49 PT — PHRASEBANK-P1 local audit mirror, vespera_support_v3, and 0-leak policy families

- **P1 HOLD commit:** `5f3b8e8` (Q1 set to HOLD in `queue.json`, READY = 0 in `MORNING_BRIEF.md`).
- **Data & generator commit for NZChiefy re-audit:** `93d58fe`.
  - Added `generators/audit_local/phrase_audit.py` mirroring NZChiefy's exact, fuzzy-NN, and 1..7-gram train-only lookups + sentence leak check (reproduces P1 fuzzy-NN 90.25% ch / 91.67% anc).
  - Built `vespera_support_v3` (`generators/rule_specs/support_policy_v3.yaml`, `generators/gold_core/support_v3.py`) with zero v1 imports and 5 interacting hidden factors.
  - Tightened `disjoint_surfaces.py` and regenerated `kestrel_refund_adjudication`, `vespera_access_approval`, and `insurance_claim_triage`.
  - All 4 candidates: 0 leaked sentences on challenge & anchors (against own train + P1 train), all 3 lookups < 70% on challenge & anchors, gold gate PASS (100% hidden-state agreement), AST v1-import check CLEAN.
  - Hold tests: 7/7 passed. Spec-lint: 9/9 passed. Pinned P1 files untouched.
  - READY = 0 until NZChiefy clears a rebuilt family.

## 2026-12-30 08:02 PT — NZChiefy HARD fails on 6632f0e (READY = 0)

- Code/data commit: `bd675cd`.
- Base-venv gold_gate import fixed by removing the top-level hidden_agreement import. Hold tests 7/7. gold_gate --all --bar strict runs in the base venv.
- Refund spec 1.1 declares not_received_late, changed_mind_repeat, and desk_finding_overrides_buyer. Prompt-plus-spec agreement on refund: train_eval 100%, challenge 100%, anchors 100%.
- Access and insurance specs 1.1 declare output_mapping for priority, queue, sla_hours, and needs_human. Same for refund.
- Independent agreement re-derives labels from the rendered prompt plus the spec, not hidden state. All three judgment families and vespera_support_v3: 100% on train_eval, challenge, and anchors.
- Deleted vespera_support_v2 and excluded it from the gate registry and phrase audit.
- v3 challenge covers all 11 classes.
- Structural issue left open: a spec parser on the fixed templates scores 100% on the 3 judgment families. William is deciding. Not solved here.
- READY = 0.

## 2026-12-30 08:17 PT — GATE-BYPASS and Q1-HOLD-GAP (READY = 0)

- Code commit: `46aadaa`.
- gold_gate hard-fails a family with no independent checker.
- Strict bar fails pinned vespera_support for PHRASEBANK-P1, and fails refund, access, insurance, and support_v3 because the prompt+spec parser is 100% on challenge.
- vespera_support manifest set to HOLD. train jobs plan and train jobs run preview refuse Q1 with exit 1.
- phrase_audit.py marked advisory only.
- Tests: 11 passed.
- Waiting on William's choice of paraphrase pass, relaxed bar, real benchmarks, or all three.

- Docs commit: `1c98b88`.

## 2026-12-30 — support_escalation hold (READY = 0)

- The current `out/text/support_escalation` training and challenge data are byte-identical to the data on which Feldy reproduced PHRASEBANK-P1. The auditor's training-only fuzzy lookup plus spec scores 354/400 (88.50%) on challenge and 56/60 (93.33%) on anchors.
- The strict gold gate now fails `support_escalation`, and its manifest is on HOLD, so `generators.jobs_plan`, `train jobs plan`, and the `train jobs run` preview refuse it.
- Added `tests/generators/test_support_escalation_hold.py`. Offline run with the existing hold and gate tests: 16 passed.
- Dataset files and pinned P1 files are unchanged. No paid jobs. No merge.
- READY = 0. Still waiting on William's choice of paraphrase pass, relaxed bar, real benchmarks, or all three.
