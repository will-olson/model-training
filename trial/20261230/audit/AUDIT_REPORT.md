# Independent Audit Report — Model-Training Data-Expansion Run (M2 + Stretch Complete)

**Auditor:** NZChiefy (independent; never read `generators/common/audit.py`, `run_audits.py`, `workflows/score.py`, or `trial/20261230/audit_summary.json`)
**Data Run PR / Branch:** PR #1 — `bots/data-run-20261230` @ `c67af47` (base `origin/main` `6afcb4b`, v1.3.1 landed at `7f58472`)
**Audit PR / Branch:** PR #2 — `bots/audit-20261230` (https://github.com/will-olson/model-training/pull/2)
**Last Updated:** 2026-12-30 05:06 PT

---

## OPEN BLOCKERS

> **Repro command for BLOCKER-002, BLOCKER-003, BLOCKER-004:**
> ```bash
> cd /workspace/mt-audit && uv run --frozen python generators/audit_independent/label_and_spec_audit.py
> ```

### BLOCKER-002 — `kestrel_reconcile`: 16.6% ungrounded/impossible `amount_minor` labels (agreement 83.4% < 98%)
- **Family:** `kestrel_reconcile`
- **SHA:** `ee960d8` -> still open at `c67af47`
- **Files:** `/workspace/mt-run/out/high_roi_private/kestrel_reconcile/{train_eval.jsonl,challenge.jsonl}`
- **Numbers:** **83 / 500 (16.60%)** challenge rows and **732 / 4,400 (16.64%)** train_eval rows have `target.amount_minor` completely absent from `prompt` -> independent label agreement **83.40%** (< 98%). On the remaining 83.4% grounded rows (`417/417` challenge), spec-regex Baseline (b) gets **100%**.
- **Example row ID:** `syn-kch-rec-challenge-00005` — prompt has `OpenInvoice: KCH-STD-4485 (USD 641.96) | Advice: bundled wire covers KCH-STD-4485 and KCH-STD-9511.` (no payment amount), while target demands `"amount_minor": 114196` (`64196 + 50000`, unrendered constant).
- **Spec line:** `generators/rule_specs/reconcile_house_rules_v2.yaml` (`6d05d914...`) — `multi_invoice_rule` & `null_amount_rule`.
- **Suggested fix:** Render the bundled wire total in the Advice text OR emit `amount_minor: null`. **Also** replace the rigid `OpenInvoice: ... | Advice: ...` template with varied messy remittance prose (emails, bank lines, OCR/currency formats, split-disjoint phrasings), otherwise fixing the missing amount alone pushes Baseline (b) to **100% >= 95%**.
- **Clear condition:** Independent label agreement **>= 98%**, AND all deterministic baselines (a, b, c) **< 95%** on `challenge.jsonl`, with 0 leakage.

### BLOCKER-003 — `vespera_doc_to_json`: fails "demands fine-tune?" (spec-regex Baseline b = 100.0% >= 95%) + undeclared rounding rule
- **Family:** `vespera_doc_to_json`
- **SHA:** `ee960d8` -> still open at `c67af47`
- **Files:** `/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/{train_eval.jsonl,challenge.jsonl}`
- **Numbers:** Spec-regex Baseline (b) achieves **500 / 500 (100.00%)** on `challenge.jsonl` and **4,400 / 4,400 (100.00%)** on `train_eval.jsonl` (>= 95% blocking threshold). Additionally, **169 / 500 (33.8%)** challenge rows and **1,439 / 4,400 (32.7%)** train_eval rows differ by 1 minor unit between `gross - (gross * bps // 10000)` (tax-floored) and `ROUND_HALF_UP`.
- **Example row ID:** `syn-vsp-doc-challenge-00001` (`Region: EMEA`, `Gross: GBP 3572.31` -> target `339370` vs rounded `339369`).
- **Spec line:** `generators/rule_specs/doc_schema_v2.yaml` (`b96d9bfc...`) — `withholding_bps_by_region` omits rounding rule; prose typo `CC-AP-04` vs table `APAC: CC-AP-03, LATAM: CC-LA-04`.
- **Suggested fix:** Replace rigid pipe-delimited prompts with unstructured voucher/email/invoice prose (varied dates, implicit regions via city/entity, mixed currency formats, distractors, split-disjoint phrasings), document the integer rounding rule in `doc_schema_v2.yaml`, and fix the `CC-AP-04` typo.
- **Clear condition:** Independent label agreement **>= 98%** against documented rounding rule, AND all deterministic baselines (b, c) **< 95%** on `challenge.jsonl`, with 0 leakage.

