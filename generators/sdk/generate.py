"""Seeded generator for api-snippets / SDK (REAL v1.3.1 contract, python metric).

Generates versioned mock SDK request-builder functions covering:
- cursor, page, and offset pagination
- snake_case vs camelCase field mapping
- typed filters & bounds validation (ValueError on invalid input)
- v1 vs v2 endpoint/parameter differences
Runs diagnostic AST parse + in-process execution of REFERENCE code only (never model output).
Containerized functional grading is marked inconclusive on this box (no Docker).
"""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from generators.common.io import sanitize_repo_row, write_jsonl, write_manifest
from generators.common.paraphrase import SplitBank
from generators.common.rng import SCALE_PRESETS, make_faker, make_rng

RESOURCES_BY_SPLIT = {
    "train": ("invoices", "customers", "subscriptions", "payouts", "disputes", "refunds", "ledgers", "webhooks"),
    "selection": ("settlements", "transfers", "credit_notes", "tax_rates"),
    "challenge": ("mandates", "chargebacks", "treasury_accounts", "issuing_cards"),
}

PATTERNS = (
    "cursor_paginated",
    "page_paginated_camel",
    "offset_limit_validated",
    "required_id_v1",
    "required_id_v2_expand",
    "typed_filter_status",
    "amount_range_filter",
    "date_window_filter",
)

SYS_FRAME = SplitBank(
    train=(
        "Write only a Python function named {fn} (no imports, no API calls) matching this synthetic SDK contract.",
        "Implement only the pure Python request-builder function {fn} per the SDK spec below. Do not perform network I/O.",
        "Return valid Python defining only {fn} according to the versioned SDK request contract below.",
    ),
    selection=(
        "Define only the Python function {fn} building the exact request dictionary specified below. No network calls.",
        "Pure Python SDK builder task: emit only def {fn}(...) matching the contract.",
    ),
    challenge=(
        "Versioned SDK request spec: output only the Python function {fn} with exact validation and field mapping. No API call.",
        "Write strictly the Python function {fn} implementing the contract below without external imports or I/O.",
    ),
)


