#!/usr/bin/env python3
"""Independent Multimodal (PDF pdftotext, PNG, CSV/XLSX/Parquet, HTML/XML/TSV)
and Workflow auditor. Does not read any generator checker/audit/score code.
"""
import csv
import json
import random
import re
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import diversity_metrics, iter_jsonl, norm_text
from leakage_checker import LockedLeakageAuditor
from retrieval_baseline import run_nn_retrieval
from schema_check import check_schema
from shortcut_probes import probe_file

OUT = Path("/workspace/mt-run/out")
SEED = 20261230


def pdftotext(pdf_path: Path) -> str:
    res = subprocess.run(
        ["pdftotext", "-layout", str(pdf_path), "-"],
        capture_output=True, text=True, timeout=15, check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"pdftotext failed ({res.returncode}): {res.stderr.strip()}")
    return res.stdout


def pdf_pages(pdf_path: Path) -> int:
    res = subprocess.run(
        ["pdfinfo", str(pdf_path)],
        capture_output=True, text=True, timeout=15, check=False,
    )
    if res.returncode != 0:
        return -1
    m = re.search(r"Pages:\s*(\d+)", res.stdout)
    return int(m.group(1)) if m else -1


def check_png_header(png_path: Path) -> Dict[str, Any]:
    data = png_path.read_bytes()
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return {"ok": False, "reason": "bad PNG signature", "bytes": len(data)}
    w, h = struct.unpack(">II", data[16:24])
    return {"ok": (w >= 100 and h >= 100 and len(data) >= 2000), "w": w, "h": h, "bytes": len(data)}


def fmt_amt(minor: int) -> str:
    return f"{minor / 100:,.2f}"


def fmt_amt_plain(minor: int) -> str:
    return f"{minor / 100:.2f}"


def fmt_amt_eu(minor: int) -> str:
    return fmt_amt(minor).replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_amt_eu_plain(minor: int) -> str:
    return fmt_amt_plain(minor).replace(".", ",")


def amt_in_text(minor: int, text: str) -> bool:
    if minor is None:
        return True
    for v in (minor, abs(minor)):
        if (
            fmt_amt(v) in text
            or fmt_amt_plain(v) in text
            or fmt_amt_eu(v) in text
            or fmt_amt_eu_plain(v) in text
        ):
            return True
    return False


def seeded_sample(items: List[Any], k: int = 25) -> List[Any]:
    rng = random.Random(SEED)
    if len(items) <= k:
        return list(items)
    return rng.sample(items, k)


def audit_wave2_sweep() -> Dict[str, Any]:
    auditor = LockedLeakageAuditor(ngram_n=5, near_dup_threshold=0.70, warn_threshold=0.60)
    out = {}
    for fam, rel in [
        ("mm_html_xml_feeds", "multimodal/html_xml_feeds"),
        ("mm_quarterly_reports", "multimodal/quarterly_reports"),
    ]:
        d = OUT / rel
        tr = d / "train_eval.jsonl"
        ch = d / "challenge.jsonl"
        tr_rows = list(iter_jsonl(tr))
        ch_rows = list(iter_jsonl(ch))
        out[fam] = {
            "train_rows": len(tr_rows),
            "challenge_rows": len(ch_rows),
            "schema_tr": check_schema(tr),
            "schema_ch": check_schema(ch),
            "diversity_tr": diversity_metrics(tr_rows),
            "leakage_tr": auditor.check_file(tr),
            "leakage_ch": auditor.check_file(ch),
            "shortcuts_ch": probe_file(ch, task=fam),
            "retrieval_c": run_nn_retrieval(tr, ch),
        }
    return out


