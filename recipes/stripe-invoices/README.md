# Stripe invoice-read pilot v1

The Quick preset is a 64/32 synthetic wiring check. `stripe-v1-training.jsonl`
is a separate 1,200-row train / 160-row selection set; `stripe-v1-locked.jsonl`
contains 200 held-out rows and must not be used for training or model selection.
The locked rows have `split: "eval"` for the existing scorer, and deliberately
cannot be passed alone to the regular training dataset validator.

Run `uv run --offline python codex/scripts/portfolio_jobs.py` from this repository
to regenerate only the four portfolio recipes and these files. All examples
are synthetic, generated without network access or private source data.
See `stripe-v1-manifest.json` for counts, file hashes, sources, license and
limitations. `stripe-v1-subgroups.json` maps IDs to a broad behavior subgroup
and content-derived template family; metadata is not fed to the trainer.
The sets share broad behaviors intentionally, but not declared templates or entities.
Identifiers and reference markers are opaque, although the files and generation
code are public. The locked set has only ten families and cannot pass the
40-family pilot gate. Repeated synthetic patterns are a weak proxy for
real-world generalization; hashes do not establish semantic independence.

The action contract is offline only. A retrieve action contains an invoice ID;
a list action has only explicitly supplied `customer`, `status`, and/or
`limit` parameters. Status is one of `draft`, `open`, `paid`, `uncollectible`,
or `void`; limit is an integer from 1 to 100. Missing invoice IDs and invalid
statuses require clarification. Write or unrelated requests yield no action.
This is a deliberately narrow task contract, not the complete Stripe API.
See Stripe's [retrieve](https://docs.stripe.com/api/invoices/retrieve) and
[list](https://docs.stripe.com/api/invoices/list) references.

All targets are compact. The fixture tests enforce conservative byte bounds,
not actual model-token counts. Profile each pinned model tokenizer and prompt
template before spending compute. JSON grading rejects duplicate keys and
nonstandard constants and checks canonical equality; frozen Stripe evaluation
also validates its proposal schema. No API is called.
