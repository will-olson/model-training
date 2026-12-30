# Read-only SQL

Derived from [b-mc2/sql-create-context](https://huggingface.co/datasets/b-mc2/sql-create-context) at revision `9d80a6a118b838d9defc3798d659a54a2ac2ff37`, license CC-BY-4.0.

b-mc2, sql-create-context (2023); derived from WikiSQL and Spider. Review source and upstream WikiSQL/Spider terms before redistribution.

Quick uses `data.jsonl` (64/32). Pilot training and selection use `pilot.jsonl`. `locked.jsonl` is held out by source family: database schema or contract.
SQL answers are graded by executing the query on generated fixtures, not by string match. The original WikiSQL/Spider databases are not included.
