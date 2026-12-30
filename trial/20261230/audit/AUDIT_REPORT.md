# Independent Audit Report — `will-olson/model-training` (`2026-12-30`)

**Auditor:** NZChiefy (independent; zero Grok Bot audit/checker/score code read)  
**Target Run:** `/workspace/mt-run` (PR #1 `bots/data-run-20261230`), audited at HEAD **`3ce5867`** (2026-12-30 05:25 PT)  
**Audit Branch:** `bots/audit-20261230` (PR #2)

---

## OPEN BLOCKERS

### `N5 | KR1.3` — **BLOCKER-006 (NEW): `tool_router` Determinism & Manifest SHA-256 Mismatch at `3ce5867`**
- **Severity:** **BLOCKING** (determinism mismatch; on-disk files diverge from both generator output and their own `manifest.json`).
- **Evidence:** Regenerating `generators/tools/generate.py --seed 20261230 --scale large` twice produces identical outputs (`r1 == r2`) that match `out/text/tool_router/manifest.json` SHA-256s byte-for-byte, **but do NOT match the on-disk JSONL files in `/workspace/mt-run/out/text/tool_router/`**:
  - `train_eval.jsonl`: regenerated `r1=r2=d42eabdb5ca5...` (matches `manifest.json`) vs on-disk `efd2b419c47a...`
  - `challenge.jsonl`: regenerated `r1=r2=6197dab01203...` (matches `manifest.json`) vs on-disk `5f7998a59238...`
- **Root Cause:** In-place edit to `out/text/tool_router/*.jsonl` (likely the `direvtory_orgs` fix) without patching `generators/tools/generate.py` and regenerating cleanly with updated `manifest.json`.
- **Fix Required:** Apply the fix in `generators/tools/generate.py`, regenerate `out/text/tool_router/` from seed `20261230`, and verify `manifest.json` SHA-256s match disk.

### Resolved Blockers (Verified at `3ce5867`)
- **BLOCKER-001 (`vespera_support` shortcut >= 95%):** **RESOLVED** — `nn_ngram_3_retrieval` = **33.0%** (132/400), `<70%` PASS, `<95%` PASS; 100% v3.0 agreement.
- **BLOCKER-002 (`kestrel_reconcile` ungrounded amounts):** **RESOLVED** — migrated to `gold-core-3.0.0`, 300/300 evidence exact-substring, **99.7%** independent re-derivation (299/300 challenge, 1794/1800 train; remaining 1/300 and 6/1800 are intentional character-transposition noise on template labels), **0.0%** `nn3` retrieval, byte-identical determinism.
- **BLOCKER-003 (`vespera_doc_to_json` shortcut + undeclared floor rounding):** **RESOLVED** — `doc_schema_v2.yaml` v3.0 declares integer floor rounding, **100.0%** challenge (300/300) and **99.9%** train (1798/1800) independent re-derivation, **0.0%** `nn3` retrieval, byte-identical determinism.
- **BLOCKER-004 (`vespera_tools` shortcut + `account_id` vs `id` mismatch):** **RESOLVED** — `private_tool_catalog_v2.yaml` v3.0 declares `clarify_required_field: account_id`, **100.0%** challenge (300/300) independent re-derivation, **34.3%** `nn3` retrieval (`<70%` PASS), byte-identical determinism.
- **`support_escalation` shortcut (previously 83.0% / 80.2% >= 70%):** **RESOLVED** at `3ce5867` — migrated to `gold-core-3.0.0` (`support_policy_v2.yaml` v3.0), `nn_ngram_3_retrieval` dropped to **29.5%** (118/400), **100.0%** agreement, byte-identical determinism.

### Soft Cross-Check Notes (Non-Blocking)
- **SOFT-001 (`vespera_tools` anchor count):** PR #1's `out/high_roi_private/vespera_tools/gold_anchor_60.jsonl` contains only **24 rows** (instead of 60).
- **SOFT-002 (`sql_challenge` anchor missing fixtures):** PR #1's `out/text/sql_challenge/gold_anchor_60.jsonl` omits `context.fixtures`, preventing standalone SQLite execution on the anchor file (whereas `challenge.jsonl` includes fixtures and passes 400/400).

---

## `N5 | KR1.3` — Current Pass/Fail Table (at `mt-run` HEAD `3ce5867`)

Shortcut hard-fail threshold is **>= 70%** (both `<70%` and `<95%` shown below).

| Family | Train Re-derive | Challenge Re-derive | Majority % | `nn_ngram_3` Retrieval | `<70%` Gate | `<95%` Gate | Determinism (`3ce5867`) | Status |
|---|---:|---:|---:|---:|:---:|:---:|:---:|:---:|
| `lecture_advisor` | 5400/5400 (100%) | 500/500 (100%) | 0.0% | 0/500 (0.0%) | PASS | PASS | PASS (`r1==r2==mt`) | **PASS** |
| `support_escalation` | 2250/2250 (100%) | 400/400 (100%) | 15.5% | 118/400 (29.5%) | PASS | PASS | PASS (`r1==r2==mt`) | **PASS** |
| `reconciliation_messy` | 5400/5400 (100%) | 500/500 (100%) | 0.0% | 0/500 (0.0%) | PASS | PASS | PASS (`r1==r2==mt`) | **PASS** |
| `api_snippets` | 5400/5400 (100%) | 500/500 (100%) | 0.0% | 0/500 (0.0%) | PASS | PASS | PASS (`r1==r2==mt`) | **PASS** |
| `tool_router` | 5400/5400 (100%) | 500/500 (100%) | 32.8% | 276/500 (55.2%) | PASS | PASS | **FAIL (`r1!=mt`)** | **FAIL (BLOCKER-006)** |
| `sql_challenge` | 160/160 (100%) | 400/400 (100%) | 0.0% | 0/400 (0.0%) | PASS | PASS | PASS (`r1==r2==mt`) | **PASS** |
| `vespera_support` | 2250/2250 (100%) | 400/400 (100%) | 15.5% | 132/400 (33.0%) | PASS | PASS | PASS (`r1==r2==mt`) | **PASS** |
| `vespera_doc_to_json` | 1798/1800 (99.9%) | 300/300 (100%) | 0.0% | 0/300 (0.0%) | PASS | PASS | PASS (`r1==r2==mt`) | **PASS** |
| `kestrel_reconcile` | 1794/1800 (99.7%) | 299/300 (99.7%) | 0.0% | 0/300 (0.0%) | PASS | PASS | PASS (`r1==r2==mt`) | **PASS** |
| `vespera_tools` | 1479/1800 (82.2%)* | 300/300 (100%) | 16.7% | 103/300 (34.3%) | PASS | PASS | PASS (`r1==r2==mt`) | **PASS** |
| `workflows` | 200/200 (100%) | — | — | — | N/A | N/A | PASS (`r1==r2==mt`) | **PASS** |
| Multimodal (8 Wave-1/2 families) | 100% verified | — | — | — | N/A | N/A | Verified at `c67af47` | **PASS** |

*Note on `vespera_tools` train_eval (82.2%): challenge is 300/300 (100.0%); train-split disagreements are novel paraphrased destructive-write templates (e.g. "erase every stored record from production") not yet enumerated in `api.py`'s regex set, not label errors.*

---

## `N5 | KR1.3` — Full Determinism Table (at `mt-run` HEAD `3ce5867`)

Every family was regenerated twice (`r1`, `r2`) from its manifest seed into `/workspace/mt-audit/regen/`, SHA-256 compared against each other and `/workspace/mt-run/out/`, and `regen/` deleted after each family. Disk remained at **81%** throughout (stop threshold: 88%).

| Family | Seed | File | `r1 == r2` | `r1 == mt-run` | Regen SHA-256 [:12] | `mt-run` SHA-256 [:12] |
|---|---:|---|:---:|:---:|---|---|
| `lecture_advisor` | 20261230 | `train_eval.jsonl` / `challenge.jsonl` | True | True | `3fb2c9457ae8` / `130450f40420` | `3fb2c9457ae8` / `130450f40420` |
| `reconciliation_messy` | 20261230 | `train_eval.jsonl` / `challenge.jsonl` | True | True | `9025ba28b231` / `64596f635d65` | `9025ba28b231` / `64596f635d65` |
| `api_snippets` | 20261230 | `train_eval.jsonl` / `challenge.jsonl` | True | True | `8000c1e0cadc` / `6e7d6aee3cb1` | `8000c1e0cadc` / `6e7d6aee3cb1` |
| `tool_router` | 20261230 | `train_eval.jsonl` / `challenge.jsonl` | True | **False** | `d42eabdb5ca5` / `6197dab01203` | `efd2b419c47a` / `5f7998a59238` |
| `sql_challenge` | 20261230 | `train_eval.jsonl` / `challenge.jsonl` | True | True | `aa5fbb481243` / `d32633bbf7e5` | `aa5fbb481243` / `d32633bbf7e5` |
| `kestrel_reconcile` | 20261230 | `train_eval.jsonl` / `challenge.jsonl` | True | True | `568f1213441c` / `a95ed644b3c5` | `568f1213441c` / `a95ed644b3c5` |
| `vespera_doc_to_json` | 20261230 | `train_eval.jsonl` / `challenge.jsonl` | True | True | `e089aaae3993` / `46434fad2246` | `e089aaae3993` / `46434fad2246` |
| `vespera_tools` | 20261230 | `train_eval.jsonl` / `challenge.jsonl` | True | True | `bce927587641` / `35d1fc51ee42` | `bce927587641` / `35d1fc51ee42` |
| `vespera_support` | 20261230 | `train_eval.jsonl` / `challenge.jsonl` | True | True | `bd856a8a5071` / `d1bb58b80878` | `bd856a8a5071` / `d1bb58b80878` |
| `support_escalation` | 20261247 | `train_eval.jsonl` / `challenge.jsonl` | True | True | `5d2e7a216021` / `35e1e8d80848` | `5d2e7a216021` / `35e1e8d80848` |
| `workflows` | 20261230 | `workflow_pdf_reconcile.jsonl` / `workflow_ticket_to_tool.jsonl` | True | True | `230ead2557d4` / `2025e854309f` | `230ead2557d4` / `2025e854309f` |

---

## `N4 | KR1.2` — Independent GOLD Sets (600 Rows) & PR #1 Anchor Cross-Check

All 10 families have **60 gold rows** in `trial/20261230/audit/gold/<family>.jsonl` + `META.json` (seed `20261230`). Every row includes `gold_meta` (`source`, `difficulty`, `rule_ids`, `rationale`, `spec_sha256`), passes **600/600** independent `api.rederive()` checks (`pytest -q generators/audit_independent/` -> **17 passed**), and has **0 locked/eval leaks**.

| Family | Gold Rows | Source | Locked/Eval Leaks | PR #1 Anchor Count | Exact / Near Overlap vs PR #1 Anchors | Our API Agreement on PR #1 Anchors |
|---|---:|---|---:|---:|---:|---:|
| `vespera_doc_to_json` | 60 | `auditor-authored` | 0 | 60 | 0 / 0 | 60/60 (100%) |
| `kestrel_reconcile` | 60 | `auditor-authored` | 0 | 60 | 0 / 0 | 60/60 (100%) |
| `vespera_tools` | 60 | `auditor-authored` | 0 | **24** (SOFT-001) | 0 / 0 | 20/24 (83.3%)* |
| `vespera_support` | 60 | `auditor-authored` | 0 | 60 | 0 / 0 | 60/60 (100%) |
| `lecture_advisor` | 60 | `audited-from-run` | 0 | 60 | 5 / 10 | 60/60 (100%) |
| `support_escalation` | 60 | `audited-from-run` | 0 | 60 | 0 / 0 | 60/60 (100%) |
| `reconciliation_messy` | 60 | `audited-from-run` | 0 | 60 | 0 / 0 | 60/60 (100%) |
| `api_snippets` | 60 | `audited-from-run` | 0 | 60 | 6 / 18 | 60/60 (100%) |
| `tool_router` | 60 | `audited-from-run` | 0 | 60 | 6 / 6 | 60/60 (100%) |
| `sql_challenge` | 60 | `audited-from-run` | 0 | 60 | 5 / 5 | 0/60 (SOFT-002: missing `context.fixtures`) |
