"""Content-addressed, single-source ablations on the existing lecture Pilot."""

import json
import re
from collections import Counter

import httpx
from huggingface_hub import HfApi

from model_training.cli.finetune.catalog import describe, task_for
from model_training.cli.finetune.corpus import check
from model_training.cli.finetune.storage import fingerprint, read, write
from model_training.eval import canonical, digest, load_rows, validate_rows
from model_training.stanford.gate import lecture_id

from . import sources, tokenizer


def data_hash(rows):
    return digest("".join(canonical(r) + "\n" for r in rows).encode())


def pilot(svc, model):
    task = task_for("lecture-advisor")
    card = describe(svc, task, "pilot", model=model)
    if card["capability"] != "train":
        raise ValueError("Choose a trainable lecture Pilot model.")
    audit = check(svc, task)
    root = svc.registry.recipe_dir(task.recipe)
    rows = load_rows(root / "pilot.jsonl", "grounded")
    locked = validate_rows(
        [json.loads(line) for line in (root / "locked.jsonl").read_text().splitlines()],
        "grounded",
        single=True,
    )
    if (
        data_hash(rows) != audit["pilot_rows_sha256"]
        or card["data_sha256"] != audit["pilot_rows_sha256"]
        or data_hash(locked) != audit["locked_rows_sha256"]
    ):
        raise ValueError("Lecture Pilot or locked data differ from the frozen corpus.")
    return card, audit, rows, locked


def matrix(svc):
    task = task_for("lecture-advisor")
    card, audit, rows, locked = pilot(svc, "qwen")
    models = []
    for offer in task.offers:
        if offer.tier == "pilot":
            current = describe(svc, task, "pilot", model=offer.model)
            if current["data_sha256"] != card["data_sha256"]:
                raise ValueError("Pilot offers use different data.")
            models.append(
                {
                    k: current[k]
                    for k in (
                        "model",
                        "repo",
                        "gated",
                        "hardware",
                        "timeout_minutes",
                        "estimate",
                        "budget",
                    )
                }
            )

    def group(items):
        return {
            "rows": len(items),
            "lectures": len({lecture_id(r["id"]) for r in items}),
            "courses": dict(Counter(r["id"].split("-")[0] for r in items)),
            "variants": dict(Counter(r["id"].split("--")[-1] for r in items)),
        }

    train = group([r for r in rows if r["split"] == "train"])
    selection = group([r for r in rows if r["split"] == "eval"])
    abstentions = {
        json.loads(r["target"])["answer"] for r in rows + locked if r["id"].endswith("--not_covered")
    }
    return {
        "abstention_answers": len(abstentions),
        "models": models,
        "price_source": "offline_timeout_estimate",
        "train": train,
        "selection": selection,
        "locked": group(locked),
        "local_verification_generations": 2 * (selection["rows"] + len(locked)),
        "pilot_sha256": card["data_sha256"],
        "locked_sha256": audit["locked_rows_sha256"],
        "locked_approved": audit["locked_reviewed"],
        "locked_cards": audit["card_splits"]["locked"],
        "license": audit["license"],
        "review_status": audit["review_status"],
    }


def folder(svc, model, source):
    if source not in sources.SOURCES or not task_for("lecture-advisor").offer("pilot", model):
        raise ValueError("Choose a registered source and Pilot model.")
    return svc.store.runs_dir / "lecture-study" / model / source


def totals(rows, lengths):
    values = [lengths[r["id"]] for r in rows if r["split"] == "train"]
    return [sum(v[i] for v in values) for i in (0, 1)]


def protected_rows(rows, locked):
    from .probes import TOPICS

    probes = [{"prompt": q, "target": ""} for questions in TOPICS.values() for q in questions[1:]]
    return rows + locked + probes


