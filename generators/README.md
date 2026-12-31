# Experimental generators and audit checks

The independent checkers and sample anchors were selected from `bots/audit-20261230` at `bd81a3d`. The text generators and rule specifications were selected from `bots/data-run-20261230` at `4c8e8e2`. Full bot challenge datasets were not included. The anchors are synthetic fixtures and their agreement with a checker is not independent human validation. The checkers contain family-specific assumptions and published spec hashes. They do not load or verify specification bytes. Review the relevant assumptions and verify spec hashes before applying them to another pack.

These are research tools, not training offers. The bot audit found phrase lookup and deterministic shortcuts for several families, including support. Regenerating data does not clear those findings. Existing FineTune recipes and their locked sets have separate identities. Do not treat these checks as evidence for an adapter or as an authorization to submit a job.

Install the optional generator dependency and run focused checks from the repository root.

```bash
uv pip install -r generators/requirements.txt
uv run --extra dev pytest -q generators/audit_independent/test_api_and_gold.py generators/audit_independent/test_baselines.py generators/audit_independent/test_retrieval_determinism.py tests/generators/test_generators.py
uv run python generators/support/generate.py --seed 20261230 --scale quick --out /tmp/support-research
```

Inspect generator arguments before using other outputs. Dataset rows and model predictions can contain sensitive information. Generated outputs should be stored outside Git unless deliberately reviewed. For retrieval comparisons use `--train-only`, and keep challenge cases separate from selection. The default retrieval mode can include evaluation rows when separate files are supplied.

Verify the audit checkers' declared specification pins with `uv run python -m generators.audit_independent.spec_pins`. The audit's Kestrel checker is pinned to the historical v2 specification under `rule_specs/historical/`. The current file at `rule_specs/reconcile_house_rules_v2.yaml` has different bytes. Digest agreement does not establish that checker logic implements a spec faithfully.

The source audit marked specific generated snapshots as held. The shared training service checks the recorded snapshot identities described in `codex/updates/branch-integration.md`. The identity checks have explicit coverage limits and do not establish that modified or unseen datasets are safe or useful.

To reproduce the held bot support snapshot without writing to the repository, choose a new output directory. Install `generators/requirements.txt` first.

```bash
uv run python codex/scripts/reproduce_bot_data.py vespera-support --out /tmp/vespera-support-research
```

The `support-escalation`, `vespera-doc` and `vespera-tools` families also reproduced the recorded train, challenge, Quick and Pilot hashes with Faker 37.1.0. `kestrel` reproduces the recorded row hashes using the archived v3.0 spec at source commit `87aba4b`. The later source manifest states v3.1, so the source metadata should not be read as the specification used to generate those rows. A matching dataset remains held until the audit findings are resolved.

`uv run python -m generators.base_eval --help` describes an offline scorer for externally supplied JSON predictions on eval-only files. It does not run a model or verify the supplied model identifier or prediction provenance. The `--dry-run` option scores targets against themselves only to test the scoring pipeline. Do not treat that result as model performance. Duplicate dataset IDs, duplicate prediction keys and unknown prediction IDs are rejected.

The portable split-overlap diagnostic compares normalized prompts and exact word-trigram Jaccard similarity between `train` and `eval` or `selection` rows. It reads only the files supplied and reports counts by default. `--show-matches` includes row IDs, so keep that output private if IDs are sensitive.

```bash
uv run python -m generators.audit_independent.split_overlap recipes/support-escalation/pilot.jsonl recipes/support-escalation/pilot.jsonl
```

Shared instructions can inflate similarity. A low score does not prove semantic independence. The diagnostic does not decide whether to train or evaluate a model.
