# Document extraction

Fictional, generator-authored Apache-2.0 data; no external datasets or real records. See manifest.json for provenance, hashes and limitations.

`data.jsonl` is Quick (64 train/32 eval); `pilot.jsonl` is Pilot-sized (1,200 train/160 selection); `locked.jsonl` contains 200 held-out rows. These are wiring fixtures, not a valid pilot evaluation. `metadata.json` maps neutral IDs to fictional entity labels and trusted grading fixtures; these labels are not independent scenario or template families.

Presets use the existing worker's exact JSON-reference metric. `model_training.eval.task_graders.grade(task, prediction, target, context)` is a separate offline check; SQL and formula answers are executed against the row's trusted `context` from metadata. It is not integrated into worker scoring. All partitions reuse scenario templates and schemas; the declared entities do not establish independence. **These packs are not valid for pilot evidence or claims of generalization.** Randomized identifiers and hashes do not fix that. Tokenizer and real GPU execution remain unverified. Orchestrator is research-and-development only.
