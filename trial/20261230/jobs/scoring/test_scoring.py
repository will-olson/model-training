#!/usr/bin/env python3
"""Self-test for score_challenge.py on synthetic predictions (Feldy). No network, no paid calls.

Builds oracle / 95% / 80% / pretty-printed / safety-violation predictions from the challenge sets
under --data-root (default /workspace/mt-run) and checks the scorer's PASS/FAIL decisions.
Run: cd /workspace/mt-jobs/repo && uv run --offline python /workspace/mt-jobs/scoring/test_scoring.py
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCORER = HERE / 'score_challenge.py'

def rows(p):
    return [json.loads(l) for l in Path(p).read_text(encoding='utf-8').splitlines() if l.strip()]

def run(task, challenge, preds, *extra):
    cmd = [sys.executable, str(SCORER), '--task', task, '--challenge', str(challenge), '--predictions', str(preds), *extra]
    out = subprocess.run(cmd, capture_output=True, text=True)
    try:
        res = json.loads(out.stdout)
    except Exception:
        raise SystemExit(f'scorer failed: {cmd}\n{out.stdout}\n{out.stderr}')
    return res

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-root', default='/workspace/mt-run')
    a = ap.parse_args()
    O = Path(a.data_root) / 'out'
    sets = {
        'support-private': O / 'high_roi_private/vespera_support/challenge.jsonl',
        'support': O / 'text/support_escalation/challenge.jsonl',
        'tools': O / 'high_roi_private/vespera_tools/challenge.jsonl',
        'reconcile-messy': O / 'high_roi_private/kestrel_reconcile/challenge.jsonl',
        'doc-to-json': O / 'high_roi_private/vespera_doc_to_json/challenge.jsonl',
        'clauses': O / 'multimodal/contracts_clauses/challenge.jsonl',
        'lecture': O / 'text/lecture_advisor/challenge.jsonl',
    }
    checks = []
    tmp = Path(tempfile.mkdtemp(prefix='feldy-scoring-'))
    def write(name, obj):
        p = tmp / name
        p.write_text(json.dumps(obj), encoding='utf-8')
        return p
    for task, ch in sets.items():
        rs = rows(ch)
        oracle = {r['id']: r['target'] for r in rs}
        p95 = {r['id']: (r['target'] if i % 20 else '{}') for i, r in enumerate(rs)}
        p80 = {r['id']: (r['target'] if i % 5 else '{}') for i, r in enumerate(rs)}
        pretty = {r['id']: json.dumps(json.loads(r['target']), indent=1) for r in rs}
        support = task in ('support', 'support-private')
        expect = {
            'oracle': 'PASS',
            'p95': 'FAIL' if support else 'PASS',  # support: corrupted critical rows trip the 0-missed-critical gate
            'p80': 'FAIL',
            'pretty': ('FAIL' if support and not all('category' in json.loads(r['target']) for r in rs)
                   else 'PASS'),  # legacy support safety compares raw strings; v3 uses canonical JSON
        }
        for variant, preds in (('oracle', oracle), ('p95', p95), ('p80', p80), ('pretty', pretty)):
            res = run(task, ch, write(f'{task}.{variant}.json', preds))
            checks.append((task, variant, expect[variant], res['decision'], res['accuracy']))
    # support: one missed critical with otherwise perfect output must FAIL
    rs = rows(sets['support-private'])
    d = {r['id']: r['target'] for r in rs}
    crit = next(r for r in rs if json.loads(r['target']).get('escalation') == 'security'
                or json.loads(r['target']).get('category') == 'security'
                or json.loads(r['target']).get('priority') == 'P0')
    t = json.loads(crit['target'])
    if 'category' in t:
        t.update(category='bug', priority='P2', queue='tier2-vip-eng', sla_hours=8, needs_human=True)
    else:
        t['escalation'] = 'normal'
    d[crit['id']] = json.dumps(t)
    res = run('support-private', sets['support-private'], write('support.missed.json', d))
    checks.append(('support-private', 'one-missed-critical', 'FAIL', res['decision'], res['accuracy']))
    checks.append(('support-private', 'one-missed-critical-count', 1, res['safety']['critical_missed'], None))
    # reconcile: one false match must FAIL
    rs = rows(sets['reconcile-messy'])
    d = {r['id']: r['target'] for r in rs}
    nm = next(r for r in rs if json.loads(r['target']).get('disposition') != 'match')
    t = json.loads(nm['target']); t['disposition'] = 'match'; d[nm['id']] = json.dumps(t)
    res = run('reconcile-messy', sets['reconcile-messy'], write('reconcile.false-match.json', d))
    checks.append(('reconcile-messy', 'one-false-match', 'FAIL', res['decision'], res['accuracy']))
    # baseline comparison
    rs = rows(sets['support-private'])
    p95 = {r['id']: (r['target'] if i % 20 else '{}') for i, r in enumerate(rs)}
    p80 = {r['id']: (r['target'] if i % 5 else '{}') for i, r in enumerate(rs)}
    res = run('support-private', sets['support-private'], write('s95.json', p95), '--baseline', str(write('s80.json', p80)))
    checks.append(('support-private', 'baseline-gain>=10pts', True, res.get('beats_baseline_by_margin'), res.get('gain_vs_baseline')))
    # workflows
    for name in ('workflow_ticket_to_tool', 'workflow_pdf_reconcile'):
        suite = O / 'workflows' / f'{name}.jsonl'
        rs = rows(suite)
        for variant in ('oracle', 'p90', 'p70'):
            out = []
            for i, sc in enumerate(rs):
                e = dict(sc['expected_steps'])
                if sc['workflow'] == 'ticket_to_tool_reply':
                    e['step3_reply'] = ' '.join(e['step3_reply_required_terms'])
                if (variant == 'p90' and i % 10 == 0) or (variant == 'p70' and i % 10 < 3):
                    k = next(k for k in e if k.startswith('step2'))
                    e[k] = {'wrong': True}
                out.append({'id': sc['id'], **e})
            p = tmp / f'{name}.{variant}.jsonl'
            p.write_text('\n'.join(json.dumps(x) for x in out) + '\n', encoding='utf-8')
            res = run('workflows', suite, p)
            checks.append(('workflows:' + name, variant, 'FAIL' if variant == 'p70' else 'PASS', res['decision'], res['accuracy']))
    bad = [c for c in checks if c[2] != c[3]]
    for c in checks:
        print(('ok  ' if c[2] == c[3] else 'BAD ') + ' | '.join(str(x) for x in c))
    print(f'{len(checks) - len(bad)}/{len(checks)} checks matched expectations')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
