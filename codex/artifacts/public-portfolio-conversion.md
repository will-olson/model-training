# Convert public imports to frozen portfolio packs

The standalone converter consumes the output of `import_public_datasets.py`
without network access and creates a new, private output directory. It does not
change recipes, original imports, existing files, or model settings.

```bash
uv run --no-sync python -m codex.scripts.convert_public_import \
  --input runs/public-import-cuad-2026-12-29 \
  --output runs/public-portfolio-cuad-2026-12-29

uv run --no-sync python -m codex.scripts.convert_public_import \
  --input runs/public-import-sql-2026-12-29 \
  --output runs/public-portfolio-sql-2026-12-29 --sql-metric json

uv run --no-sync pytest -q tests/test_public_portfolio_conversion.py
```

Choose output paths that do not already exist. The parent must exist. The
converter refuses output inside the input directory or `recipes/`; output
directories and files are private to the current user. If writing fails after
the new directory is created, inspect the incomplete directory and choose a
new path; reruns never overwrite it.

Each pack contains:

- `training.jsonl`: original training rows (`split: train`) and selection rows
  (`split: eval`), with importer-only `group` fields removed.
- `locked.jsonl`: separate locked rows (`split: eval`).
- `training-groups.json` and `locked-groups.json`: exact ID-to-family sidecars,
  in the format expected by `model_training.eval.portfolio.prepare`. CUAD
  entries additionally label `found` or `not_found`; the latter is declared as
  a safety group if present in the locked split.
- `evaluation-manifest.json`: the portfolio evaluator's supported manifest
  format, freezing SHA-256 hashes for both datasets and both sidecars.
- `provenance.json`: the complete original import manifest, its byte hash,
  attribution, rights caveat, source revisions, conversion counts and
  exclusions. `bundle-manifest.json` hashes all of the above.

Save the printed bundle and evaluation manifest hashes independently **before**
generating predictions. A local manifest and matching file hashes demonstrate
consistency, not when it was frozen or that the original download was
independently authenticated. Keep the bundle with any redistribution and
observe the original source attribution, upstream licenses, and the CUAD card's
warning that the rights status of the underlying contracts is not guaranteed.
See `codex/artifacts/public-dataset-import.md` for source details.

The converter verifies the input manifest's pinned source identifiers, all
three input hashes, counts and group counts. It validates rows using the
project's JSON validator and checks ID, normalized prompt and family
separation across train, selection and locked. Normalized-prompt collisions
across splits are all discarded. Within a split, identical references are
deduplicated deterministically and conflicting references are all discarded;
exclusion totals are recorded in provenance. Declared groups do not prove
semantic independence or prevent prior exposure.

## What the metric means

Both packs use the portfolio evaluator's `json` metric: exact JSON-reference
comparison after JSON normalization, **not execution or semantic equivalence**.
CUAD uses `{"quotes": [...]}`: array order and exact quote text matter, and
`not_found` means no annotated quote in the fixed excerpt, not necessarily
absent from the entire contract. This is not the synthetic clause-extract
grader's `{"type": ..., "quote": ...}` format.

SQL imports do **not** contain database execution fixtures. The existing SQL
grader requires per-row bounded fixtures and is restricted to its own synthetic
table shape, so the converter refuses SQL by default and rejects
`--sql-metric sql`. `--sql-metric json` is an explicit opt-in to a reference
string match only: different SQL strings that execute equivalently will be
marked different. A proper execution evaluation requires separately sourced,
validated database fixtures and an appropriate grader; this converter does not
fabricate fixtures or execute queries.

Import byte limits are only screening heuristics. Neither this conversion nor
the portfolio manifest validates model-specific token counts, establishes a
benchmark gain, or proves independent groups. Preserve the locked rows for
evaluation only after baseline and model selection.
