# Python API-integration snippets

## Contract and value
Generate a small Python request-building function for a documented, mocked API
contract, including pagination or missing-input handling. No vendor calls or
credentials are used. Potential value is reducing repetitive integration work;
neither production safety nor saved developer time is established.

## Forecast, frozen before measurement
| Model | Absolute score | Paired gain | Confidence |
|---|---|---|---|
| Mistral 7B | Medium-high | Medium | Low |
| Qwen3 1.7B | Medium | Medium | Low |

These are relative hypotheses, not observed scores.

## Protocol
Keep source scenarios and phrasings disjoint across training, selection and
final evaluation. The built-in Python grader compares ASTs and is a strict
syntax proxy, not a functional correctness test. Only report functional
correctness after running a documented isolated evaluator with no host
credentials or network; generated code is untrusted. Report syntax accuracy
and functional pass rates separately with paired gain and regressions.
The [opt-in container evaluator](../../code-sandbox.md) supports these fixture
contracts and can compare prediction files using `train eval heldout-code`, or
run the local base and adapter first with `train eval heldout-code-run`.
Prepare a separate frozen test set and sidecars first; the Quick fixture alone
is not an independent locked test. Docker and a trusted, locally available
digest-pinned image are required. Container outcomes are advisory and can be
forged by adversarial code; they are not a security guarantee.

## Evidence log
- No real-weight or paid pilot has been run for this job.
- 2026-12-29: miniature random-weight worker checks passed for both curated
  pairings; these verify execution only, not task accuracy or improvement.
