# Phase 0 Preflight — 2026-12-30

- **Timestamp:** 2026-12-30 04:12 AM PT
- **Repo:** `will-olson/model-training`
- **Base SHA (`origin/main`):** `189896d0f64738e37a297e59b9e05b18f72f0674`
- **Branch:** `bots/data-run-20261230`
- **v1.3.1 landed?** **No.** Only the plan file `.cursor/plans/finetune_v1.3.1_seven-task_ergo_cross-experience.plan.md` is on `main`. `finetune list` exposes `sql`, `tools`, `clauses`. No `src/model_training/cli/finetune/evaluators/` and no `recipes/support-escalation/`.
- **Mode:** Provisional (`contract_source: "plan-v1.3.1"`, `provisional: true`) for v1.3.1 tasks (`support`, `reconcile`, `sdk`, `lecture-advisor`). All generators emit neutral intermediate records (`*.records.jsonl`) plus contract renderers so rebasing onto landed v1.3.1 only requires updating thin renderers.
- **Test suite:** `uv run --extra dev pytest -q` -> **437 passed, 7 skipped** in 94.6s.
- **Existing recipes validated:** `sql-query`, `tool-router`, `clause-extract`, `lecture-advisor`, `reconciliation` all `valid: true`.
- **Stanford cards:** 615 cards (390 train, 75 selection, 150 locked); manifest sha256 `9d3c6bdd27518895755f7c471e92af55cca6008e92fa09842295a5403569db63`. Locked lectures are strictly excluded from generation.
- **Pins recorded (untouched):**
  - `sql`: `041357f0ff8356b94e36b38263a278cdb76c82daa9d67692d67e0e8239070671`
  - `tools`: `271a42b1187b1e31015b60a27ac7b042a2241d9115679ce645b3232b5d345538`
  - `clauses`: `1444a4b399c31b6631e45b78b5dd5e6ae443cef8c2834ac2876e0b60c3787442`
- **Box capabilities:** 8 CPU, 15 GB RAM, no GPU, no Docker (`sdk` functional container grading inconclusive; diagnostic AST + in-process mock transport on reference code only), `pdftotext` + `pdftoppm` available.
- **Paid / HF safety:** No HF_TOKEN read, no `finetune quote`, no `--paid`, no HF Jobs submissions. Offline `train jobs plan` verified working.
