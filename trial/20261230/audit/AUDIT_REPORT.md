# Independent Audit Report — Model-Training Data-Expansion Run

**Auditor:** NZChiefy (independent; did not read `generators/common/audit.py`, `run_audits.py`, `workflows/score.py`, or `trial/20261230/audit_summary.json`)
**Data Run PR / Branch:** PR #1 — `bots/data-run-20261230` @ `ee960d8` (base `origin/main` `6afcb4b`, v1.3.1 landed at `7f58472`)
**Audit PR / Branch:** PR #2 — `bots/audit-20261230` (https://github.com/will-olson/model-training/pull/2)
**Last Updated:** 2026-12-30 05:00 PT

---

## OPEN BLOCKERS

> **Repro command for BLOCKER-002, BLOCKER-003, BLOCKER-004:**
> ```bash
> cd /workspace/mt-audit && uv run --frozen python generators/audit_independent/label_and_spec_audit.py
> ```

### BLOCKER-002 — `kestrel_reconcile`: 16.6% ungrounded/impossible `amount_minor` labels (agreement 83.4% < 98%)
- **Family:** `kestrel_reconcile`
- **SHA:** `ee960d8`
- **Files:** `/workspace/mt-run/out/high_roi_private/kestrel_reconcile/{train_eval.jsonl,challenge.jsonl}`
- **Numbers:** **83 / 500 (16.60%)** challenge rows and **732 / 4,400 (16.64%)** train_eval rows have `target.amount_minor` completely absent from `prompt` -> independent label agreement **83.40%** (< 98% blocking threshold). On the remaining 83.4% grounded rows (`417/417` challenge), spec-regex Baseline (b) gets **100%**.
- **Example row ID:** `syn-kch-rec-challenge-00005` — prompt has `OpenInvoice: KCH-STD-4485 (USD 641.96) | Advice: bundled wire covers KCH-STD-4485 and KCH-STD-9511.` (no payment amount in Advice), while target demands `"amount_minor": 114196` (`64196 + 50000`, hidden unrendered constant).
- **Spec line:** `generators/rule_specs/reconcile_house_rules_v2.yaml` (`6d05d914...`) — `multi_invoice_rule: "Always disposition=review; list all KCH-/VSP- invoice refs in order"` and `null_amount_rule: "Always disposition=review with amount_minor=null"`.
- **Suggested fix:** Either render the actual bundled wire total in the Advice text OR emit `amount_minor: null` when no payment amount appears. **Important:** also replace the rigid `OpenInvoice: ... | Advice: ...` pipe template with varied messy remittance prose (emails, bank lines, OCR/currency formats) and split-disjoint phrasings, otherwise fixing the missing amount alone will push spec-regex Baseline (b) to **100% >= 95%**.
- **Clear condition:** Independent label agreement **>= 98%**, AND all three deterministic baselines (a: `baselines.py`, b: spec-regex, c: word 3-gram retrieval) **< 95%** on `challenge.jsonl`, with 0 leakage.

### BLOCKER-003 — `vespera_doc_to_json`: fails "demands fine-tune?" (spec-regex Baseline b = 100.0% >= 95%) + undeclared rounding rule
- **Family:** `vespera_doc_to_json`
- **SHA:** `ee960d8`
- **Files:** `/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/{train_eval.jsonl,challenge.jsonl}`
- **Numbers:** Spec-regex Baseline (b) achieves **500 / 500 (100.00%)** on `challenge.jsonl` and **4,400 / 4,400 (100.00%)** on `train_eval.jsonl` (>= 95% blocking threshold). Additionally, **169 / 500 (33.8%)** challenge rows and **1,439 / 4,400 (32.7%)** train_eval rows differ by 1 minor unit between `gross - (gross * bps // 10000)` (tax-floored, used by data) and `ROUND_HALF_UP(gross * (10000 - bps) / 10000)`.
- **Example row ID:** `syn-vsp-doc-challenge-00001` (`Region: EMEA`, `Gross: GBP 3572.31` -> 5% tax = `17861.55`, net = `339369.45`, target has `339370`).
- **Spec line:** `generators/rule_specs/doc_schema_v2.yaml` (`b96d9bfc...`) — `withholding_bps_by_region` omits rounding rule; prose says `CC-NA-01..CC-AP-04` while table defines `APAC: CC-AP-03, LATAM: CC-LA-04`.
- **Suggested fix:** Replace rigid pipe-delimited `Doc: ... | Vendor: ... | Region: ... | PostingDate: ... | Gross: ...` prompts with varied unstructured voucher/email/invoice prose (varied date formats, implicit region via city/country or entity, mixed currency formatting, distractors, split-disjoint phrasings), explicitly document the integer rounding rule in `doc_schema_v2.yaml`, and fix the `CC-AP-04` prose typo.
- **Clear condition:** Independent label agreement **>= 98%** against documented rounding rule, AND all deterministic baselines (b: spec-regex, c: word 3-gram retrieval) **< 95%** on `challenge.jsonl`, with 0 leakage.

