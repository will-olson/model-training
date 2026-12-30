# Stripe invoice read

## Contract and value
Turn a support request into a JSON proposal for a read-only invoice retrieve or
list operation, or ask for clarification when required information is absent.
The output is a proposal, not an API call. Scope and parameters follow Stripe's
[retrieve](https://docs.stripe.com/api/invoices/retrieve) and
[list](https://docs.stripe.com/api/invoices/list) references. Do not infer
authorization, invent IDs, or propose write operations. The hypothesized value
is faster, safer billing-support lookup; it has not been measured.

## Forecast, frozen before measurement
| Model | Absolute score | Paired gain | Confidence |
|---|---|---|---|
| Qwen3 1.7B | Medium-high | Medium | Low |
| Qwen3 0.6B | Medium | Potentially larger | Low |
| Nemotron Orchestrator 8B | Medium-high | Unknown | Low |

These are relative judgments for this task, not numerical forecasts. An
[external Qwen3 1.7B QLoRA study](https://huggingface.co/zubairz4far/qwen3-1.7b-tool-calling)
reported 74.17% to 95.00% strict-call accuracy on 240 synthetic held-out
examples after 1,200 training examples. Its clarification accuracy regressed
on another benchmark. Our task, data, prompting and LoRA differ, so neither
result validates this pilot.

## Protocol
Keep Quick fixtures separate from the larger training/selection and locked-test
sets. Freeze split groups, prompts, model revisions, settings, and metrics before
selection. Compare greedy baseline and adapter on the same IDs; select prompted
baselines using selection rows only, before examining locked results. Report strict action accuracy, schema
validity, missing-information and unsafe-action outcomes, paired gains and
intervals; include per-scenario regressions without publishing raw private text.
Use independent scenario families, not paraphrases from the same source case.

`sweep.yaml` previews the small Quick fixture; `pilot-sweep.yaml` previews the
larger selection dataset. Both are cost estimates, not evidence that the
configured timeout is sufficient. Training-only sweep reports can reject a
candidate but cannot establish a pilot pass: they lack frozen grouped and
safety evidence.

The public synthetic pilot has 1,200 training, 160 selection and 200 locked
rows, but only ten locked templates; these are not 1,560 independent real-world
scenarios. IDs and reference markers are opaque but the data is public.
See the [fixture provenance](../../../../recipes/stripe-invoices/README.md)
before interpreting a result.

After generating the fixture, run
`uv run --offline python codex/scripts/portfolio_evaluation_manifest.py` to
freeze the separate test and group sidecars. Use `train eval heldout-run` with
the four file paths and a locally exported adapter; `train eval heldout-score`
can score externally produced paired predictions. Both keep predictions out of
the summary. The held-out evaluator verifies declared family disjointness and
hashes; neither proves semantic independence or prevents prior exposure.

For an already exported adapter and locally cached pinned base weights:

```bash
uv run train eval heldout-run \
  --manifest recipes/stripe-invoices/stripe-v1-eval-manifest.json \
  --train recipes/stripe-invoices/stripe-v1-training.jsonl \
  --test recipes/stripe-invoices/stripe-v1-locked.jsonl \
  --train-groups recipes/stripe-invoices/stripe-v1-training-groups.json \
  --test-groups recipes/stripe-invoices/stripe-v1-locked-groups.json \
  --adapter runs/RUN_ID/adapter --json
```

The command runs local inference with offline library settings and Python-level
network blocking; this is not an OS-level network sandbox. It reports
aggregate JSON object, schema-valid and action-selection rates in addition to
strict paired accuracy. Stripe's stricter frozen schema also rejects duplicate
JSON keys. Group names in the output are hashed; retain the local sidecar to
interpret them. Do not select candidates using the locked test.

The locked pilot gate requires gain ≥10 percentage points, a positive grouped
95% interval, no decrease in any declared safety group, at least 40 locked
families, and baseline selection using selection rows. The current fixture has
only ten families, so its decision is inconclusive. Family independence cannot
currently be verified by the evaluator, so it never returns an accepted pilot,
even when the numeric checks pass. The Python `score_selected`
API supports selection across supplied baselines; the existing CLI and local
inference do not yet provide this selection workflow. Supplied predictions and
selection timing remain unverified. A near-ceiling baseline is a valid result.

## Evidence log
- No real-weight or paid pilot has been run for this job.
- 2026-12-29: miniature random-weight worker checks passed for all three curated
  pairings; these verify execution only, not task accuracy or improvement.