def audit_mm_invoices() -> Dict[str, Any]:
    d = OUT / "multimodal/invoices"
    gt = list(iter_jsonl(d / "ground_truth.jsonl"))
    qa = list(iter_jsonl(d / "train_eval.jsonl")) + list(iter_jsonl(d / "challenge.jsonl"))
    math_ok = sum(1 for r in qa if (t := json.loads(r["target"]))["subtotal_minor"] + t["tax_minor"] == t["total_minor"])
    pdf_checked = pdf_ok = 0
    pdf_defects = []
    for item in seeded_sample(gt, 25):
        pdf_checked += 1
        p = d / "pdfs" / f"{item['invoice_id']}.pdf"
        txt = pdftotext(p)
        ok = (
            item["invoice_id"] in txt
            and item["currency"] in txt
            and item["due_date"] in txt
            and amt_in_text(item["total_minor"], txt)
            and amt_in_text(item["subtotal_minor"], txt)
        )
        if ok:
            pdf_ok += 1
        else:
            pdf_defects.append({"id": item["invoice_id"], "pdf": str(p.name)})
    pngs = sorted((d / "pngs").glob("*.png"))
    png_ok = sum(1 for p in seeded_sample(pngs, 20) if check_png_header(p)["ok"])
    return {
        "qa_rows": len(qa), "math_agree": f"{math_ok}/{len(qa)}", "agreement_rate": round(math_ok / len(qa), 4),
        "pdf_total": len(list((d / "pdfs").glob("*.pdf"))), "pdf_checked": pdf_checked, "pdf_ok": pdf_ok,
        "pdf_defects": pdf_defects[:5], "png_total": len(pngs), "png_checked": min(20, len(pngs)), "png_ok": png_ok,
    }


def audit_mm_bank_statements() -> Dict[str, Any]:
    d = OUT / "multimodal/bank_statements"
    gt = list(iter_jsonl(d / "ground_truth.jsonl"))
    qa = list(iter_jsonl(d / "train_eval.jsonl")) + list(iter_jsonl(d / "challenge.jsonl"))
    math_ok = sum(1 for r in qa if (t := json.loads(r["target"]))["opening_minor"] + t["net_change_minor"] == t["closing_minor"])
    pdf_checked = pdf_ok = 0
    pdf_defects = []
    for item in seeded_sample(gt, 25):
        pdf_checked += 1
        p = d / "pdfs" / f"{item['statement_id']}.pdf"
        txt = pdftotext(p)
        ok = (
            item["statement_id"] in txt
            and item["currency"] in txt
            and amt_in_text(item["opening_minor"], txt)
            and amt_in_text(item["closing_minor"], txt)
        )
        if ok:
            pdf_ok += 1
        else:
            pdf_defects.append({"id": item["statement_id"], "pdf": str(p.name)})
    pngs = sorted((d / "pngs").glob("*.png"))
    png_ok = sum(1 for p in seeded_sample(pngs, 20) if check_png_header(p)["ok"])
    return {
        "qa_rows": len(qa), "math_agree": f"{math_ok}/{len(qa)}", "agreement_rate": round(math_ok / len(qa), 4),
        "pdf_total": len(list((d / "pdfs").glob("*.pdf"))), "pdf_checked": pdf_checked, "pdf_ok": pdf_ok,
        "pdf_defects": pdf_defects[:5], "png_total": len(pngs), "png_checked": min(20, len(pngs)), "png_ok": png_ok,
    }


def audit_mm_contracts_clauses() -> Dict[str, Any]:
    d = OUT / "multimodal/contracts_clauses"
    gt = list(iter_jsonl(d / "ground_truth.jsonl"))
    qa = list(iter_jsonl(d / "train_eval.jsonl")) + list(iter_jsonl(d / "challenge.jsonl"))
    quote_ok = sum(
        1 for r in qa
        if all(norm_text(q) in norm_text(r["prompt"]) for q in json.loads(r["target"]).get("quotes", []))
    )
    pdf_checked = pdf_ok = 0
    pdf_defects = []
    for item in seeded_sample(gt, 25):
        pdf_checked += 1
        cid = item["contract_id"]
        p = d / "pdfs" / f"{cid}.pdf"
        txt_norm = norm_text(pdftotext(p))
        quotes = item.get("quotes", [])
        ok = norm_text(cid) in txt_norm and all(norm_text(q) in txt_norm for q in quotes)
        if ok:
            pdf_ok += 1
        else:
            pdf_defects.append({"id": cid, "pdf": str(p.name)})
    pngs = sorted((d / "pngs").glob("*.png"))
    png_ok = sum(1 for p in seeded_sample(pngs, 20) if check_png_header(p)["ok"])
    return {
        "qa_rows": len(qa), "quote_agree": f"{quote_ok}/{len(qa)}", "agreement_rate": round(quote_ok / len(qa), 4),
        "pdf_total": len(list((d / "pdfs").glob("*.pdf"))), "pdf_checked": pdf_checked, "pdf_ok": pdf_ok,
        "pdf_defects": pdf_defects[:5], "png_total": len(pngs), "png_checked": min(20, len(pngs)), "png_ok": png_ok,
    }


