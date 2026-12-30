# Independent Audit Report — Model-Training Data-Expansion Run (Milestone 1)

**Auditor:** NZChiefy (independent; did not read `generators/common/audit.py`, `run_audits.py`, `workflows/score.py`, or `trial/20261230/audit_summary.json`)
**Target branch:** `bots/data-run-20261230` @ `d8773e7` (base `origin/main` `6afcb4b`, v1.3.1 landed at `7f58472`)
**Audit branch:** `bots/audit-20261230`
**Timestamp:** 2026-12-30 04:48 PT

---

## 1. Executive Summary

- **Frozen artifacts:** `git diff --stat 6afcb4b..d8773e7 -- recipes/ pyproject.toml uv.lock` is **empty** (PASS).
- **Main pytest baseline (`7f58472`):** `uv run --frozen --extra dev pytest -q` -> **463 passed, 7 skipped, 3 failed**. All 3 failures (`test_quick[lecture-advisor]`, `test_pilot[lecture-advisor]`, `test_v13::test_corpus_gate_validates_real_rows`) fail solely with `FileNotFoundError: .../data/stanford/manifest.json` and are confirmed **environment-only**.
- **Leakage (exact + near-dup + locked lectures + group/family):** **0 leaks** across all 17 families against 63 indexed locked/eval files (6,735 unique locked/eval prompt hashes, 6,738 pair hashes, 100 locked Stanford lecture keys, 300 locked excerpt/quote hashes, plus locked families/entity groups).
  - *Near-dup threshold:* exact SHA-256 of normalized prompt/pair + word 5-gram Jaccard >= 0.70 (0.60–0.70 logged as warning). All 30 warnings in `lecture_advisor` (max 0.6549) are against `pilot.jsonl` / `data.jsonl` (selection/train lectures, NOT `locked.jsonl`).
  - *Group-level leakage rule* (aligned with `src/model_training/eval/portfolio.py:117` and `src/model_training/eval/task_locked.py:99`): normalize via casefold + whitespace collapse; for portfolio packs (`support-escalation`, `reconciliation-messy`, `reconciliation`, `api-snippets`, `contract-renewal`, `stripe-invoices`), the disjointness key is `family` (semantic class/safety tags like `security`, `billing`, `match`, `review`, `complete`, `not_found` are excluded); for `task_locked` packs (`tool-router`, `api-request`, `sql-query`, `clause-extract`, etc.), the key is `family or group` (capturing `org_XXX` entity tags and SHA-256 schema/contract hashes); for `lecture-advisor`, locked `(course, lecture)` citations and excerpt/quote hashes.
- **Blocking defect confirmed (BLOCKER-001):** **`vespera_support` FAILS "demands fine-tune?"** — pure word 3-gram nearest-neighbor retrieval (`nn_ngram_3_retrieval`, no model) scores **96.67% (290/300)** on `challenge.jsonl` (>= 95% blocking threshold). See `BLOCKERS.md`.
- **Milestone 2 (next after PR open & resume):** per-family independent label re-derivation checkers (threshold >= 98%), spec-driven keyword/regex heuristics (baseline b), private rule-spec consistency audit, seeded 20-row hand reviews + PDF `pdftotext` + PNG spot-checks, determinism regeneration checks, planted-error recall tests (1%/2%/5%), and read-only audit of Feldy's scripts in `/workspace/mt-jobs`.

---

## 2. Versioned Private Rule Specs Recorded (SHA-256)

