"""Provider boundaries shared by direct commands and interactive menus."""

import json
import math
import re
import select
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import typer
from httpx import HTTPError
from huggingface_hub.utils import (
    are_progress_bars_disabled,
    disable_progress_bars,
    enable_progress_bars,
)

from model_training.backends.hf_jobs import TERMINAL_STAGES
from model_training.cli.recommended import plan_ready
from model_training.cli.specialize.results import review
from model_training.cli.specialize.views import say

from .catalog import describe, identify
from .storage import fingerprint, write
from .verify import check_machine, contract, frozen, saved

PROVIDER_ERRORS = (OSError, ValueError, KeyError, RuntimeError, HTTPError)


@contextmanager
def quiet_transfer():
    disabled = are_progress_bars_disabled()
    if not disabled:
        disable_progress_bars()
    try:
        yield
    finally:
        if not disabled:
            enable_progress_bars()


def tty():
    return sys.stdin.isatty() and sys.stdout.isatty()


def confirm(question):
    if not tty():
        raise PermissionError("Use an interactive terminal for this operation.")
    return typer.confirm(question, default=False)


def access(svc, interactive=True):
    try:
        if not svc.auth.resolve_token()[0] and interactive and tty():
            svc.auth_set(
                typer.prompt(
                    "Hugging Face token (session only)", hide_input=True
                ).strip(),
                persist="memory",
                verify=True,
                compact=True,
            )
        status = svc.auth_status(compact=True)
    except (typer.Abort, KeyboardInterrupt):
        raise
    except PROVIDER_ERRORS:
        raise PermissionError(
            "Authentication failed. Check your Hugging Face account."
        ) from None
    if not status.authenticated:
        raise PermissionError(
            "Configure HF_TOKEN in the private .env or connect interactively."
        )
    return status.username


def quote(svc, task, tier, budget, interactive=True, *, model=None, init_adapter=None, mix=None, seed=42):
    if mix is not None and (task.key != "lecture-advisor" or tier != "pilot" or init_adapter):
        raise ValueError("--mix requires a fresh lecture-advisor Pilot.")
    card = describe(svc, task, tier, model=model)
    if card.get("capability") == "evaluate":
        raise PermissionError(
            f"{card['model']} is evaluation-only. Use `finetune evaluate {task.key} --model {card['model']}`."
        )
    if budget is not None and (
        not math.isfinite(budget) or not 0 < budget <= card["budget"]
    ):
        raise ValueError(f"Budget must be positive and at most USD {card['budget']}.")
    if tier == "pilot" and task.evaluator in ("locked", "portfolio", "portfolio_code"):
        frozen(svc, task, card["data_sha256"])
    if task.evaluator == "grounded" and mix is None:
        from .corpus import check as corpus_check

        corpus = corpus_check(svc, task)
        expected_hash = (
            corpus["quick_rows_sha256"] if tier == "quick" else corpus["pilot_rows_sha256"]
        )
        if expected_hash != card["data_sha256"]:
            raise PermissionError(
                "Lecture-advisor rows differ from the frozen corpus. "
                "Run `uv run train stanford build --json`."
            )
    owner = access(svc, interactive)
    try:
        plan = svc.plan_job(
            preset_id=card["preset"],
            budget_usd=budget,
            model_id=card["model"],
            lecture_mix=mix,
            seed=seed,
        )
    except ValueError as exc:
        raise PermissionError(
            f"{exc} Check https://huggingface.co/{card['repo']}"
        ) from None
    if init_adapter:
        from model_training.cli.finetune.warmstart import resolve_init_adapter

        plan = resolve_init_adapter(svc, plan, init_adapter)
    problems = plan_ready(plan, card["preset"])
    study = plan.manifest["settings"].get("lecture_study")
    if mix is not None and (not study or study["spec"]["source"] != mix):
        problems.append("Rehearsal source mismatch.")
    if (
        plan.manifest.get("owner") != owner
        or plan.model_repo != card["repo"]
        or (study["pilot_sha256"] if study else plan.data_sha256) != card["data_sha256"]
        or not re.fullmatch("[a-f0-9]{40}", plan.manifest.get("revision") or "")
    ):
        problems.append("Account, model or data drift. Check access and revision.")
    if problems:
        raise PermissionError(" ".join(problems))
    return plan