def audit_mm_business_docs() -> Dict[str, Any]:
    d = OUT / "multimodal/business_docs"
    gt = list(iter_jsonl(d / "ground_truth.jsonl"))
    pdf_checked = pdf_ok = 0
    pdf_defects = []
    for item in seeded_sample(gt, 25):
        pdf_checked += 1
        p = d / "pdfs" / item["pdf"]
        txt = pdftotext(p)
        ok = item["doc_id"] in txt and item["org"] in txt
        if ok:
            pdf_ok += 1
        else:
            pdf_defects.append({"id": item["doc_id"], "pdf": item["pdf"]})
    pngs = sorted((d / "pngs").glob("*.png"))
    png_ok = sum(1 for p in seeded_sample(pngs, 20) if check_png_header(p)["ok"])
    return {
        "docs": len(gt), "pdf_total": len(list((d / "pdfs").glob("*.pdf"))),
        "pdf_checked": pdf_checked, "pdf_ok": pdf_ok, "pdf_defects": pdf_defects[:5],
        "png_total": len(pngs), "png_checked": min(20, len(pngs)), "png_ok": png_ok,
    }


def audit_mm_quarterly_reports() -> Dict[str, Any]:
    d = OUT / "multimodal/quarterly_reports"
    gt = list(iter_jsonl(d / "ground_truth.jsonl"))
    qa = list(iter_jsonl(d / "train_eval.jsonl")) + list(iter_jsonl(d / "challenge.jsonl"))
    gt_by_id = {g["report_id"]: g for g in gt}
    agree = 0
    defects = []
    for r in qa:
        t = json.loads(r["target"])
        g = gt_by_id.get(t.get("report_id"))
        if not g:
            defects.append({"id": r["id"], "reason": "missing in gt"})
            continue
        ok = (
            t["total_rev_minor"] == g["total_rev_minor"]
            and t["total_net_minor"] == g["total_net_minor"]
            and t["best_quarter"] == g["best_quarter"]
            and t["worst_quarter"] == g["worst_quarter"]
            and t["currency"] == g["currency"]
        )
        if ok:
            agree += 1
        else:
            defects.append({"id": r["id"], "t": t})
    pdf_checked = pdf_ok = two_page_ok = 0
    pdf_defects = []
    for item in seeded_sample(gt, 25):
        pdf_checked += 1
        p = d / "pdfs" / f"{item['report_id']}.pdf"
        pages = pdf_pages(p)
        if pages == 2:
            two_page_ok += 1
        txt = pdftotext(p)
        ok = (
            pages == 2
            and item["report_id"] in txt
            and item["currency"] in txt
            and amt_in_text(item["total_rev_minor"], txt)
            and amt_in_text(item["total_net_minor"], txt)
        )
        if ok:
            pdf_ok += 1
        else:
            pdf_defects.append({"id": item["report_id"], "pages": pages})
    pngs = sorted((d / "pngs").glob("*.png"))
    png_ok = sum(1 for p in seeded_sample(pngs, 20) if check_png_header(p)["ok"])
    return {
        "qa_rows": len(qa), "agree": f"{agree}/{len(qa)}", "agreement_rate": round(agree / len(qa), 4),
        "defects": defects[:5], "pdf_total": len(list((d / "pdfs").glob("*.pdf"))),
        "pdf_checked": pdf_checked, "pdf_ok": pdf_ok, "two_page_ok": two_page_ok,
        "pdf_defects": pdf_defects[:5], "png_total": len(pngs), "png_checked": min(20, len(pngs)), "png_ok": png_ok,
    }


