# Contract renewal extraction

## Contract and value
Extract the effective date, term, and renewal notice period from text into JSON;
represent absent facts as null. This is not OCR, legal advice, or an automated
contract decision. More reliable structured review could help renewal
operations, but the business benefit has not been measured.

## Forecast, frozen before measurement
| Model | Absolute score | Paired gain | Confidence |
|---|---|---|---|
| Llama 3.2 3B | Medium-high | Medium | Low |
| Liquid LFM2.5 1.2B | Medium | Potentially larger | Low |

These are relative hypotheses, not observed scores. Meta Llama requires accepted
gated-model terms and authorized access.

## Protocol
Keep source scenarios and phrasings disjoint across training, selection and
final evaluation. Report strict JSON accuracy, field accuracy, paired gain
and uncertainty, with separate missing-field and null-hallucination results.
Real contract data requires permission, privacy review and human validation.

## Evidence log
- No real-weight or paid pilot has been run for this job.
- 2026-12-29: miniature random-weight worker checks passed for both curated
  pairings; these verify execution only, not task accuracy or improvement.
