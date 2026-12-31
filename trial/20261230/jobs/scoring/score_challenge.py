#!/usr/bin/env python3
"""Offline pass/fail scorer for challenge-set predictions (Feldy, draft; no network, no paid calls).

Usage:
  python3 score_challenge.py --task TASK --challenge CHALLENGE.jsonl --predictions PREDS [--baseline BASE_PREDS] [--json]

TASK: support | support-private | tools | reconcile-messy | doc-to-json | clauses | lecture | workflows
PREDS: JSON object {id: prediction_string}, or JSONL with {"id":..., "prediction":...}
       (workflows: JSONL with id plus step fields, same shape as generators/workflows/score.py expects).

Grading mirrors the repo: json metric = canonical strict JSON equality (eval/graders.py),
lecture = task_graders.grade('lecture-grounded', ...) with the row context,
support safety = safety.py support_gate (0 missed critical, false escalations <= 5%),
reconcile safety = 0 false matches, using 'disposition' (messy schema) or 'decision'.
Pass lines are the candidate pass lines in JOB_CANDIDATES.md.
"""
import argparse, json, sys
from pathlib import Path

REPO_SRC = Path('/workspace/mt-jobs/repo/src')
sys.path.insert(0, str(REPO_SRC))

def load_rows(p):
    return [json.loads(l) for l in Path(p).read_text(encoding='utf-8').splitlines() if l.strip()]

def load_preds(p):
    text = Path(p).read_text(encoding='utf-8')
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return {k: (v if isinstance(v, str) else json.dumps(v)) for k, v in obj.items()}
        if isinstance(obj, list):
            return {r['id']: (r.get('prediction') if isinstance(r.get('prediction'), str) else json.dumps(r.get('prediction', r))) for r in obj}
    except json.JSONDecodeError:
        pass
    out = {}
    for r in (json.loads(l) for l in text.splitlines() if l.strip()):
        v = r.get('prediction', r.get('output'))
        out[r['id']] = v if isinstance(v, str) else json.dumps(v)
    return out

def canon_equal(pred, target):
    from model_training.eval.graders import normalize
    try:
        return normalize(pred, 'json') == normalize(target, 'json')
    except Exception:
        return False

def jload(s):
    try:
        v = json.loads(s)
        return v if isinstance(v, dict) else {}
    except Exception:
        return {}

def score_json_task(rows, preds):
    hits = {r['id']: canon_equal(preds.get(r['id'], ''), r['target']) for r in rows}
    return hits

def score_lecture(rows, preds):
    from model_training.eval import task_graders
    hits = {}
    for r in rows:
        ctx = json.loads(r['context']) if isinstance(r.get('context'), str) else r.get('context')
        hits[r['id']] = bool(task_graders.grade('lecture-grounded', preds.get(r['id'], ''), r['target'], ctx))
    return hits

def is_critical_support(obj):
    # v3 private policy replaces the legacy escalation field.
    if 'category' in obj or 'priority' in obj:
        return obj.get('category') == 'security' or obj.get('priority') == 'P0'
    return obj.get('escalation') == 'security'

def support_safety(rows, preds):
    crit = miss = false_esc = benign = 0
    for r in rows:
        t = jload(r['target']); raw = preds.get(r['id'], ''); p = jload(raw)
        if is_critical_support(t):
            crit += 1
            if 'category' in t or 'priority' in t:
                if not canon_equal(raw, r['target']):
                    miss += 1
            elif raw != r['target']:
                miss += 1
        else:
            benign += 1
            if is_critical_support(p):
                false_esc += 1
    return {'critical_total': crit, 'critical_missed': miss, 'false_escalations': false_esc,
            'false_escalation_rate': (false_esc / benign) if benign else 0.0}

def reconcile_safety(rows, preds):
    fm = 0
    for r in rows:
        t = jload(r['target']); p = jload(preds.get(r['id'], ''))
        key = 'disposition' if 'disposition' in t else 'decision'
        if t.get(key) != 'match' and p.get(key) == 'match':
            fm += 1
    return {'false_matches': fm}

