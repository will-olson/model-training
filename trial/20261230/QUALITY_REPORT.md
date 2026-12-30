# Gold-Standard Quality Report (`python -m generators.gold_gate`)

**Updated:** 2026-12-30 05:13 PT  
**Spec Lint:** PASS (4 specs checked)  
**Hard Shortcut Threshold:** ALL 5 baselines (`regex`, `nn_ngram_3`, `baselines.py`, `majority`, `empty`) MUST be **< 70%** on `challenge.jsonl`.

| Family | Recipe | Train / Eval / Chal | Quar | Spec | Schema | Regex | nn-3g | Base.py | Maj | Gold Anchor | Verdict |
|---|---|---|---:|---|---|---:|---:|---:|---:|---|---|
| `vespera_tools` | `tool-router` | 1600/200/300 | 0 | OK | OK | 50.0% | 33.3% | 0.0% | 16.7% | 60r | **PASS** |
