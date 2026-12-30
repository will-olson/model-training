# Standalone public dataset importer

`codex/scripts/import_public_datasets.py` produces separate `train.jsonl`,
`selection.jsonl`, and `locked.jsonl` files plus a provenance and hash manifest.
It does not edit recipes, submit jobs, upload data, or execute SQL. It creates a
new output directory and refuses to overwrite an existing one or write inside
`recipes/`. Choose a private location: CUAD contains real contracts.

From the repository root, for example:

```bash
uv run --no-sync --with huggingface-hub==2.8.0 --with pyarrow==27.0.0 --with sqlglot==30.41.0 \
  python codex/scripts/import_public_datasets.py --dataset cuad --output /tmp/cuad-import
uv run --no-sync --with huggingface-hub==2.8.0 --with pyarrow==27.0.0 --with sqlglot==30.41.0 \
  python codex/scripts/import_public_datasets.py --dataset sql --output /tmp/sql-import
uv run --no-sync --with pyarrow==27.0.0 --with sqlglot==30.41.0 \
  pytest -q tests/test_public_dataset_import.py
```

Public downloads use `huggingface_hub` with `token=False`; no credentials are
needed. Inputs are pinned to immutable Hub commits and every downloaded data
file is checked against the SHA-256 published in the Hub repository metadata.
The manifest records revisions, checksums, attribution, transformation,
rejections, row/group counts, and output hashes. Pin dependency versions as
above when reproducing. No source data or outputs are committed by this script.

## Sources and rights

- [CUAD dataset card at the pinned card revision](https://huggingface.co/datasets/theatticusproject/cuad-qa/blob/6d9a118fb629814c4384a1e63cfc84f5c01894b3/README.md):
  The Atticus Project; Dan Hendrycks, Collin Burns, Anya Chen, Spencer Ball,
  *CUAD: An Expert-Annotated NLP Dataset for Legal Contract Review* (2021).
  CUAD is listed as [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  The card explicitly says the creators make **no representation or warranty
  regarding the license status of the underlying contracts**, which were
  obtained from SEC EDGAR. Public access does not establish a copyright license;
  review rights and the card's privacy policy and disclaimer before reuse or
  redistribution.
- [sql-create-context dataset card at the pinned revision](https://huggingface.co/datasets/b-mc2/sql-create-context/blob/9d80a6a118b838d9defc3798d659a54a2ac2ff37/README.md):
  b-mc2, *sql-create-context* (2023), listed as CC BY 4.0. It is derived from
  WikiSQL (Zhong, Xiong and Socher) and Spider (Yu et al.); consult the source
  card and upstream terms and citations for intended reuse.

The CUAD Hub card and loader revision is
`6d9a118fb629814c4384a1e63cfc84f5c01894b3`, but that loader references a
mutable upstream `data.zip`. To avoid silently following that mutable URL, the
importer instead pins the Hub's previously converted parquet snapshot
`d9c4ee0250ae2eb97bdb5b50773ab14ea62d0631` and its four file hashes. This
provides a reproducible snapshot; it does not independently establish the
upstream archive revision used by that conversion.

## Split and transformation policy

All source splits are recombined, then assigned deterministically to
train/selection/locked by connected group hash (nominal 80/10/10). CUAD groups
connect case/Unicode/whitespace-normalized contract titles, exact full-contract
hashes, and identical prompts. SQL groups connect normalized parsed CREATE
TABLE schemas, case-folded unqualified table names and identical prompts.
Connecting any shared table is deliberately conservative: subsets of a
database schema cannot cross splits just because their DDL differs. Generic
table names can join otherwise unrelated databases, possibly making splits
very unbalanced. Full schemas are inferred from provided CREATE statements,
not database IDs; differently named aliases, near-duplicate contracts and
other semantic similarities cannot be ruled out. Every output row retains its
opaque group hash; split group and prompt disjointness is checked before
writing. Duplicate prompt/target pairs are deduplicated and prompts with
conflicting targets are discarded.

CUAD uses the *first* 400 UTF-8 bytes of the contract (at a valid character
boundary), chosen without the answer or split. The same procedure applies to
every partition. It does not retrieve or center an answer window. The target is
the list of exact annotated answer strings occurring completely in that prefix;
an empty list means no annotated answer in the excerpt, not no clause in the
contract. Nonverbatim answers and annotations crossing the boundary are
discarded. This is a deliberately different, prefix-only task and can have a
large negative-label bias; it is not a full-document CUAD benchmark.

SQL DDL is parsed, not executed; unsupported schema syntax is discarded. The
reference answer must parse as one query without data-modifying AST nodes.
That check is not a security sandbox, a dialect guarantee, or proof that the
query is correct. There are no database contents or execution fixtures here;
do not claim execution-based grading from this import.

Rows exceeding 768 UTF-8 bytes for prompt plus target, or 128 bytes for the
target alone, are discarded. These are conservative screening heuristics,
**not** proof that a row fits 1,024 model tokens or a generation limit: chat
templates, tokenization and special tokens vary by model. Run the actual
model-specific tokenizer checks before training or evaluation. Filtering also
changes the data distribution. Splits and group counts are not guaranteed to
meet the plan's Quick or Pilot sizes. This importer does not wire data into
presets, graders or paid workflows.
