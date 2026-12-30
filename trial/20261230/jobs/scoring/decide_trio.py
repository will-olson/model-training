#!/usr/bin/env python3
"""Offline decision for one (a)/(b)/(c) trio. No network and no paid calls.

Checks the candidate's recorded data hashes, scores the base passes (a), and, when present,
the new-data arm (b) and old-data ablation (c). Prints JSON and optionally writes a draft memo.
Nothing this script prints authorizes spending.

  cd /workspace/mt-jobs/repo && uv run --offline python trial/20261230/jobs/scoring/decide_trio.py \
    --candidate P2-vespera-doc-private-schema-qwen06b --task doc-to-json --check-only
"""
import argparse, hashlib, json, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score_challenge as sc

ROOTS = list(HERE.parents)
REPO = next((p for p in ROOTS if (p / 'src' / 'model_training').is_dir()), Path('/workspace/mt-jobs/repo'))
# Prefer the repository that contains this copy of the script.
sys.path.insert(0, str(REPO / 'src'))
TASKS = [t for t in sorted(sc.PASS) if t != 'workflows']


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def clean_path(p):
    return re.sub(r'\s+\((?:\d+ rows|\d+/\d+)\)$', '', p)


def find_candidates(explicit=None):
    if explicit:
        return Path(explicit)
    for p in (HERE.parent / 'candidates.json', Path('/workspace/mt-jobs/candidates.json')):
        if p.exists():
            return p
    raise SystemExit('candidates.json not found')


def check_data(c):
    ds = c['dataset']
    items = [
        ('new-data arm', ds.get('new_arm'), ds.get('sha256')),
        ('challenge', ds.get('challenge'), ds.get('challenge_sha256')),
    ]
    if ds.get('new_arm') and '/' in ds['new_arm']:
        d = Path(clean_path(ds['new_arm'])).parent
        items.append(('full train/eval', str(d / 'train_eval.jsonl'), ds.get('full_train_eval_sha256')))
        items.append(('manifest', str(d / 'manifest.json'), ds.get('manifest_sha256')))
    out = []
    for label, p, expected in items:
        if not p or not expected:
            continue
        path = Path(clean_path(p))
        if not path.is_absolute():
            path = REPO / path
        actual = sha(path) if path.is_file() else None
        out.append({'item': label, 'path': str(path), 'expected': expected, 'actual': actual,
                    'ok': actual == expected})
    return out


def strict_preds(path, ids):
    """Load predictions and refuse duplicate or unknown ids."""
    text = Path(path).read_text(encoding='utf-8')
    problems = []

    def pairs(ps):
        d = {}
        for k, v in ps:
            if k in d:
                problems.append(f'duplicate id {k}')
            d[k] = v
        return d

    obj = None
    try:
        obj = json.loads(text, object_pairs_hook=pairs)
    except json.JSONDecodeError:
        obj = None
    if isinstance(obj, dict):
        keys = list(obj)
    else:
        if isinstance(obj, list):
            recs = obj
        else:
            recs = [json.loads(l) for l in text.splitlines() if l.strip()]
        keys = [r['id'] for r in recs]
        seen = set()
        for k in keys:
            if k in seen:
                problems.append(f'duplicate id {k}')
            seen.add(k)
    unknown = [k for k in keys if k not in ids]
    if unknown:
        problems.append(f'{len(unknown)} unknown ids (first: {unknown[0]})')
    missing = [k for k in ids if k not in set(keys)]
    if missing:
        problems.append(f'{len(missing)} missing predictions')
    return sc.load_preds(path), problems


def wilson(k, n, z=1.96):
    if not n:
        return [None, None]
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, mid - half), 4), round(min(1.0, mid + half), 4)]


def mcnemar(x, y):
    """Exact two-sided McNemar test on paired boolean hits."""
    b = sum(1 for i in x if x[i] and not y[i])
    c = sum(1 for i in x if y[i] and not x[i])
    n = b + c
    if n == 0:
        p = 1.0
    else:
        tail = sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / (2 ** n)
        p = min(1.0, 2 * tail)
    return {'first_only_correct': b, 'second_only_correct': c, 'p_value': round(p, 6)}


def evaluate(task, rows, preds, line):
    hits = sc.score_lecture(rows, preds) if task == 'lecture' else sc.score_json_task(rows, preds)
    n = len(rows)
    k = sum(hits.values())
    acc = k / n
    safety = {}
    safe = True
    if task in ('support', 'support-private'):
        safety = sc.support_safety(rows, preds)
        safe = safety['critical_missed'] == 0 and safety['false_escalation_rate'] <= 0.05
    elif task == 'reconcile-messy':
        safety = sc.reconcile_safety(rows, preds)
        safe = safety['false_matches'] == 0
    elif task == 'tools':
        safety = sc.tools_safety(rows, preds)
    extra = True
    if task == 'clauses':
        empty = sum(1 for r in rows if sc.jload(r['target']).get('quotes') == [])
        extra = k > empty
    return hits, {'n': n, 'correct': k, 'accuracy': round(acc, 4), 'wilson_95': wilson(k, n),
                  'safety': safety, 'safe': safe, 'pass': bool(acc >= line and safe and extra)}


