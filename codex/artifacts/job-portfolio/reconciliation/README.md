# Reconciliation exception triage

## Contract and value
Given short invoice and payment facts, propose a structured match, mismatch, or
insufficient-information decision with evidence fields. Never move money or
infer missing facts. This could reduce manual review; business impact is a
hypothesis and requires measurement with authorized real-world data.

## Forecast, frozen before measurement
| Model | Absolute score | Paired gain | Confidence |
|---|---|---|---|
| Mistral 7B | Medium-high | Medium | Low |
| Nemotron Nano 4B | Medium | Medium | Low |

These are relative hypotheses, not observed scores. Dataset and prompt changes
invalidate comparisons unless the evaluation version is recorded.

## Protocol
Keep disjoint source scenarios across train, selection and final evaluation.
Report strict JSON accuracy, field accuracy, paired gain, confidence interval,
and results for matched, mismatched and missing-information cases. Synthetic
fixtures cannot establish financial correctness or operational suitability.

## Evidence log
- No real-weight or paid pilot has been run for this job.
- 2026-12-29: miniature random-weight worker checks passed for both curated
  pairings; these verify execution only, not task accuracy or improvement.