def build_sdk_case(pattern: str, resource: str, idx: int, split: str, rng) -> tuple[str, str, dict]:
    fn = f"build_{resource}_{pattern[:6]}_{idx:04d}"
    api_ver = rng.choice(["v1", "v2"])

    if pattern == "cursor_paginated":
        spec_txt = (
            f"Function {fn}(cursor, limit=50): validate that limit is an int between 1 and 100 "
            f"(else raise ValueError). Return a dict with 'version': '{api_ver}', 'resource': '{resource}', "
            f"'params': {{'cursor': cursor, 'limit': limit}} (omit 'cursor' if cursor is None)."
        )
        code = (
            f"def {fn}(cursor, limit=50):\n"
            f"    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1 or limit > 100:\n"
            f"        raise ValueError('limit out of range')\n"
            f"    params = {{'limit': limit}}\n"
            f"    if cursor is not None:\n"
            f"        params['cursor'] = cursor\n"
            f"    return {{'version': '{api_ver}', 'resource': '{resource}', 'params': params}}"
        )
        test_spec = {
            "fn": fn,
            "valid": [{"args": ["cur_abc", 25], "expect": {"version": api_ver, "resource": resource, "params": {"limit": 25, "cursor": "cur_abc"}}},
                      {"args": [None, 50], "expect": {"version": api_ver, "resource": resource, "params": {"limit": 50}}}],
            "invalid": [{"args": ["c1", 0]}, {"args": ["c1", 101]}],
        }
    elif pattern == "page_paginated_camel":
        spec_txt = (
            f"Function {fn}(page, page_size=20): require page >= 1 and 1 <= page_size <= 200 (else raise ValueError). "
            f"Map to camelCase keys 'pageNumber' and 'pageSize' inside 'query', with 'resource': '{resource}', 'apiVersion': '{api_ver}'."
        )
        code = (
            f"def {fn}(page, page_size=20):\n"
            f"    if not isinstance(page, int) or page < 1 or not isinstance(page_size, int) or page_size < 1 or page_size > 200:\n"
            f"        raise ValueError('invalid pagination')\n"
            f"    return {{'apiVersion': '{api_ver}', 'resource': '{resource}', 'query': {{'pageNumber': page, 'pageSize': page_size}}}}"
        )
        test_spec = {
            "fn": fn,
            "valid": [{"args": [2, 25], "expect": {"apiVersion": api_ver, "resource": resource, "query": {"pageNumber": 2, "pageSize": 25}}}],
            "invalid": [{"args": [0, 20]}, {"args": [1, 500]}],
        }
    elif pattern == "offset_limit_validated":
        spec_txt = (
            f"Function {fn}(offset=0, limit=25): reject negative offset or limit outside 1..500 with ValueError. "
            f"Return {{'endpoint': '/{api_ver}/{resource}', 'offset': offset, 'limit': limit}}."
        )
        code = (
            f"def {fn}(offset=0, limit=25):\n"
            f"    if offset < 0 or limit < 1 or limit > 500:\n"
            f"        raise ValueError('invalid offset or limit')\n"
            f"    return {{'endpoint': '/{api_ver}/{resource}', 'offset': offset, 'limit': limit}}"
        )
        test_spec = {
            "fn": fn,
            "valid": [{"args": [10, 50], "expect": {"endpoint": f"/{api_ver}/{resource}", "offset": 10, "limit": 50}}],
            "invalid": [{"args": [-1, 10]}, {"args": [0, 0]}],
        }
    elif pattern == "required_id_v1":
        spec_txt = (
            f"Function {fn}(item_id): reject empty/non-string item_id with ValueError; otherwise strip whitespace and "
            f"return {{'method': 'GET', 'path': '/v1/{resource}/' + item_id.strip(), 'id': item_id.strip()}}."
        )
        code = (
            f"def {fn}(item_id):\n"
            f"    if not isinstance(item_id, str) or not item_id.strip():\n"
            f"        raise ValueError('missing item_id')\n"
            f"    clean = item_id.strip()\n"
            f"    return {{'method': 'GET', 'path': '/v1/{resource}/' + clean, 'id': clean}}"
        )
        test_spec = {
            "fn": fn,
            "valid": [{"args": ["  obj_42 "], "expect": {"method": "GET", "path": f"/v1/{resource}/obj_42", "id": "obj_42"}}],
            "invalid": [{"args": [""]}, {"args": ["   "]}],
        }
    elif pattern == "required_id_v2_expand":
        spec_txt = (
            f"Function {fn}(item_id, expand=None): require non-empty string item_id (else ValueError). "
            f"Return {{'method': 'GET', 'path': '/v2/{resource}/' + item_id, 'expand': list(expand) if expand else []}}."
        )
        code = (
            f"def {fn}(item_id, expand=None):\n"
            f"    if not isinstance(item_id, str) or not item_id:\n"
            f"        raise ValueError('item_id required')\n"
            f"    return {{'method': 'GET', 'path': '/v2/{resource}/' + item_id, 'expand': list(expand) if expand else []}}"
        )
        test_spec = {
            "fn": fn,
            "valid": [{"args": ["id_9", ["customer"]], "expect": {"method": "GET", "path": f"/v2/{resource}/id_9", "expand": ["customer"]}}],
            "invalid": [{"args": [""]}],
        }
    elif pattern == "typed_filter_status":
        allowed = ("open", "paid", "void", "draft")
        spec_txt = (
            f"Function {fn}(status, currency='USD'): validate status is in {list(allowed)} (else raise ValueError). "
            f"Normalize currency to uppercase. Return {{'resource': '{resource}', 'filter': {{'status': status, 'currency': currency.upper()}}}}."
        )
        code = (
            f"def {fn}(status, currency='USD'):\n"
            f"    if status not in ('open', 'paid', 'void', 'draft'):\n"
            f"        raise ValueError('unsupported status')\n"
            f"    return {{'resource': '{resource}', 'filter': {{'status': status, 'currency': currency.upper()}}}}"
        )
        test_spec = {
            "fn": fn,
            "valid": [{"args": ["paid", "eur"], "expect": {"resource": resource, "filter": {"status": "paid", "currency": "EUR"}}}],
            "invalid": [{"args": ["unknown", "USD"]}],
        }
    elif pattern == "amount_range_filter":
        spec_txt = (
            f"Function {fn}(min_minor, max_minor): require integers with 0 <= min_minor <= max_minor (else ValueError). "
            f"Return {{'resource': '{resource}', 'amountRange': {{'minMinor': min_minor, 'maxMinor': max_minor}}}}."
        )
        code = (
            f"def {fn}(min_minor, max_minor):\n"
            f"    if not isinstance(min_minor, int) or not isinstance(max_minor, int) or min_minor < 0 or min_minor > max_minor:\n"
            f"        raise ValueError('invalid range')\n"
            f"    return {{'resource': '{resource}', 'amountRange': {{'minMinor': min_minor, 'maxMinor': max_minor}}}}"
        )
        test_spec = {
            "fn": fn,
            "valid": [{"args": [100, 5000], "expect": {"resource": resource, "amountRange": {"minMinor": 100, "maxMinor": 5000}}}],
            "invalid": [{"args": [500, 100]}, {"args": [-1, 10]}],
        }
    else:  # date_window_filter
        spec_txt = (
            f"Function {fn}(start_date, end_date): require non-empty strings with start_date <= end_date (else ValueError). "
            f"Return {{'resource': '{resource}', 'window': {{'from': start_date, 'to': end_date}}}}."
        )
        code = (
            f"def {fn}(start_date, end_date):\n"
            f"    if not start_date or not end_date or start_date > end_date:\n"
            f"        raise ValueError('invalid window')\n"
            f"    return {{'resource': '{resource}', 'window': {{'from': start_date, 'to': end_date}}}}"
        )
        test_spec = {
            "fn": fn,
            "valid": [{"args": ["2026-01-01", "2026-01-31"], "expect": {"resource": resource, "window": {"from": "2026-01-01", "to": "2026-01-31"}}}],
            "invalid": [{"args": ["2026-02-01", "2026-01-01"]}],
        }

    prompt = f"{SYS_FRAME.pick(split, rng).format(fn=fn)}\n{spec_txt}"
    return prompt, code, test_spec