| Spec File | SHA-256 |
|---|---|
| `generators/rule_specs/support_policy_v2.yaml` | `fdc6d899d874e9a3b200953a9d78f02a083d90162567868bcb9f3153c66673d2` |
| `generators/rule_specs/reconcile_house_rules_v2.yaml` | `6d05d914160ba03ef148226ef7153776be5e47c2cfb56c17d5b081f98a636d8e` |
| `generators/rule_specs/internal_sdk_v2.yaml` | `6a3ca4e320a866ba9f3d9ccbe5b6aafedf1c883c93df21270a5a8f77ebcd0138` |
| `generators/rule_specs/private_tool_catalog_v2.yaml` | `dc4d3d00745e116a8dd9b49e06ccc3c00ee61e9d471eb663802175dc3e7d449c` |
| `generators/rule_specs/doc_schema_v2.yaml` | `b96d9bfc1538b5e45fdc6af87367a3a507991f975c5cd4697ed21dfdc3334042` |

---

## 3. Per-Family Verdict Table (Milestone 1 — `d8773e7`)

| Family | Rows (primary) | Schema Err | Leaks (Exact/ND/Grp) | Diversity (skel/r, top, distTgt vs pack) | Shortcuts (maj / emp / nc) | Demands Fine-Tune? (a: baselines.py, b: spec-regex, c: nn-ret) | Spec Consistency & Label Check | M1 Verdict |
|---|---:|---:|---:|---|---|---|---|---|
| `lecture_advisor` | 5,400 + 500 ch | 0 | 0 / 0 (30w*) / 0 | 1.00 / 0.0002 / 3,135 (vs 76) | 3.6% / 0.0% / 32.4% | a: N/A, b: M2, c: **0.0%** | M2 (independent checker pending) | **M1 PASS** (M2 pending) |
| `support_escalation` | 5,400 + 500 ch | 0 | 0 / 0 / 0 | 0.999 / 0.0006 / 16 (vs 16) | 6.4% / 0.0% / 0.0% | a: **25.6%** ch (25.0% ev), b: M2, c: **81.4%** (SOFT watch) | M2 (independent checker pending) | **M1 PASS** (SOFT watch nnRet 81.4%; M2 pending) |
| `reconciliation_messy` | 5,400 + 500 ch | 0 | 0 / 0 / 0 | 0.981 / 0.0011 / 5,400 (vs 8) | 0.2% / 0.0% / 0.0% | a: **0.0%**, b: M2, c: **0.0%** | M2 (independent checker pending) | **M1 PASS** (M2 pending) |
| `api_snippets` | 5,400 + 500 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0002 / 5,400 (vs 96) | 0.2% / 0.0% / 0.0% | a: N/A, b: M2, c: **0.0%** | M2 (spec `6a3ca4e3` + AST/exec pending) | **M1 PASS** (M2 pending) |
| `tool_router` | 5,400 + 500 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0002 / 1,399 (vs 6/4) | 32.8% / 0.0% / 0.0% | a: N/A, b: M2, c: **55.0%** | M2 (independent checker pending) | **M1 PASS** (M2 pending) |
| `sql_challenge` | 560 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0063 / 160 (vs 96) | 0.25% / 0.0% / 0.0% | a: N/A, b: M2, c: **0.0%** | M2 (SQLite execution check pending) | **M1 PASS** (M2 pending) |
| `kestrel_reconcile` | 1,650 + 200 ch | 0 | 0 / 0 / 0 | 0.993 / 0.0018 / 1,650 (vs 8) | 0.5% / 0.0% / 0.0% | a: **0.0%**, b: M2, c: **0.0%** | M2 (spec `6d05d914` pending) | **M1 PASS** (M2 pending) |
| `vespera_doc_to_json` | 1,650 + 200 ch | 0 | 0 / 0 / 0 | 0.988 / 0.0018 / 1,650 | 0.5% / 0.0% / 0.0% | a: N/A, b: M2, c: **0.0%** | M2 (spec `b96d9bfc` pending) | **M1 PASS** (M2 pending) |
| `vespera_support` | 2,200 + 300 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0005 / 13 (vs 16) | 14.0% / 0.0% / 0.0% | a: **28.0%** ch (27.5% ev), b: M2, c: **96.67% (290/300) >= 95%** | M2 (spec `fdc6d899` pending) | **FAIL — BLOCKING (doesn't demand fine-tune)** |
| `vespera_tools` | 2,200 + 297 ch | 0 | 0 / 0 / 0 | 0.997 / 0.0014 / 1,453 | 16.7% / 0.0% / 0.0% | a: N/A, b: M2, c: **33.8%** | M2 (spec `dc4d3d00` pending) | **M1 PASS** (M2 pending) |
| `mm_bank_statements` | 215 + 35 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0047 / 215 | 2.9% / 0.0% / 0.0% | a: N/A, b: M2, c: **0.0%** | M2 (PDF `pdftotext` + PNG pending) | **M1 PASS** (M2 pending) |
| `mm_business_docs` | 240 docs (0 QA) | N/A | 0 / 0 / 0 | N/A (doc corpus) | N/A | N/A | M2 (PDF `pdftotext` + PNG pending) | **M1 PASS** (M2 pending) |
| `mm_charts_vlm` | 520 + 80 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0019 / 453 | 1.25% / 0.0% / 0.0% | a: N/A, b: M2, c: **0.0%** | M2 (PNG spot-check pending) | **M1 PASS** (M2 pending) |
| `mm_contracts_clauses` | 215 + 35 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0047 / 11 (vs 14/45) | 25.7% / 25.7% / 0.0% | a: N/A, b: M2, c: **57.1%** | M2 (PDF `pdftotext` + quote check pending) | **M1 PASS** (M2 pending) |
| `mm_invoices` | 260 + 40 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0038 / 260 | 2.5% / 0.0% / 0.0% | a: N/A, b: M2, c: **0.0%** | M2 (PDF `pdftotext` + PNG pending) | **M1 PASS** (M2 pending) |
| `mm_messy_tables` | 1,040 + 160 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0010 / 787 | 8.1% / 0.0% / 0.0% | a: N/A, b: M2, c: **4.4%** | M2 (CSV/XLSX/Parquet check pending) | **M1 PASS** (M2 pending) |
| `workflows` | 200 scenarios | N/A | 0 / 0 / 0 | N/A (multi-step schema) | N/A | M2 | M2 (independent workflow check pending) | **M1 PASS** (M2 pending) |

* `lecture_advisor` 30 warnings in Jaccard `[0.60, 0.70)` (max `0.6549`) all match `pilot.jsonl` / `data.jsonl` (selection/train lectures, not `locked.jsonl`); 0 locked-lecture or locked-excerpt leaks.

---

## 4. Product Safety Gate Self-Checks (`src/model_training/cli/finetune/safety.py`)

| Family | File | Critical Total | Critical Recall (oracle) | False Escalation / False Matches (oracle) | Macro F1 (oracle) |
|---|---|---:|---:|---:|---:|
| `support_escalation` | `train_eval.jsonl` (5,400) | 1,352 | 1.000 | 0.000 (limit 0.05) | 1.000 (6 labels) |
| `support_escalation` | `challenge.jsonl` (500) | 128 | 1.000 | 0.000 (limit 0.05) | 1.000 (6 labels) |
| `vespera_support` | `train_eval.jsonl` (2,200) | 809 | 1.000 | 0.000 (limit 0.05) | 1.000 (6 labels) |
| `vespera_support` | `challenge.jsonl` (300) | 107 | 1.000 | 0.000 (limit 0.05) | 1.000 (6 labels) |
| `reconciliation_messy` | `train_eval.jsonl` (5,400) | N/A | N/A | 0 false matches | N/A |
| `reconciliation_messy` | `challenge.jsonl` (500) | N/A | N/A | 0 false matches | N/A |
| `kestrel_reconcile` | `train_eval.jsonl` (1,650) | N/A | N/A | 0 false matches | N/A |
| `kestrel_reconcile` | `challenge.jsonl` (200) | N/A | N/A | 0 false matches | N/A |
