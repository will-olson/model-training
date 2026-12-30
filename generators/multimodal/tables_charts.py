"""Multimodal synthetic tables (CSV/XLSX/Parquet/MD + Table QA) and PNG charts (+ Chart QA)."""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import openpyxl
from openpyxl.styles import Font, PatternFill

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from generators.common.io import sanitize_repo_row, write_csv, write_jsonl, write_manifest, write_parquet
from generators.common.noise import format_money
from generators.common.rng import make_faker, make_rng

REGIONS = ("North America", "EMEA", "APAC", "LATAM", "ANZ", "DACH")
DEPARTMENTS = ("Engineering", "Sales", "Support", "Infrastructure", "Finance", "Security")


def _gen_one_table(args: tuple[int, int, str]) -> dict:
    idx, seed, out_root = args
    split = "train" if idx < 220 else "selection" if idx < 260 else "challenge"
    repo_split = "train" if split == "train" else "eval"
    fam = f"tbl_{split}_f{idx % 12}"
    rng = make_rng(seed, "mm_table", split, fam, idx)
    faker = make_faker(seed, "mm_table", split, fam, idx)

    tbl_id = f"TBL-{2026000 + idx}"
    company = faker.company()
    cur = rng.choice(["USD", "EUR", "GBP"])
    style = rng.choice(["us_symbol", "eu_comma", "iso_prefix"])
    n_rows = rng.randint(4, 6)
    selected_dims = rng.sample(list(REGIONS), n_rows)

    rows = []
    for dim in selected_dims:
        q1 = rng.randint(25000, 400000)
        q2 = rng.randint(25000, 400000)
        cost = rng.randint(15000, 250000)
        rows.append({
            "region": dim, "q1_rev_minor": q1, "q2_rev_minor": q2,
            "cost_minor": cost, "net_minor": (q1 + q2) - cost,
        })

    total_q1 = sum(r["q1_rev_minor"] for r in rows)
    total_q2 = sum(r["q2_rev_minor"] for r in rows)
    total_net = sum(r["net_minor"] for r in rows)
    top_row = max(rows, key=lambda r: r["net_minor"])

    base = Path(out_root)
    write_csv(base / "csv" / f"{tbl_id}.csv", rows)
    write_parquet(base / "parquet" / f"{tbl_id}.parquet", rows)

    xlsx_p = base / "xlsx" / f"{tbl_id}.xlsx"
    xlsx_p.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Financials"
    ws.merge_cells("A1:E1")
    ws["A1"] = f"[SYNTHETIC SAMPLE] {company} - Regional Revenue & Net ({cur})"
    ws["A1"].font = Font(bold=True, size=12)
    ws.append([])
    ws.append(["Region", "Q1 Revenue", "Q2 Revenue", "Operating Cost", "Net Margin"])
    for cell in ws[3]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F2937")
    for r in rows:
        ws.append([
            r["region"], format_money(r["q1_rev_minor"], cur, style),
            format_money(r["q2_rev_minor"], cur, style), format_money(r["cost_minor"], cur, style),
            format_money(r["net_minor"], cur, style),
        ])
    ws.append([
        "TOTAL", format_money(total_q1, cur, style), format_money(total_q2, cur, style),
        format_money(sum(r["cost_minor"] for r in rows), cur, style), format_money(total_net, cur, style),
    ])
    ws.append([f"Footnote: SYNTHETIC SAMPLE TABLE ({tbl_id}). All figures generated programmatically."])
    wb.save(xlsx_p)

    md_lines = [
        f"# [SYNTHETIC] {company} Regional Summary ({tbl_id}, {cur})",
        "",
        "| Region | Q1 Revenue | Q2 Revenue | Operating Cost | Net Margin |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in rows:
        md_lines.append(
            f"| {r['region']} | {format_money(r['q1_rev_minor'], cur, style)} | "
            f"{format_money(r['q2_rev_minor'], cur, style)} | {format_money(r['cost_minor'], cur, style)} | "
            f"{format_money(r['net_minor'], cur, style)} |"
        )
    md_lines.append(f"| **TOTAL** | **{format_money(total_q1, cur, style)}** | **{format_money(total_q2, cur, style)}** | **{format_money(sum(r['cost_minor'] for r in rows), cur, style)}** | **{format_money(total_net, cur, style)}** |")
    md_text = "\n".join(md_lines) + "\n"
    md_p = base / "md" / f"{tbl_id}.md"
    md_p.parent.mkdir(parents=True, exist_ok=True)
    md_p.write_text(md_text, encoding="utf-8")

    qa_rows = [
        sanitize_repo_row({
            "id": f"syn-mm-tbl-{split}-{idx:04d}-q0", "split": repo_split,
            "prompt": f"Answer from this SYNTHETIC financial table. Return JSON with keys total_q1_minor, total_q2_minor, total_net_minor (integer cents) and currency.\n\n{md_text}",
            "target": json.dumps({"currency": cur, "total_net_minor": total_net, "total_q1_minor": total_q1, "total_q2_minor": total_q2}, sort_keys=True, separators=(",", ":")),
        }),
        sanitize_repo_row({
            "id": f"syn-mm-tbl-{split}-{idx:04d}-q1", "split": repo_split,
            "prompt": f"Which region has the highest Net Margin in this SYNTHETIC table? Return JSON with keys top_region and net_minor (integer cents).\n\n{md_text}",
            "target": json.dumps({"net_minor": top_row["net_minor"], "top_region": top_row["region"]}, sort_keys=True, separators=(",", ":")),
        }),
        sanitize_repo_row({
            "id": f"syn-mm-tbl-{split}-{idx:04d}-q2", "split": repo_split,
            "prompt": f"Compute Q2 minus Q1 revenue delta (in integer minor units) for {rows[0]['region']} from this SYNTHETIC table. Return JSON with keys region and q2_minus_q1_minor.\n\n{md_text}",
            "target": json.dumps({"q2_minus_q1_minor": rows[0]["q2_rev_minor"] - rows[0]["q1_rev_minor"], "region": rows[0]["region"]}, sort_keys=True, separators=(",", ":")),
        }),
        sanitize_repo_row({
            "id": f"syn-mm-tbl-{split}-{idx:04d}-q3", "split": repo_split,
            "prompt": f"Count how many regions in this SYNTHETIC table have Q2 Revenue > Q1 Revenue. Return JSON with key growing_regions_count (integer).\n\n{md_text}",
            "target": json.dumps({"growing_regions_count": sum(1 for r in rows if r["q2_rev_minor"] > r["q1_rev_minor"])}, sort_keys=True, separators=(",", ":")),
        }),
    ]
    gt = {"table_id": tbl_id, "company": company, "currency": cur, "total_net_minor": total_net, "top_region": top_row["region"], "synthetic": True}
    return {"split": split, "gt": gt, "rows": qa_rows}


def _gen_one_chart(args: tuple[int, int, str]) -> dict:
    idx, seed, out_root = args
    split = "train" if idx < 220 else "selection" if idx < 260 else "challenge"
    repo_split = "train" if split == "train" else "eval"
    chart_type = ("bar", "hbar", "line", "grouped_bar")[idx % 4]
    rng = make_rng(seed, "mm_chart", split, chart_type, idx)
    faker = make_faker(seed, "mm_chart", split, chart_type, idx)

    chart_slug = f"chart_{split}_{idx:04d}"
    rel_img = f"charts/{chart_slug}.png"
    img_p = Path(out_root) / rel_img
    img_p.parent.mkdir(parents=True, exist_ok=True)

    cats = list(rng.sample(DEPARTMENTS, 5))
    vals = [rng.randint(12, 180) for _ in cats]
    vals2 = [rng.randint(12, 180) for _ in cats]
    metric_label = rng.choice(["Latency (ms)", "Tickets Resolved", "Revenue (k USD)", "Throughput (req/s)", "Cost (k USD)"])
    title = f"[SYNTHETIC] {faker.company()} - {metric_label}"

    fig, ax = plt.subplots(figsize=(6.4, 3.8), dpi=100)
    if chart_type == "bar":
        bars = ax.bar(cats, vals, color="#2563eb")
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 2, str(v), ha="center", va="bottom", fontsize=8)
    elif chart_type == "hbar":
        bars = ax.barh(cats, vals, color="#0d9488")
        for b, v in zip(bars, vals):
            ax.text(v + 2, b.get_y() + b.get_height() / 2, str(v), va="center", fontsize=8)
    elif chart_type == "line":
        ax.plot(cats, vals, marker="o", color="#7c3aed", linewidth=2)
        for c, v in zip(cats, vals):
            ax.text(c, v + 3, str(v), ha="center", fontsize=8)
    else:
        x = list(range(len(cats)))
        w = 0.35
        ax.bar([i - w / 2 for i in x], vals, width=w, label="Q1", color="#2563eb")
        ax.bar([i + w / 2 for i in x], vals2, width=w, label="Q2", color="#f59e0b")
        ax.set_xticks(x)
        ax.set_xticklabels(cats)
        ax.legend()

    ax.set_title(title, fontsize=10)
    ax.set_ylabel(metric_label if chart_type != "hbar" else "")
    ax.grid(axis="y" if chart_type != "hbar" else "x", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(img_p, metadata={"Software": "Grok Bot SYNTHETIC Chart Generator"})
    plt.close(fig)

    max_idx = max(range(len(vals)), key=lambda i: vals[i])
    min_idx = min(range(len(vals)), key=lambda i: vals[i])
    total_v = sum(vals)
    series_note = "Q1 series" if chart_type == "grouped_bar" else "primary series"

    qa_rows = [
        sanitize_repo_row({
            "id": f"syn-mm-cht-{split}-{idx:04d}-q0", "split": repo_split, "image": rel_img,
            "prompt": f"Read the SYNTHETIC {chart_type} chart ({metric_label}) for {title}. For the {series_note}, return JSON with keys max_category, max_value, min_category, min_value.",
            "target": json.dumps({"max_category": cats[max_idx], "max_value": vals[max_idx], "min_category": cats[min_idx], "min_value": vals[min_idx]}, sort_keys=True, separators=(",", ":")),
        }),
        sanitize_repo_row({
            "id": f"syn-mm-cht-{split}-{idx:04d}-q1", "split": repo_split, "image": rel_img,
            "prompt": f"Read the SYNTHETIC {chart_type} chart ({metric_label}) for {title}. Return JSON with key total_primary_value (sum of the {series_note}).",
            "target": json.dumps({"total_primary_value": total_v}, sort_keys=True, separators=(",", ":")),
        }),
    ]
    gt = {"chart_id": chart_slug, "chart_type": chart_type, "image": rel_img, "categories": cats, "values": vals, "values_q2": vals2 if chart_type == "grouped_bar" else None, "synthetic": True}
    return {"split": split, "gt": gt, "rows": qa_rows}


def run_all(seed: int, out_base: Path, workers: int = 8) -> dict:
    summary = {}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        tbl_dir = out_base / "messy_tables"
        t_res = list(ex.map(_gen_one_table, [(i, seed, str(tbl_dir)) for i in range(300)]))
        t_te = [row for r in t_res if r["split"] in ("train", "selection") for row in r["rows"]]
        t_ch = [row for r in t_res if r["split"] == "challenge" for row in r["rows"]]
        t_qm = [r for r in t_te if r["split"] == "train"][:64] + [r for r in t_te if r["split"] == "eval"][:32]
        f_te = write_jsonl(tbl_dir / "train_eval.jsonl", t_te)
        f_ch = write_jsonl(tbl_dir / "challenge.jsonl", t_ch)
        f_qm = write_jsonl(tbl_dir / "quick_matched.jsonl", t_qm)
        f_gt = write_jsonl(tbl_dir / "ground_truth.jsonl", [r["gt"] for r in t_res])
        f_sp = write_jsonl(tbl_dir / "sample_20.jsonl", t_te[:10] + t_ch[:10])
        (tbl_dir / "DATASET_CARD.md").write_text(
            "# Dataset Card: Synthetic Messy Tables (CSV/XLSX/Parquet/MD + Table QA)\n\n"
            "- **Provenance:** 100% SYNTHETIC / SAMPLE data.\n"
            "- **Contents:** 300 business tables in 4 formats (CSV, messy XLSX with merged headers/totals/footnotes, Snappy Parquet, Markdown) + 1,200 Table QA supervised rows.\n",
            encoding="utf-8",
        )
        write_manifest(tbl_dir, task="mm_messy_tables", master_seed=seed, scale="300_tables_1200_qa", contract_source="v1.3.1-doc-to-json", provisional=False,
                       files={"train_eval": f_te, "challenge": f_ch, "quick_matched": f_qm, "ground_truth": f_gt, "sample_20": f_sp},
                       counts={"tables": 300, "csv": 300, "xlsx": 300, "parquet": 300, "md": 300, "train_qa": sum(1 for r in t_te if r["split"] == "train"), "selection_qa": sum(1 for r in t_te if r["split"] == "eval"), "challenge_qa": len(t_ch)},
                       family_counts={"train": 12, "selection": 12, "challenge": 12})
        summary["messy_tables"] = {"tables_x4_formats": 300, "qa_rows": len(t_te) + len(t_ch)}

        ch_dir = out_base / "charts_vlm"
        c_res = list(ex.map(_gen_one_chart, [(i, seed, str(ch_dir)) for i in range(300)]))
        c_te = [row for r in c_res if r["split"] in ("train", "selection") for row in r["rows"]]
        c_ch = [row for r in c_res if r["split"] == "challenge" for row in r["rows"]]
        f_te = write_jsonl(ch_dir / "train_eval.jsonl", c_te)
        f_ch = write_jsonl(ch_dir / "challenge.jsonl", c_ch)
        f_gt = write_jsonl(ch_dir / "ground_truth.jsonl", [r["gt"] for r in c_res])
        f_sp = write_jsonl(ch_dir / "sample_20.jsonl", c_te[:10] + c_ch[:10])
        (ch_dir / "DATASET_CARD.md").write_text(
            "# Dataset Card: Synthetic Charts VLM (PNG + Chart QA)\n\n"
            "- **Provenance:** 100% SYNTHETIC / SAMPLE charts rendered via Matplotlib.\n"
            "- **Contents:** 300 PNG charts (charts/chart_<split>_<id>.png, matching validator.py IMAGE_PATTERN) + 600 Chart QA supervised rows for future VLM fine-tuning.\n",
            encoding="utf-8",
        )
        write_manifest(ch_dir, task="mm_charts_vlm", master_seed=seed, scale="300_charts_600_qa", contract_source="exploratory-vlm-chart", provisional=False,
                       files={"train_eval": f_te, "challenge": f_ch, "ground_truth": f_gt, "sample_20": f_sp},
                       counts={"png_charts": 300, "train_qa": sum(1 for r in c_te if r["split"] == "train"), "selection_qa": sum(1 for r in c_te if r["split"] == "eval"), "challenge_qa": len(c_ch)},
                       family_counts={"bar": 75, "hbar": 75, "line": 75, "grouped_bar": 75})
        summary["charts_vlm"] = {"png_charts": 300, "qa_rows": len(c_te) + len(c_ch)}

    return summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "out" / "multimodal")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    print(json.dumps(run_all(args.seed, args.out, args.workers), indent=2))


if __name__ == "__main__":
    main()