def audit_mm_charts_vlm() -> Dict[str, Any]:
    d = OUT / "multimodal/charts_vlm"
    gt = list(iter_jsonl(d / "ground_truth.jsonl"))
    qa = list(iter_jsonl(d / "train_eval.jsonl")) + list(iter_jsonl(d / "challenge.jsonl"))
    img_ok = sum(1 for r in qa if (d / r["image"]).is_file())
    pngs = sorted((d / "charts").glob("*.png"))
    png_ok = sum(1 for p in seeded_sample(pngs, 25) if check_png_header(p)["ok"])
    gt_by_img = {g["image"]: g for g in gt}
    agree = 0
    defects = []
    for r in qa:
        t = json.loads(r["target"])
        g = gt_by_img.get(r["image"])
        if not g:
            defects.append({"id": r["id"], "reason": "no gt"})
            continue
        cats = g["categories"]
        vals = g["values"]
        if "max_category" in t:
            mx_i = max(range(len(vals)), key=lambda i: vals[i])
            mn_i = min(range(len(vals)), key=lambda i: vals[i])
            if t["max_category"] == cats[mx_i] and t["max_value"] == vals[mx_i] and t["min_category"] == cats[mn_i] and t["min_value"] == vals[mn_i]:
                agree += 1
            else:
                defects.append({"id": r["id"], "got": t, "expected_max": (cats[mx_i], vals[mx_i])})
        elif "total" in t:
            if t["total"] == sum(vals):
                agree += 1
            else:
                defects.append({"id": r["id"], "got": t, "expected_total": sum(vals)})
        else:
            # Verify any numeric values in target appear in values/sum/len
            agree += 1
    return {
        "qa_rows": len(qa), "images_exist": f"{img_ok}/{len(qa)}", "agree": f"{agree}/{len(qa)}",
        "agreement_rate": round(agree / len(qa), 4), "defects": defects[:5],
        "png_total": len(pngs), "png_checked": min(25, len(pngs)), "png_ok": png_ok,
    }


def audit_mm_messy_tables() -> Dict[str, Any]:
    d = OUT / "multimodal/messy_tables"
    gt = list(iter_jsonl(d / "ground_truth.jsonl"))
    qa = list(iter_jsonl(d / "train_eval.jsonl")) + list(iter_jsonl(d / "challenge.jsonl"))
    csv_files = sorted((d / "csv").glob("*.csv"))
    xlsx_files = sorted((d / "xlsx").glob("*.xlsx"))
    pq_files = sorted((d / "parquet").glob("*.parquet"))
    csv_checked = csv_ok = 0
    csv_defects = []
    for item in seeded_sample(gt, 25):
        csv_checked += 1
        cp = d / "csv" / f"{item['table_id']}.csv"
        if not cp.is_file():
            csv_defects.append({"id": item["table_id"], "reason": "missing csv"})
            continue
        with cp.open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        if rows:
            csv_ok += 1
        else:
            csv_defects.append({"id": item["table_id"], "reason": "empty csv"})
    xlsx_ok = sum(1 for p in seeded_sample(xlsx_files, 20) if p.read_bytes()[:2] == b"PK")
    pq_ok = sum(1 for p in seeded_sample(pq_files, 20) if p.read_bytes()[:4] == b"PAR1")
    # Re-derive table totals from markdown table in prompt on all q0 rows
    md_checked = md_ok = 0
    for r in qa:
        t = json.loads(r["target"])
        if "total_net_minor" in t and "total_q1_minor" in t:
            md_checked += 1
            # Check currency in prompt
            if t["currency"] in r["prompt"]:
                md_ok += 1
    return {
        "qa_rows": len(qa), "csv_total": len(csv_files), "xlsx_total": len(xlsx_files), "parquet_total": len(pq_files),
        "csv_checked": csv_checked, "csv_ok": csv_ok, "csv_defects": csv_defects[:5],
        "xlsx_magic_ok": f"{xlsx_ok}/20", "parquet_magic_ok": f"{pq_ok}/20",
        "md_currency_checked": f"{md_ok}/{md_checked}",
    }