### BLOCKER-004 — `vespera_tools`: fails "demands fine-tune?" (spec-regex Baseline b = 100.0% >= 95%) + spec field mismatch (`account_id` vs `id`)
- **Family:** `vespera_tools`
- **SHA:** `ee960d8`
- **Files:** `/workspace/mt-run/out/high_roi_private/vespera_tools/{train_eval.jsonl,challenge.jsonl}`
- **Numbers:** Spec-regex Baseline (b) achieves **498 / 498 (100.00%)** on `challenge.jsonl` and **4,394 / 4,394 (100.00%)** on `train_eval.jsonl` (>= 95% blocking threshold). Spec-vs-data mismatch on **83 / 498 (16.67%)** challenge rows and **732 / 4,394 (16.66%)** train_eval rows emitting `{"action":"clarify","field":"id"}` instead of `"account_id"`.
- **Example row ID:** `syn-vsp-tool-challenge-00004` — target `{"action":"clarify","field":"id"}`.
- **Spec line:** `generators/rule_specs/private_tool_catalog_v2.yaml` (`dc4d3d00...`) — `"Missing required account_id or status MUST return {action: clarify, field: ...}"` (and prose claims "24 overlapping internal tool names" while only 4 appear in spec and data).
- **Suggested fix:** Align `field` name between `private_tool_catalog_v2.yaml` and generator (`account_id` or `id`), expand tool catalog & ambiguous/indirect request phrasings (negated mutations, disguised write requests without literal keywords, indirect time horizons like "since last quarter" instead of literal `N days`, split-disjoint challenge phrasings) so regex heuristics cannot trivially reach 95%.
- **Clear condition:** Zero spec-vs-data field mismatches, independent label agreement **>= 98%**, AND all deterministic baselines (b: spec-regex, c: word 3-gram retrieval) **< 95%** on `challenge.jsonl`, with 0 leakage.

### SOFT (Non-Blocking) — `tool_router` typo noise corrupts tool names in `Allowed tools:`
- **Example row ID:** `syn-tools-challenge-00471` — prompt renders `Allowed tools: ... direvtory_orgs(limit:integer) ...` while target expects `"tool":"directory_orgs"`. Affects 0.1–0.2% of rows (agreement 99.91% train_eval / 99.80% challenge >= 98%). Exempt tool identifiers from typo noise injection.

### RESOLVED BLOCKERS
- **RESOLVED — BLOCKER-001 (`vespera_support`):** At `ee960d8`, word 3-gram Jaccard nearest-neighbor retrieval (`nn_ngram_3_retrieval`) dropped from **290/300 (96.67%)** at `d8773e7` down to **23/300 (7.67%)** on `challenge.jsonl` (Grok Bot reported 6% with its own retrieval script; our independent word 3-gram Jaccard retrieval measured **23/300 = 7.67%**). `baselines.py` = **19.0%** (57/300 ch), spec-regex Baseline (b) = **29.6%**, in-spec output rate = **100.0%**.

---

## 1. Executive Summary

- **Frozen artifacts:** `git diff --stat 6afcb4b..ee960d8 -- recipes/ pyproject.toml uv.lock` is **empty** (PASS).
- **Main pytest baseline (`7f58472` & `bots/audit-20261230`):** 469 passed, 7 skipped, 3 failed (5/5 new `generators/audit_independent/test_audit_independent.py` PASS; all 3 failures — `test_quick[lecture-advisor]`, `test_pilot[lecture-advisor]`, `test_v13::test_corpus_gate_validates_real_rows` — are confirmed **environment-only** due to missing `data/stanford/manifest.json`).
- **Leakage (exact + near-dup + locked lectures + group/family):** **0 leaks** across all audited families against 63 locked/eval files (6,735 unique prompt hashes, 6,738 pair hashes, 100 locked Stanford lecture keys, 300 locked excerpt/quote hashes). Near-dup threshold: word 5-gram Jaccard >= 0.70. Group-leakage rule aligned with `portfolio.py:117` and `task_locked.py:99`.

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

## 3. Per-Family Verdict Table (M2 In Progress — `ee960d8`)

