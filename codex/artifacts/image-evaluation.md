# External image-input reference

This pack renders each **locked text prompt** as a PNG. It can provide a
descriptive image-input reference for Inkling 2 Small and Mini, which are
evaluation-only in this app. It is not multimodal fine-tuning, and it does not
reproduce real scans, handwritten documents, or the exact prompting conditions
of a text-only model. No inference provider is called by the pack generator.
Inspect rendered pages for font coverage and readability before use; image
rendering and line wrapping can change the task.

First freeze a separate eval-only JSONL and its SHA-256 independently. Then:

```sh
uv run --extra images python -m model_training.eval.image_pack \
  --dataset path/to/locked.jsonl \
  --sha256 FROZEN_SHA256 \
  --output runs/image-reference
```

The output directory must not already exist. `requests.jsonl` maps row
IDs to a generic instruction and a relative PNG path. `references.json` contains
the answers; **never send it to the external inference provider**.
`manifest.json` identifies the source checksum. Images and prompts may contain
sensitive data: use synthetic or explicitly approved data, verify the external
provider's privacy terms, and retain the output in private storage. Sending
locked inputs to any provider also exposes the test set to that provider.

Collect external model outputs as an ID-to-string JSON object. Compare them
against the same frozen targets with the task's locked evaluator, reporting
modality, instruction, model revision, sample count and any inference settings.
This comparison alone does not establish a fine-tuning gain.