def stage(svc, model, source=None, upstream=None, count=24):
    """Resolve the actual model revision and tokenize without loading weights."""
    card, audit, rows, locked = pilot(svc, model)
    spec, items, filters = None, [], {}
    if source:
        spec = sources.source_spec(source, upstream)
        items, filters = sources.candidates(
            spec, sources.fetch(svc, spec), protected_rows(rows, locked), 4 * count
        )
    token, _ = svc.auth.resolve_token()
    api = svc.auth.get_api(token) if token else HfApi(token=False)
    try:
        revision = api.model_info(card["repo"]).sha
    except (httpx.HTTPError, OSError, ValueError, RuntimeError):
        raise ValueError("Cannot resolve model revision. Check network and gated access.") from None
    if not re.fullmatch("[0-9a-f]{40}", revision or ""):
        raise ValueError("Expected a pinned model revision.")
    lengths = tokenizer.measure(svc, card["repo"], revision, rows + locked + [i["row"] for i in items])

    def fits(row):
        total, tail = lengths[row["id"]]
        return 0 < tail <= 256 and tail < total <= 1024

    if not all(map(fits, rows + locked)):
        raise ValueError("A frozen example exceeds the 1024/256 token budget. Do not launch.")
    report = {
        "model": model,
        "repo": card["repo"],
        "revision": revision,
        "pilot_sha256": data_hash(rows),
        "locked_sha256": audit["locked_rows_sha256"],
        "total_and_supervised_tokens_per_epoch": totals(rows, lengths),
        "longest_row": max(lengths[r["id"]][0] for r in rows + locked),
        "longest_answer": max(lengths[r["id"]][1] for r in rows + locked),
    }
    if spec:
        eligible = [i for i in items if fits(i["row"])]
        filters["over_token_limit"] = len(items) - len(eligible)
        if not eligible:
            raise ValueError("No examples fit this model's token limits.")
        selected = eligible[:count]
        keys = {r["id"] for r in rows if r["split"] == "train"} | {i["row"]["id"] for i in selected}
        pack = {
            "control": report,
            "spec": spec,
            "items": selected,
            "lengths": {k: lengths[k] for k in keys},
        }
        path = folder(svc, model, source) / "candidates.json"
        write(path, pack)
        return dict(
            report,
            spec=spec,
            candidates=len(selected),
            filters=filters,
            packet_sha256=fingerprint(pack),
            path=str(path),
        )
    return report


def approve(svc, model, source, pack, ids, reviewer, rights_reference):
    """Keep human attestations private. The paid plan carries their hash."""
    if not ids or len(set(ids)) != len(ids) or not set(ids) <= {i["row"]["id"] for i in pack["items"]}:
        raise ValueError("Select at least one unique candidate.")
    for field in (reviewer, rights_reference):
        if (
            not isinstance(field, str)
            or not 3 <= len(field.strip()) <= 240
            or sources.SECRET_PATTERN.search(field)
        ):
            raise ValueError("Provide reviewer and rights-review reference.")
    path = folder(svc, model, source)
    if read(path / "candidates.json") != pack:
        raise ValueError("Staged examples changed. Review the new candidates.")
    approval = {
        "packet_sha256": fingerprint(pack),
        "ids": ids,
        "reviewer": reviewer,
        "rights_reference": rights_reference,
        "purpose": "noncommercial-research",
    }
    write(path / "approval.json", approval)


def substitute(rows, selected, lengths):
    """Keep optimizer steps fixed. Bound total AND supervised token drift to 2%."""
    before = totals(rows, lengths)
    after = before.copy()
    aux = [0, 0]
    slots = {i for i, r in enumerate(rows) if r["split"] == "train"}
    mixed = rows.copy()
    used_cards = set()
    for row in selected:
        addition = lengths[row["id"]]

        def difference(i, addition=addition):
            removal = lengths[rows[i]["id"]]
            return sum(
                abs(after[j] + addition[j] - removal[j] - before[j]) / before[j] for j in (0, 1)
            ), fingerprint(rows[i]["id"])

        choices = [i for i in slots if rows[i]["id"].split("--")[0] not in used_cards]
        if not choices:
            raise ValueError("Insufficient lecture slots.")
        slot = min(choices, key=difference)
        used_cards.add(rows[slot]["id"].split("--")[0])
        slots.remove(slot)
        for j in (0, 1):
            after[j] += addition[j] - lengths[rows[slot]["id"]][j]
            aux[j] += addition[j]
        mixed[slot] = row
    if any(abs(after[k] - before[k]) > 0.02 * before[k] or aux[k] > 0.10 * after[k] for k in (0, 1)):
        raise ValueError(
            "Mix exceeds 2% token drift or 10% public token share. Review fewer or shorter examples."
        )
    return mixed, {
        "control_tokens": before,
        "mixed_tokens": after,
        "public_tokens": aux,
        "units": ["all_per_epoch", "supervised_per_epoch"],
    }