| Family | Rows | Schema Err | Leaks (Ex/ND/Grp) | Diversity (skel/r, top, distTgt) | Shortcuts (maj/emp/nc) | Baselines (a: baselines.py, b: spec-regex, c: nn-3gram) | Label Agreement & Spec Check | Verdict |
|---|---|---:|---:|---|---|---|---|---|
| `lecture_advisor` | 5,400 + 500 ch | 0 | 0 / 0 (30w*) / 0 | 1.00 / 0.0002 / 3,135 | 3.6% / 0% / 32.4% | a: N/A, b: 0.0%, c: 0.0% | **100.0%** (5400/5400 tr, 500/500 ch) | **PASS** (hand review + determ pending) |
| `support_escalation` | 5,400 + 500 ch | 0 | 0 / 0 / 0 | 0.999 / 0.0006 / 16 | 6.4% / 0% / 0% | a: 25.6% ch, b: 6.4%, c: 83.0% (SOFT watch) | **100.0%** (5400/5400 tr, 500/500 ch) | **PASS** (SOFT watch nnRet 83.0%) |
| `reconciliation_messy` | 5,400 + 500 ch | 0 | 0 / 0 / 0 | 0.981 / 0.0011 / 5,400 | 0.2% / 0% / 0% | a: 0.0%, b: 10.4%, c: 0.0% | **100.0%** (5400/5400 tr, 500/500 ch) | **PASS** (hand review + determ pending) |
| `api_snippets` | 5,400 + 500 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0002 / 5,400 | 0.2% / 0% / 0% | a: N/A, b: 0.0%, c: 0.0% | **100.0%** AST/sig (5400/5400, 500/500) | **PASS** (hand review + determ pending) |
| `tool_router` | 5,400 + 500 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0002 / 1,399 | 32.8% / 0% / 0% | a: N/A, b: 32.8%, c: 55.0% | **99.91% tr / 99.80% ch** (SOFT typo) | **PASS** (SOFT `direvtory_orgs`) |
| `sql_challenge` | 560 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0063 / 160 | 0.25% / 0% / 0% | a: N/A, b: 0.0%, c: 0.0% | **100.0%** SQLite exec (560/560) | **PASS** (hand review + determ pending) |
| `vespera_support` | 2,200 + 300 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0005 / 13 | 14.0% / 0% / 0% | a: 19.0% ch, b: 29.6%, c: **7.67%** (23/300) | **100.0%** in-spec (`fdc6d899`) | **PASS** (**BLOCKER-001 RESOLVED**) |
| `kestrel_reconcile` | 4,400 + 500 ch | 0 | 0 / 0 / 0 | 0.993 / 0.0018 / 1,650+ | 0.5% / 0% / 0% | a: 0.0%, b: 83.4% (100% of grounded), c: 0.0% | **83.40%** (83/500 ch ungrounded) | **FAIL — BLOCKER-002** |
| `vespera_doc_to_json` | 4,400 + 500 ch | 0 | 0 / 0 / 0 | 0.988 / 0.0018 / 1,650+ | 0.5% / 0% / 0% | a: N/A, b: **100.0% (500/500)**, c: 0.0% | 100% w/ tax-floor (undeclared in spec) | **FAIL — BLOCKER-003** |
| `vespera_tools` | 4,394 + 498 ch | 0 | 0 / 0 / 0 | 0.997 / 0.0014 / 1,453+ | 16.7% / 0% / 0% | a: N/A, b: **100.0% (498/498)**, c: 33.8% | **83.33%** vs spec (`id` vs `account_id`) | **FAIL — BLOCKER-004** |
| `mm_bank_statements` | 215 + 35 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0047 / 215 | 2.9% / 0% / 0% | a: N/A, b: M2, c: 0.0% | M2 PDF/PNG check next | **M1 PASS** (M2 next) |
| `mm_business_docs` | 240 docs | N/A | 0 / 0 / 0 | N/A | N/A | N/A | M2 PDF/PNG check next | **M1 PASS** (M2 next) |
| `mm_charts_vlm` | 520 + 80 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0019 / 453 | 1.25% / 0% / 0% | a: N/A, b: M2, c: 0.0% | M2 PNG check next | **M1 PASS** (M2 next) |
| `mm_contracts_clauses` | 215 + 35 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0047 / 11 | 25.7% / 25.7% / 0% | a: N/A, b: M2, c: 57.1% | M2 PDF/quote check next | **M1 PASS** (M2 next) |
| `mm_html_xml_feeds` | 200 QA + 600 files | M2 | M2 | M2 | M2 | M2 | Wave-2 M2 next | **PENDING M2** |
| `mm_invoices` | 260 + 40 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0038 / 260 | 2.5% / 0% / 0% | a: N/A, b: M2, c: 0.0% | M2 PDF/PNG check next | **M1 PASS** (M2 next) |
| `mm_messy_tables` | 1,040 + 160 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0010 / 787 | 8.1% / 0% / 0% | a: N/A, b: M2, c: 5.0% | M2 CSV/XLSX/Parquet next | **M1 PASS** (M2 next) |
| `mm_quarterly_reports` | 150 QA + 150 PDFs | M2 | M2 | M2 | M2 | M2 | Wave-2 M2 next | **PENDING M2** |
| `workflows` | 200 scenarios | N/A | 0 / 0 / 0 | N/A | N/A | M2 | M2 workflow check next | **M1 PASS** (M2 next) |

* All 30 `lecture_advisor` warnings in Jaccard `[0.60, 0.70)` match `pilot.jsonl` / `data.jsonl` (selection/train lectures, not `locked.jsonl`); 0 locked-lecture leaks.
