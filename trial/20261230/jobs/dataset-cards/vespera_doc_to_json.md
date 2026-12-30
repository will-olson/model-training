# Dataset card: vespera_doc_to_json (private-knowledge v2, SYNTHETIC / SAMPLE)

Vespera ERP schema: Feb-1 fiscal calendar, region cost-center codes, regional withholding; schema not in prompt.

| Field | Value |
|---|---|
| Path | /workspace/mt-run/out/high_roi_private/vespera_doc_to_json/ |
| Master seed | 20261230 |
| Generator git SHA | 3ce58674801c9efd31e41a9bad5ff63a2c0ab320 |
| Contract source | v1.3.1-doc-to-json |
| Rule spec | generators/rule_specs/doc_schema_v2.yaml (sha256 6ef1270c500fb23e56411ee360f5a56c799faa9712684bde3f5c27e4f5a898af) |
| manifest.json sha256 | 5e634c88e676f6f3cbb981236fea0d2e1ab04cabfcb3064ae994cb4b9a74c846 |
| train_eval.jsonl | 1800 rows, splits {"train": 1600, "eval": 200}, distinct targets 1800, sha256 e089aaae39936df8ed953af2ad32789038855d2db2b128b16a326d91b61a85d3 |
| challenge.jsonl | 300 rows, splits {"eval": 300}, distinct targets 300, sha256 46434fad2246c3b78d22d8f3de2b203db45d83a1ced4c58a935cac42dc20a402 |
| quick_matched.jsonl | 96 rows, splits {"train": 64, "eval": 32}, distinct targets 96, sha256 939286cef90fce70e350a4fec34b78a48f2d8e703c787ef898493daf3b7c3d31 |
| pilot_matched.jsonl | 1360 rows, splits {"train": 1200, "eval": 160}, distinct targets 1360, sha256 df68bae6a5cfab9065488121ef32e207cdf225bd054fc5cb8c71d758a039ab11 |
| quick_matched validation | uv run train data validate --recipe doc-to-json: valid (64 train, 32 eval) |
| gold_anchor_60.jsonl | 60 rows, sha256 9411fd6441563b7ac93551dba9ef143438cc2393fc06b6d0c09bbd74c825fd58 |

Leakage check (Feldy): exact prompt and id overlap between train rows and challenge rows is 0.

Note: the rule spec is a separate YAML file. Step (a) of the trio should run the base model twice: zero-shot (spec withheld) and with the spec pasted into the prompt.

## Current status at snapshot

Decisions: P2: HOLD (BLOCKER-003); G2: HOLD (BLOCKER-003). Data: PR #1 f1e2ac2. Current rules: v3.0. Train/eval/challenge: 1600/200/300. Exact prompt overlap between train/eval and challenge: 0. Sections below the latest audit describe earlier versions.


## Latest independent audit

NZChiefy PR #2 17cce3b, AUDIT_REPORT.md 05:51 PT at PR #1 452cb30: NZChiefy BLOCKER-003 remains open: a deterministic prompt-only parser solves 300/300 challenge rows at f1e2ac2. The 70% spec-parser bar is pending William's decision and remains in force until then.

## Retrieval baseline (expanded pack, 04:54 PT)
- NZChiefy retrieval_baseline.py, rerun by Feldy: 0/500 = 0.0000; not blocking.