def build(svc, model, source, control_hash, locked_hash):
    """Rebuild and recheck the reviewed treatment at quote and confirmation."""
    path = folder(svc, model, source)
    if not (path / "approval.json").exists() or not (path / "candidates.json").exists():
        raise ValueError(
            f"Stage and review {source} first with finetune study stage and finetune study review."
        )
    pack, approval = read(path / "candidates.json"), read(path / "approval.json")
    spec, control = pack["spec"], pack["control"]
    if (
        spec != sources.source_spec(source, spec["upstream"])
        or control["model"] != model
        or control["pilot_sha256"] != control_hash
        or control["locked_sha256"] != locked_hash
        or approval["packet_sha256"] != fingerprint(pack)
        or approval["purpose"] != "noncommercial-research"
        or not approval["rights_reference"].strip()
        or not approval["reviewer"].strip()
    ):
        raise ValueError("Source, approval or corpus changed. Stage and review again.")
    root = svc.registry.recipe_dir("lecture-advisor")
    rows = load_rows(root / "pilot.jsonl", "grounded")
    locked = [json.loads(line) for line in (root / "locked.jsonl").read_text().splitlines()]
    if data_hash(rows) != control_hash or data_hash(locked) != locked_hash:
        raise ValueError("Frozen pack mismatch.")
    overlap = sources.Overlap(protected_rows(rows, locked))
    selected = []
    for item in pack["items"]:
        row = item["row"]
        if row["id"] not in approval["ids"]:
            continue
        turns = json.loads(row["history"]) + [
            {"role": "user", "content": row["prompt"]},
            {"role": "assistant", "content": row["target"]},
        ]
        if sources.as_row(spec, turns) != row:
            raise ValueError("Candidate content changed.")
        overlap.check(turns)
        selected.append(row)
    if not selected or len(selected) != len(approval["ids"]):
        raise ValueError("Approval IDs do not match staged rows.")
    mixed, budget = substitute(rows, selected, pack["lengths"])
    validate_rows(mixed, "grounded", allow_rehearsal=True)
    study = {
        "spec": spec,
        "pilot_sha256": control_hash,
        "locked_sha256": locked_hash,
        "approval_sha256": fingerprint(approval),
        "packet_sha256": fingerprint(pack),
        "selection_sha256": data_hash([r for r in rows if r["split"] == "eval"]),
        "model_revision": control["revision"],
        "examples": len(selected),
        **budget,
    }
    return {"lecture_study": study, "rows_override": mixed}


def archive(svc, model, source, options):
    path = folder(svc, model, source)
    pack, approval = read(path / "candidates.json"), read(path / "approval.json")
    study = options["lecture_study"]
    if fingerprint(pack) != study["packet_sha256"] or fingerprint(approval) != study["approval_sha256"]:
        raise ValueError("Review changed before launch.")
    write(
        svc.store.runs_dir / "lecture-study" / "archive" / (study["approval_sha256"] + ".json"),
        {"packet": pack, "approval": approval, "study": study},
    )


def prepare_mix(svc, model, source):
    _, audit, _, _ = pilot(svc, model)
    return build(svc, model, source, audit["pilot_rows_sha256"], audit["locked_rows_sha256"])
