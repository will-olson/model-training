"""Create private, blinded lecture-review packets from actual Pilot outputs."""

import secrets

from model_training.cli.finetune.storage import fingerprint
from model_training.stanford.gate import lecture_id
from model_training.stanford.scorecard import scorecard


def blind(cases, *, run_id=None, evidence_sha256=None):
    if not cases:
        raise ValueError("No paired results to review.")
    packet, assignments = [], {}
    for case in cases:
        key = case["id"]
        if key in assignments:
            raise ValueError("Duplicate case ID.")
        base_first = secrets.randbelow(2) == 0
        assignments[key] = "A" if base_first else "B"
        packet.append({"id": key, "prompt": case["prompt"], "reference": case["reference"],
                       "A": case["baseline"] if base_first else case["adapter"],
                       "B": case["adapter"] if base_first else case["baseline"]})
    dataset_hash = fingerprint([{k: c[k] for k in ("id", "prompt", "reference")} for c in packet])
    body = {"version": 1, "regime": "provided_excerpt", "dataset_sha256": dataset_hash,
            "cases": packet,
            "note": "Draft references are not automatically gold; review against the source."}
    return body, {"packet_sha256": fingerprint(body), "base_label": assignments,
                  "run_id": run_id, "evidence_sha256": evidence_sha256}


def summarize(packet, key, annotations):
    if key.get("packet_sha256") != fingerprint(packet):
        raise ValueError("Review packet changed since blinding.")
    if not isinstance(annotations, dict) or set(annotations) != {"reviewer", "cases"}:
        raise ValueError("Annotations need reviewer and cases.")
    reviewer = annotations["reviewer"]
    if not isinstance(reviewer, str) or not reviewer.strip() or not isinstance(annotations["cases"], list):
        raise ValueError("A reviewer and list of cases are required.")
    rows, ids = [], set()
    expected = {case["id"] for case in packet["cases"]}
    for item in annotations["cases"]:
        if not isinstance(item, dict) or set(item) != {"id", "A", "B"}:
            raise ValueError("Each annotation needs id, A and B.")
        case_id = item["id"]
        if not isinstance(case_id, str) or case_id in ids or case_id not in expected or key["base_label"].get(case_id) not in ("A", "B"):
            raise ValueError("Duplicate or unknown annotation ID.")
        ids.add(case_id)
        base_label = key["base_label"][case_id]
        rows.append({"id": case_id, "lecture": lecture_id(case_id), "reviewer": reviewer,
                     "base": item[base_label], "adapter": item["B" if base_label == "A" else "A"]})
    result = scorecard({"regime": packet["regime"], "dataset_sha256": packet["dataset_sha256"], "cases": rows})
    result["packet_cases"] = len(expected)
    result["reviewed_cases"] = len(ids)
    result["coverage_complete"] = ids == expected
    result["packet_sha256"] = key["packet_sha256"]
    result["run_id"] = key.get("run_id")
    result["evidence_sha256"] = key.get("evidence_sha256")
    return result
