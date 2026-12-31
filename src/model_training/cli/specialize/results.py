"""Join verified paired flags to matching recipe rows only."""

import json
from pathlib import Path

from model_training.eval import canonical, digest, load_rows
from model_training.guided import evidence

OUTCOMES = {
    (0, 1): "improved",
    (1, 0): "regressed",
    (0, 0): "both-wrong",
    (1, 1): "both-right",
}


def examples(svc, run, report):
    try:
        spec, preset = svc.registry.find_preset(run.preset_id)
        path = svc.registry.dataset_path(
            spec.key, method=preset.method, explicit=preset.dataset
        )
        rows = load_rows(path, spec.metric, method=preset.method)
    except (ValueError, KeyError, OSError, TypeError):
        return {}
    encoded = ("\n".join(map(canonical, rows)) + "\n").encode()
    held = {row["id"]: row for row in rows if row["split"] == "eval"}
    if held.keys() != report["by_id"].keys():
        return {}
    if digest(encoded) != report["data_sha256"]:
        # Mixed Pilots replace train rows only. Require the approved control
        # hash AND the complete held-row hash before showing any reference.
        study = report.get("manifest", {}).get("settings", {}).get("lecture_study")
        if not study or spec.key != "lecture-advisor" or preset.tier != "pilot":
            return {}
        selection = "".join(canonical(row) + "\n" for row in held.values()).encode()
        if digest(encoded) != study["pilot_sha256"] or digest(selection) != study["selection_sha256"]:
            return {}
    return held


def review(svc, identifier):
    run = svc.get_run(identifier, refresh=False)
    if not run.report_path:
        raise ValueError(
            f"No local report. After completion use uv run train jobs export {run.run_id}"
        )
    report = evidence(svc, run.run_id)
    manifest = report["manifest"]
    if any(run.config[key] != manifest[key] for key in ("revision", "data_sha256")):
        raise ValueError("Receipt mismatch. Recover the original export.")
    rows = examples(svc, run, report)
    cases, groups = [], {}
    for key, flags in report["by_id"].items():
        item = {
            "id": key,
            "outcome": OUTCOMES[tuple(flags)],
            "before": flags[0],
            "after": flags[1],
        }
        if key in rows:
            row = rows[key]
            item.update(prompt=row["prompt"], reference=row["target"])
            if run.recipe == "tool-router":
                action = json.loads(row["target"])["action"]
                item["action"] = action
                group = groups.setdefault(action, {"n": 0, "before": 0, "after": 0})
                group["n"] += 1
                group["before"] += flags[0]
                group["after"] += flags[1]
        cases.append(item)
    counts = {v: sum(c["outcome"] == v for c in cases) for v in OUTCOMES.values()}
    if counts["regressed"]:
        next_step = "Inspect regressions first."
    elif counts["both-wrong"]:
        next_step = "Inspect cases both models missed."
    elif run.recipe == "tool-router":
        next_step = "Try new identifiers and limits in the router challenge."
    else:
        next_step = "Try a new request before drawing conclusions."
    return {
        "run_id": run.run_id,
        "preset": run.preset_id,
        "recipe": run.recipe,
        "model": report["model"],
        "revision": manifest["revision"],
        "metric": report["metric"],
        "before": sum(c["before"] for c in cases),
        "after": sum(c["after"] for c in cases),
        "n": len(cases),
        "gain": report["gain"],
        "interval": report["interval"],
        "counts": counts,
        "groups": groups,
        "examples_verified": bool(rows),
        "unique_references": len({r["target"] for r in rows.values()})
        if rows
        else None,
        "warning": report["warning"],
        "next_step": next_step,
        "adapter_url": report["adapter_url"],
        "receipt": str(run.receipt_path or "Unavailable"),
        "folder": str(Path(run.report_path).parent),
        "cases": cases,
    }
