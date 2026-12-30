"""Task-specific evaluator adapters for finetune verification.

Each adapter exposes the same small interface used by ``verify``:

- ``prepare(svc, task, expected)`` -> opaque prepared state
- ``selection_rows(prepared)`` -> rows used for prompted-baseline selection
- ``locked_rows(prepared)`` -> rows used for the locked comparison
- ``select(prepared, outputs)`` -> baseline-selection record
- ``score(prepared, outputs, selection)`` -> (summary, flags)
- ``contract_extras(task)`` -> fields bound into the pre-training contract
"""

from . import grounded, locked, portfolio_adapter


def for_task(task):
    if task.evaluator == "locked":
        return locked
    if task.evaluator == "grounded":
        return grounded
    if task.evaluator in ("portfolio", "portfolio_code"):
        return portfolio_adapter
    raise ValueError(f"Unknown evaluator for task '{task.key}'.")


__all__ = ["for_task"]