def diagnostic_check_reference(code: str, test_spec: dict) -> bool:
    """AST parse + execute ONLY generator-built reference code against its mock test spec."""
    ast.parse(code)
    ns: dict = {}
    exec(compile(code, "<sdk-ref>", "exec"), {"__builtins__": {"isinstance": isinstance, "int": int, "bool": bool, "str": str, "list": list, "ValueError": ValueError}}, ns)
    fn = ns[test_spec["fn"]]
    for case in test_spec["valid"]:
        if fn(*case["args"]) != case["expect"]:
            return False
    for case in test_spec["invalid"]:
        raised = False
        try:
            fn(*case["args"])
        except ValueError:
            raised = True
        if not raised:
            return False
    return True


def generate(master_seed: int, scale: str, out_dir: Path) -> dict:
    counts_cfg = SCALE_PRESETS[scale]
    records, train_eval, challenge, sidecars = [], [], [], []
    train_groups, challenge_groups = {}, {}
    seen_prompts: set[str] = set()
    cov_cells: set[tuple[str, str]] = set()
    checked_ok = 0

    for split_name in ("train", "selection", "challenge"):
        target_n = counts_cfg[split_name]
        resources = RESOURCES_BY_SPLIT[split_name]
        repo_split = "train" if split_name == "train" else "eval"
        produced = 0
        attempt = 0

        while produced < target_n and attempt < target_n * 5:
            attempt += 1
            resource = resources[(attempt - 1) % len(resources)]
            pattern = PATTERNS[((attempt - 1) // len(resources)) % len(PATTERNS)]
            family = f"{split_name}-{resource}-{pattern}"
            rng = make_rng(master_seed, "api_snippets", split_name, family, attempt)

            prompt, code, test_spec = build_sdk_case(pattern, resource, produced, split_name, rng)
            pkey = " ".join(prompt.casefold().split())
            if pkey in seen_prompts:
                continue
            if not diagnostic_check_reference(code, test_spec):
                continue

            checked_ok += 1
            seen_prompts.add(pkey)
            cov_cells.add((split_name, pattern))
            row_id = f"syn-sdk-{split_name}-{produced:05d}"
            repo_row = sanitize_repo_row({"id": row_id, "split": repo_split, "prompt": prompt, "target": code})
            grp = {"family": family, "groups": [pattern, resource]}

            records.append({
                "id": row_id, "split": split_name, "family": family, "resource": resource,
                "pattern": pattern, "test_spec": test_spec, "synthetic": True, "row": repo_row,
            })
            sidecars.append({
                "id": row_id, "split": split_name, "family": family, "group": pattern,
                "safety_group": "input_validation", "synthetic": True,
            })
            if split_name in ("train", "selection"):
                train_eval.append(repo_row)
                train_groups[row_id] = grp
            else:
                challenge.append(repo_row)
                challenge_groups[row_id] = grp
            produced += 1

    out_dir.mkdir(parents=True, exist_ok=True)
    f_records = write_jsonl(out_dir / "records.jsonl", records)
    f_te = write_jsonl(out_dir / "train_eval.jsonl", train_eval)
    f_ch = write_jsonl(out_dir / "challenge.jsonl", challenge)
    f_sc = write_jsonl(out_dir / "sidecar.jsonl", sidecars)
    f_samp = write_jsonl(out_dir / "sample_20.jsonl", train_eval[:10] + challenge[:10])
    f_tg = out_dir / "training-groups.json"
    f_cg = out_dir / "challenge-groups.json"
    f_tg.write_text(json.dumps(train_groups, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    f_cg.write_text(json.dumps(challenge_groups, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    fam_counts = {s: len({sc["family"] for sc in sidecars if sc["split"] == s}) for s in ("train", "selection", "challenge")}
    write_manifest(
        out_dir,
        task="api_snippets",
        master_seed=master_seed,
        scale=scale,
        contract_source="v1.3.1-real",
        provisional=False,
        files={
            "records": f_records, "train_eval": f_te, "challenge": f_ch,
            "sidecar": f_sc, "sample_20": f_samp,
            "training_groups": f_tg, "challenge_groups": f_cg,
        },
        counts={"train": sum(1 for r in train_eval if r["split"] == "train"), "selection": sum(1 for r in train_eval if r["split"] == "eval"), "challenge": len(challenge)},
        family_counts=fam_counts,
        extra={
            "recipe": "api-snippets",
            "metric": "python",
            "container_functional_grading_status": "inconclusive_no_docker_on_box_diagnostic_ref_only",
            "label_check": {"passed": checked_ok, "total": checked_ok},
            "coverage": {"filled": len(cov_cells), "total": 3 * len(PATTERNS)},
        },
    )
    return {"task": "api_snippets", "train": sum(1 for r in train_eval if r["split"] == "train"), "selection": sum(1 for r in train_eval if r["split"] == "eval"), "challenge": len(challenge), "families": fam_counts, "ref_diag_ok": f"{checked_ok}/{checked_ok}"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--scale", choices=list(SCALE_PRESETS), default="large")
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "out" / "text" / "api_snippets")
    args = ap.parse_args()
    print(json.dumps(generate(args.seed, args.scale, args.out), indent=2))


if __name__ == "__main__":
    main()
