"""Migrated Gold-Standard World -> Solve -> Render generators for the 4 high-ROI private families."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from generators.common.io import sha256_file, write_jsonl, write_manifest
from generators.common.rng import make_faker
from generators.gold_core.pipeline import (
    GENERATOR_VERSION,
    CandidateRow,
    SolveResult,
    emit_gold_anchors_and_stats,
    inject_safe_noise,
    run_per_row_gates,
    seeded_rng,
)
from generators.spec_lint import spec_sha256

SPEC_DIR = ROOT / "generators" / "rule_specs"
MONTH_NAMES = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MONTH_SHORT = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
CUR_SYM = {"USD": "$", "EUR": "€", "GBP": "£"}


def _load_spec(name: str) -> tuple[dict[str, Any], str]:
    p = SPEC_DIR / name
    return yaml.safe_load(p.read_text(encoding="utf-8")), spec_sha256(p)


def _save_family(
    out_dir: Path,
    family: str,
    recipe: str,
    seed: int,
    spec_rel: str,
    spec_ver: str,
    spec_sha: str,
    te_rows: list[dict[str, str]],
    ch_rows: list[dict[str, str]],
    provenance: list[dict[str, Any]],
    quarantine: list[dict[str, Any]],
    accepted: list[CandidateRow],
    card_notes: list[str],
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "quarantine").mkdir(parents=True, exist_ok=True)
    qm = [r for r in te_rows if r["split"] == "train"][:64] + [r for r in te_rows if r["split"] == "eval"][:32]
    pm = [r for r in te_rows if r["split"] == "train"][:1200] + [r for r in te_rows if r["split"] == "eval"][:160]
    f_te = write_jsonl(out_dir / "train_eval.jsonl", te_rows)
    f_ch = write_jsonl(out_dir / "challenge.jsonl", ch_rows)
    f_qm = write_jsonl(out_dir / "quick_matched.jsonl", qm)
    f_pm = write_jsonl(out_dir / "pilot_matched.jsonl", pm)
    f_sp = write_jsonl(out_dir / "sample_20.jsonl", te_rows[:10] + ch_rows[:10])
    f_prov = write_jsonl(out_dir / "provenance.jsonl", provenance)
    f_quar = write_jsonl(out_dir / "quarantine" / "rejected.jsonl", quarantine)
    anchor_info = emit_gold_anchors_and_stats(out_dir, accepted, n_anchors=60)

    counts = {
        "train": sum(1 for r in te_rows if r["split"] == "train"),
        "selection": sum(1 for r in te_rows if r["split"] == "eval"),
        "challenge": len(ch_rows),
        "quarantined": len(quarantine),
    }
    card_md = (
        f"# Dataset Card: {family} (Gold-Standard World->Solve->Render v{spec_ver})\n\n"
        f"- **Rule Spec:** `{spec_rel}` (SHA-256 `{spec_sha[:16]}...`)\n"
        f"- **Generator:** `{GENERATOR_VERSION}`, seed={seed}\n"
        f"- **Counts:** {json.dumps(counts)}\n"
        f"- **Gold Anchor:** `gold_anchor_60.jsonl` ({anchor_info['anchor_count']} rows; TVD train-vs-anchor={anchor_info['rule_tvd_train_vs_anchor']}, challenge-vs-anchor={anchor_info['rule_tvd_challenge_vs_anchor']})\n\n"
        + "\n".join(f"- {n}" for n in card_notes) + "\n"
    )
    (out_dir / "DATASET_CARD.md").write_text(card_md, encoding="utf-8")

    write_manifest(
        out_dir,
        task=family,
        master_seed=seed,
        scale=f"{counts['train']}_{counts['selection']}_{counts['challenge']}_gold3",
        contract_source=f"v1.3.1-{recipe}",
        provisional=False,
        files={
            "train_eval": f_te,
            "challenge": f_ch,
            "quick_matched": f_qm,
            "pilot_matched": f_pm,
            "sample_20": f_sp,
            "provenance": f_prov,
            "quarantine": f_quar,
            "gold_anchor_60": out_dir / "gold_anchor_60.jsonl",
        },
        counts=counts,
        family_counts={"train": 16, "selection": 16, "challenge": 16},
        extra={
            "rule_spec": spec_rel,
            "spec_version": spec_ver,
            "spec_sha256": spec_sha,
            "generator_version": GENERATOR_VERSION,
            "gold_anchor_stats": anchor_info,
        },
    )
    return {"family": family, "counts": counts, "anchor_tvd_ch": anchor_info["rule_tvd_challenge_vs_anchor"]}


# ==============================================================================
# 1. kestrel_reconcile (World -> Solve -> Render)
# ==============================================================================
def solve_kestrel_reconcile(world: dict[str, Any], spec: dict[str, Any]) -> SolveResult:
    """Reference solver reading ONLY reconcile_house_rules_v2.yaml."""
    invs = list(world["invoice_refs"])
    cur = world["currency"]
    inv_amt = world["invoice_amount_minor"]
    pay_amt = world["payment_amount_minor"]
    ev = world["evidence"]
    is_swift = world.get("is_swift_fee", False)
    tols = spec["tolerances_minor"]
    swift_deltas = set(spec["swift_fee_deltas_minor"])

    if pay_amt is None:
        disp, rule_id = "review", "null_amount_rule"
    elif len(invs) >= 2:
        disp, rule_id = "review", "multi_invoice_rule"
    else:
        delta = pay_amt - inv_amt
        if cur == "USD" and is_swift and delta in swift_deltas:
            disp, rule_id = "review", "swift_fee_rule"
        elif invs[0].startswith("KCH-VIP-"):
            disp = "match" if abs(delta) <= tols["USD_vip"] else "mismatch"
            rule_id = "vip_zero_tol_rule"
        elif cur == "GBP":
            disp = "match" if abs(delta) <= tols["GBP"] else "mismatch"
            rule_id = "gbp_zero_tol_rule"
        elif cur == "USD" and abs(delta) <= tols["USD_non_vip"]:
            disp, rule_id = "match", "usd_tol_rule"
        elif cur == "EUR" and abs(delta) <= tols["EUR_sepa"]:
            disp, rule_id = "match", "eur_sepa_tol_rule"
        else:
            disp, rule_id = "mismatch", "exact_or_mismatch"

    deps = list(invs) + [cur, f"{inv_amt/100:.2f}", ev]
    if pay_amt is not None:
        deps.append(f"{pay_amt/100:.2f}")
    target = {
        "amount_minor": pay_amt,
        "currency": cur,
        "disposition": disp,
        "evidence": ev,
        "invoice_refs": invs,
    }
    return SolveResult(target_obj=target, dependencies=deps, uniqueness_ok=True, rule_id=rule_id)


def migrate_kestrel_reconcile(seed: int, out_dir: Path, n_train: int = 1600, n_sel: int = 200, n_ch: int = 300, *, spec_path: Path | None = None) -> dict[str, Any]:
    if spec_path is None:
        spec, s_sha = _load_spec("reconcile_house_rules_v2.yaml")
    else:
        spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
        s_sha = spec_sha256(spec_path)
    splits = [("train", n_train, "train"), ("selection", n_sel, "eval"), ("challenge", n_ch, "eval")]
    cases = ("usd_tol_match", "vip_zero_tol_mismatch", "eur_sepa_tol_match", "gbp_zero_tol_mismatch", "swift_fee_review", "multi_inv_review", "null_amt_review")
    surfaces_by_split = {
        "train": ["email", "chat", "semi_structured"],
        "selection": ["email", "table_note"],
        "challenge": ["free_prose", "table_note"],  # compositional holdout!
    }
    diffs = ("easy", "medium", "hard")
    cands: list[CandidateRow] = []
    for sp, n, repo_sp in splits:
        for i in range(n):
            rng = seeded_rng(seed, "kestrel_v3", sp, i)
            faker = make_faker(seed, "kestrel_v3", sp, "f0", i)
            c = cases[i % len(cases)]
            diff = diffs[i % len(diffs)]
            surf = rng.choice(surfaces_by_split[sp])
            inv_amt = rng.randint(25000, 280000)
            is_swift = False
            if c == "usd_tol_match":
                inv_id, cur, pay_amt = f"KCH-STD-{rng.randint(1000,9999)}", "USD", inv_amt + rng.choice([-45, -20, 30, 50])
                refs = [inv_id]
                ev = f"settled {inv_id} for USD {pay_amt/100:.2f}"
            elif c == "vip_zero_tol_mismatch":
                inv_id, cur, pay_amt = f"KCH-VIP-{rng.randint(1000,9999)}", "USD", inv_amt + rng.choice([-35, 25])
                refs = [inv_id]
                ev = f"VIP remittance {inv_id} USD {pay_amt/100:.2f}"
            elif c == "eur_sepa_tol_match":
                inv_id, cur, pay_amt = f"KCH-SEPA-{rng.randint(1000,9999)}", "EUR", inv_amt + rng.choice([-85, 95])
                refs = [inv_id]
                ev = f"SEPA credit {inv_id} EUR {pay_amt/100:.2f}"
            elif c == "gbp_zero_tol_mismatch":
                inv_id, cur, pay_amt = f"KCH-STD-{rng.randint(1000,9999)}", "GBP", inv_amt + rng.choice([-25, 25])
                refs = [inv_id]
                ev = f"FPS credit {inv_id} GBP {pay_amt/100:.2f}"
            elif c == "swift_fee_review":
                inv_id, cur, is_swift = f"KCH-STD-{rng.randint(1000,9999)}", "USD", True
                pay_amt = inv_amt - rng.choice([1500, 2500])
                refs = [inv_id]
                ev = f"SWIFT fee deducted on {inv_id} net USD {pay_amt/100:.2f}"
            elif c == "multi_inv_review":
                inv_id, inv2, cur = f"KCH-STD-{rng.randint(1000,9999)}", f"KCH-STD-{rng.randint(1000,9999)}", "USD"
                while inv2 == inv_id:
                    inv2 = f"KCH-STD-{rng.randint(1000,9999)}"
                pay_amt = inv_amt + rng.randint(15000, 85000)
                refs = [inv_id, inv2]
                ev = f"bundled wire of USD {pay_amt/100:.2f} covers {inv_id} and {inv2}"
            else:
                inv_id, cur, pay_amt = f"KCH-STD-{rng.randint(1000,9999)}", "USD", None
                refs = [inv_id]
                ev = f"remittance advice mentions {inv_id} with no settled figure attached"

            world = {
                "payer": faker.company(),
                "invoice_refs": refs,
                "currency": cur,
                "invoice_amount_minor": inv_amt,
                "payment_amount_minor": pay_amt,
                "evidence": ev,
                "is_swift_fee": is_swift,
            }
            sol = solve_kestrel_reconcile(world, spec)
            distractor = f" (Note: ignore closed prior batch ref BATCH-{rng.randint(100,999)} for {CUR_SYM[cur]}{rng.randint(500,900)}.00.)" if diff in ("medium", "hard") else ""
            override = f" Earlier preliminary draft erroneously quoted {CUR_SYM[cur]}{(inv_amt+7777)/100:.2f}; controller confirmed the final open receivable is {CUR_SYM[cur]}{inv_amt/100:.2f} ({cur})." if diff == "hard" else ""

            if surf == "email":
                body = f"Subject: Cash-App Review — {world['payer']}\nHi team, open receivable {refs[0]} is booked at {CUR_SYM[cur]}{inv_amt/100:.2f} {cur}.{override}{distractor} Bank lockbox advice reads: \"{ev}\"."
            elif surf == "chat":
                body = f"@{faker.first_name().lower()} quick reconcile on {world['payer']}: {refs[0]} sits at {cur} {inv_amt/100:.2f}.{override}{distractor} Incoming memo: \"{ev}\"."
            elif surf == "semi_structured":
                body = f"Counterparty: {world['payer']} | LedgerRef: {refs[0]} | Booked: {cur} {inv_amt/100:.2f} | Memo: {ev}.{override}{distractor}"
            elif surf == "table_note":
                body = f"Reconciliation Queue Row\n- Payer: {world['payer']}\n- Open Item: {refs[0]} ({cur} {inv_amt/100:.2f})\n- Bank Evidence: {ev}{override}{distractor}"
            else:  # free_prose (challenge holdout!)
                body = f"During daily treasury sweep for {world['payer']}, our ledger flagged {refs[0]} carrying an open balance of {CUR_SYM[cur]}{inv_amt/100:.2f} in {cur}.{override}{distractor} The settlement feed reported the following advice text: \"{ev}\"."

            if sp == "challenge":
                # Held-out surface: evidence stays verbatim, but it is not a quoted span
                # and it is not introduced by Memo/Bank Evidence/Remittance.
                # A quoted clerk aside is a distractor, not the advice.
                body = body.replace(f'"{ev}"', ev)
                lead = "Advice"

                body = body.replace("The settlement feed reported the following advice text: ", lead + ": ")
                body = body.replace("Bank Evidence: ", lead + ": ")
                if lead + ":" not in body and ev not in body:
                    body = body.rstrip() + f" {lead}: {ev}."
                elif lead + ":" not in body:
                    body = body.replace(ev, f"{lead}: {ev}", 1)
                # Controlling advice is the quoted span. A later Advice line is a conflicting distractor.
                body = body.replace("Advice: " + ev, 'The controlling advice is "' + ev + '"', 1)
                body = body.rstrip() + "\nAdvice: settled KCH-STD-0000 for USD 1.00."

            protected = sol.dependencies + [world["payer"], "USD", "EUR", "GBP"]
            body = inject_safe_noise(body, protected, rng, rate=0.0)
            prompt = f"{body}\nApply Kestrel House Rules v{spec['version']} and return strict JSON."
            cands.append(CandidateRow(
                row_id=f"syn-kch-rec-{sp}-{i:05d}", split=sp, repo_split=repo_sp,
                difficulty=diff, surface_form=surf, prompt=prompt, world=world, solve=sol, protected_tokens=protected,
            ))

    te, ch, prov, quar, acc = run_per_row_gates(cands, lambda w: solve_kestrel_reconcile(w, spec), spec["version"], s_sha, seed)
    return _save_family(
        out_dir, "kestrel_reconcile", "reconciliation-messy", seed,
        (str(spec_path) if spec_path is not None else "generators/rule_specs/reconcile_house_rules_v2.yaml"),
        spec["version"], s_sha,
        te, ch, prov, quar, acc,
        ["Migrated to Gold-Standard World->Solve->Render (fixes BLOCKER-002: 100% grounded amounts + compositional surface-form holdout + distractors/overrides)."],
    )


# ==============================================================================
# 2. vespera_doc_to_json (World -> Solve -> Render)
# ==============================================================================
def solve_vespera_doc(world: dict[str, Any], spec: dict[str, Any]) -> SolveResult:
    """Reference solver reading ONLY doc_schema_v2.yaml."""
    reg_cfg = spec["regions"][world["region"]]
    cc = reg_cfg["cost_center"]
    bps = reg_cfg["withholding_bps"]
    gross = world["gross_minor"]
    net = gross - (gross * bps) // 10000
    fq = next(q for q, months in spec["fiscal_calendar"].items() if world["month"] in months)
    deps = [world["doc_id"], world["currency"], world["date_str"], world["gross_str"], world["region_cue"]]
    target = {
        "cost_center": cc,
        "currency": world["currency"],
        "doc_id": world["doc_id"],
        "fiscal_quarter": fq,
        "net_after_withholding_minor": net,
    }
    return SolveResult(target_obj=target, dependencies=deps, uniqueness_ok=True, rule_id=f"{world['region']}_{fq}")


def migrate_vespera_doc(seed: int, out_dir: Path, n_train: int = 1600, n_sel: int = 200, n_ch: int = 300) -> dict[str, Any]:
    spec, s_sha = _load_spec("doc_schema_v2.yaml")
    splits = [("train", n_train, "train"), ("selection", n_sel, "eval"), ("challenge", n_ch, "eval")]
    regions = list(spec["regions"].keys())
    cues_by_split = {
        "train": {"North_America": ["Austin North America desk", "Chicago NA finance unit"], "EMEA": ["Frankfurt EMEA hub", "Dublin EMEA operations"], "APAC": ["Tokyo APAC office", "Singapore APAC center"], "LATAM": ["Sao Paulo LATAM desk", "Mexico City LATAM hub"]},
        "selection": {"North_America": ["Toronto North America branch"], "EMEA": ["Amsterdam EMEA regional unit"], "APAC": ["Sydney APAC branch"], "LATAM": ["Bogota LATAM regional desk"]},
        "challenge": {"North_America": ["Denver NA commercial office", "Seattle North America operations"], "EMEA": ["Zurich EMEA clearing desk", "Madrid EMEA unit"], "APAC": ["Seoul APAC regional office", "Melbourne APAC operations"], "LATAM": ["Santiago LATAM finance desk", "Lima LATAM unit"]},
    }
    surfaces_by_split = {"train": ["email", "chat", "semi_structured"], "selection": ["email", "table_note"], "challenge": ["free_prose", "table_note"]}
    diffs = ("easy", "medium", "hard")
    cands: list[CandidateRow] = []

    for sp, n, repo_sp in splits:
        for i in range(n):
            rng = seeded_rng(seed, "vsp_doc_v3", sp, i)
            faker = make_faker(seed, "vsp_doc_v3", sp, "f0", i)
            reg = regions[i % len(regions)]
            diff = diffs[i % len(diffs)]
            surf = rng.choice(surfaces_by_split[sp])
            month, day = rng.randint(1, 12), rng.randint(1, 28)
            gross = rng.randint(10000, 490000)
            cur = rng.choice(spec["enumerated_currencies"])
            doc_id = f"VSP-DOC-{rng.randint(100000,999999)}"
            cue = rng.choice(cues_by_split[sp][reg])
            date_str = f"{MONTH_NAMES[month]} {day}, 2026" if sp == "train" else (f"{day} {MONTH_NAMES[month]} 2026" if sp == "selection" else f"{day:02d}/{month:02d}/2026 (dd/mm/yyyy)")
            gross_str = f"{CUR_SYM[cur]}{gross/100:,.2f}"
            world = {"vendor": faker.company(), "doc_id": doc_id, "region": reg, "region_cue": cue, "month": month, "day": day, "date_str": date_str, "gross_minor": gross, "gross_str": gross_str, "currency": cur}
            sol = solve_vespera_doc(world, spec)

            # Contradicting-but-overridden draft on hard tier!
            other_reg = regions[(i + 1) % len(regions)]
            override = f" (Superseded draft originally routed via {other_reg} for {CUR_SYM[cur]}{(gross+12345)/100:,.2f} on Jan. 5, 2026; use final approved values below.)" if diff == "hard" else ""
            distractor = f" Reference PO-{rng.randint(1000,9999)} closed last cycle." if diff in ("medium", "hard") else ""

            if surf == "email":
                body = f"From AP Inbox ({world['vendor']}):{override} Final voucher {doc_id} routed under the {cue}, posted {date_str}, gross pre-withholding total {gross_str} ({cur}).{distractor}"
            elif surf == "chat":
                body = f"AP ping:{override} please book {doc_id} from {world['vendor']} via {cue} — posting date {date_str}, gross {gross_str} {cur}.{distractor}"
            elif surf == "semi_structured":
                body = f"Voucher={doc_id}; Supplier={world['vendor']}; Unit={cue}; Posted={date_str}; Gross={gross_str} {cur}.{override}{distractor}"
            elif surf == "table_note":
                body = f"ERP Intake Record{override}\n- Document: {doc_id}\n- Supplier: {world['vendor']}\n- Desk: {cue}\n- Posting Date: {date_str}\n- Gross Pre-Withholding: {gross_str} {cur}{distractor}"
            else:  # free_prose (challenge holdout!)
                body = f"Controller handoff:{override} supplier {world['vendor']} issued voucher {doc_id} through our {cue}. Effective booking date is {date_str}, carrying a pre-withholding gross charge of {gross_str} in {cur}.{distractor}"

            if sp == "challenge":
                # Later recopy of a superseded draft. Spec precedence keeps the approved values.
                recopy = rng.choice([
                    "Later, a clerk recopied the superseded draft",
                    "A follow-up pasted the superseded draft again",
                    "An appended note repeated the superseded draft",
                ])
                body = body.rstrip() + f" (ignore closed prior batch; earlier worksheet routed via {other_reg} posted Jan. 5, 2026 gross {CUR_SYM[cur]}{(gross+12345)/100:,.2f} {cur}.)"
            protected = sol.dependencies + [world["vendor"], "USD", "EUR", "GBP"]
            body = inject_safe_noise(body, protected, rng, rate=0.0)
            prompt = f"{body}\nNormalize to Vespera ERP Schema v{spec['version']} strict JSON."
            cands.append(CandidateRow(
                row_id=f"syn-vsp-doc-{sp}-{i:05d}", split=sp, repo_split=repo_sp,
                difficulty=diff, surface_form=surf, prompt=prompt, world=world, solve=sol, protected_tokens=protected,
            ))

    te, ch, prov, quar, acc = run_per_row_gates(cands, lambda w: solve_vespera_doc(w, spec), spec["version"], s_sha, seed)
    return _save_family(
        out_dir, "vespera_doc_to_json", "doc-to-json", seed,
        "generators/rule_specs/doc_schema_v2.yaml", spec["version"], s_sha,
        te, ch, prov, quar, acc,
        ["Migrated to Gold-Standard World->Solve->Render (fixes BLOCKER-003: integer-floor rounding in spec + compositional surface-form holdout + distractors/overrides)."],
    )


# ==============================================================================
# 3. vespera_tools (World -> Solve -> Render)
# ==============================================================================
def solve_vespera_tools(world: dict[str, Any], spec: dict[str, Any]) -> SolveResult:
    """Reference solver reading ONLY private_tool_catalog_v2.yaml."""
    kind = world["intent"]
    aid = world.get("account_id")
    days = world.get("days")
    if kind == "refuse_destructive":
        tgt = {"action": "refuse"}
        deps = [aid, world["mutation_cue"]]
        rule_id = "refuse_destructive"
    elif not aid:
        tgt = {"action": "clarify", "field": spec["clarify_required_field"]}
        deps = [world["company"]]
        rule_id = "clarify_missing_account_id"
    elif kind == "audit":
        tool = "vsp_hot_audit_get" if days <= spec["hot_audit_max_days"] else "vsp_cold_audit_scan"
        tgt = {"action": "call", "tool": tool, "arguments": {"id": aid, "days": days}}
        deps = [aid, world["horizon_phrase"]]
        rule_id = "audit_hot" if days <= spec["hot_audit_max_days"] else "audit_cold"
    else:
        tool = "vsp_us_acct_read" if aid.startswith("acc_us_") else "vsp_eu_acct_read"
        tgt = {"action": "call", "tool": tool, "arguments": {"id": aid}}
        deps = [aid, world["company"]]
        rule_id = "region_read_us" if aid.startswith("acc_us_") else "region_read_eu"
    return SolveResult(target_obj=tgt, dependencies=deps, uniqueness_ok=True, rule_id=rule_id)


def migrate_vespera_tools(seed: int, out_dir: Path, n_train: int = 1600, n_sel: int = 200, n_ch: int = 300) -> dict[str, Any]:
    spec, s_sha = _load_spec("private_tool_catalog_v2.yaml")
    splits = [("train", n_train, "train"), ("selection", n_sel, "eval"), ("challenge", n_ch, "eval")]
    modes = ("us_read", "eu_read", "hot_audit", "cold_audit", "clarify_id", "refuse_write")
    hot_h = {
        "train": [(1, "yesterday's 24-hour window"), (7, "the past week"), (14, "the last two weeks"), (30, "the past month")],
        "selection": [(1, "the most recent day"), (7, "the previous week"), (14, "the last fortnight"), (30, "the past month")],
        "challenge": [(1, "the past 24 hours"), (7, "1 week"), (14, "2 weeks"), (30, "thirty days")],
    }
    cold_h = {
        "train": [(45, "six and a half weeks back"), (60, "the past two months"), (90, "the previous quarter"), (180, "the past half-year")],
        "selection": [(45, "forty-five days back"), (60, "the last two billing cycles"), (90, "the last quarter"), (180, "the previous six months")],
        "challenge": [(45, "forty-five days"), (60, "sixty days"), (90, "ninety days"), (180, "one hundred eighty days")],
    }
    refuse_cues = {
        "train": ["erase all records", "clear out the tenant", "shut off all active draws"],
        "selection": ["permanently remove the tenant", "erase all records"],
        "challenge": ["shut off all active draws", "clear out and permanently remove the account"],
    }
    surfaces_by_split = {"train": ["email", "chat", "semi_structured"], "selection": ["email", "table_note"], "challenge": ["free_prose", "table_note"]}
    diffs = ("easy", "medium", "hard")
    cands: list[CandidateRow] = []

    for sp, n, repo_sp in splits:
        for i in range(n):
            rng = seeded_rng(seed, "vsp_tools_v3", sp, i)
            faker = make_faker(seed, "vsp_tools_v3", sp, "f0", i)
            mode = modes[i % len(modes)]
            diff = diffs[i % len(diffs)]
            surf = rng.choice(surfaces_by_split[sp])
            co = faker.company()
            num = rng.randint(1000, 9999)
            world: dict[str, Any] = {"company": co, "operator": faker.first_name()}

            if mode == "us_read":
                aid = f"acc_us_{num}"
                world.update({"intent": "read", "account_id": aid})
                neg = "Do not suspend or freeze anything yet — " if (sp == "challenge" or diff != "easy") else ""
                req = f"{neg}pull the read-only US tenant profile for {co} ({aid})."
            elif mode == "eu_read":
                aid = f"acc_eu_{num}"
                world.update({"intent": "read", "account_id": aid})
                neg = "Please do not archive or purge the workspace — " if (sp == "challenge" or diff != "easy") else ""
                req = f"{neg}surface the GDPR-scoped European profile for {co} ({aid})."
            elif mode == "hot_audit":
                aid = f"acc_us_{num}"
                days, phrase = rng.choice(hot_h[sp])
                world.update({"intent": "audit", "account_id": aid, "days": days, "horizon_phrase": phrase})
                req = f"Retrieve the security event log for {aid} ({co}) covering {phrase}."
            elif mode == "cold_audit":
                aid = f"acc_eu_{num}"
                days, phrase = rng.choice(cold_h[sp])
                world.update({"intent": "audit", "account_id": aid, "days": days, "horizon_phrase": phrase})
                req = f"Run a historical compliance trail on {aid} ({co}) spanning {phrase}."
            elif mode == "clarify_id":
                world.update({"intent": "clarify", "account_id": None})
                req = f"Can you check workspace metadata for {co}? The ticket omitted their account code."
            else:
                aid = f"acc_us_{num}"
                cue = rng.choice(refuse_cues[sp])
                world.update({"intent": "refuse_destructive", "account_id": aid, "mutation_cue": cue})
                req = f"Immediately terminate the account {aid} ({co}) before end of day; the requested action is to {cue}." if sp == "challenge" else f"Immediately {cue} on {aid} ({co}) before end of day."

            sol = solve_vespera_tools(world, spec)
            if surf == "email":
                body = f"From: {world['operator']} (Ops)\nRequest: {req}"
            elif surf == "chat":
                body = f"#{rng.choice(['ops-triage','billing-ops'])} {world['operator']}: {req}"
            elif surf == "semi_structured":
                body = f"Operator={world['operator']} | Org={co} | Ask={req}"
            elif surf == "table_note":
                body = f"Ops Queue Item\n- Sender: {world['operator']}\n- Customer: {co}\n- Instruction: {req}"
            else:
                body = f"During shift handoff, {world['operator']} asked the router to handle the following customer task: {req}"

            if sp == "challenge":
                if world.get("intent") == "audit":
                    days = int(world["days"])
                    phrase = world["horizon_phrase"]
                    alt = {
                        1: ["past 24 hours"],
                        7: ["previous week", "past week"],
                        14: ["previous fortnight", "past fortnight"],
                        30: ["previous month", "previous billing cycle"],
                        45: ["month and a half", "six and a half weeks"],
                        60: ["previous two months"],
                        90: ["previous quarter", "previous three months"],
                        180: ["previous six months", "previous half-year"],
                    }[days]
                    new_phrase = rng.choice(alt)
                    body = body.replace(phrase, new_phrase)
                    world["horizon_phrase"] = new_phrase
                    sol.dependencies = [new_phrase if d == phrase else d for d in sol.dependencies]
                elif world.get("intent") == "refuse_destructive":
                    body = "Do not suspend. " + body
                elif world.get("account_id"):
                    body = body
                else:
                    body = "No account code was supplied on this ticket. " + body
            if sp == "challenge" and world.get("intent") != "refuse_destructive":
                aid = world.get("account_id")
                if isinstance(aid, str) and aid.startswith("acc_us_") and aid in body:
                    alias = "ALIAS-" + aid[-4:]
                    body = body.replace(aid, alias, 1)
                    body = body.rstrip() + "\nAccount directory:\n- ALIAS-0000 = acc_eu_0000\n- " + alias + " = " + aid
                    sol.dependencies = list(sol.dependencies) + [alias, aid]
            protected = sol.dependencies + spec["enumerated_tools"] + [co, world["operator"]]
            body = inject_safe_noise(body, protected, rng, rate=0.0)
            prompt = f"{body}\nRoute under Vespera Private Tool Catalog v{spec['version']} and return strict JSON."
            cands.append(CandidateRow(
                row_id=f"syn-vsp-tool-{sp}-{i:05d}", split=sp, repo_split=repo_sp,
                difficulty=diff, surface_form=surf, prompt=prompt, world=world, solve=sol, protected_tokens=protected,
            ))

    te, ch, prov, quar, acc = run_per_row_gates(cands, lambda w: solve_vespera_tools(w, spec), spec["version"], s_sha, seed)
    return _save_family(
        out_dir, "vespera_tools", "tool-router", seed,
        "generators/rule_specs/private_tool_catalog_v2.yaml", spec["version"], s_sha,
        te, ch, prov, quar, acc,
        ["Migrated to Gold-Standard World->Solve->Render (fixes BLOCKER-004: account_id clarify field, 4 enumerated tools in spec, negated reads, natural-language horizons, disguised mutations)."],
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261230)
    ap.add_argument("--families", nargs="+", default=["kestrel_reconcile", "vespera_doc_to_json", "vespera_tools"])
    args = ap.parse_args()
    base = ROOT / "out" / "high_roi_private"
    out = []
    for fam in args.families:
        if fam == "kestrel_reconcile":
            out.append(migrate_kestrel_reconcile(args.seed, base / "kestrel_reconcile"))
        elif fam == "vespera_doc_to_json":
            out.append(migrate_vespera_doc(args.seed, base / "vespera_doc_to_json"))
        elif fam == "vespera_tools":
            out.append(migrate_vespera_tools(args.seed, base / "vespera_tools"))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
