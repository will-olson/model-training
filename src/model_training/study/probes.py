"""New, deliberately non-qualifying student follow-ups from selection lectures only."""

import json
import secrets
from pathlib import Path

from model_training.cli.finetune.storage import fingerprint, write
from model_training.cli.specialize import replay
from model_training.cli.specialize.results import review
from model_training.cli.specialize.views import say
from model_training.eval import digest
from model_training.stanford.review_packet import blind
from model_training.stanford.scorecard import DIMENSIONS

from .design import pilot

# One supplied topic, an explanation, a misconception and a nearby unsupported request.
TOPICS = {
    "cs106a-l21-c2": (
        "a text field",
        "What does setting its size to ten mean here?",
        "I thought it comes with its own label. Is that right?",
        "What default font size will it use?",
    ),
    "cs106b-l12-c3": (
        "inserting Jake into a list",
        "Where should the new cell point, and why?",
        "I only need to adjust one pointer, right?",
        "What address in memory did the allocator give Jake?",
    ),
    "cs107-l27-c2": (
        "the appeal of ML",
        "What work does the language do for the programmer?",
        "So I must write the type everywhere, like in C?",
        "Which version of the compiler did the lecturer use?",
    ),
    "cs223a-l06-c3": (
        "a robot arm",
        "Why does the Jacobian come up again when studying static forces?",
        "Are forces completely unrelated to the velocity model?",
        "Exactly how many newton-metres should I apply to joint two?",
    ),
    "cs229-l17-c2": (
        "a deterministic simulator",
        "Why can the expectation simplify here?",
        "So the same state and action can produce random next states in this example?",
        "What numeric discount factor did they choose?",
    ),
    "ee261-l05-c1": (
        "the move from Fourier series to transforms",
        "How does the type of phenomenon change?",
        "Is this the only way to teach the transition?",
        "Which normalization constant will the lecturer use?",
    ),
    "ee263-l05-c1": (
        "the two ranges",
        "What extra information does the perpendicular sign give me?",
        "Does their sum span only a proper subset of the space?",
        "How many columns does the first matrix have?",
    ),
    "ee364a-l11-c2": (
        "a noisy measurement",
        "Why would a zero norm make it useless?",
        "Does setting the norm to zero eliminate the noise and reveal X?",
        "What numerical noise variance was measured?",
    ),
    "ee364b-l17-c1": (
        "choosing a policy",
        "How do observations affect what I choose?",
        "So I should just pick U once in advance?",
        "What is the numerical value of the minimized cost?",
    ),
}


def prompts(rows, course=None):
    selection = {
        r["id"].split("--")[0]: json.loads(r["context"])
        for r in rows
        if r["split"] == "eval" and r["id"].endswith("--answer")
    }
    suite = {}
    for card, (topic, *questions) in TOPICS.items():
        if course and course != card.split("-")[0]:
            continue
        context = selection[card]
        history = [
            {
                "role": "user",
                "content": f"Help me understand {topic} using only this passage.\n"
                f"Lecture: {context['citation']}\nExcerpt:\n{context['excerpt']}",
            },
            {"role": "assistant", "content": "Which part would you like to discuss?"},
        ]
        for kind, question in zip(("explain", "correct", "abstain"), questions):
            suite[f"{card}--followup--{kind}"] = {
                "history": history,
                "prompt": question + " Explain plainly and correct any misconception. "
                "Return JSON with answer, quote and citation. Quote the excerpt exactly when supported. "
                "If the excerpt is insufficient, say so and leave the quote empty.",
            }
    if not suite:
        raise ValueError("Choose a course from " + ", ".join(k.split("-")[0] for k in TOPICS))
    return suite


def probe(svc, run_id, course, local, confirm):
    record = svc.get_run(run_id, refresh=False)
    if record.recipe != "lecture-advisor":
        raise ValueError("Supply an exported lecture-advisor run.")
    report = review(svc, record.run_id)
    manifest = record.config["manifest"]
    _, _, rows, _ = pilot(svc, manifest["settings"]["model_id"])
    if manifest["settings"]["template"] != "chat":
        raise ValueError("Follow-up probes require a native chat template.")
    suite = prompts(rows, course)
    say(f"Selection follow-ups · {len(suite)} cases · {2 * len(suite)} local generations")
    say("Draft diagnostic. Some source passages may already be familiar. No locked cases.")
    for key, turn in suite.items():
        say(f"{key} · {turn['prompt'].split(' Explain plainly')[0]}")
    if not local:
        say("Preview only. Add --local to review local inference requirements.")
        return
    folder = Path(report["folder"])
    say(replay.preflight(folder))
    if not confirm("Generate paired answers locally and save a private blinded packet?"):
        return
    with replay.worker_session(folder, token=svc.auth.resolve_token()[0]) as send:
        response = send({"base": suite})
    cases = []
    for key, turn in suite.items():
        context = "\n".join(f"{m['role']}: {m['content']}" for m in turn["history"])
        cases.append(
            {
                "id": key,
                "prompt": context + "\nuser: " + turn["prompt"],
                "reference": "Review against the supplied passage. Draft intent: "
                + key.split("--")[-1],
                "baseline": response["outputs"]["base"][key],
                "adapter": response["outputs"]["adapter"][key],
            }
        )
    evidence = {
        "run_id": record.run_id,
        "plan": record.config["plan_id"],
        "suite": suite,
        "suite_sha256": fingerprint(suite),
        "response": response,
        "report_sha256": digest(Path(record.report_path).read_bytes()),
    }
    packet, key = blind(cases, run_id=record.run_id, evidence_sha256=fingerprint(evidence))
    path = svc.store.run_dir(record.run_id) / "finetune" / "probes" / secrets.token_hex(12)
    path.mkdir(mode=0o700, parents=True)
    write(path / "evidence.json", evidence)
    write(path / "packet.json", packet)
    write(path / "key.json", key)
    template = {
        "reviewer": "",
        "cases": [
            {"id": c["id"], "A": dict.fromkeys(DIMENSIONS), "B": dict.fromkeys(DIMENSIONS)}
            for c in cases
        ],
    }
    with (path / "annotations.json").open("x") as handle:
        json.dump(template, handle, indent=2)
    say(f"Private files · {path}")
    say("Review packet.json and fill annotations.json. Keep key.json and evidence.json separate.")
    say("Score · uv run finetune lecture-review-score DIRECTORY DIRECTORY/annotations.json --json")
