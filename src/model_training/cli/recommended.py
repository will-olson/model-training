"""Guided Quick tests: offline evidence, one job choice, one paid approval."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
import json
import math
import shutil
import sys
import textwrap
import time

import typer

from model_training.backends.hf_jobs import TERMINAL_STAGES
from model_training.catalog import profiles
from model_training.core.auth import redact_secrets
from model_training.eval import load_rows
from model_training.guided import evidence, replay


SHORTLIST = (
    {
        "preset_id": "orchestrator-tool-router-quick",
        "model_id": "orchestrator",
        "recipe": "tool-router",
        "title": "Route tool requests",
        "model_label": "NVIDIA Orchestrator 8B",
        "goal": "Choose a tool, ask for missing details, or refuse a write.",
        "score": "Exact JSON match, ignoring key order",
        "provenance": "generated",
        "use": "Research and development only",
        "inspect": "Did valid calls improve? Separately inspect missing-ID clarifications and refusals of writes. A reference match is an offline check. No tools execute.",
    },
    {
        "preset_id": "mistral-reconciliation-quick",
        "model_id": "mistral",
        "recipe": "reconciliation",
        "title": "Check payments",
        "model_label": "Mistral 7B",
        "goal": "Classify invoice and payment agreement from the supplied evidence.",
        "score": "Exact JSON match, ignoring key order",
        "provenance": "generated",
        "use": "Offline classification only. No payments execute.",
        "inspect": "Did it identify the exact discrepancy? Flag any previously correct mismatch or insufficient-information case that regressed. No payments execute.",
    },
    {
        "preset_id": "llama-sql-query-quick",
        "model_id": "llama",
        "recipe": "sql-query",
        "title": "Generate read-only SQL",
        "model_label": "Meta Llama 3.2 3B",
        "goal": "Write a read-only SQL query for the schema and question.",
        "score": "Bounded fixture execution of the generated query",
        "provenance": "public · b-mc2/sql-create-context · CC-BY-4.0",
        "use": "Requires Meta access. Checks supplied cases only. Never connects to a user's database.",
        "inspect": "Did the query return the expected result on the bounded fixtures? This checks supplied cases only. Never connect to a user's database.",
    },
)

POLL_SECONDS = 15
LLAMA_REPO = "meta-llama/Llama-3.2-3B-Instruct"
LLAMA_CONSENT = "https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct"
NON_TTY_HINT = (
    "This command needs an interactive terminal.\n"
    "  uv run train demo --json\n"
    "  uv run train jobs plan --preset orchestrator-tool-router-quick --json"
)


def is_terminal():
    return sys.stdin.isatty() and sys.stdout.isatty()


def width():
    return max(40, shutil.get_terminal_size((80, 24)).columns)


def wrap(text):
    return textwrap.fill(str(text), width=width())


def echo(text=""):
    typer.echo(text)


def excerpt(text, limit=72):
    compact = " ".join(str(text).split())
    if len(compact) <= limit:
        return compact
    return compact[: max(1, limit - 1)] + "…"


def money(value):
    return f"${float(value):.2f}"


def pp(value):
    return f"{value * 100:+.1f}"


@dataclass
class Card:
    index: int
    meta: dict
    spec: object | None = None
    preset: object | None = None
    profile: object | None = None
    dataset: object | None = None
    rows: list = field(default_factory=list)
    train_rows: int = 0
    eval_rows: int = 0
    estimate: float | None = None
    error: str | None = None
    example: dict | None = None

    @property
    def available(self):
        return self.error is None and self.preset is not None


@dataclass
class Session:
    attempted: list = field(default_factory=list)
    skipped: list = field(default_factory=list)
    blocked: list = field(default_factory=list)
    completed: list = field(default_factory=list)


class Quit(Exception):
    pass


class Back(Exception):
    pass


def safe_error(svc, exc):
    text = str(exc)
    token, _ = svc.auth.resolve_token()
    if token:
        text = text.replace(token, "[redacted]")
    return redact_secrets(text)


def ask(prompt, *, help_text=""):
    while True:
        try:
            answer = typer.prompt(prompt, default="", show_default=False).strip()
        except (typer.Abort, EOFError):
            raise Quit() from None
        lowered = answer.casefold()
        if lowered == "q":
            raise Quit()
        if lowered == "b":
            raise Back()
        if lowered == "?":
            echo(help_text or "Enter a listed choice. b goes back. q finishes. Leaving does not cancel a remote job.")
            continue
        return answer


def confirm_yes(prompt):
    try:
        answer = typer.prompt(prompt, default="", show_default=False).strip().casefold()
    except (typer.Abort, EOFError):
        return False
    if answer == "q":
        raise Quit()
    if answer == "b":
        raise Back()
    return answer in {"y", "yes"}


def dataset_path(svc, spec, preset):
    return svc.registry.dataset_path(spec.key, method=preset.method, explicit=preset.dataset)


def pick_example(card):
    train = [row for row in card.rows if row.get("split") == "train"]
    if not train:
        return None
    preset_id = card.meta["preset_id"]
    if preset_id == "orchestrator-tool-router-quick":
        for row in train:
            if "Look up account" in row["prompt"]:
                return row
    if preset_id == "mistral-reconciliation-quick":
        for row in train:
            if '"decision":"mismatch"' in row["target"] or '"decision": "mismatch"' in row["target"]:
                return row
    return train[0]


def resolve_cards(svc):
    models = profiles(svc.registry)
    cards = []
    for index, meta in enumerate(SHORTLIST, 1):
        card = Card(index=index, meta=meta)
        try:
            spec, preset = svc.registry.find_preset(meta["preset_id"])
            if (
                preset.tier != "quick"
                or preset.kind != "adapter"
                or preset.method != "lora"
                or preset.model_id != meta["model_id"]
                or spec.key != meta["recipe"]
            ):
                raise ValueError("Preset binding does not match the approved Quick job.")
            profile = models[preset.model_id]
            path = dataset_path(svc, spec, preset)
            result = svc.validate_dataset(spec.key, dataset_path=path, metric=spec.metric, method=preset.method)
            if not result.valid:
                raise ValueError("; ".join(result.errors) or "Dataset validation failed")
            rows = load_rows(path, spec.metric, method=preset.method)
            quote = svc.provider.quote(None, preset.flavor, preset.minutes, Decimal(str(preset.budget_usd)))
            card.spec, card.preset, card.profile = spec, preset, profile
            card.dataset, card.rows = path, rows
            card.train_rows, card.eval_rows = result.train_rows, result.eval_rows
            card.estimate = quote.estimated_max_usd
            card.example = pick_example(card)
        except Exception as exc:
            card.error = str(exc)
        cards.append(card)
    if not any(card.available for card in cards):
        raise ValueError("None of the approved Quick jobs could be resolved.")
    return cards


def unfinished_runs(svc):
    runs = []
    for run in svc.list_runs(limit=50):
        if run.preset_id not in {item["preset_id"] for item in SHORTLIST}:
            continue
        stage = run.stage.upper()
        if stage not in TERMINAL_STAGES or (stage == "COMPLETED" and not run.report_path):
            runs.append(run)
    return runs


def load_replay(svc):
    try:
        recorded = replay(svc.registry)
        rows = load_rows(svc.registry.dataset_path("intent"), "exact")
        return recorded, rows, None
    except (OSError, ValueError, KeyError) as exc:
        return None, None, str(exc)


def flag_counts(trial):
    flags = trial["by_id"]
    n = len(flags)
    before = sum(pair[0] for pair in flags.values())
    after = sum(pair[1] for pair in flags.values())
    return before, after, n


def label_after(rows, flags, label):
    matched = [row for row in rows if row["split"] == "eval" and row["target"] == label]
    hits = sum(flags[row["id"]][1] for row in matched)
    return hits, len(matched)


def show_home(svc, cards, recorded, rows, replay_error, *, expanded=False):
    echo("model-training                                      Quick tests")
    echo()
    pending = unfinished_runs(svc)
    if pending:
        echo(f"Resume {pending[0].run_id}")
        echo()
    echo("What changed after fine-tuning?")
    if recorded is None:
        echo("Recorded example unavailable")
        if replay_error:
            echo(wrap(replay_error))
        echo("Diagnostic: uv run train demo --json")
    elif pending and not expanded:
        _, after, n = flag_counts(recorded["runs"][0])
        echo(f"Recorded CPU example · {after}/{n} after tuning · Free")
    else:
        echo("Recorded CPU example · Qwen3 0.6B · Device commands · Free")
        original, _, n = flag_counts(recorded["runs"][0])
        echo(f"Original     {original}/{n} correct")
        tuned_bits = []
        for trial in recorded["runs"]:
            _, after, n = flag_counts(trial)
            tuned_bits.append(f"{after}/{n} correct (seed {trial['seed']})")
        echo("Tuned       " + "    ".join(tuned_bits))
        for note in replay_notes(recorded, rows):
            echo(note)
        echo(f"Same {n} synthetic examples · strict action codes · no new training")
        if expanded:
            echo()
            echo(f"Strict {recorded.get('limit', 6)}-token evaluation on one shared test set.")
            show_replay_cases(recorded, rows)
    echo()
    echo(f"{'Choose a job to preview':<52} Est. at timeout")
    for card in cards:
        if not card.available:
            echo(f"{card.index}  {card.meta['title']:<24} unavailable")
            echo(wrap(f"   {card.error}"))
            continue
        line = (
            f"{card.index}  {card.meta['title']:<24} {card.meta['model_label']:<24} "
            f"{money(card.estimate):>6}   {card.preset.minutes} min"
        )
        if width() < 72:
            echo(f"{card.index}  {card.meta['title']}")
            echo(f"   {card.meta['model_label']}  {money(card.estimate)}  {card.preset.minutes} min")
        else:
            echo(line)
    echo("   1  R&D only      3  Requires Meta access")
    echo()
    echo("Enter  Explore recorded example     r  My runs     q  Quit")


def replay_notes(recorded, rows):
    notes = []
    if not rows:
        return notes
    seeds = recorded["runs"]
    on_off_ok = True
    down_miss = None
    for trial in seeds:
        on_hits, on_n = label_after(rows, trial["by_id"], "ON")
        off_hits, off_n = label_after(rows, trial["by_id"], "OFF")
        if on_hits != on_n or off_hits != off_n:
            on_off_ok = False
        if trial["seed"] == 43:
            down_hits, down_n = label_after(rows, trial["by_id"], "DOWN")
            down_miss = (down_n - down_hits, down_n)
    if on_off_ok:
        notes.append("Both learned ON/OFF.")
    if down_miss and down_miss[0] == down_miss[1] and down_miss[1]:
        notes.append(f"Seed 43 missed all {down_miss[1]} volume-down requests.")
    elif down_miss and down_miss[0]:
        notes.append(f"Seed 43 missed {down_miss[0]} of {down_miss[1]} volume-down requests.")
    return notes


def show_replay_cases(recorded, rows):
    if not rows:
        return
    by_id = {row["id"]: row for row in rows if row["split"] == "eval"}
    flags = recorded["runs"][0]["by_id"]
    changed = next((key for key, pair in flags.items() if pair == [0, 1]), None)
    failed = next((key for key, pair in recorded["runs"][1]["by_id"].items() if pair[1] == 0), None)
    if changed and changed in by_id:
        row = by_id[changed]
        echo(f"Changed  {changed}  expected {row['target']}  before fail  after pass")
        echo(wrap(row["prompt"]))
    if failed and failed in by_id:
        row = by_id[failed]
        echo(f"Failure  {failed}  expected {row['target']}  seed 43 fail")
        echo(wrap(row["prompt"]))
        echo("Generated text is unavailable for this recorded example.")


def show_preview(card, *, details=False):
    echo()
    echo(f"{card.index} / 3   {card.meta['title']:<36} {card.meta['model_label']}")
    echo(f"Goal    {card.meta['goal']}")
    example = card.example or {}
    prompt = example.get("prompt", "")
    target = example.get("target", "")
    if details:
        echo("Input")
        echo(wrap(prompt))
        echo("Target")
        echo(wrap(target))
    else:
        shown = excerpt(prompt)
        if card.meta["preset_id"] == "orchestrator-tool-router-quick" and "Look up account a1." in prompt:
            shown = "Look up account a1."
        echo(f"Input   {shown}                         [training excerpt]")
        echo(f"Target  {excerpt(target, 88)}")
    echo(f"Score   {card.meta['score']}")
    echo(f"Data    {card.train_rows} train / {card.eval_rows} evaluation · {card.meta['provenance']} · Quick")
    echo(f"Cost    About {money(card.estimate)} offline · {card.preset.flavor} · {card.preset.minutes} min limit")
    echo(f"Use     {card.meta['use']}")
    echo("Keep    Private Hub adapter + dataset, local receipt and scored report")
    echo()
    echo("Enter  Get live quote     d  Details     b  Back     q  Quit")


def validate_configured_token(svc, *, announce=True):
    token, source = svc.auth.resolve_token()
    if not token:
        if announce:
            echo("Hugging Face: not connected. Put HF_TOKEN in the gitignored .env file, or paste a token when asked for a live quote.")
        return False
    status = svc.auth_status(compact=True)
    if status.authenticated:
        if announce:
            echo(f"Hugging Face: connected as {status.username} from {source}")
            if not status.jobs_available:
                echo("Jobs API is not available for this token.")
        return True
    if announce:
        echo("Configured Hugging Face token failed validation. Check .env or paste a new token when asked for a live quote.")
        for warning in status.warnings:
            echo(wrap(warning))
    return False


def ensure_token(svc):
    if validate_configured_token(svc, announce=False):
        return True
    echo("Hugging Face token needed for a live quote. Input is hidden.")
    try:
        entered = typer.prompt("Hugging Face token", hide_input=True).strip()
    except (typer.Abort, EOFError):
        raise Quit() from None
    try:
        svc.auth_set(entered, persist="memory", verify=True, compact=True)
    except Exception:
        echo("Connection failed. Check your fine-grained token and permissions.")
        return False
    echo("Connected for this session.")
    if confirm_yes("Save this token locally in .env for future sessions? [y/N]"):
        svc.auth_set(entered, persist="env", verify=True, compact=True)
        echo("Token saved locally in .env.")
    else:
        echo("This token stays in the current process. A separate terminal needs its own credential.")
    token, _ = svc.auth.resolve_token()
    return bool(token)


def check_model_access(svc, card):
    token, _ = svc.auth.resolve_token()
    if not token:
        return False, "Hugging Face token not configured."
    api = svc.auth.get_api(token)
    repo = card.profile.repo
    try:
        api.auth_check(repo, repo_type="model")
        api.whoami()
        return True, ""
    except Exception as exc:
        message = safe_error(svc, exc)
        if repo == LLAMA_REPO or card.profile.gated:
            return False, f"Cannot access {repo}. Accept the model terms at {LLAMA_CONSENT if repo == LLAMA_REPO else 'https://huggingface.co/' + repo}. {message}"
        return False, f"Cannot access {repo}. {message}"


def plan_ready(plan, preset_id):
    quote = plan.quote
    rate = quote.unit_cost_usd
    estimate = quote.estimated_max_usd
    problems = []
    if not quote.live:
        problems.append("Live pricing is unavailable. Offline estimates cannot authorize a launch.")
    if rate is None or not math.isfinite(rate) or rate <= 0:
        problems.append("Live hardware rate is missing or not a positive finite number.")
    if estimate is None or not math.isfinite(estimate) or estimate <= 0:
        problems.append("Live estimate is missing or not a positive finite number.")
    if not quote.within_budget:
        problems.append("Estimate exceeds the admission budget.")
    if not plan.manifest.get("owner"):
        problems.append("Verified account owner is missing.")
    if not plan.manifest.get("revision"):
        problems.append("Pinned model revision is missing.")
    if plan.preset_id != preset_id:
        problems.append("Plan preset does not match the selected job.")
    if not plan.plan_id:
        problems.append("Plan ID is missing.")
    return problems


def show_review(plan, card):
    revision = str(plan.manifest.get("revision") or "")
    echo()
    echo(f"Review one paid job                              @{plan.manifest.get('owner')}")
    echo(f"{plan.model_repo} @ {revision[:12]}                  {plan.preset_id}")
    echo(f"{plan.flavor} · {plan.minutes} min limit · {plan.train_rows} train / {plan.eval_rows} test")
    echo(f"Live compute estimate at timeout     USD {plan.quote.estimated_max_usd}")
    echo(f"Admission budget                     USD {plan.budget_usd}")
    echo("Actual billing may vary. This budget is not a provider billing cap.")
    echo("Private Hub dataset and adapter · local export after completion")
    echo(card.meta["use"])
    for warning in plan.warnings:
        echo(wrap(warning))
    echo()
    echo("Submit this paid job? [y/N]")


def fallback_commands(run_id):
    echo(f"uv run train jobs status {run_id}")
    echo(f"uv run train jobs logs {run_id} --follow")
    echo(f"uv run train jobs export {run_id}")
    echo(f"uv run train jobs evidence {run_id} --json")
    echo(f"Cancel separately: uv run train jobs cancel {run_id} --yes")
    echo("Resume later with uv run train test, then r")


def latest_log(svc, run_id):
    try:
        lines = svc.get_logs(run_id, tail=1)
        return lines[-1] if lines else ""
    except Exception:
        return ""


def track_run(svc, run):
    echo()
    echo(f"Tracking {run.run_id}                            {run.job_url or run.job_id or ''}")
    echo("Submitted > Queued > Running > Export > Verify")
    echo("Closing this terminal leaves the remote job running.")
    fallback_commands(run.run_id)
    started = time.time()
    delay = POLL_SECONDS
    failures = 0
    record = run
    while True:
        try:
            record = svc.get_run(run.run_id, refresh=True)
            failures = 0
            delay = POLL_SECONDS
        except Exception as exc:
            failures += 1
            echo(wrap(f"Status check failed: {safe_error(svc, exc)}"))
            if failures >= 5:
                echo("Retry later with uv run train test, then r. The remote job was not canceled.")
                return record
            delay = min(60, POLL_SECONDS * (2 ** (failures - 1)))
            time.sleep(delay)
            continue
        elapsed = int(time.time() - started)
        checked = time.strftime("%H:%M:%S")
        echo(f"{record.stage} · elapsed {elapsed // 60:02d}:{elapsed % 60:02d} wall time · last checked {checked}")
        message = latest_log(svc, record.run_id)
        if message:
            echo(f"Latest worker message    {message}")
        if record.stage.upper() in TERMINAL_STAGES:
            return record
        time.sleep(delay)


def row_lookup(card):
    return {row["id"]: row for row in card.rows}


def case_line(row, flags, row_id):
    pair = flags.get(row_id, [0, 0])
    target = row["target"] if row else ""
    return f"{row_id}  expected {excerpt(target, 60)}  before {'pass' if pair[0] else 'fail'}  after {'pass' if pair[1] else 'fail'}"


def subgroup_lines(card, flags):
    lines = []
    recipe = card.meta["recipe"]
    groups = {}
    for row in card.rows:
        if row["split"] != "eval" or row["id"] not in flags:
            continue
        key = None
        try:
            payload = json.loads(row["target"])
        except json.JSONDecodeError:
            payload = None
        if recipe == "tool-router" and isinstance(payload, dict):
            key = payload.get("action")
        elif recipe == "reconciliation" and isinstance(payload, dict):
            key = payload.get("decision")
        if not key:
            continue
        bucket = groups.setdefault(key, {"n": 0, "before": 0, "after": 0, "regressed": 0})
        before, after = flags[row["id"]]
        bucket["n"] += 1
        bucket["before"] += before
        bucket["after"] += after
        if before == 1 and after == 0:
            bucket["regressed"] += 1
    for name, bucket in groups.items():
        lines.append(
            f"{name}: {bucket['before']} → {bucket['after']} of {bucket['n']}"
            + (f" · {bucket['regressed']} previously correct cases regressed" if bucket["regressed"] else "")
        )
    return lines


def show_result(svc, card, run, report):
    flags = report["by_id"]
    n = report["n"]
    before = sum(pair[0] for pair in flags.values())
    after = sum(pair[1] for pair in flags.values())
    delta = after - before
    if delta > 0:
        headline = "more correct on this Quick set"
    elif delta < 0:
        headline = "fewer correct on this Quick set"
    else:
        headline = "unchanged on this Quick set"
    echo()
    echo(f"{card.meta['title']:<48} {run.run_id}")
    echo(headline)
    echo(f"Before {before}/{n}    After {after}/{n}    {delta:+d}  ({pp(report['gain'])} pp)")
    echo(f"{report['better']} improved · {report['tied']} tied · {report['worse']} regressed")
    lo, hi = report["interval"]
    echo(f"Paired 95% interval   {pp(lo)} to {pp(hi)} percentage points")
    if lo <= 0 <= hi:
        echo("No clear difference.")
    lookup = row_lookup(card)
    improved = next((key for key, pair in flags.items() if pair == [0, 1]), None)
    missed = next((key for key, pair in flags.items() if pair == [1, 0]), None)
    if missed is None:
        missed = next((key for key, pair in flags.items() if pair[1] == 0), None)
    if improved:
        echo(case_line(lookup.get(improved), flags, improved))
    if missed:
        echo(case_line(lookup.get(missed), flags, missed))
        echo("Flags show pass or fail only. They do not reconstruct the model's wording.")
    for line in subgroup_lines(card, flags):
        echo(line)
    echo(card.meta["inspect"])
    if after == n:
        echo("Ceiling result. More discriminating examples would be needed before expanding.")
    safety_groups = {"clarify", "refuse", "mismatch", "insufficient"}
    if any("regressed" in line and line.split(":")[0] in safety_groups for line in subgroup_lines(card, flags)):
        echo("Review the affected safety cases before expanding.")
    echo()
    echo("Quick check · Limited evidence. Locked evaluation has not run.")
    echo(f"Private adapter   {report['adapter_url']}")
    echo(f"Local report      {run.report_path}")
    echo()
    echo("Enter  Inspect examples    a  Artifacts    n  Next job    q  Finish")


def show_examples(card, report):
    flags = report["by_id"]
    lookup = row_lookup(card)
    echo()
    echo("Verified row outcomes. Generated text is shown only when present in the export.")
    shown = 0
    for row_id, pair in flags.items():
        row = lookup.get(row_id)
        echo(case_line(row, flags, row_id))
        if row:
            echo(wrap(row["prompt"]))
        shown += 1
        if shown >= 8:
            echo("Additional rows are in the local report.")
            break


def show_artifacts(card, run, report):
    echo()
    echo(f"Base revision     {report['manifest'].get('revision')}")
    if report.get("adapter_revision"):
        echo(f"Adapter commit    {report['adapter_revision']}")
    echo(f"Private dataset   {report['dataset_url']}")
    echo(f"Private adapter   {report['adapter_url']}")
    echo(f"Local adapter     {run.adapter_path}")
    echo(f"Receipt           {run.receipt_path}")
    echo(f"Report            {run.report_path}")
    echo(f"uv run train jobs evidence {run.run_id} --json")
    echo("Inference loads this adapter with the matching base model revision.")
    echo(card.meta["use"])


def show_finish(session):
    echo()
    echo("Session summary")
    for label, items in (
        ("Completed", session.completed),
        ("Attempted", session.attempted),
        ("Skipped", session.skipped),
        ("Blocked", session.blocked),
    ):
        if not items:
            continue
        echo(label)
        for item in items:
            echo(f"  {item}")
    echo("Estimates are not actual spend. Pilot evaluation stays in a separate workflow.")


def card_for_run(cards, run):
    for card in cards:
        if card.available and card.preset.id == run.preset_id:
            return card
    return None


def export_and_show(svc, cards, session, run):
    card = card_for_run(cards, run)
    if card is None:
        echo("This run is outside the approved Quick shortlist.")
        return None
    try:
        exported = svc.export_run(run.run_id)
        report = evidence(svc, run.run_id)
    except Exception as exc:
        echo("Training finished · evidence unavailable")
        echo(wrap(safe_error(svc, exc)))
        echo(f"Retry: uv run train jobs export {run.run_id}")
        session.attempted.append(f"{run.run_id} · evidence unavailable")
        return None
    session.completed.append(f"{run.run_id} · {card.meta['title']} · uv run train jobs evidence {run.run_id} --json")
    show_result(svc, card, exported, report)
    return card, exported, report


def recover_run(svc, cards, session, run):
    echo()
    echo(f"{run.run_id} · {run.stage} · {run.preset_id}")
    if not run.job_id:
        echo("Submission is uncertain. Reconcile provider labels before any retry.")
        echo("uv run train jobs list --sync")
        if not ensure_token(svc):
            return
        svc.list_runs(sync=True)
        run = svc.get_run(run.run_id, refresh=True)
        echo(f"After sync: {run.stage} · job {run.job_id or 'none'}")
        if not run.job_id:
            echo("No unique provider job matched. No new key was generated.")
            return
    stage = run.stage.upper()
    if stage not in TERMINAL_STAGES:
        if not ensure_token(svc):
            return
        if confirm_yes("Track this run? [y/N]"):
            run = track_run(svc, run)
            stage = run.stage.upper()
        else:
            if confirm_yes("Request cancellation? [y/N]"):
                run = svc.cancel_run(run.run_id)
                echo(f"{run.run_id} · provider status {run.stage}")
            return
    if stage == "COMPLETED":
        if not ensure_token(svc):
            return
        export_and_show(svc, cards, session, run)
        return
    echo(f"Run ended in {run.stage}. Inspect logs with uv run train jobs logs {run.run_id}")


def my_runs(svc, cards, session):
    runs = [run for run in svc.list_runs(limit=50) if run.preset_id in {item["preset_id"] for item in SHORTLIST}]
    if not runs:
        echo("No approved Quick runs recorded.")
        return
    echo()
    for index, run in enumerate(runs, 1):
        echo(f"{index}  {run.run_id} · {run.stage} · {run.preset_id}")
    echo("b  Back     q  Quit")
    answer = ask("Choose a run", help_text="Enter a run number, b to go back, or q to finish.")
    if not answer.isdigit() or not 1 <= int(answer) <= len(runs):
        echo("Invalid selection.")
        return
    recover_run(svc, cards, session, runs[int(answer) - 1])


def approve_and_run(svc, cards, session, card):
    session.attempted.append(card.meta["preset_id"])
    if not ensure_token(svc):
        session.blocked.append(card.meta["preset_id"])
        return None
    ok, message = check_model_access(svc, card)
    if not ok:
        echo(wrap(message))
        echo("Retry or go back. Other jobs remain available.")
        session.blocked.append(card.meta["preset_id"])
        return None
    try:
        plan = svc.plan_job(preset_id=card.preset.id)
    except Exception as exc:
        echo(wrap(safe_error(svc, exc)))
        echo("Fix the reported problem, then request a fresh quote.")
        session.blocked.append(card.meta["preset_id"])
        return None
    problems = plan_ready(plan, card.preset.id)
    if problems:
        for problem in problems:
            echo(problem)
        echo("Request a fresh quote after the problem is fixed. No job submitted.")
        session.blocked.append(card.meta["preset_id"])
        return None
    show_review(plan, card)
    if not confirm_yes("Submit this paid job? [y/N]"):
        echo("No job submitted.")
        session.skipped.append(card.meta["preset_id"])
        return None
    fresh = svc.plan_job(preset_id=card.preset.id)
    if fresh.plan_id != plan.plan_id or plan_ready(fresh, card.preset.id):
        echo("Plan inputs changed. Review a fresh quote. No job submitted.")
        session.skipped.append(card.meta["preset_id"])
        return None
    run = svc.submit_job(
        preset_id=card.preset.id,
        plan_id=plan.plan_id,
        idempotency_key=plan.plan_id,
        paid=True,
    )
    echo(f"Submitted {run.run_id}")
    done = track_run(svc, run)
    if done.stage.upper() != "COMPLETED":
        echo(f"{done.stage}. Inspect uv run train jobs logs {done.run_id}")
        return None
    return export_and_show(svc, cards, session, done)


def next_card(cards, current):
    start = current.index
    ordered = cards[start:] + cards[: start - 1]
    for card in ordered:
        if card.available:
            return card
    return None


def run(svc):
    if not is_terminal():
        raise ValueError("This command needs an interactive terminal.")
    validate_configured_token(svc)
    cards = resolve_cards(svc)
    session = Session()
    recorded, rows, replay_error = load_replay(svc)
    screen = "home"
    selected = None
    details = False
    expanded = False
    result_state = None
    try:
        while True:
            try:
                if screen == "home":
                    show_home(svc, cards, recorded, rows, replay_error, expanded=expanded)
                    answer = ask(
                        "Choose a job",
                        help_text="Enter 1, 2 or 3 to preview. Enter expands the recorded example. r opens My runs. q finishes.",
                    )
                    expanded = False
                    if answer == "":
                        screen = "example"
                    elif answer.casefold() == "r":
                        screen = "runs"
                    elif answer in {"1", "2", "3"}:
                        card = cards[int(answer) - 1]
                        if not card.available:
                            echo("That choice is unavailable. Pick another job.")
                            continue
                        selected = card
                        details = False
                        screen = "preview"
                    else:
                        echo("Invalid selection.")
                elif screen == "example":
                    show_home(svc, cards, recorded, rows, replay_error, expanded=True)
                    expanded = False
                    screen = "home"
                    ask("Enter to return", help_text="Enter returns home. q finishes.")
                elif screen == "runs":
                    my_runs(svc, cards, session)
                    screen = "home"
                elif screen == "preview":
                    show_preview(selected, details=details)
                    answer = ask(
                        "Preview",
                        help_text="Enter requests a live quote. d expands details. b returns home. q finishes.",
                    )
                    if answer == "":
                        result_state = approve_and_run(svc, cards, session, selected)
                        screen = "result" if result_state else "preview"
                    elif answer.casefold() == "d":
                        details = not details
                    else:
                        echo("Invalid selection.")
                elif screen == "result":
                    card, exported, report = result_state
                    answer = ask(
                        "Result",
                        help_text="Enter inspects examples. a shows artifacts. n opens the next preview. q finishes.",
                    )
                    if answer == "":
                        show_examples(card, report)
                    elif answer.casefold() == "a":
                        show_artifacts(card, exported, report)
                    elif answer.casefold() == "n":
                        nxt = next_card(cards, card)
                        if nxt is None:
                            echo("No other approved Quick job is available.")
                        else:
                            selected = nxt
                            details = False
                            screen = "preview"
                    else:
                        echo("Invalid selection.")
            except Back:
                if screen in {"preview", "runs", "example", "result"}:
                    screen = "home"
                    details = False
                else:
                    raise Quit()
    except Quit:
        show_finish(session)
        echo("Finished. Remote jobs continue until canceled.")
