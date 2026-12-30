"""Explicit, isolated functional comparisons for api-snippets predictions."""

from . import digest, paired
from .code_sandbox import evaluate_code, specification_for_portfolio_row
from .portfolio import _gate, _grouped_interval, _predictions


def compare_predictions(prepared, baseline, candidate, *, image, metadata=None):
    """Run each prediction in a separate container; never return source code.

    An infrastructure failure aborts the comparison. Container results remain
    advisory and are not tamper-proof; see codex/artifacts/code-sandbox.md.
    """
    rows = prepared["test"]
    if prepared["manifest"]["metric"] != "python":
        raise ValueError("Functional portfolio comparison requires Python targets")
    ids = {row["id"] for row in rows}
    baseline = _predictions(baseline, ids)
    candidate = _predictions(candidate, ids)
    before, after = {}, {}
    for row in rows:
        specification = specification_for_portfolio_row(row)
        row_id = row["id"]
        before[row_id] = int(evaluate_code(baseline[row_id], specification, image=image).passed)
        after[row_id] = int(evaluate_code(candidate[row_id], specification, image=image).passed)
    report = paired(before, after)
    report["interval"], family_count = _grouped_interval(before, after, prepared["test_groups"])
    report.pop("by_id")
    report.pop("warning")
    groups = {}
    for row_id, entry in prepared["test_groups"].items():
        for label in entry["groups"]:
            groups.setdefault(label, []).append(row_id)
    report["groups"] = sorted(
        [
            {
                "group_sha256": digest(label.encode()),
                "n": len(members),
                "baseline": sum(before[i] for i in members) / len(members),
                "candidate": sum(after[i] for i in members) / len(members),
                "regressions": sum(before[i] > after[i] for i in members),
            }
            for label, members in groups.items()
        ],
        key=lambda item: item["group_sha256"],
    )
    report.update(
        metric="container_functional_pass",
        bootstrap={"draws": 1000, "seed": 42, "unit": "family", "families": family_count,
                   "interval": "95% percentile"},
        gate=_gate(prepared, report, family_count, groups, before, after, None),
        manifest_sha256=prepared["manifest_sha256"],
        test_sha256=prepared["manifest"]["test_sha256"],
        warnings=[
            "Container tests are advisory and not tamper-proof; Docker is not a strong multi-tenant boundary.",
            "The interval resamples declared families; it does not prove independence.",
            "Functional baseline selection is not supported; the pilot gate is inconclusive.",
        ],
    )
    if metadata:
        report["generation"] = metadata
    else:
        report["warnings"].append(
            "Predictions and model revisions were supplied externally and their provenance cannot be verified."
        )
    return report
