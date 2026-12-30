"""Local, per-run investment ledger. Never silently promote an estimate to a bill."""

import math
import time

from model_training.cli.specialize.results import review

from .catalog import identify
from .storage import directory, read, write
from .verify import saved


def calculate(inputs, locked):
    result = {
        "inputs": inputs,
        "investment_usd": None,
        "reported_net_usd": None,
        "reported_roi_pct": None,
        "forecast": None,
    }
    if "billed" in inputs:
        cost = inputs["billed"] + inputs.get("other_cost", 0)
        result["investment_usd"] = round(cost, 6)
        if "realized" in inputs:
            net = inputs["realized"] - cost
            result.update(
                reported_net_usd=round(net, 6),
                reported_roi_pct=round(100 * net / cost, 2) if cost else None,
            )
    if not locked or locked["decision"] != "passed" or locked["exploratory"]:
        result["status"] = "No qualifying held-out gain"
        return result
    result["status"] = "Held-out gain passed. Financial value requires operating data."
    if "volume" in inputs and "per_correct" in inputs:
        gain = locked["gain"]
        volume = inputs["volume"]
        unit = gain * inputs["per_correct"] - inputs.get("extra_per_case", 0)
        cost = result["investment_usd"]
        result["forecast"] = {
            "additional_correct": round(volume * gain, 2),
            "additional_correct_interval": [
                round(volume * x, 2) for x in locked["interval"]
            ],
            "contribution_usd": round(unit * volume, 6),
            "net_usd": round(unit * volume - cost, 6) if cost is not None else None,
            "cost_per_additional_correct_usd": round(
                (cost + inputs.get("extra_per_case", 0) * volume) / (gain * volume), 6
            )
            if cost is not None
            else None,
            "net_interval_usd": [
                round(
                    (x * inputs["per_correct"] - inputs.get("extra_per_case", 0))
                    * volume
                    - cost,
                    6,
                )
                for x in locked["interval"]
            ]
            if cost is not None
            else None,
            "break_even_cases": math.ceil(cost / unit)
            if unit > 0 and cost is not None
            else None,
        }
    return result


def ledger(svc, record, **changes):
    identify(record)
    path = directory(svc, record) / "investment.json"
    log = read(path) if path.exists() else []
    if log and log[-1]["run"] != record.run_id:
        raise ValueError("Ledger run mismatch.")
    inputs = dict(log[-1]["inputs"]) if log else {}
    changes = {k: v for k, v in changes.items() if v is not None}
    for key, value in changes.items():
        if (
            not math.isfinite(value)
            or abs(value) > 1e12
            or (key != "realized" and value < 0)
            or (key == "volume" and value == 0)
        ):
            raise ValueError("Use finite nonnegative amounts and positive volume.")
    inputs.update(changes)
    if changes:
        log.append(
            {"run": record.run_id, "updated_at": int(time.time()), "inputs": inputs}
        )
        write(path, log)
    return inputs


def value(svc, record, **changes):
    if record.report_path:
        review(svc, record.run_id)
    locked = saved(svc, record)
    return dict(
        run_id=record.run_id,
        quote_usd=record.estimated_max_compute_usd,
        **calculate(ledger(svc, record, **changes), locked),
    )


def task_rollup(svc, task_key=None):
    """Aggregate all attempts for a task/version, including failed jobs.

    Actual invoices stay separate from estimates; unknown amounts stay None.
    """
    items = []
    for record in svc.list_runs(limit=-1):
        try:
            task, tier = identify(record)
        except ValueError:
            continue
        if task_key and task.key != task_key:
            continue
        inputs = ledger(svc, record)
        items.append({
            "run_id": record.run_id,
            "task": task.key,
            "model": record.model_repo,
            "tier": tier,
            "stage": record.stage,
            "data_sha256": record.config.get("manifest", {}).get("data_sha256"),
            "quote_usd": record.estimated_max_compute_usd,
            "billed_usd": inputs.get("billed"),
            "other_cost_usd": inputs.get("other_cost"),
            "realized_usd": inputs.get("realized"),
            "investment_usd": calculate(inputs, None)["investment_usd"],
            "init_adapter": record.config.get("manifest", {}).get("init_adapter"),
        })
    known = [r for r in items if r["investment_usd"] is not None]
    return {
        "task": task_key,
        "attempts": len(items),
        "completed": sum(r["stage"].upper() == "COMPLETED" for r in items),
        "failed": sum(r["stage"].upper() in {"FAILED", "ERROR", "TIMEOUT"} for r in items),
        "canceled": sum(r["stage"].upper() in {"CANCELED", "CANCELLED", "DELETED"} for r in items),
        "missing_bills": sum(r["billed_usd"] is None for r in items),
        "investment_usd": round(sum(r["investment_usd"] for r in known), 6) if known else None,
        "realized_usd": round(
            sum(r["realized_usd"] for r in known if r["realized_usd"] is not None), 6
        ) if any(r["realized_usd"] is not None for r in known) else None,
        "runs": items,
    }


def history(svc, sync=False):
    items = []
    for record in svc.list_runs(sync=sync, limit=-1):
        try:
            task, tier = identify(record)
        except ValueError:
            continue
        inputs = ledger(svc, record)
        items.append(
            {
                "run_id": record.run_id,
                "task": task.key,
                "model": record.model_repo,
                "tier": tier,
                "stage": record.stage,
                "quote_usd": record.estimated_max_compute_usd,
                "billed_usd": inputs.get("billed"),
                "investment_usd": calculate(inputs, None)["investment_usd"],
                "realized_usd": inputs.get("realized"),
                "created_at": record.created_at,
            }
        )
    reconciled = [
        r
        for r in items
        if r["investment_usd"] is not None and r["realized_usd"] is not None
    ]
    return {
        "runs": items,
        "reconciled_runs": len(reconciled),
        "reconciled_net_usd": round(
            sum(r["realized_usd"] - r["investment_usd"] for r in reconciled), 6
        )
        if reconciled
        else None,
        "recorded_investment_usd": round(
            sum(r["investment_usd"] or 0 for r in items), 6
        ),
        "missing_bills": sum(r["billed_usd"] is None for r in items),
    }
