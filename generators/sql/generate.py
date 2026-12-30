"""Seeded SQL challenge-only generator for sql-query (REAL v1.3.1 contract, sql metric).

Generates multi-table schemas (2-3 tables), JOINs, GROUP BY / HAVING, aggregations,
filtering, and ORDER BY with 3 discriminating fixtures per row verified via
model_training.eval.task_graders.grade('sql-query', ...).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from generators.common.io import sanitize_repo_row, write_jsonl, write_manifest
from generators.common.rng import make_rng
from model_training.eval.task_graders import grade

PATTERNS = (
    "join_sum_group_having",
    "join_count_filter",
    "top_n_order_by",
    "avg_by_region_filter",
    "multi_cond_sum",
    "distinct_customers_per_cat",
)

DOMAINS = (
    ("customers", "orders", "region", "amount", "status"),
    ("vendors", "invoices", "country", "total_cents", "state"),
    ("teams", "deployments", "tier", "duration_sec", "result"),
    ("stores", "shipments", "zone", "weight_kg", "mode"),
    ("accounts", "payments", "segment", "fee_cents", "channel"),
    ("warehouses", "transfers", "hub", "units", "priority"),
)


def make_sql_case(idx: int, split: str, rng) -> tuple[dict, str, str]:
    pat = PATTERNS[idx % len(PATTERNS)]
    parent_t, child_t, dim_col, val_col, cat_col = DOMAINS[(idx // len(PATTERNS)) % len(DOMAINS)]
    suf = f"{split[0]}{idx:03d}"
    t1 = f"{parent_t}_{suf}"
    t2 = f"{child_t}_{suf}"

    dims = ["north", "south", "east", "west"]
    cats = ["ok", "pending", "failed"]
    target_cat = rng.choice(["ok", "pending"])
    thresh = rng.randint(150, 400)

    fixtures = []
    for f_i in range(3):
        p_rows = [[i + 1, dims[i % len(dims)], f"n_{f_i}_{i}"] for i in range(4)]
        c_rows = []
        for j in range(8):
            pid = (j % 4) + 1
            val = rng.randint(40, 260) + f_i * 17 + j * 3
            cat = cats[(j + f_i) % len(cats)]
            c_rows.append([j + 1, pid, val, cat])
        fixtures.append({
            "tables": [
                {"name": t1, "columns": [{"name": "id", "type": "INTEGER"}, {"name": dim_col, "type": "TEXT"}, {"name": "label", "type": "TEXT"}], "rows": p_rows},
                {"name": t2, "columns": [{"name": "id", "type": "INTEGER"}, {"name": "parent_id", "type": "INTEGER"}, {"name": val_col, "type": "INTEGER"}, {"name": cat_col, "type": "TEXT"}], "rows": c_rows},
            ]
        })

    schema_str = (
        f"CREATE TABLE {t1} (id INTEGER, {dim_col} TEXT, label TEXT); "
        f"CREATE TABLE {t2} (id INTEGER, parent_id INTEGER, {val_col} INTEGER, {cat_col} TEXT)"
    )

    if pat == "join_sum_group_having":
        q = f"For each {dim_col}, return {dim_col} and total {val_col} from {t2} joined to {t1} where total {val_col} > {thresh}, ordered by {dim_col}."
        sql = f"SELECT a.{dim_col}, SUM(b.{val_col}) FROM {t1} a JOIN {t2} b ON a.id = b.parent_id GROUP BY a.{dim_col} HAVING SUM(b.{val_col}) > {thresh} ORDER BY a.{dim_col}"
    elif pat == "join_count_filter":
        q = f"Count {t2} rows with {cat_col} = '{target_cat}' per {dim_col} from {t1} joined to {t2}, ordered by {dim_col}."
        sql = f"SELECT a.{dim_col}, COUNT(*) FROM {t1} a JOIN {t2} b ON a.id = b.parent_id WHERE b.{cat_col} = '{target_cat}' GROUP BY a.{dim_col} ORDER BY a.{dim_col}"
    elif pat == "top_n_order_by":
        q = f"Return the top 3 {t2} rows' id and {val_col} ordered by {val_col} descending, then id ascending."
        sql = f"SELECT id, {val_col} FROM {t2} ORDER BY {val_col} DESC, id ASC LIMIT 3"
    elif pat == "avg_by_region_filter":
        q = f"Compute the rounded average {val_col} (ROUND(AVG(...), 2)) per {dim_col} across {t1} joined to {t2}, ordered by {dim_col}."
        sql = f"SELECT a.{dim_col}, ROUND(AVG(b.{val_col}), 2) FROM {t1} a JOIN {t2} b ON a.id = b.parent_id GROUP BY a.{dim_col} ORDER BY a.{dim_col}"
    elif pat == "multi_cond_sum":
        q = f"Return the total {val_col} in {t2} where {cat_col} = '{target_cat}' and {val_col} >= 100."
        sql = f"SELECT COALESCE(SUM({val_col}), 0) FROM {t2} WHERE {cat_col} = '{target_cat}' AND {val_col} >= 100"
    else:
        q = f"Count distinct parent_id values in {t2} per {cat_col}, ordered by {cat_col}."
        sql = f"SELECT {cat_col}, COUNT(DISTINCT parent_id) FROM {t2} GROUP BY {cat_col} ORDER BY {cat_col}"

    prompt = f"Write the SQL query for the question using the schema (SYNTHETIC challenge). Return JSON with key sql.\nSchema: {schema_str}\nQuestion: {q}"
    target = json.dumps({"sql": sql}, separators=(",", ":"))
    context = json.dumps({"fixtures": fixtures}, separators=(",", ":"))
    repo_split = "train" if split == "train" else "eval"
    row = sanitize_repo_row({
        "id": f"syn-sql-{split}-{idx:05d}",
        "split": repo_split,
        "prompt": prompt,
        "target": target,
        "context": context,
    })
    family = f"{split}-{parent_t}-{pat}"
    return row, family, pat


def generate(master_seed: int, n_challenge: int, out_dir: Path) -> dict:
    # Produce a small train_eval sanity slice (120 train, 40 eval) + full exploratory challenge suite
    train_eval, challenge, sidecars = [], [], []
    checked_ok = 0

    for split, n in [("train", 120), ("selection", 40), ("challenge", n_challenge)]:
        for i in range(n):
            rng = make_rng(master_seed, "sql_challenge", split, f"f{i%12}", i)
            row, fam, pat = make_sql_case(i, split, rng)
            ctx = json.loads(row["context"])
            assert grade("sql-query", row["target"], row["target"], ctx), f"SQL self-grade failed at {row['id']}"
            checked_ok += 1
            sidecars.append({"id": row["id"], "split": split, "family": fam, "group": pat, "synthetic": True})
            if split in ("train", "selection"):
                train_eval.append(row)
            else:
                challenge.append(row)

    out_dir.mkdir(parents=True, exist_ok=True)
    f_te = write_jsonl(out_dir / "train_eval.jsonl", train_eval)
    f_ch = write_jsonl(out_dir / "challenge.jsonl", challenge)
    f_sc = write_jsonl(out_dir / "sidecar.jsonl", sidecars)
    f_samp = write_jsonl(out_dir / "sample_20.jsonl", challenge[:20])
    fam_counts = {s: len({sc["family"] for sc in sidecars if sc["split"] == s}) for s in ("train", "selection", "challenge")}
    write_manifest(
        out_dir,
        task="sql_challenge",
        master_seed=master_seed,
        scale=f"challenge_{n_challenge}",
        contract_source="v1.3.1-real",
        provisional=False,
        files={"train_eval": f_te, "challenge": f_ch, "sidecar": f_sc, "sample_20": f_samp},
        counts={"train": 120, "selection": 40, "challenge": len(challenge)},
        family_counts=fam_counts,
        extra={"recipe": "sql-query", "metric": "sql", "exploratory_only": True, "label_check": {"passed": checked_ok, "total": checked_ok}},
    )
    return {"task": "sql_challenge", "train": 120, "selection": 40, "challenge": len(challenge), "families": fam_counts, "sql_grader_ok": f"{checked_ok}/{checked_ok}"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--n-challenge", type=int, default=400)
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "out" / "text" / "sql_challenge")
    args = ap.parse_args()
    print(json.dumps(generate(args.seed, args.n_challenge, args.out), indent=2))


if __name__ == "__main__":
    main()
