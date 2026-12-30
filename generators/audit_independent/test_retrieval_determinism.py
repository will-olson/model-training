import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import retrieval_baseline


def save(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return path


def test_retrieval_ties_use_first_corpus_row(tmp_path):
    train = save(tmp_path / "train.jsonl", [
        {"split": "train", "prompt": "one two three four five", "target": "first"},
        {"split": "train", "prompt": "one two three four five", "target": "second"},
        {"split": "eval", "prompt": "one two three four five", "target": "first"},
    ])
    challenge = save(tmp_path / "challenge.jsonl", [
        {"split": "eval", "prompt": "ONE, two  three four five!", "target": "first"},
        {"split": "eval", "prompt": "one two three four five", "target": "second"},
    ])
    for exact in (False, True):
        result = retrieval_baseline.run_nn_retrieval(train, challenge, exact=exact)
        assert result["correct"] == 1
        filtered = retrieval_baseline.run_nn_retrieval(train, challenge, exact=exact, train_only=True)
        assert filtered["train_rows"] == 2
    assert retrieval_baseline.run_nn_retrieval(train, challenge)["train_rows"] == 3


def test_retrieval_independent_of_hash_seed(tmp_path):
    rows = [
        {"split": "train", "prompt": f"alpha beta gamma delta epsilon zeta filler{i}", "target": f"label{i}"}
        for i in range(60)
    ]
    rows.append({"split": "train", "prompt": "zeta eta theta iota kappa", "target": "other"})
    train = save(tmp_path / "train.jsonl", rows)
    challenge = save(tmp_path / "challenge.jsonl", [
        {"split": "eval", "prompt": "alpha beta gamma delta epsilon zeta eta theta", "target": "label0"},
        {"split": "eval", "prompt": "alpha beta gamma delta epsilon zeta eta theta", "target": "label59"},
    ])
    import os
    outputs = []
    for seed in ("0", "1", "2", "42"):
        outputs.append(subprocess.check_output(
            [sys.executable, str(HERE / "retrieval_baseline.py"), str(train), str(challenge)],
            env=dict(os.environ, PYTHONHASHSEED=seed, PYTHONDONTWRITEBYTECODE="1"), text=True))
    assert len(set(outputs)) == 1
    assert json.loads(outputs[0])["correct"] == 1

