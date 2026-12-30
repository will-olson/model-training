# Offline tool-router teacher import

`model_training.eval.teacher_pilot` prepares paired datasets from the existing
seven-task tool-router pilot pack. It makes no model calls and requires an
already exported local teacher-answer file. No credentials or GPU are needed.

The tool-router pack uses held-out template families. Teacher import keeps a
teacher answer only when it passes the task grader. Hashes verify that supplied
bytes match a manifest, not that references are correct, the manifest was
frozen in advance, the teacher provenance is true, or the teacher has never
seen held-out examples. Independently review and freeze the pack manifest
digest before obtaining answers. No paid teacher calls are made.

## Input

Use the unmodified `recipes/tool-router` pack and an independently retained
SHA-256 of its `manifest.json`. The importer checks the manifest against that
digest and checks its `pilot.jsonl`, `locked.jsonl` and `metadata.json` hashes.
It validates both datasets, checks IDs and prompts for duplication, and checks
declared groups across training, selection and locked partitions. The pilot's
`train` rows are teacher inputs, its `eval` rows are selection, and locked rows
never enter either output.

Provide a UTF-8 JSONL file with exactly one answer per **training** row:

```json
{"id":"<exact training ID>","prompt_sha256":"<SHA-256 of exact UTF-8 prompt>","answer":"{\"action\":\"refuse\"}"}
```

`answer` is a string containing a JSON object. Duplicates, missing training IDs,
selection IDs, locked IDs, unknown IDs and prompt hash mismatches fail the
whole import. Calculate prompt hashes from the exact string in `pilot.jsonl`;
do not normalize the prompt before hashing.

Provide a separate local JSON provenance file:

```json
{"model":"<teacher model>","revision":"<teacher revision>","source":"<local export description>","answers_sha256":"<SHA-256 of exact teacher JSONL bytes>"}
```

For each answer, the importer checks strict JSON object equality to the frozen
pilot target **and** the tool-router task grader. Invalid or nonmatching answers
fall back to the original target rather than dropping examples. Accepted
answers retain their original text, so JSON key order or formatting can differ
while the parsed answers match. This conservative policy may reject other
potentially valid answers. It does not independently establish correctness of
the frozen reference.

## Prepare and validate

```bash
uv run python -m model_training.eval.teacher_pilot \
  --pack recipes/tool-router \
  --manifest-sha256 "$FROZEN_MANIFEST_SHA256" \
  --answers /path/to/teacher-answers.jsonl \
  --teacher-metadata /path/to/teacher-provenance.json \
  --output-dir /path/to/new-output-directory

uv run train data validate --recipe tool-router --dataset /path/to/new-output-directory/baseline.jsonl --method lora --json
uv run train data validate --recipe tool-router --dataset /path/to/new-output-directory/teacher.jsonl --method lora --json
```

The output directory must not already exist and must be outside the pack; the
importer creates it with private permissions. Keep it outside `recipes/`.
`baseline.jsonl` contains the original pilot training and selection rows.
`teacher.jsonl` contains the same IDs, prompts, order, splits and unchanged
selection rows, substituting only accepted teacher labels. `provenance.json`
records source metadata, hashes of all inputs and outputs, per-training-row
teacher/fallback status, and counts of text changes.

The two outputs are prepared labels for a controlled future comparison, not a
comparison of model performance. No training or evaluation is performed.
