"""Continuous offline metrics. Keep these separate from binary paired accuracy."""
from collections import Counter
import json


def macro_f1(pairs):
    truth = Counter(a for a, _ in pairs)
    predicted = Counter(b for _, b in pairs)
    correct = Counter(a for a, b in pairs if a == b)
    labels = truth.keys() | predicted.keys()
    return sum(2 * correct[y] / (truth[y] + predicted[y]) for y in labels) / len(labels)


def field_f1(pairs):
    scores = []
    def fields(text):
        value = json.loads(text)
        if not isinstance(value, dict):
            raise ValueError("Expected JSON object")
        return {(k, json.dumps(v, sort_keys=True)) for k, v in value.items()}
    for target, prediction in pairs:
        target = fields(target)
        try:
            candidate = fields(prediction)
        except ValueError:
            scores.append(0.0)
            continue
        size = len(target) + len(candidate)
        scores.append(2 * len(target & candidate) / size if size else 1.0)
    return sum(scores) / len(scores)


METRICS = {"macro_f1": macro_f1, "field_f1": field_f1}


def score(rows, predictions, metric):
    pairs = [(row["target"], predictions.get(row["id"], "")) for row in rows if row["split"] == "eval"]
    if not pairs or metric not in METRICS or not all(isinstance(p, str) for _, p in pairs):
        raise ValueError("Expected a supported metric and string predictions for held-out rows")
    return dict(metric=metric, n=len(pairs), score=METRICS[metric](pairs))
