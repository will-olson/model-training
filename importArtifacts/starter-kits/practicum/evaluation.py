"""Small, auditable reference graders. No execution of generated code or tools."""

import ast, csv, json, re, random, hashlib
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def crm_call(value):
    """Apply one proposed write to a fresh in-memory CRM."""
    args = json.loads(value)
    if (
        not isinstance(args, dict)
        or set(args) != {"account", "action", "tool"}
        or args["tool"] != "log_note"
    ):
        raise ValueError("Expected log_note")
    if not all(isinstance(v, str) and v.strip() for v in args.values()):
        raise ValueError("Empty field")
    records = {args["account"]: [args["action"]]}
    return records


def normalize(s, metric):
    if metric == "python":
        return ast.dump(ast.parse(s.strip()), include_attributes=False)
    if metric == "crm":
        return canonical(crm_call(s))
    if metric == "json":
        return canonical(json.loads(s))
    if metric == "exact":
        return " ".join(s.split())
    raise ValueError("Unsupported metric")


def validate(rows, metric):
    ids = set()
    prompts = set()
    for i, r in enumerate(rows, 1):
        if (
            not isinstance(r, dict)
            or not {"id", "split", "prompt", "target"} <= r.keys()
            or set(r) - {"id", "split", "prompt", "target", "image", "rejected"}
        ):
            raise ValueError(f"Check columns at row {i}")
        if not all(isinstance(v, str) and v.strip() for v in r.values()) or r["split"] not in (
            "train",
            "eval",
        ):
            raise ValueError(f"Invalid values at row {i}")
        if "image" in r and not re.fullmatch(r"charts/[a-z0-9_-]+\.png", r["image"]):
            raise ValueError(f"Invalid image at row {i}")
        if "rejected" in r and r["rejected"].strip() == r["target"].strip():
            raise ValueError(f"Identical preference pair at row {i}")
        p = " ".join(r["prompt"].casefold().split()) + "|" + r.get("image", "")
        if r["id"] in ids or p in prompts:
            raise ValueError(f"Duplicate ID or prompt at row {i}")
        ids.add(r["id"])
        prompts.add(p)
        if len(canonical(r)) > 32768 or re.search(
            r"hf_[A-Za-z0-9]{12,}|sk-[a-zA-Z0-9_-]{18,}", canonical(r)
        ):
            raise ValueError(f"Oversized row or possible secret at row {i}")
        try:
            normalize(r["target"], metric)
        except Exception:
            raise ValueError(f"Invalid reference at row {i}") from None
    if {r["split"] for r in rows} != {"train", "eval"}:
        raise ValueError("Need train and eval rows")
    return rows


def load_rows(path, metric):
    path = Path(path)
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = (
            list(csv.DictReader(f))
            if path.suffix == ".csv"
            else [json.loads(l) for l in f if l.strip()]
        )
    return validate(rows, metric)


def evaluate(rows, predictions, metric):
    flags = {}
    for r in rows:
        if r["split"] != "eval":
            continue
        try:
            value = predictions[r["id"]]
            flags[r["id"]] = int(
                isinstance(value, str)
                and len(value) <= 32768
                and normalize(value, metric) == normalize(r["target"], metric)
            )
        except (ValueError, TypeError, SyntaxError, KeyError, RecursionError, AttributeError):
            flags[r["id"]] = 0
    return flags


def paired(a, b):
    if not a or a.keys() != b.keys():
        raise ValueError("Need the same held-out IDs")
    diffs = [b[k] - a[k] for k in sorted(a)]
    n = len(diffs)
    rng = random.Random(42)
    draws = sorted(sum(rng.choices(diffs, k=n)) / n for _ in range(1000))
    return dict(
        n=n,
        baseline=sum(a.values()) / n,
        candidate=sum(b.values()) / n,
        gain=sum(diffs) / n,
        interval=[draws[25], draws[974]],
        better=diffs.count(1),
        tied=diffs.count(0),
        worse=diffs.count(-1),
        by_id={k: [a[k], b[k]] for k in a},
        warning="Small sample. Use for workflow checks only."
        if n < 30
        else "Bootstrap over evaluation rows. Check independence.",
    )
