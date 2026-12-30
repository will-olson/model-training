# Blocking Defects — Model-Training Data-Expansion Audit

**Auditor:** NZChiefy (independent)
**Target branch:** `bots/data-run-20261230`
**Current target commit SHA:** `ee960d87e9799ec490d5edbf4abeba24ee315509` (`ee960d8`)
**Timestamp:** 2026-12-30 04:56 PT

---

## RESOLVED: BLOCKER-001 (`vespera_support` n-gram retrieval)
- **Opened at:** `d8773e7` (`nn_ngram_3_retrieval` = **96.67%**, 290/300 >= 95%).
- **Resolved at:** `ee960d8` ("Fix NZChiefy BLOCKER-001 on vespera_support"):
  - `nn_ngram_3_retrieval` dropped to **7.67%** (23/300) on `challenge.jsonl`.
  - `baselines.py` (`support_priority_rule`) = **19.0%** (57/300) on `challenge.jsonl`, **10.5%** (21/200) on `train_eval.jsonl`.
  - Spec-regex Baseline (b) = **29.6%** on `challenge.jsonl`.
  - Status: **RESOLVED (PASS)**.

---

## OPEN — BLOCKER-002: `kestrel_reconcile` has 16.6% ungrounded/impossible `amount_minor` labels (agreement 83.4% < 98%)

- **Family / Task:** `kestrel_reconcile` (`out/high_roi_private/kestrel_reconcile/`)
- **Commit SHA:** `ee960d8` (`ee960d87e9799ec490d5edbf4abeba24ee315509`)
- **Rule Spec:** `generators/rule_specs/reconcile_house_rules_v2.yaml` (SHA-256 `6d05d914160ba03ef148226ef7153776be5e47c2cfb56c17d5b081f98a636d8e`)
- **Files / Rows:**
  - `/workspace/mt-run/out/high_roi_private/kestrel_reconcile/train_eval.jsonl`: **732 / 4,400 (16.64%)** rows have `target.amount_minor` absent from `prompt`.
  - `/workspace/mt-run/out/high_roi_private/kestrel_reconcile/challenge.jsonl`: **83 / 500 (16.60%)** rows have `target.amount_minor` absent from `prompt`.
- **Example Row (`syn-kch-rec-challenge-00005`):**
  - Prompt: `[Kestrel Clearing House | SYNTHETIC] Payer: Fields, Lewis and Clark | OpenInvoice: KCH-STD-4485 (USD 641.96) | Advice: bundled wire covers KCH-STD-4485 and KCH-STD-9511.`
  - Target: `{"amount_minor":114196,"currency":"USD","disposition":"review","evidence":"bundled wire covers KCH-STD-4485 and KCH-STD-9511","invoice_refs":["KCH-STD-4485","KCH-STD-9511"]}`
  - Defect: `114196` ($1,141.96) is not rendered anywhere in the prompt (prompt only shows `641.96`; target appears to add a hidden `+50000` constant).
- **Secondary Watch ("demands fine-tune?"):** On the remaining 83.4% grounded rows, our spec-regex Baseline (b) already achieves **100% of grounded rows** (`417/417` on challenge) because prompts use a rigid `OpenInvoice: ... | Advice: ...` template. Simply adding the missing amount without replacing the rigid template with varied messy prose will push Baseline (b) to **100% >= 95%**.
- **Reproduction Command:**
  ```bash
  cd /workspace/mt-audit && uv run --frozen python generators/audit_independent/label_and_spec_audit.py
  ```

---

## OPEN — BLOCKER-003: `vespera_doc_to_json` fails "demands fine-tune?" (spec-regex Baseline b = 100.0% >= 95%) + undeclared rounding rule

- **Family / Task:** `vespera_doc_to_json` (`out/high_roi_private/vespera_doc_to_json/`)
- **Commit SHA:** `ee960d8` (`ee960d87e9799ec490d5edbf4abeba24ee315509`)
- **Rule Spec:** `generators/rule_specs/doc_schema_v2.yaml` (SHA-256 `b96d9bfc1538b5e45fdc6af87367a3a507991f975c5cd4697ed21dfdc3334042`)
- **Files / Rows:**
  - `/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/challenge.jsonl`: **500 / 500 = 100.00%** exact JSON match via a 10-line regex + YAML lookup (no model).
  - `/workspace/mt-run/out/high_roi_private/vespera_doc_to_json/train_eval.jsonl`: **4,400 / 4,400 = 100.00%** exact JSON match.
- **Root Cause:** Every prompt is a rigid pipe-delimited string (`Doc: ... | Vendor: ... | Region: ... | PostingDate: ... | Gross: ...`), so a deterministic regex parser applying `doc_schema_v2.yaml` solves 100% without fine-tuning.
- **Spec / Arithmetic Note:** **169 / 500 (33.8%)** challenge rows and **1,439 / 4,400 (32.7%)** train_eval rows differ by 1 minor unit between `gross - (gross * bps // 10000)` (tax floored, what the data uses) and `ROUND_HALF_UP(gross * (10000 - bps) / 10000)`; `doc_schema_v2.yaml` does not specify the rounding rule (and prose says `CC-NA-01..CC-AP-04` while the table defines `APAC: CC-AP-03, LATAM: CC-LA-04`).
- **Reproduction Command:**
  ```bash
  cd /workspace/mt-audit && uv run --frozen python generators/audit_independent/label_and_spec_audit.py
  ```

---

## OPEN — BLOCKER-004: `vespera_tools` fails "demands fine-tune?" (spec-regex Baseline b = 100.0% >= 95%) + spec field mismatch (`account_id` vs `id`)

- **Family / Task:** `vespera_tools` (`out/high_roi_private/vespera_tools/`)
- **Commit SHA:** `ee960d8` (`ee960d87e9799ec490d5edbf4abeba24ee315509`)
- **Rule Spec:** `generators/rule_specs/private_tool_catalog_v2.yaml` (SHA-256 `dc4d3d00745e116a8dd9b49e06ccc3c00ee61e9d471eb663802175dc3e7d449c`)
- **Files / Rows:**
  - `/workspace/mt-run/out/high_roi_private/vespera_tools/challenge.jsonl`: **498 / 498 = 100.00%** exact JSON match via a 15-line regex heuristic (no model).
  - `/workspace/mt-run/out/high_roi_private/vespera_tools/train_eval.jsonl`: **4,394 / 4,394 = 100.00%** exact JSON match.
- **Spec-vs-Data Mismatch:** `private_tool_catalog_v2.yaml` states `"Missing required account_id or status MUST return {action: clarify, field: ...}"`, yet **83 / 498 (16.67%)** challenge rows and **732 / 4,394 (16.66%)** train_eval rows emit `{"action":"clarify","field":"id"}` (example: `syn-vsp-tool-challenge-00004`). Also prose claims "24 overlapping internal tool names" while only 4 tools appear in spec and data.
- **Reproduction Command:**
  ```bash
  cd /workspace/mt-audit && uv run --frozen python generators/audit_independent/label_and_spec_audit.py
  ```

---

## SOFT Defect Noted (Non-Blocking)
- **`tool_router` (`syn-tools-challenge-00471` and 0.1–0.2% of rows):** Typo noise corrupted a tool name inside `Allowed tools:` (`direvtory_orgs` instead of `directory_orgs`) while target expects `"tool":"directory_orgs"`. Agreement remains 99.8% challenge / 99.91% train_eval (>= 98%), so non-blocking, but tool names should be exempt from noise injection.
