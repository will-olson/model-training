# Blockers — `will-olson/model-training` at `452cb30`

**Roadmap:** `N5 | KR1.3`  
**HEAD:** `452cb301c85b6a158bbced9b1640cc0e12504ddb`  
**VERDICT: DO NOT SHIP**  
The >= 70% spec-parser bar is pending William's decision and stays in force meanwhile.

## OPEN
- **BLOCKER-002 `kestrel_reconcile` STILL OPEN:** spec solver 300/300 = 100.0% challenge. Example `syn-kch-rec-challenge-00000`.
- **BLOCKER-003 `vespera_doc_to_json` STILL OPEN:** spec regex 300/300 = 100.0% challenge. Example `syn-vsp-doc-challenge-00000`.
- **BLOCKER-004 `vespera_tools` STILL OPEN:** phrase table 300/300 = 100.0% challenge. Example `syn-vsp-tool-challenge-00000`.
- **NEW-B STILL OPEN:** regex extraction 60/60 = 100.0% on `purchase_orders`, `payroll_stubs`, `insurance_claims`, `medical_billing`.

## RESOLVED
- **NEW-A RESOLVED on challenge:** keyword baseline 64/400 = 16.0% `vespera_support`, 60/400 = 15.0% `support_escalation`. Train remains 98.5% / 98.2%. Grammar defect `reported that please` is 0/400 after `452cb30`.
- **NEW-C RESOLVED:** shipping truncation 0/60 challenge, 0/540 train, 0/60 anchor; row sums match labels.
- **DEFECT-01 RESOLVED:** tool_router regen `r1 == r2 == manifest` (`2d79ce0b9bdc` / `752888cfac53`).

## Gate note
`gold_gate` loads NZChiefy `api.py` and `baselines.py`, reports the strong baseline, and explicitly does not use it to flip the verdict. It would not catch the remaining 100% spec/regex shortcuts.

## Non-blocking
- `workflows/sample_20.jsonl` hash `9be314567072` != manifest `53c3607e57d7`.