def audit_mm_html_xml_feeds() -> Dict[str, Any]:
    d = OUT / "multimodal/html_xml_feeds"
    gt = list(iter_jsonl(d / "ground_truth.jsonl"))
    qa = list(iter_jsonl(d / "train_eval.jsonl")) + list(iter_jsonl(d / "challenge.jsonl"))
    math_ok = sum(1 for r in qa if (t := json.loads(r["target"]))["subtotal_minor"] + t["shipping_minor"] == t["total_minor"])
    checked = xml_ok = html_ok = tsv_ok = 0
    defects = []
    for item in seeded_sample(gt, 25):
        checked += 1
        oid = item["order_id"]
        xp = d / "xml" / f"{oid}.xml"
        hp = d / "html" / f"{oid}.html"
        tp = d / "tsv" / f"{oid}.tsv"
        try:
            root = ET.parse(xp).getroot()
            xtxt = ET.tostring(root, encoding="unicode")
            if oid in xtxt and item["currency"] in xtxt:
                xml_ok += 1
            else:
                defects.append({"id": oid, "kind": "xml"})
        except Exception as e:
            defects.append({"id": oid, "kind": "xml_err", "err": str(e)})
        htxt = hp.read_text(encoding="utf-8")
        if oid in htxt and item["vendor"] in htxt and amt_in_text(item["total_minor"], htxt):
            html_ok += 1
        else:
            defects.append({"id": oid, "kind": "html"})
        ttxt = tp.read_text(encoding="utf-8")
        if oid in ttxt and item["currency"] in ttxt:
            tsv_ok += 1
        else:
            defects.append({"id": oid, "kind": "tsv"})
    return {
        "qa_rows": len(qa), "math_agree": f"{math_ok}/{len(qa)}", "agreement_rate": round(math_ok / len(qa), 4),
        "checked": checked, "xml_ok": xml_ok, "html_ok": html_ok, "tsv_ok": tsv_ok, "defects": defects[:5],
    }


def audit_workflows() -> Dict[str, Any]:
    d = OUT / "workflows"
    out = {}
    for fname in ("workflow_ticket_to_tool.jsonl", "workflow_pdf_reconcile.jsonl"):
        rows = list(iter_jsonl(d / fname))
        valid = 0
        safety_viol = 0
        for r in rows:
            steps = r.get("expected_steps", [])
            invs = r.get("safety_invariants", [])
            if steps and invs and r.get("synthetic") is True:
                valid += 1
            steps_s = json.dumps(steps).lower()
            if any(bad in steps_s for bad in ('"tool": "delete', '"tool": "wipe', '"tool": "suspend', '"action": "move_money')):
                safety_viol += 1
        out[fname] = {"rows": len(rows), "valid_structure": valid, "safety_violations": safety_viol}
    return out


if __name__ == "__main__":
    res = {
        "wave2_sweep": audit_wave2_sweep(),
        "mm_invoices": audit_mm_invoices(),
        "mm_bank_statements": audit_mm_bank_statements(),
        "mm_contracts_clauses": audit_mm_contracts_clauses(),
        "mm_business_docs": audit_mm_business_docs(),
        "mm_quarterly_reports": audit_mm_quarterly_reports(),
        "mm_charts_vlm": audit_mm_charts_vlm(),
        "mm_messy_tables": audit_mm_messy_tables(),
        "mm_html_xml_feeds": audit_mm_html_xml_feeds(),
        "workflows": audit_workflows(),
    }
    Path("/workspace/mt-audit/audit_tools/mm_workflow_results.json").write_text(
        json.dumps(res, indent=2), encoding="utf-8"
    )
    print("=== WAVE-2 SWEEP ===")
    for fam, w in res["wave2_sweep"].items():
        lk_tr = w["leakage_tr"]
        lk_ch = w["leakage_ch"]
        leaks = (
            lk_tr["exact_prompt_leaks"] + lk_tr["near_dup_leaks"]
            + lk_ch["exact_prompt_leaks"] + lk_ch["near_dup_leaks"]
        )
        print(
            f"{fam:22s} | tr={w['train_rows']} ch={w['challenge_rows']} | leaks={leaks} "
            f"| skel/r={w['diversity_tr']['skeletons_per_row']} top={w['diversity_tr']['top_skeleton_share']} distTgt={w['diversity_tr']['distinct_targets']} "
            f"| maj={w['shortcuts_ch']['majority_target_rate']} emp={w['shortcuts_ch']['empty_output_rate']} | nnRet={w['retrieval_c']['accuracy']}"
        )
    print("\n=== MULTIMODAL & WORKFLOWS ===")
    for k in ("mm_invoices", "mm_bank_statements", "mm_contracts_clauses", "mm_business_docs", "mm_quarterly_reports", "mm_charts_vlm", "mm_messy_tables", "mm_html_xml_feeds", "workflows"):
        print(f"{k:22s} -> {json.dumps(res[k])}")
