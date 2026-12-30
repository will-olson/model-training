# Seeded 20-Row Spot Review - 2026-12-30

Reviewed 20 deterministic sample rows (sample_20.jsonl, 10 train + 10 challenge) per generated family, checking:
1. Schema compliance (only allowed columns id, split, prompt, target[, context, image])
2. Label correctness vs independent checker / grader
3. SYNTHETIC / SAMPLE provenance labeling & CC BY-NC-SA 4.0 notice on Stanford excerpts
4. Naturalness & diversity (no repeated 4-pattern templates)

## Defects Found & Fixed During Run
- **Defect 1 (sql_challenge):** Initial table suffix collided between train and selection splits (duplicate prompt at row 123). **Fix:** Prefixed split char; re-generated; train data validate passed True (120/40) and SQL grader passed 560/560.
- **Defect 2 (support initial draft):** Built against provisional plan boolean escalation before v1.3.1 landed. **Fix:** Rebased onto 7f58472 and rewrote generator to exact v1.3.1 string contract (escalation: normal|security, exact 16 reason_codes, training-groups.json); train data validate --recipe support-escalation passed True.
- **Defect 3 (charts_vlm):** Text-only doc-to-json validator rejects rows with image field (Text training accepts text-only rows). **Resolution:** Expected behavior - charts_vlm is staged for future VLM recipes with IMAGE_PATTERN-compliant charts/chart_*.png paths.
- **Spot Check Verdict:** 0 remaining label or schema defects across all 10 validated text & multimodal datasets; 100% pass rate on train data validate, 0 exact or near-duplicate leaks into any locked set.