def display_quote(plan):
    say(f"\nLIVE QUOTE   {plan.preset_id} · {plan.model_repo}")
    say(f"Private model + dataset · @{plan.manifest['owner']} / mt-{plan.recipe}-…")
    say(f"Revision   {plan.manifest['revision']}")
    say(f"Training   {plan.train_rows} rows · {plan.eval_rows} evaluation · {plan.epochs} epochs · seed {plan.manifest['settings']['seed']}")
    say(
        f"{plan.flavor} · ${plan.quote.unit_cost_usd * 60:.4f}/h · {plan.minutes} min timeout"
    )
    say(
        f"At timeout   ${plan.quote.estimated_max_usd:.6f} · admission budget ${plan.budget_usd:.2f}"
    )
    say("Estimate only. Actual charges and local evaluation costs are separate.")
    if plan.recipe == "lecture-advisor" and plan.preset_id.endswith("-pilot"):
        say("Draft diagnostic · repeated abstention template. Check natural follow-ups before scaling.")
        say("Locked verification requires 1,350 local generations · CC BY-NC-SA 4.0")
    if study := plan.manifest["settings"].get("lecture_study"):
        spec = study["spec"]
        say(f"Research mix · {study['examples']} substitutions from {spec['repo']} · {spec['upstream'] or 'train'}")
        say(f"Tokens per epoch [all, supervised] · {study['control_tokens']} → {study['mixed_tokens']}")
        say(f"Public tokens · {study['public_tokens']} · {spec['license']}")
        say("CC BY-NC-SA lecture material · private noncommercial research only")
    say(f"Data    {plan.data_sha256}")
    say(f"Worker  {plan.manifest['worker_sha256']}")
    say(f"Plan    {plan.plan_id}")


def launch(svc, task, tier, budget, *, model=None, init_adapter=None, mix=None, seed=42):
    if not tty():
        raise PermissionError(
            "Paid launches require a terminal. Use finetune quote instead."
        )
    plan = quote(svc, task, tier, budget, model=model, init_adapter=init_adapter, mix=mix, seed=seed)
    freeze = contract(task, plan.manifest, plan.plan_id) if tier == "pilot" else None
    display_quote(plan)
    if freeze is not None:
        say(f"Evaluation contract  {fingerprint(freeze)}")
    prior = svc.store.find_by_idempotency_key(plan.plan_id)
    if prior:
        if not prior.job_id:
            raise RuntimeError(
                "Unconfirmed submission. Check uv run finetune runs --sync and the Jobs dashboard."
            )
        say(f"Existing plan · {prior.run_id}. No new submission.")
        return prior
    if tier == "pilot" and not check_machine(svc, plan, confirm):
        return None
    if not confirm("Submit this paid training job?"):
        return None
    fresh = quote(svc, task, tier, budget, model=model, init_adapter=init_adapter, mix=mix, seed=seed)
    if (
        fresh.plan_id != plan.plan_id
        or fresh.manifest != plan.manifest
        or fresh.quote != plan.quote
        or (freeze is not None and contract(task, fresh.manifest, fresh.plan_id) != freeze)
    ):
        raise PermissionError("Plan changed. Review a new quote. No job submitted.")
    if tier == "pilot":
        write(svc.store.runs_dir / "finetune-plans" / (plan.plan_id + ".json"), freeze)
    say("Rechecking paid plan and staging private artifacts…")
    try:
        with quiet_transfer():
            run = svc.submit_job(
                preset_id=plan.preset_id,
                budget_usd=budget,
                plan_id=plan.plan_id,
                idempotency_key=plan.plan_id,
                init_adapter=init_adapter,
                lecture_mix=mix,
                seed=seed,
                paid=True,
            )
    except PROVIDER_ERRORS:
        raise RuntimeError(
            "Submission failed or uncertain. Run uv run finetune runs --sync before retrying."
        ) from None
    say(f"Submitted {run.run_id}   {run.job_url or run.job_id}")
    say(f"Resume   uv run finetune watch {run.run_id}")
    return run


