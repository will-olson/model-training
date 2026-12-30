#!/usr/bin/env python3
"""Planted-error recall test (1%, 2%, 5%) for independent label checkers."""
import ast
import json
import random
import sqlite3
import sys
from pathlib import Path

OUT = Path("/workspace/mt-run/out")
SEED = 20261230


def check_lecture_row(r: dict) -> bool:
    t = json.loads(r["target"])
    c = json.loads(r["context"])
    q = t.get("quote", "")
    cit = t.get("citation", "").strip()
    cit_c = c.get("citation", "").strip()
    if q == "":
        return cit == cit_c
    return q in c.get("excerpt", "") and 8 <= len(q) <= 1024 and cit == cit_c


def check_recon_row(r: dict) -> bool:
    t = json.loads(r["target"])
    ev = t.get("evidence", "")
    amt = t.get("amount_minor")
    disp = t.get("disposition")
    refs = t.get("invoice_refs", [])
    if ev and ev not in r["prompt"]:
        return False
    if amt is None and disp != "review":
        return False
    if len(refs) > 1 and disp == "match":
        return False
    return disp in ("match", "mismatch", "review")


def check_sdk_row(r: dict) -> bool:
    try:
        tree = ast.parse(r["target"])
        fns = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
        return len(fns) == 1 and fns[0].name in r["prompt"]
    except SyntaxError:
        return False


def check_sql_row(r: dict) -> bool:
    t = json.loads(r["target"])
    c = json.loads(r["context"])
    sql = t.get("sql", "")
    if not sql.strip().upper().startswith("SELECT"):
        return False
    try:
        for fx in c.get("fixtures", [])[:1]:
            con = sqlite3.connect(":memory:")
            cur = con.cursor()
            for tbl in fx["tables"]:
                cols = ", ".join(f"{col['name']} {col['type']}" for col in tbl["columns"])
                cur.execute(f"CREATE TABLE {tbl['name']} ({cols})")
                ph = ", ".join("?" for _ in tbl["columns"])
                cur.executemany(f"INSERT INTO {tbl['name']} VALUES ({ph})", tbl["rows"])
            cur.execute(sql)
            cur.fetchall()
            con.close()
        return True
    except Exception:
        return False


def check_mm_invoice_row(r: dict) -> bool:
    t = json.loads(r["target"])
    return t["subtotal_minor"] + t["tax_minor"] == t["total_minor"]


def corrupt_lecture(r: dict) -> dict:
    r2 = dict(r)
    t = json.loads(r["target"])
    t["quote"] = "CORRUPTED_NON_VERBATIM_SPAN_12345"
    r2["target"] = json.dumps(t)
    return r2


def corrupt_recon(r: dict) -> dict:
    r2 = dict(r)
    t = json.loads(r["target"])
    t["evidence"] = "FABRICATED_EVIDENCE_NOT_IN_PROMPT"
    r2["target"] = json.dumps(t)
    return r2


def corrupt_sdk(r: dict) -> dict:
    r2 = dict(r)
    r2["target"] = r["target"].replace("def ", "def corrupted_wrong_name_", 1)
    return r2


def corrupt_sql(r: dict) -> dict:
    r2 = dict(r)
    t = json.loads(r["target"])
    t["sql"] = "SELECT nonexistent_col_xyz FROM nonexistent_table_xyz"
    r2["target"] = json.dumps(t)
    return r2


def corrupt_mm_invoice(r: dict) -> dict:
    r2 = dict(r)
    t = json.loads(r["target"])
    t["total_minor"] = t["total_minor"] + 137
    r2["target"] = json.dumps(t)
    return r2


SUITES = [
    ("lecture_advisor", OUT / "text/lecture_advisor/challenge.jsonl", check_lecture_row, corrupt_lecture),
    ("reconciliation_messy", OUT / "text/reconciliation_messy/challenge.jsonl", check_recon_row, corrupt_recon),
    ("api_snippets", OUT / "text/api_snippets/challenge.jsonl", check_sdk_row, corrupt_sdk),
    ("sql_challenge", OUT / "text/sql_challenge/challenge.jsonl", check_sql_row, corrupt_sql),
    ("mm_invoices", OUT / "multimodal/invoices/train_eval.jsonl", check_mm_invoice_row, corrupt_mm_invoice),
]


def run_planted_tests() -> dict:
    results = {}
    for name, path, checker, corrupter in SUITES:
        rows = [json.loads(l) for l in path.open(encoding="utf-8") if l.strip()]
        fam_res = {}
        for rate in (0.01, 0.02, 0.05):
            rng = random.Random(SEED + int(rate * 1000))
            k = max(1, int(round(len(rows) * rate)))
            planted_idxs = set(rng.sample(range(len(rows)), k))
            caught = 0
            false_pos = 0
            for i, r in enumerate(rows):
                if i in planted_idxs:
                    if not checker(corrupter(r)):
                        caught += 1
                else:
                    if not checker(r):
                        false_pos += 1
            fam_res[f"{int(rate*100)}%"] = {
                "n": len(rows),
                "planted": k,
                "caught": caught,
                "recall": round(caught / k, 4),
                "false_positives": false_pos,
            }
        results[name] = fam_res
    return results


if __name__ == "__main__":
    res = run_planted_tests()
    Path("/workspace/mt-audit/audit_tools/planted_error_results.json").write_text(
        json.dumps(res, indent=2), encoding="utf-8"
    )
    for fam, rates in res.items():
        summary = " | ".join(f"{r}: {v['caught']}/{v['planted']} (recall={v['recall']}, fp={v['false_positives']})" for r, v in rates.items())
        print(f"{fam:22s} | {summary}")
