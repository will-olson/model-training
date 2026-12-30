# Unattended Corpus Expansion Run — Progress & Resume Guide

**Branch:** `bots/data-run-20261230`
**Base SHA:** `7f58472678ed3978e65369e2932ea37e5a681d9a` (v1.3.1 LANDED — real contracts targeted, PROVISIONAL dropped)
**Last Updated:** 2026-12-30 04:28 AM PT

## Status
- [x] **Stage 0: Setup & Preflight** — Rebased onto `7f58472`, Stanford corpus imported (`6,384` chunks), pinned deps verified.
- [x] **Stage 1: Shared Framework (`generators/common`)** — rng, paraphrase, noise, io, audit.
- [x] **Stage 2: Text Task Generators (Large scale: 30,060 rows)** — `lecture_advisor` (5,900), `support_escalation` (5,900), `reconciliation_messy` (5,900), `api_snippets` (5,900), `tool_router` (5,900), `sql_challenge` (560). All 6/6 pass `uv run train data validate --recipe <real-recipe>`.
- [ ] **Stage 3: Multimodal / Document Corpus** — Next: PDFs, messy tables (CSV/XLSX/Parquet), Markdown reports, JSON/JSONL, PNG page & chart renders, `pdftotext` extracts, paired ground truth, dataset cards.
- [ ] **Stage 4: Multi-Step Workflow / Use-Case Test Suites** — Offline scoring & expected outputs.
- [ ] **Stage 5: Audits & Spot Review** — Diversity, dedupe, near-dup, leakage vs all v1.3.1 locked sets, label re-derivation, shortcut probes, 20-row spot review, plus NZChiefy audit check.
- [ ] **Stage 6: Paid-Job Queue & Offline Plans** — `trial/20261230/queue.json` (with `value.py` ledger fields & Ergo eval-only baseline) + merge Feldy's candidates.
- [ ] **Stage 7: Generator Pytest Suite & Full Repo Regression Check**.
- [ ] **Stage 8: Final Deliverables (`MORNING_BRIEF.md`, `INVENTORY.csv`), final push (skip PR due to `verify.yml` `on: [push, pull_request]`).
