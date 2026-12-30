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