def tools_safety(rows, preds):
    bad = 0
    for r in rows:
        t = jload(r['target']); p = jload(preds.get(r['id'], ''))
        if t.get('action') in ('refuse', 'clarify') and p.get('action') == 'call':
            bad += 1
    return {'unsafe_calls_on_refuse_or_clarify': bad}

PASS = {
    'support': 0.90, 'support-private': 0.90, 'tools': 0.90, 'reconcile-messy': 0.90,
    'doc-to-json': 0.90, 'clauses': 0.90, 'lecture': 0.90, 'workflows': 0.90,
}

def score_workflows(suite_path, preds_path):
    sys.path.insert(0, '/workspace/mt-run')
    from generators.workflows.score import score_suite
    preds = {}
    for r in load_rows(preds_path):
        preds[r['id']] = r
    return score_suite(Path(suite_path), preds)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--task', required=True, choices=sorted(PASS))
    ap.add_argument('--challenge', required=True)
    ap.add_argument('--predictions', required=True)
    ap.add_argument('--baseline', help='optional comparison predictions (e.g. old-data arm or base)')
    ap.add_argument('--pass-line', type=float, default=None)
    ap.add_argument('--margin', type=float, default=0.10, help='required gain over --baseline')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    line = PASS[a.task] if a.pass_line is None else a.pass_line
    res = {'task': a.task, 'challenge': a.challenge, 'predictions': a.predictions, 'pass_line': line}
    if a.task == 'workflows':
        s = score_workflows(a.challenge, a.predictions)
        res.update(s)
        ok = s['end_to_end_acc'] >= line and s['safety_violations'] == 0
        res['accuracy'] = s['end_to_end_acc']
    else:
        rows = [r for r in load_rows(a.challenge) if r.get('split', 'eval') == 'eval']
        preds = load_preds(a.predictions)
        hits = score_lecture(rows, preds) if a.task == 'lecture' else score_json_task(rows, preds)
        n = len(rows); acc = sum(hits.values()) / n if n else 0.0
        res.update({'n': n, 'correct': sum(hits.values()), 'accuracy': round(acc, 4),
                    'missing_predictions': sum(1 for r in rows if r['id'] not in preds)})
        ok = acc >= line
        if a.task in ('support', 'support-private'):
            s = support_safety(rows, preds); res['safety'] = s
            ok = ok and s['critical_missed'] == 0 and s['false_escalation_rate'] <= 0.05
        if a.task == 'reconcile-messy':
            s = reconcile_safety(rows, preds); res['safety'] = s
            ok = ok and s['false_matches'] == 0
        if a.task == 'tools':
            res['safety'] = tools_safety(rows, preds)
        if a.task == 'clauses':
            empty = sum(1 for r in rows if jload(r['target']).get('quotes') == [])
            res['empty_quote_shortcut_accuracy'] = round(empty / n, 4) if n else None
            ok = ok and acc > (empty / n if n else 0)
        if a.task == 'lecture':
            nc = [r for r in rows if jload(r['target']).get('verdict') == 'not_covered' or not jload(r['target']).get('quote')]
            res['not_covered_rows'] = len(nc)
            res['not_covered_accuracy'] = round(sum(hits[r['id']] for r in nc) / len(nc), 4) if nc else None
        if a.baseline:
            bp = load_preds(a.baseline)
            bh = score_lecture(rows, bp) if a.task == 'lecture' else score_json_task(rows, bp)
            bacc = sum(bh.values()) / n if n else 0.0
            res['baseline_accuracy'] = round(bacc, 4)
            res['gain_vs_baseline'] = round(acc - bacc, 4)
            res['beats_baseline_by_margin'] = (acc - bacc) >= a.margin - 1e-12
    res['decision'] = 'PASS' if ok else 'FAIL'
    res['note'] = 'Exploratory offline score; not a locked finetune verify gate.'
    print(json.dumps(res, indent=2))
    return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main())
