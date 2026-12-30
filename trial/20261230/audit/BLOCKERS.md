# Blocking Defects — Model-Training Data-Expansion Audit

**Auditor:** NZChiefy (independent)
**Target branch:** `bots/data-run-20261230`
**Target commit SHA:** `d8773e7` (base `origin/main` `6afcb4b`)
**Timestamp:** 2026-12-30 04:48 PT

---

## BLOCKER-001: `vespera_support` fails "demands fine-tune?" gate (n-gram retrieval baseline = 96.67% >= 95%)

- **Family / Task:** `vespera_support` (`out/high_roi_private/vespera_support/`)
- **Commit SHA:** `d8773e7`
- **Files / Rows:**
  - Train/eval: `/workspace/mt-run/out/high_roi_private/vespera_support/train_eval.jsonl` (2,200 rows)
  - Challenge: `/workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl` (300 rows)
- **Measured Numbers:**
  - **Baseline (c) — Nearest-neighbor word 3-gram retrieval (`nn_ngram_3_retrieval`, no model):** **290 / 300 = 96.67% (`0.9667`)** — **EXCEEDS the 95% blocking threshold** ("doesn't demand fine-tune").
  - Baseline (a) — Repo `baselines.py` (`support_priority_rule`): 27.5% on `train_eval` eval split (55/200), 28.0% on `challenge` (84/300).
  - Shortcut probes on `challenge.jsonl`: majority target = 14.0% (42/300), empty = 0.0%, always `not_covered` = 0.0%.
  - Distinct targets: 13 across 2,200 train_eval rows and 300 challenge rows.
- **Root Cause:**
  - Prompts embed explicit structured key-value tokens (e.g., `compliance: none | eventcode: evt_key_rot`) that map almost 1-to-1 to the 13 distinct target JSONs. Because `challenge.jsonl` shares the same literal `eventcode` / `compliance` token n-grams as `train_eval.jsonl`, a pure nearest-neighbor 3-gram lookup achieves 96.67% exact JSON match with zero training.
  - Note: `support_escalation` (public/general) also has an elevated 3-gram retrieval score of **81.4%** (407/500) — below the 95% blocker threshold, flagged as SOFT watch.
- **Reproduction Command:**
  ```bash
  python3 /workspace/mt-audit/generators/audit_independent/retrieval_baseline.py \
    /workspace/mt-run/out/high_roi_private/vespera_support/train_eval.jsonl \
    /workspace/mt-run/out/high_roi_private/vespera_support/challenge.jsonl
  ```
- **Required Action:** Redesign `vespera_support` prompts/challenge phrasings (e.g., remove literal `eventcode` copy-through or require multi-rule prose reasoning + held-out phrasings/scenarios where n-gram retrieval drops well below 95%), regenerate, and re-audit.
