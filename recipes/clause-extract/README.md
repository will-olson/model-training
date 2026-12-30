# Clause extraction

Derived from [theatticusproject/cuad-qa](https://huggingface.co/datasets/theatticusproject/cuad-qa) at revision `d9c4ee0250ae2eb97bdb5b50773ab14ea62d0631`, license CC-BY-4.0.

The Atticus Project; Hendrycks, Burns, Chen and Ball, CUAD (2021). CUAD creators make no warranty about rights in the underlying contracts.

Quick uses `data.jsonl` (64/32). Pilot training and selection use `pilot.jsonl`. `locked.jsonl` is held out by source family: database schema or contract.
Targets list every exact quote present in the excerpt, or an empty list when the clause is absent.