### BLOCKER-004 — `vespera_tools`: fails "demands fine-tune?" (spec-regex Baseline b = 100.0% >= 95%) + spec field mismatch (`account_id` vs `id`)
- **Family:** `vespera_tools`
- **SHA:** `ee960d8` -> still open at `c67af47`
- **Files:** `/workspace/mt-run/out/high_roi_private/vespera_tools/{train_eval.jsonl,challenge.jsonl}`
- **Numbers:** Spec-regex Baseline (b) achieves **498 / 498 (100.00%)** on `challenge.jsonl` and **4,394 / 4,394 (100.00%)** on `train_eval.jsonl` (>= 95%). Spec-vs-data mismatch on **83 / 498 (16.67%)** challenge rows and **732 / 4,394 (16.66%)** train_eval rows emitting `{"action":"clarify","field":"id"}` instead of `"account_id"`.
- **Example row ID:** `syn-vsp-tool-challenge-00004`.
- **Spec line:** `generators/rule_specs/private_tool_catalog_v2.yaml` (`dc4d3d00...`) — `"Missing required account_id or status MUST return {action: clarify, field: ...}"` (and prose claims 24 internal tools while only 4 appear).
- **Suggested fix:** Align `field` name between spec and generator, expand tool catalog & indirect/ambiguous request phrasings (negated mutations, disguised writes, indirect time horizons, split-disjoint challenge phrasings) so regex heuristics drop well below 95%.
- **Clear condition:** Zero spec-vs-data mismatches, independent label agreement **>= 98%**, AND all deterministic baselines (b, c) **< 95%** on `challenge.jsonl`, with 0 leakage.

### SOFT (Non-Blocking) — `tool_router` typo noise corrupts tool names in `Allowed tools:`
- **Example row ID:** `syn-tools-challenge-00471` (`direvtory_orgs` in prompt vs `directory_orgs` in target). Agreement 99.91% tr / 99.80% ch (>= 98%). Exempt tool identifiers from typo noise.

### RESOLVED BLOCKERS
- **RESOLVED — BLOCKER-001 (`vespera_support`):** At `ee960d8` (confirmed at `c67af47`), independent word 3-gram Jaccard nearest-neighbor retrieval (`nn_ngram_3_retrieval`) dropped from **290/300 (96.67%)** at `d8773e7` down to **23/300 (7.67%)** on `challenge.jsonl` (Grok Bot reported 6% with its own script; our independent word 3-gram Jaccard retrieval measured **23/300 = 7.67%**). `baselines.py` = **19.0%**, Baseline (b) = **29.6%**, in-spec output rate = **100.0%**.

---

## 1. Per-Family Final Verdict Table (All 19 Families — `c67af47`)