def local(svc, key):
    record = svc.get_run(key, refresh=False)
    identify(record)
    return record


def remote(svc, key, interactive=True):
    record = local(svc, key)
    if not record.job_id:
        raise RuntimeError(
            "Missing job ID. Reconcile with uv run finetune runs --sync."
        )
    if access(svc, interactive) != record.config["manifest"]["owner"]:
        raise PermissionError("Switch to the account on the original receipt.")
    return record


def cancel(svc, key):
    record = remote(svc, key)
    current = svc.get_run(record.run_id)
    if current.stage.upper() in TERMINAL_STAGES:
        say(current.stage)
        return
    say(
        f"{record.run_id} · {record.config['manifest']['owner']} · {record.job_id} · {current.stage}"
    )
    if confirm("Request cancellation?"):
        fresh = svc.get_run(record.run_id)
        if fresh.job_id != current.job_id:
            raise RuntimeError("Job changed. Review status again.")
        if fresh.stage.upper() not in TERMINAL_STAGES:
            fresh = svc.cancel_run(record.run_id)
        say(f"Provider state · {fresh.stage}. Monitor until terminal.")


def logs(svc, key, tail, follow):
    record = remote(svc, key)
    lines = (
        svc.stream_logs(record.run_id)
        if follow
        else svc.get_logs(record.run_id, tail=tail)
    )
    for line in lines:
        say(line)


def wait_input(seconds):
    if tty():
        try:
            if select.select([sys.stdin], [], [], seconds)[0]:
                return input().strip().lower()
            return ""
        except (OSError, ValueError):
            pass
    time.sleep(seconds)
    return ""


def watch(svc, key):
    remote(svc, key)
    say(
        "L logs · D detach · C cancel · press Enter after a key. Ctrl-C leaves the remote job running."
    )
    started = time.monotonic()
    failures = 0
    last = None
    while True:
        try:
            record = svc.get_run(key)
            failures = 0
        except PROVIDER_ERRORS:
            failures += 1
            if failures > 3:
                raise RuntimeError(
                    f"Status unavailable. Resume with uv run finetune watch {key}"
                ) from None
            say("Retrying provider status…")
            time.sleep(2**failures)
            continue
        stage = record.stage.upper()
        if last != stage or tty():
            line = f"{stage} · {int(time.monotonic() - started)}s · {time.strftime('%H:%M:%S')}"
            if tty():
                typer.echo("\r" + line.ljust(38), nl=stage in TERMINAL_STAGES)
            else:
                say(line)
            last = stage
        if stage in TERMINAL_STAGES:
            if stage != "COMPLETED":
                raise RuntimeError(f"{stage}. Check uv run finetune logs {key}")
            return record
        action = wait_input(15)
        if action:
            say()
        if action == "d":
            say(f"Detached · uv run finetune watch {key}")
            return None
        if action == "l":
            logs(svc, key, 10, False)
        if action == "c":
            cancel(svc, key)


def result(svc, key, export=False, interactive=True):
    record = local(svc, key)
    if export and (not record.report_path or not Path(record.report_path).is_file()):
        remote(svc, key, interactive)
        try:
            with quiet_transfer():
                record = svc.export_run(record.run_id)
        except PROVIDER_ERRORS:
            raise RuntimeError(
                f"Export unavailable. After completion retry uv run finetune export {record.run_id}"
            ) from None
    data = review(svc, record.run_id)
    task, tier = identify(record)
    data.update(
        task=task.key,
        tier=tier,
        quote_usd=record.estimated_max_compute_usd,
        verification=saved(svc, record),
    )
    if task.key == "clauses" and data["examples_verified"]:
        for name in ("present", "absent"):
            cases = [
                c
                for c in data["cases"]
                if bool(json.loads(c["reference"])["quotes"]) == (name == "present")
            ]
            data["groups"][name] = {
                "n": len(cases),
                "before": sum(c["before"] for c in cases),
                "after": sum(c["after"] for c in cases),
            }
    return data
