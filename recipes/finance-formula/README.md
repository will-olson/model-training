# Finance formula

Fictional, generator-authored Apache-2.0 data; no external datasets or real records. See manifest.json for provenance, hashes and limitations.

`data.jsonl` is Quick (64 train/32 eval); `pilot.jsonl` is Pilot-sized (1,200 train/160 selection); `locked.jsonl` contains 200 held-out rows. These are wiring fixtures, not a valid pilot evaluation. `metadata.json` maps neutral IDs to fictional entity labels and trusted grading fixtures; these labels are not independent scenario or template families.

Training and locked evaluation use the same bounded execution grader and dataset-supplied row fixtures. The context is not part of the model prompt. All partitions reuse scenario templates and schemas; the declared entities do not establish independence. **These packs are not valid for pilot evidence or claims of generalization.** Randomized identifiers and hashes do not fix that. Tokenizer and real GPU execution remain unverified. Orchestrator is research-and-development only.