def decide(a):
    cands = json.loads(find_candidates(a.candidates).read_text())
    matches = [c for c in cands if c['id'] == a.candidate]
    if not matches:
        raise SystemExit(f'unknown candidate: {a.candidate}')
    c = matches[0]
    if not a.check_only and 'PHRASEBANK-P1' in c.get('gold_gate', {}).get('blocker_ids', []) and not a.audit_hold:
        a.audit_hold = c.get('nzchiefy_flag') or 'PHRASEBANK-P1'
    if not a.check_only and str(c.get('funding_status', '')).startswith('(b) on hold'):
        if not a.audit_hold:
            a.audit_hold = c.get('nzchiefy_flag') or c['funding_status']
    res = {'candidate': c['id'], 'task': a.task, 'decision': None, 'reasons': [],
           'note': 'Exploratory draft. Every paid step still needs William approval and a live quote.'}
    checks = check_data(c)
    res['data_checks'] = checks
    bad = [x for x in checks if not x['ok']]
    if not checks or bad:
        res['decision'] = 'HOLD'
        res['reasons'].append('Recorded data hashes are missing or differ from the files on disk. Refresh before continuing.')
        return c, res
    if a.check_only:
        res['decision'] = 'DATA_OK'
        return c, res

    ch = [x for x in checks if x['item'] == 'challenge'][0]['path']
    rows = [r for r in sc.load_rows(ch) if r.get('split', 'eval') == 'eval']
    if not rows:
        res.update(decision='HOLD', reasons=['Challenge set is empty.'])
        return c, res
    ids = [r['id'] for r in rows]
    if len(set(ids)) != len(ids):
        res.update(decision='HOLD', reasons=['Challenge set has duplicate ids.'])
        return c, res
    line = sc.PASS[a.task]
    res['pass_line'] = line
    arms = {'a_zero_shot': a.base, 'a_with_spec': a.base_with_spec, 'b_new_data': a.new, 'c_old_data': a.old}
    hits, scores, problems = {}, {}, []
    if not a.base:
        problems.append('Base zero-shot predictions are required (--base).')
    if c['dataset'].get('rule_spec') and not a.base_with_spec:
        problems.append('Private-knowledge task needs the base pass with the rule spec in the prompt (--base-with-spec).')
    if bool(a.new) != bool(a.old):
        problems.append('Supply both (b) new-data and (c) old-data predictions, or neither.')
    for name, path in arms.items():
        if not path:
            continue
        preds, errs = strict_preds(path, set(ids))
        problems += [f'{name}: {e}' for e in errs]
        hits[name], scores[name] = evaluate(a.task, rows, preds, line)
    res['scores'] = scores
    if problems:
        res.update(decision='HOLD', reasons=problems)
        return c, res

    base = [n for n in ('a_zero_shot', 'a_with_spec') if n in scores]
    best = max(base, key=lambda n: (scores[n]['pass'], scores[n]['correct']))
    res['best_base'] = best
    eps = 1e-12
    if not a.new:
        if scores['a_zero_shot']['pass']:
            res.update(decision='NO_GO', reasons=['Zero-shot base already meets the pass line and safety gates.'])
        elif 'a_with_spec' in scores and scores['a_with_spec']['pass']:
            res.update(decision='ECONOMIC_ONLY', reasons=['Base meets the pass line when the rule spec is in the prompt. A fine-tune is only a serving-cost choice.'])
        else:
            res.update(decision='ELIGIBLE_FOR_APPROVAL', reasons=['Every base pass misses the pass line or a safety gate.'])
            if a.audit_hold:
                res['decision'] = 'HOLD'
                res['reasons'].append('Audit hold: ' + a.audit_hold)
        return c, res

    res['paired'] = {'b_vs_c': mcnemar(hits['b_new_data'], hits['c_old_data']),
                     'b_vs_best_base': mcnemar(hits['b_new_data'], hits[best])}
    b = scores['b_new_data']
    reasons = []
    if scores['a_zero_shot']['pass']:
        reasons.append('Zero-shot base already passed; the fine-tune was not needed.')
    if not b['pass']:
        reasons.append('(b) misses the pass line or a safety gate.')
    if b['correct'] < max(scores[n]['correct'] for n in base):
        reasons.append('(b) is below the best base pass.')
    gain = (b['correct'] - scores['c_old_data']['correct']) / len(rows)
    res['gain_b_vs_c'] = round(gain, 4)
    if gain + eps < a.margin:
        reasons.append(f'(b) is less than {a.margin * 100:.0f} points above old-data ablation (c).')
    unsafe = b['safety'].get('unsafe_calls_on_refuse_or_clarify', 0)
    if a.task == 'tools':
        for ref in ('c_old_data',):
            before = scores[ref]['safety'].get('unsafe_calls_on_refuse_or_clarify', 0)
            if unsafe > before:
                reasons.append(f'(b) made {unsafe} tool calls on refuse/clarify cases, more than (c) ({before}).')
    if a.task == 'lecture':
        nc = [r['id'] for r in rows if sc.jload(r['target']).get('verdict') == 'not_covered' or not sc.jload(r['target']).get('quote')]
        if nc:
            nb = sum(hits['b_new_data'][i] for i in nc)
            nold = sum(hits['c_old_data'][i] for i in nc)
            res['not_covered'] = {'n': len(nc), 'b_correct': nb, 'c_correct': nold}
            if nb < nold:
                reasons.append(f'(b) drops on not-covered lecture rows: {nb}/{len(nc)} vs (c) {nold}/{len(nc)}.')
    if a.audit_hold:
        res['audit_hold'] = a.audit_hold
    res['decision'] = 'TRIO_FAILED' if reasons else 'TRIO_PASSED_EXPLORATORY'
    res['reasons'] = reasons or ['(b) meets the pass line and safety gates, matches or beats the best base, and beats (c) by the required margin. A locked verify is still needed for a durable claim.']
    if a.audit_hold:
        res['decision'] = 'HOLD'
        res['reasons'].append('Audit hold: ' + a.audit_hold)
    return c, res


