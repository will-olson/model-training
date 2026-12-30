# Training job portfolio

This directory records reproducible job hypotheses, frozen evaluation protocols,
and sanitized evidence. It is not a run registry and does not authorize compute.
Each task has a contract, a forecast, an evidence log, and a valid sweep preview.

1. [Stripe invoice reads](stripe-invoices/README.md)
2. [Reconciliation exceptions](reconciliation/README.md)
3. [Contract renewals](contract-renewal/README.md)
4. [Python API integration](api-snippets/README.md)

The bundled 64/32 Quick fixtures are wiring checks, not business benchmarks.
The Stripe pilot's separate larger synthetic split is for experiments. Freeze
the dataset, prompt, model revision, decoding, and decision rules before
measurement; use selection data for model selection and a locked test only
afterward. The current workers provide paired before/after scores under the
same prompt. A separately prompted base is an additional comparator, not a
replacement for the paired baseline.

Forecasts are ordinal, low-confidence hypotheses, not observed performance or
calibrated probabilities. Record absolute score and paired gain separately,
along with sample count, uncertainty, subgroup results, and measured cost.
Never infer business impact from benchmark accuracy alone. Log failed and
inconclusive results as well as successes.

Append dated, sanitized summaries to each evidence log; do not rewrite history.
Leave private inputs, raw predictions, private repository URLs, receipts,
credentials, model weights, and provider logs in ignored `runs/`. Check that
summary identifiers and hashes cannot disclose sensitive records.

Preview a sweep with `uv run train experiments sweep PATH`. A preview
uses the one dataset and metric in that sweep; it is not a cross-task ranking.
The built-in sweep gate checks score, gain, total regression fraction, and
sample count; it does not enforce confidence intervals or subgroup criteria.
Apply the stricter task protocol separately.
Hardware prices and available models change. A paid run requires a fresh live
quote, explicit approval, and the platform's idempotency controls. The admission
estimate is not a provider billing cap.
