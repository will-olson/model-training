# Independent Audit Report — `will-olson/model-training` (`2026-12-30`)

**Roadmap:** `N5 | KR1.3` (plus `N4 | KR1.2` GOLD sets & API)  
**Auditor:** NZChiefy (independent; zero Grok Bot audit/checker/score code read)  
**Target Run:** `/workspace/mt-run` (PR #1 `bots/data-run-20261230`) at committed HEAD **`3ce5867`** (`3ce58674801c9efd31e41a9bad5ff63a2c0ab320`, 2026-12-30 05:28 PT)  
**Audit Branch:** `bots/audit-20261230` (PR #2)  
**VERDICT AT `3ce5867`:** **DO NOT SHIP**

> **Policy Note on the 70% Spec-Parser Bar:** Whether strong spec-derived parsers/solvers (Baseline b) are subject to the same **>= 70%** hard-fail shortcut bar as retrieval/naive baselines is **pending William's decision, and stays in force meanwhile**. All 70% failures below therefore remain **OPEN BLOCKERS** until fixed or explicitly waived by William.

---

## OPEN BLOCKERS (`N5 | KR1.3` — at `3ce5867`)

1. **BLOCKER-002 — `kestrel_reconcile` (STILL OPEN on 70% bar; grounding fixed):**
   - **Numbers:** Strong spec-solver baseline scores **300/300 = 100.0%** on challenge (`>= 70%` hard-fail). Grounding & labels are now fixed (1800/1800 train, 300/300 challenge, 60/60 anchor; 0 ungrounded amounts; `nn3 = 0.0%`). Advice text uses 7 fixed templates mapping 1-to-1 to dispositions.
   - **Example ID:** `syn-kch-rec-challenge-00000`
   - **Fix Condition:** Strong spec-solver/regex baseline on challenge **< 70%** (or explicit waiver from William on spec-parser bar), while keeping 100% grounding & determinism.
   - **Repro Script:** `/workspace/mt-log/NZChiefy/reaudit-b501a7c/run_baselines_3ce5867.py` (packaged under `generators/audit_independent/baselines.py`)

2. **BLOCKER-003 — `vespera_doc_to_json` (STILL OPEN on 70% bar; rounding & labels fixed):**
   - **Numbers:** Strong spec-regex baseline scores **300/300 = 100.0%** on challenge (`>= 70%` hard-fail). Integer-floor rounding is now declared in `doc_schema_v2.yaml` v3.0 and label agreement is 100% (`nn3 = 0.0%`).
   - **Example ID:** `syn-vsp-doc-challenge-00000`
   - **Fix Condition:** Strong spec-regex baseline on challenge **< 70%** (or explicit waiver from William on spec-parser bar).
   - **Repro Script:** `/workspace/mt-log/NZChiefy/reaudit-b501a7c/run_baselines_3ce5867.py` (packaged under `generators/audit_independent/baselines.py`)

3. **BLOCKER-004 — `vespera_tools` (STILL OPEN on 70% bar; `account_id` & labels fixed):**
   - **Numbers:** Strong spec-derived heuristic (including disguised refuse paraphrases + natural-language horizons) scores **300/300 = 100.0%** on challenge (`>= 70%` hard-fail; naive literal-only regex is 150/300 = 50.0%; `nn3 = 34.3%`). `clarify` field is now `account_id` on every clarify row.
   - **Example ID:** `syn-vsp-tool-challenge-00000`
   - **Fix Condition:** Strong spec-heuristic baseline on challenge **< 70%** (or explicit waiver from William on spec-parser bar).
   - **Repro Script:** `/workspace/mt-log/NZChiefy/reaudit-b501a7c/run_baselines_3ce5867.py` (packaged under `generators/audit_independent/baselines.py`)

4. **NEW-A — `vespera_support` & `support_escalation` (NEW BLOCKER on 70% bar):**
   - **Numbers:** Spec-keyword baseline scores **397/400 = 99.2%** on `vespera_support` challenge (2216/2250 = 98.5% train) and **398/400 = 99.5%** on `support_escalation` challenge (`>= 70%` hard-fail; `nn3` is 32.3% / 29.5%).
   - **Example IDs:** `syn-vespera_-challenge-00000`, `syn-support_-challenge-00000`
   - **Fix Condition:** Spec-keyword baseline on challenge **< 70%** for both families (or explicit waiver from William on spec-parser bar).
   - **Repro Script:** `/workspace/mt-log/NZChiefy/reaudit-b501a7c/support_check.py` (packaged under `generators/audit_independent/baselines.py`)

5. **NEW-B — Wave-3 Multimodal Docs (`purchase_orders`, `payroll_stubs`, `insurance_claims`, `medical_billing`) (NEW BLOCKER on 70% bar):**
   - **Numbers:** Pure regex extraction scores **60/60 = 100.0%** on challenge for **all 4 families** (`>= 70%` hard-fail; `nn3 = 0.0%`, 0 leaks, 25/25 `pdftotext` match).
   - **Example IDs:** `po-00540`, `pay-00540`, `clm-00540`, `eob-00540`
   - **Fix Condition:** Regex extraction baseline on challenge **< 70%** across all 4 families (or explicit waiver from William on spec-parser bar).
   - **Repro Script:** `/workspace/mt-log/NZChiefy/reaudit-b501a7c/mm_new_audit.py` (packaged under `generators/audit_independent/baselines.py`)

6. **NEW-C — `multimodal/shipping_manifests` Prompt Truncation & Ungrounded Labels (NEW BLOCKER — HARD DATA DEFECT):**
   - **Numbers:** Prompt text is truncated at ~3,299 characters, dropping container rows on **45/60 (75.0%) challenge**, **401/540 (74.3%) train_eval**, and **48/60 (80.0%) gold_anchor_60** rows—so JSON labels are **not grounded in the prompt** (labels match the full PDF on 600/600 rows; rendered PNGs are page 1 only).
   - **Example ID:** `bol-00540` (`prompt_len=3572`)
   - **Fix Condition:** Include full untruncated manifest text (all container rows) in every prompt (and multi-page PNGs if VLM-evaluated) so 100% of labels are grounded in the prompt text.
   - **Repro Script:** `/workspace/mt-log/NZChiefy/reaudit-b501a7c/mm_trunc2.py` (packaged under `generators/audit_independent/baselines.py`)

### Non-Blocking Defects (at `3ce5867`)
- **DEFECT-01 (`tool_router` stale manifest hashes / determinism mismatch):** `generators/tools/generate.py --seed 20261230 --scale large` reproduces `manifest.json` SHA-256s (`train_eval: d42eabdb5ca5`, `challenge: 6197dab01203`) deterministically (`r1 == r2`), but on-disk files diverge (`train_eval: efd2b419c47a`, `challenge: 5f7998a59238`). Regenerate from generator so disk matches manifest.
- **DEFECT-02 (Wave-3 multimodal manifests missing SHA-256):** The 5 new multimodal manifests list file paths without SHA-256 hashes.
- **DEFECT-03 (`vespera_tools` anchor count):** `out/high_roi_private/vespera_tools/gold_anchor_60.jsonl` has **24 rows** instead of 60.
- **DEFECT-04 (Anchor split provenance):** PR #1's `gold_anchor_60.jsonl` files are verbatim copies of dataset rows (for `kestrel`, `doc`, `vespera_support`, `tools`, `support_escalation` all from `train`), and `sql_challenge/gold_anchor_60.jsonl` omits `context.fixtures`.
- **DEFECT-05 (First-party gate regex coverage):** First-party `kestrel` regex emits `evidence: ""` (can never exact-match), and regex is only defined for 3 families.

### Resolved Blockers
- **BLOCKER-001 (`vespera_support` `nn3` >= 95%):** RESOLVED (`nn3` dropped from 96.67% to **32.3%**).

---

## `N5 | KR1.3` — Per-Family Audit Table (at `3ce5867`)

| Family | Grounding / Labels | `nn3` Retrieval | Strong Spec Baseline | `<70%` Bar | `<95%` Bar | Determinism (`3ce5867`) | Status |
|---|---|---:|---:|:---:|:---:|:---:|:---:|
| `kestrel_reconcile` | 300/300 (fixed) | 0.0% | **100.0%** (spec solver) | **FAIL** | **FAIL** | PASS (`r1==r2==mt`) | **FAIL (BLOCKER-002)** |
| `vespera_doc_to_json` | 300/300 (fixed) | 0.0% | **100.0%** (spec regex) | **FAIL** | **FAIL** | PASS (`r1==r2==mt`) | **FAIL (BLOCKER-003)** |
| `vespera_tools` | 300/300 (fixed) | 34.3% | **100.0%** (spec phrase) | **FAIL** | **FAIL** | PASS (`r1==r2==mt`) | **FAIL (BLOCKER-004)** |
| `vespera_support` | 400/400 (100%) | 32.3% | **99.2%** (keyword) | **FAIL** | **FAIL** | PASS (`r1==r2==mt`) | **FAIL (NEW-A)** |
| `support_escalation` | 400/400 (100%) | 29.5% | **99.5%** (keyword) | **FAIL** | **FAIL** | PASS (`r1==r2==mt`) | **FAIL (NEW-A)** |
| `mm/purchase_orders` | 60/60 (100%) | 0.0% | **100.0%** (regex) | **FAIL** | **FAIL** | Pending | **FAIL (NEW-B)** |
| `mm/payroll_stubs` | 60/60 (100%) | 0.0% | **100.0%** (regex) | **FAIL** | **FAIL** | Pending | **FAIL (NEW-B)** |
| `mm/insurance_claims` | 60/60 (100%) | 0.0% | **100.0%** (regex) | **FAIL** | **FAIL** | Pending | **FAIL (NEW-B)** |
| `mm/medical_billing` | 60/60 (100%) | 0.0% | **100.0%** (regex) | **FAIL** | **FAIL** | Pending | **FAIL (NEW-B)** |
| `mm/shipping_manifests` | **15/60 (45/60 trunc)** | 0.0% | N/A (truncated) | **FAIL** | **FAIL** | Pending | **FAIL (NEW-C)** |
| `lecture_advisor` | 500/500 (100%) | 0.0% | — | PASS | PASS | PASS (`r1==r2==mt`) | **PASS** |
| `reconciliation_messy` | 500/500 (100%) | 0.0% | — | PASS | PASS | PASS (`r1==r2==mt`) | **PASS** |
| `api_snippets` | 500/500 (100%) | 0.0% | — | PASS | PASS | PASS (`r1==r2==mt`) | **PASS** |
| `tool_router` | 500/500 (100%) | 55.2% | — | PASS | PASS | Stale manifest (DEFECT-01) | **PASS (non-blocking defect)** |
| `sql_challenge` | 400/400 (100%) | 0.0% | — | PASS | PASS | PASS (`r1==r2==mt`) | **PASS** |
| `workflows` | 200/200 (100%) | N/A | N/A | N/A | N/A | PASS (`r1==r2==mt`) | **PASS** |
| Wave-1/2 Multimodal (8 families) | 100% verified | N/A | N/A | N/A | N/A | Verified at `c67af47` | **PASS** |

---

## `N5 | KR1.3` — Determinism Table (11 Text/Private/Workflow Families at `3ce5867`)

Every family was regenerated twice (`r1`, `r2`) from its manifest seed into `/workspace/mt-audit/regen/`, SHA-256 compared against each other and `/workspace/mt-run/out/`, and `regen/` deleted after each family. Disk stayed steady at **81%** (stop limit: 88%).

| Family | Seed | Files | `r1 == r2` | `r1 == mt-run` | Regen SHA-256 [:12] | `mt-run` SHA-256 [:12] |
|---|---:|---|:---:|:---:|---|---|
| `lecture_advisor` | 20261230 | `train_eval` / `challenge` | True | True | `3fb2c9457ae8` / `130450f40420` | `3fb2c9457ae8` / `130450f40420` |
| `reconciliation_messy` | 20261230 | `train_eval` / `challenge` | True | True | `9025ba28b231` / `64596f635d65` | `9025ba28b231` / `64596f635d65` |
| `api_snippets` | 20261230 | `train_eval` / `challenge` | True | True | `8000c1e0cadc` / `6e7d6aee3cb1` | `8000c1e0cadc` / `6e7d6aee3cb1` |
| `tool_router` | 20261230 | `train_eval` / `challenge` | True | **False** (DEFECT-01) | `d42eabdb5ca5` / `6197dab01203` | `efd2b419c47a` / `5f7998a59238` |
| `sql_challenge` | 20261230 | `train_eval` / `challenge` | True | True | `aa5fbb481243` / `d32633bbf7e5` | `aa5fbb481243` / `d32633bbf7e5` |
| `kestrel_reconcile` | 20261230 | `train_eval` / `challenge` | True | True | `568f1213441c` / `a95ed644b3c5` | `568f1213441c` / `a95ed644b3c5` |
| `vespera_doc_to_json` | 20261230 | `train_eval` / `challenge` | True | True | `e089aaae3993` / `46434fad2246` | `e089aaae3993` / `46434fad2246` |
| `vespera_tools` | 20261230 | `train_eval` / `challenge` | True | True | `bce927587641` / `35d1fc51ee42` | `bce927587641` / `35d1fc51ee42` |
| `vespera_support` | 20261230 | `train_eval` / `challenge` | True | True | `bd856a8a5071` / `d1bb58b80878` | `bd856a8a5071` / `d1bb58b80878` |
| `support_escalation` | 20261247 | `train_eval` / `challenge` | True | True | `5d2e7a216021` / `35e1e8d80848` | `5d2e7a216021` / `35e1e8d80848` |
| `workflows` | 20261230 | `pdf_reconcile` / `ticket_to_tool` | True | True | `230ead2557d4` / `2025e854309f` | `230ead2557d4` / `2025e854309f` |

---

## `N4 | KR1.2` — Independent GOLD Sets (600 Rows) & PR #1 Anchor Cross-Check

All 10 families have **60 independent gold rows** in `trial/20261230/audit/gold/<family>.jsonl` + `META.json` (seed `20261230`). **600/600** pass `generators/audit_independent/api.py` (`17 passed`) with **0 locked/eval leaks**, and **0 exact/near-dup overlap** on all 4 auditor-authored families against PR #1's `gold_anchor_60.jsonl`.