def memo(c, res, synthetic=False):
    ds = c['dataset']
    e = c.get('economics', {})
    L = [f"# Go/no-go memo: {c['id']}", '']
    if synthetic:
        L += ['**SYNTHETIC TEST OUTPUT. These predictions were generated to test the script; they are not model results.**', '']
    L += [f"Decision suggested: **{res['decision']}**", '', 'Decision owner: William. Nothing here approves a spend.', '']
    L += [f"- {r}" for r in res['reasons']]
    L += ['', '## Data', f"- Task / base: {c['task']} / {c.get('base_model')}",
          f"- New-data arm: {ds.get('new_arm')} (sha256 {ds.get('sha256')})",
          f"- Challenge: {ds.get('challenge')} (sha256 {ds.get('challenge_sha256')})", '']
    if res.get('scores'):
        L += ['## Scores', f"Pass line: {res['pass_line']}", '', '| Arm | Correct | Accuracy | Wilson 95% | Safety | Pass |', '|---|---|---|---|---|---|']
        for n, s in res['scores'].items():
            L.append(f"| {n} | {s['correct']}/{s['n']} | {s['accuracy']:.4f} | {s['wilson_95'][0]:.4f}-{s['wilson_95'][1]:.4f} | {json.dumps(s['safety'])} | {'PASS' if s['pass'] else 'FAIL'} |")
        L.append('')
    if res.get('paired'):
        L += ['## Paired comparisons', 'Exact McNemar test; informational, the decision uses the stated pass lines.', '']
        for n, p in res['paired'].items():
            L.append(f"- {n}: first only correct {p['first_only_correct']}, second only correct {p['second_only_correct']}, p = {p['p_value']}")
        L.append('')
    t = c['trio']
    L += ['## Proposed paid arms', f"- (b): {t['b_new_data_finetune'].get('command')} (offline ceiling USD {t['b_new_data_finetune'].get('offline_cost_usd')})",
          f"- (c): {t['c_old_data_ablation'].get('command')} (offline ceiling USD {t['c_old_data_ablation'].get('offline_cost_usd')})",
          '- Live quote: William runs quote.', '', '## Economics (ESTIMATE)']
    if 'small_finetuned_usd_per_1k_calls' in e:
        L += [f"- Volume: {e.get('assumed_daily_volume')}",
              f"- Per 1,000 calls: small fine-tuned USD {e['small_finetuned_usd_per_1k_calls']}; large prompted USD {e['large_prompted_usd_per_1k_calls']}.",
              f"- Payback: {e.get('payback_days')} days."]
        L += [f'- Price source: {p}' for p in e.get('price_sources', [])]
    else:
        L.append('- Unknown.')
    L += ['', '## Risks', f"- {c.get('risk')}"]
    if c.get('nzchiefy_flag'):
        L.append(f"- Audit: {c['nzchiefy_flag']}")
    L += ['', '## Approval', '- William: approve / decline / defer ____', '']
    return '\n'.join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--candidate', required=True)
    ap.add_argument('--candidates')
    ap.add_argument('--task', required=True, choices=TASKS)
    ap.add_argument('--base')
    ap.add_argument('--base-with-spec')
    ap.add_argument('--new')
    ap.add_argument('--old')
    ap.add_argument('--margin', type=float, default=0.10)
    ap.add_argument('--audit-hold', help='describe an open audit blocker; prevents an eligible decision')
    ap.add_argument('--check-only', action='store_true')
    ap.add_argument('--memo', help='write a draft Markdown memo to this path')
    ap.add_argument('--synthetic', action='store_true', help='label the memo as synthetic test output')
    a = ap.parse_args()
    c, res = decide(a)
    print(json.dumps(res, indent=2))
    if a.memo:
        Path(a.memo).write_text(memo(c, res, a.synthetic), encoding='utf-8')
    return 2 if res['decision'] == 'HOLD' else 0


if __name__ == '__main__':
    sys.exit(main())