| Family | Rows / Docs | Schema Err | Leaks (Ex/ND/Grp) | Diversity (skel/r, top, distTgt) | Shortcuts (maj/emp/nc) | Baselines (a: baselines.py, b: spec-regex, c: nn-3gram) | Label Agreement / Multimodal / Spec Check | Final Verdict |
|---|---|---:|---:|---|---|---|---|---|
| `lecture_advisor` | 5,400 + 500 ch | 0 | 0 / 0 (30w*) / 0 | 1.00 / 0.0002 / 3,135 | 3.6% / 0% / 32.4% | a: N/A, b: 0.0%, c: 0.0% | **100.0%** (5400/5400, 500/500); 20/20 hand review | **PASS** |
| `support_escalation` | 5,400 + 500 ch | 0 | 0 / 0 / 0 | 0.999 / 0.0006 / 16 | 6.4% / 0% / 0% | a: 25.6% ch, b: 6.4%, c: 83.0% (SOFT watch) | **100.0%** (5400/5400, 500/500); 20/20 hand review | **PASS** (SOFT watch nnRet 83%) |
| `reconciliation_messy` | 5,400 + 500 ch | 0 | 0 / 0 / 0 | 0.981 / 0.0011 / 5,400 | 0.2% / 0% / 0% | a: 0.0%, b: 10.4%, c: 0.0% | **100.0%** (5400/5400, 500/500); 20/20 hand review | **PASS** |
| `api_snippets` | 5,400 + 500 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0002 / 5,400 | 0.2% / 0% / 0% | a: N/A, b: 0.0%, c: 0.0% | **100.0%** AST/sig (5400/5400, 500/500); 20/20 hand review | **PASS** |
| `tool_router` | 5,400 + 500 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0002 / 1,399 | 32.8% / 0% / 0% | a: N/A, b: 32.8%, c: 55.0% | **99.91% tr / 99.80% ch**; 20/20 hand review | **PASS** (SOFT `direvtory_orgs`) |
| `sql_challenge` | 560 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0063 / 160 | 0.25% / 0% / 0% | a: N/A, b: 0.0%, c: 0.0% | **100.0%** SQLite exec (560/560); determinism **PASS** | **PASS** |
| `vespera_support` | 2,200 + 300 ch | 0 | 0 / 0 / 0 | 1.00 / 0.0005 / 13 | 14.0% / 0% / 0% | a: 19.0% ch, b: 29.6%, c: **7.67%** (23/300) | **100.0%** in-spec (`fdc6d899`); 20/20 hand review | **PASS** (BLOCKER-001 RESOLVED) |
| `kestrel_reconcile` | 4,400 + 500 ch | 0 | 0 / 0 / 0 | 0.993 / 0.0018 / 1,650+ | 0.5% / 0% / 0% | a: 0.0%, b: 83.4% (100% grounded), c: 0.0% | **83.40%** (83/500 ch ungrounded) | **FAIL — BLOCKER-002** |
| `vespera_doc_to_json` | 4,400 + 500 ch | 0 | 0 / 0 / 0 | 0.988 / 0.0018 / 1,650+ | 0.5% / 0% / 0% | a: N/A, b: **100.0% (500/500)**, c: 0.0% | Tax-floor rounding undeclared in `b96d9bfc` | **FAIL — BLOCKER-003** |
| `vespera_tools` | 4,394 + 498 ch | 0 | 0 / 0 / 0 | 0.997 / 0.0014 / 1,453+ | 16.7% / 0% / 0% | a: N/A, b: **100.0% (498/498)**, c: 33.8% | **83.33%** vs `dc4d3d00` (`id` vs `account_id`) | **FAIL — BLOCKER-004** |
| `mm_invoices` | 300 QA, 300 PDF, 60 PNG | 0 | 0 / 0 / 0 | 1.00 / 0.0038 / 260 | 2.5% / 0% / 0% | c: 0.0% | **300/300** math; **25/25** `pdftotext` (incl. EU format); **20/20** PNG | **PASS** |
| `mm_bank_statements` | 250 QA, 250 PDF, 50 PNG | 0 | 0 / 0 / 0 | 1.00 / 0.0047 / 215 | 2.9% / 0% / 0% | c: 0.0% | **250/250** math; **25/25** `pdftotext`; **20/20** PNG | **PASS** |
| `mm_contracts_clauses` | 250 QA, 250 PDF, 50 PNG | 0 | 0 / 0 / 0 | 1.00 / 0.0047 / 11 | 25.7% / 25.7% / 0% | c: 57.1% | **250/250** quotes verbatim; **25/25** `pdftotext`; **20/20** PNG | **PASS** |
| `mm_business_docs` | 240 PDF, 48 PNG | N/A | 0 / 0 / 0 | N/A | N/A | N/A | **25/25** `pdftotext`; **20/20** PNG | **PASS** |
| `mm_charts_vlm` | 600 QA, 300 PNG | 0 | 0 / 0 / 0 | 1.00 / 0.0019 / 453 | 1.25% / 0% / 0% | c: 0.0% | **600/600** images & re-derived min/max/total; **25/25** PNG | **PASS** |
| `mm_messy_tables` | 1,200 QA, 300 CSV/XLSX/PQ | 0 | 0 / 0 / 0 | 1.00 / 0.0010 / 787 | 8.1% / 0% / 0% | c: 5.0% | **25/25** CSV; **20/20** XLSX & Parquet magic; **300/300** MD | **PASS** |
| `mm_html_xml_feeds` (W2) | 200 QA, 200 HTML/XML/TSV | 0 | 0 / 0 / 0 | 0.994 / 0.0114 / 175 | 4.0% / 0% / 0% | c: 0.0% | **200/200** math; **25/25** XML, HTML, TSV | **PASS** |
| `mm_quarterly_reports` (W2) | 150 QA, 150 2p PDF, 120+ PNG | 0 | 0 / 0 / 0 | 1.00 / 0.0077 / 130 | 5.0% / 0% / 0% | c: 0.0% | **150/150** QA; **25/25** 2-page `pdftotext`; **20/20** PNG | **PASS** |
| `workflows` | 200 scenarios | N/A | 0 / 0 / 0 | N/A | N/A | N/A | **200/200** valid structure; **0** safety violations | **PASS** |

