# Candidate support benchmark · BANKING77

BANKING77 provides fine-grained English banking support intent labels. The dataset card describes 10,003 training and 3,080 test examples across 77 intents. PolyAI lists the license as CC BY 4.0. The card leaves collection details and the identity of language producers unspecified, so it should not be treated as a validated customer production distribution. Attribution: Iñigo Casanueva, Tadas Temčinas, Daniela Gerz, Matthew Henderson and Ivan Vulić, “Efficient Intent Detection with Dual Sentence Encoders,” ConvAI 2020. Dataset source: https://huggingface.co/datasets/PolyAI/banking77 .

## Free selection experiment

The public dataset revision was `1846984189f2bc0ac51c6fc3a600fa9e1714e0c6`. Only the training parquet was fetched, with SHA-256 `8dc89b87a188509c42cce5a086e8f7c1ff4a225bdd9ae3f23e6cdfa5806e363a`. The published test split was not downloaded or scored.

A deterministic, stratified subset contained 1,200 training cases and 160 selection cases spanning all 77 labels. Its JSONL SHA-256 was `52d507d34e3d54a8f290e4e548cc16d541907f8ac26b7a87ee58aaece6ec3dd5`. No normalized exact selection prompt matched a training prompt. That check does not rule out paraphrase overlap or dataset-wide contamination.

A train-only, exact word-trigram nearest-neighbor retrieval baseline scored **62/160 (38.75%)** on the selection subset. This gives a less saturated diagnostic than the current synthetic support Pilot selection set. It does not measure a language model, prove an adapter will help, or establish business value. No larger-model comparator, held-out test or training was run. Label IDs were used for the retrieval check. A product recipe would need verified label names, proper prompts, provenance, class-level metrics, out-of-scope handling and escalation evaluation.

## Reproduce the selection check

```bash
curl -fL 'https://huggingface.co/datasets/PolyAI/banking77/resolve/1846984189f2bc0ac51c6fc3a600fa9e1714e0c6/data/train-00000-of-00001.parquet' -o /tmp/banking77-train.parquet
uv run --with pyarrow==19.0.1 python codex/scripts/banking77_selection.py --source /tmp/banking77-train.parquet --out /tmp/banking77-selection.jsonl
uv run python -m generators.audit_independent.retrieval_baseline /tmp/banking77-selection.jsonl /tmp/banking77-selection.jsonl --exact --train-only
```

The script refuses an existing output file and checks the training source hash. The selection is based only on the public training partition and is not a locked benchmark. Do not reuse it as a pristine final test after inspecting results. Record the published test provenance and verify duplicates and rights independently before any future comparison.

## Prompt-overlap diagnostic

The portable `generators.audit_independent.split_overlap` check reported zero normalized exact prompt matches and 1/160 selection prompts with word-trigram Jaccard similarity at or above 0.70 to a training prompt. It reported 160/160 near matches on the bundled synthetic support Pilot, where every prompt includes a shared policy instruction. The two numbers are not directly comparable because the synthetic policy text inflates shared n-grams. Neither result proves semantic independence.

```bash
uv run python -m generators.audit_independent.split_overlap /tmp/banking77-selection.jsonl /tmp/banking77-selection.jsonl
```
