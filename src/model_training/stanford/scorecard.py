"""Summarize paired human annotations without claiming their provenance is verified."""

from __future__ import annotations

import re

DIMENSIONS = ("supported", "quote_exact", "quote_relevant", "paraphrase_faithful",
              "false_premise_corrected", "appropriate_abstention", "citation_correct",
              "teaching_clear")
REGIMES = ("provided_excerpt", "retrieval", "recall")


def scorecard(document):
    """Summarize applicable paired reviews; never promote supplied labels to proof."""
    if not isinstance(document, dict) or set(document) != {"regime", "dataset_sha256", "cases"}:
        raise ValueError("Expected regime, dataset_sha256 and cases.")
    if document["regime"] not in REGIMES:
        raise ValueError("Unknown evaluation regime.")
    if not isinstance(document["dataset_sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", document["dataset_sha256"]):
        raise ValueError("dataset_sha256 must be a lowercase SHA-256.")
    cases = document["cases"]
    if not isinstance(cases, list) or not cases:
        raise ValueError("At least one reviewed case is required.")
    ids = set()
    measures = {key: {"paired": 0, "base_correct": 0, "adapter_correct": 0,
                      "improved": 0, "regressed": 0} for key in DIMENSIONS}
    for case in cases:
        if not isinstance(case, dict) or set(case) != {"id", "lecture", "reviewer", "base", "adapter"}:
            raise ValueError("Each case needs id, lecture, reviewer, base and adapter.")
        if any(not isinstance(case[k], str) or not case[k].strip() for k in ("id", "lecture", "reviewer")):
            raise ValueError("Case ID, lecture and reviewer must be nonempty strings.")
        if case["id"] in ids:
            raise ValueError("Duplicate case ID.")
        ids.add(case["id"])
        for model in ("base", "adapter"):
            if not isinstance(case[model], dict) or set(case[model]) != set(DIMENSIONS):
                raise ValueError("Each response must have all scorecard dimensions; use null when not applicable.")
            if any(v is not None and type(v) is not bool for v in case[model].values()):
                raise ValueError("Dimension values must be true, false or null.")
        for key, result in measures.items():
            before, after = case["base"][key], case["adapter"][key]
            if before is None or after is None:
                continue
            result["paired"] += 1
            result["base_correct"] += before
            result["adapter_correct"] += after
            result["improved"] += not before and after
            result["regressed"] += before and not after
    return {"regime": document["regime"], "dataset_sha256": document["dataset_sha256"],
            "cases": len(cases), "lectures": len({c["lecture"] for c in cases}),
            "dimensions": measures, "status": "user_supplied_annotations_unverified",
            "note": "Annotations and their links to model outputs are not independently authenticated; no release verdict is issued."}
