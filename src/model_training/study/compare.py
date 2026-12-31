"""Compare authenticated exports on the same selection cases without exposing locked answers."""

from collections import defaultdict

from model_training.cli.finetune.catalog import identify
from model_training.cli.finetune.value import calculate, ledger
from model_training.guided import evidence
from model_training.stanford.gate import grouped_verdict

from .design import data_hash, pilot


def arm(svc, run_id):
    record = svc.get_run(run_id, refresh=False)
    task, tier = identify(record)
    if task.key != "lecture-advisor" or tier != "pilot":
        raise ValueError("Compare exported lecture-advisor Pilots only.")
    report = evidence(svc, record.run_id)
    plan = report["manifest"]
    if plan.get("init_adapter"):
        raise ValueError("Choose fresh-base runs for a controlled study.")
    settings = plan["settings"]
    study = settings.get("lecture_study")
    cost = calculate(ledger(svc, record), None)
    return report, {
        "run": record.run_id,
        "model": plan["model_repo"],
        "revision": plan["revision"],
        "source": study["spec"]["source"] if study else "lecture-only",
        "seed": settings["seed"],
        "base": report["baseline"],
        "adapter": report["candidate"],
        "gain": report["gain"],
        "quoted_usd": record.estimated_max_compute_usd,
        "recorded_usd": cost["investment_usd"],
    }


def compare(svc, control, candidate):
    left, a = arm(svc, control)
    right, b = arm(svc, candidate)
    lm, rm = left["manifest"], right["manifest"]
    if a["run"] == b["run"] or a["source"] != "lecture-only":
        raise ValueError("Provide a lecture-only control followed by a distinct candidate.")
    settings = dict(rm["settings"])
    study = settings.pop("lecture_study", None)
    for name in (
        "worker_sha256",
        "method",
        "metric",
        "backend",
        "epochs",
        "train_rows",
        "eval_ids_sha256",
    ):
        if lm[name] != rm[name]:
            raise ValueError(f"Cannot pair runs with different {name}.")
    if a["seed"] != b["seed"] or any(
        lm["settings"][key] != settings[key] for key in ("template", "limit")
    ):
        raise ValueError("Match seed, template and generation limit.")
    if a["model"] == b["model"]:
        if a["revision"] != b["revision"] or lm["settings"] != settings or lm["flavor"] != rm["flavor"]:
            raise ValueError(
                "Within-model comparisons require matching settings, hardware and revision."
            )
        if any(left["by_id"][k][0] != right["by_id"][k][0] for k in left["by_id"]):
            raise ValueError(
                "Base predictions scored differently. Investigate before attributing a gain."
            )
    elif study:
        raise ValueError("Change either model or data, one at a time.")
    _, audit, rows, _ = pilot(svc, lm["settings"]["model_id"])
    selection = [r for r in rows if r["split"] == "eval"]
    if (
        lm["data_sha256"] != audit["pilot_rows_sha256"]
        or (study["pilot_sha256"] if study else rm["data_sha256"]) != lm["data_sha256"]
        or (
            study
            and (
                study["selection_sha256"] != data_hash(selection)
                or study["locked_sha256"] != audit["locked_rows_sha256"]
            )
        )
        or left["by_id"].keys() != right["by_id"].keys()
        or set(left["by_id"]) != {r["id"] for r in selection}
    ):
        raise ValueError("Expected identical frozen selection cases and control corpus.")
    flags = {k: [v[1], right["by_id"][k][1]] for k, v in left["by_id"].items()}
    paired = grouped_verdict(flags)
    variants = defaultdict(lambda: {"n": 0, "control": 0, "candidate": 0, "regressed": 0})
    for key, (before, after) in flags.items():
        group = variants[key.split("--")[-1]]
        group["n"] += 1
        group["control"] += before
        group["candidate"] += after
        group["regressed"] += before > after
    return {
        "control": a,
        "candidate": b,
        "selection_sha256": data_hash(selection),
        "n": len(flags),
        "lectures": paired["lecture_count"],
        "by_variant": dict(variants),
        "delta": paired["gain"],
        "interval_95": paired["interval_95"],
        "improved": list(flags.values()).count([0, 1]),
        "regressed": list(flags.values()).count([1, 0]),
        "scope": "Selection diagnostics only. No release verdict or measured teaching value.",
    }
