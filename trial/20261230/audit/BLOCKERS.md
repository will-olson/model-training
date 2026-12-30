# Open & Resolved Blockers — `will-olson/model-training`

## OPEN
- **BLOCKER-006 (`N5 | KR1.3`, OPEN at `3ce5867`):** `tool_router` determinism & manifest SHA-256 mismatch. `generators/tools/generate.py --seed 20261230 --scale large` reproduces `manifest.json` SHA-256s (`d42eabdb5ca5` / `6197dab01203`) deterministically (`r1 == r2`), but on-disk `out/text/tool_router/train_eval.jsonl` (`efd2b419c47a`) and `challenge.jsonl` (`5f7998a59238`) differ. Fix in generator and regenerate cleanly.

## SOFT NOTES
- **SOFT-001:** `out/high_roi_private/vespera_tools/gold_anchor_60.jsonl` has only 24 rows instead of 60.
- **SOFT-002:** `out/text/sql_challenge/gold_anchor_60.jsonl` omits `context.fixtures`.

## RESOLVED
- **BLOCKER-001 (`vespera_support` shortcut >= 95%):** RESOLVED (`nn3 = 33.0%`).
- **BLOCKER-002 (`kestrel_reconcile` ungrounded amounts):** RESOLVED (migrated to v3.0, 300/300 evidence grounded, 0.0% `nn3`, deterministic).
- **BLOCKER-003 (`vespera_doc_to_json` shortcut + undeclared floor):** RESOLVED (v3.0 spec declares integer floor, 300/300 challenge, 0.0% `nn3`, deterministic).
- **BLOCKER-004 (`vespera_tools` shortcut + `account_id`):** RESOLVED (v3.0 spec declares `account_id`, 300/300 challenge, 34.3% `nn3`, deterministic).
- **`support_escalation` shortcut (83%/80.2% >= 70%):** RESOLVED at `3ce5867` (`nn3 = 29.5%`, deterministic).