* All 30 `lecture_advisor` Jaccard `[0.60, 0.70)` warnings match `pilot.jsonl`/`data.jsonl` (selection/train lectures, not `locked.jsonl`); 0 locked-lecture leaks.

---

## 2. Determinism, Planted-Error Recall, Spec Consistency & `/workspace/mt-jobs` Audit

- **Determinism (PASS):** Regenerated `sql_challenge` twice from seed `20261230` with `faker==37.1.0` -> byte-identical SHA-256 across Run 1, Run 2, and `/workspace/mt-run/out/text/sql_challenge/` (`challenge.jsonl`: `d32633bbf7e50ffd603c4a8afb7c52dd7fda171e6eec351586ac335b3141253e`; `train_eval.jsonl`: `aa5fbb4812434f4059024a32cc49b3856584f88cee7854fdfe1727da54e0083e`). Cleaned up `/workspace/mt-audit/regen`.
- **Planted-Error Recall (1%, 2%, 5% — PASS):** **100.0% recall, 0 false positives** across all 5 suites (`lecture_advisor`, `reconciliation_messy`, `api_snippets`, `sql_challenge`, `mm_invoices`) at 1%, 2%, and 5% corruption rates (`generators/audit_independent/planted_error_test.py`).
- **Cross-Family Rule-Spec Consistency (`generators/audit_independent/spec_consistency_audit.py`):**
  - 2 HARD findings (tracked as BLOCKER-003 rounding rule and BLOCKER-004 `account_id` vs `id`).
  - 6 SOFT prose-vs-table discrepancies: `support_policy_v2.yaml` prose says 18 rules / 4 overlays (`FedRAMP`, `SOC2` unused) vs 13 declared rules; `doc_schema_v2.yaml` prose says `CC-AP-04` vs `CC-LA-04`; `private_tool_catalog_v2.yaml` prose says 24 tools vs 4 declared; `internal_sdk_v2.yaml` v3.4 is prose-only.
  - Cross-family `FY_Q1..FY_Q4` alignment between `doc_schema_v2.yaml` and `mm_quarterly_reports` = **PASS (aligned)**.
- **Read-Only Audit of Feldy's `/workspace/mt-jobs` (20 candidates):**
  - **Paid calls:** **0 executed** (all commands are offline string templates; `plan_summary.py` explicitly strips `HF_TOKEN` from `os.environ`).
  - **Train/eval leakage:** **0 train-on-locked or train-on-challenge leaks** across all 20 candidates.
  - **Gating advisory:** Hold funding `P2`, `G2` (`vespera_doc_to_json`), `P3` (`kestrel_reconcile`), `P4` (`vespera_tools`), and `G4` until BLOCKER-002/003/004 clear. `P1` / `G1` (`vespera_support`) are **unblocked** (BLOCKER-001 resolved at `ee960d8`).
- **Reusable CLI:** `generators/audit_independent/cli.py` (`index|sweep|labels|multimodal|specs|planted|all`).
- **Seeded 20-Row Hand Reviews:** Recorded in `trial/20261230/audit/HAND_REVIEW.md`.
- **Main Pytest Confirmation (`7f58472` & `bots/audit-20261230`):** 469 passed, 7 skipped, 3 failed — all 3 confirmed environment-only due to missing `data/stanford/manifest.json`.
