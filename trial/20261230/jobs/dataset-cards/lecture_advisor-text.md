# Dataset card: lecture_advisor (text, SYNTHETIC / SAMPLE)

Landed 04:21 AM PT Dec 30 2026 on the local branch bots/data-run-20261230 (/workspace/mt-run, untracked). Not a PDF/table/md/json family; recorded because it is the only landed generated dataset.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/text/lecture_advisor/ |
| Master seed | 20261230 |
| Generator git SHA | 7f58472678ed3978e65369e2932ea37e5a681d9a |
| train_eval.jsonl | 5400 rows, splits {"train": 5000, "eval": 400}, sha256 3fb2c9457ae8e9babfdc8ba8ac62cb02958582eb140752fb790caeb97b5159ce |
| challenge.jsonl | 500 rows, splits {"eval": 500}, sha256 130450f404203db1a12e6182802ec310f8ba33b67e76696d7b731d21066241cb |
| sidecar.jsonl | 5900 rows, splits {"train": 5000, "selection": 400, "challenge": 500}, sha256 eab21ce8bd7e3773ba3cdf6ca34d349e48696ee7a931d42f1167402ae5306357 |
| Families | train 1170, selection 45, challenge 90 |
| Coverage | 27/27 cells |
| Label check | 5900/5900 passed (manifest) |
| Diversity (counted) | 3135 distinct targets, 5400 distinct prompts; intents definition, procedure, comparison, example, clarification, conclusion, student_informal, reason, multi_sentence (~655 each) |
| Empty quote | 1793 of 5400 |
| Locked lectures excluded | 50 |
| Validation | uv run train data validate --recipe lecture-advisor --dataset train_eval.jsonl: valid true |
| Licence | CC BY-NC-SA 4.0 |
| Provenance | "SYNTHETIC / SAMPLE - quote: human Stanford lecture transcript; question/answer: template-drafted, AI-drafted, not human-verified" (manifest) |
| provisional | true; contract_source plan-v1.3.1+existing-lecture-advisor |
| Audit | Stage 5 audit not recorded yet in PROGRESS.md |
| gold_anchor_60.jsonl | 60 rows, sha256 4bbd7f36b97047ec846dcc168871b649e2b7abdfe51cc550df91c422987b637d |

Use: rank 1 candidate in ../JOB_CANDIDATES.md. Size-match to 64 train rows for the Quick ablation.
