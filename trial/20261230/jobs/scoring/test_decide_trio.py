#!/usr/bin/env python3
"""Tests for decide_trio.py. Self-contained synthetic data; no network, no paid calls."""
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    tmp = Path(tempfile.mkdtemp(prefix='feldy-trio-'))
    rows = [{'id': f'r{i}', 'split': 'eval', 'prompt': f'question {i}',
             'target': json.dumps({'answer': i})} for i in range(100)]
    ch = tmp / 'challenge.jsonl'
    tr = tmp / 'quick_matched.jsonl'
    ch.write_text(''.join(json.dumps(r) + '\n' for r in rows[:0]) + ''.join(json.dumps(r) + '\n' for r in rows))
    tr.write_text(json.dumps({'id': 'train', 'split': 'train'}) + '\n')

    def sha(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    c = {'id': 'TEST', 'task': 'doc-to-json', 'base_model': 'synthetic', 'risk': 'synthetic',
         'dataset': {'new_arm': str(tr), 'sha256': sha(tr), 'challenge': str(ch) + ' (100 rows)',
                     'challenge_sha256': sha(ch), 'rule_spec': 'synthetic.yaml'},
         'trio': {'b_new_data_finetune': {'command': 'none', 'offline_cost_usd': 1.05},
                  'c_old_data_ablation': {'command': 'none', 'offline_cost_usd': 1.05}},
         'economics': {}}
    cand = tmp / 'candidates.json'
    cand.write_text(json.dumps([c]))

    def pred(n):
        p = tmp / f'pred-{n}.json'
        p.write_text(json.dumps({r['id']: (r['target'] if i < n else '{}') for i, r in enumerate(rows)}))
        return p

    checks = []

    def run(name, expected, args):
        out = subprocess.run([sys.executable, str(HERE / 'decide_trio.py'), '--candidates', str(cand),
                              '--candidate', 'TEST', '--task', 'doc-to-json', *map(str, args)],
                             capture_output=True, text=True)
        try:
            res = json.loads(out.stdout)
        except Exception:
            raise SystemExit(f'{name}: script failed\n{out.stdout}\n{out.stderr}')
        decision = res['decision']
        expected_code = 2 if expected == 'HOLD' else 0
        checks.append((name, expected, decision, out.returncode == expected_code))
        return res

    run('data check', 'DATA_OK', ['--check-only'])
    run('zero-shot passes', 'NO_GO', ['--base', pred(95), '--base-with-spec', pred(96)])
    run('spec passes', 'ECONOMIC_ONLY', ['--base', pred(20), '--base-with-spec', pred(90)])
    run('both miss', 'ELIGIBLE_FOR_APPROVAL', ['--base', pred(20), '--base-with-spec', pred(89)])
    run('audit hold', 'HOLD', ['--base', pred(20), '--base-with-spec', pred(50), '--audit-hold', 'test blocker'])
    run('spec pass absent', 'HOLD', ['--base', pred(20)])
    run('one trained arm', 'HOLD', ['--base', pred(20), '--base-with-spec', pred(50), '--new', pred(95)])
    memo = tmp / 'memo.md'
    res = run('trio passes', 'TRIO_PASSED_EXPLORATORY',
              ['--base', pred(20), '--base-with-spec', pred(50), '--new', pred(95), '--old', pred(85),
               '--memo', memo, '--synthetic'])
    run('ablation too close', 'TRIO_FAILED',
        ['--base', pred(20), '--base-with-spec', pred(50), '--new', pred(95), '--old', pred(86)])
    run('new arm fails', 'TRIO_FAILED',
        ['--base', pred(20), '--base-with-spec', pred(50), '--new', pred(80), '--old', pred(40)])

    missing = tmp / 'missing.json'
    d = json.loads(pred(20).read_text()); d.pop('r0'); missing.write_text(json.dumps(d))
    run('missing prediction', 'HOLD', ['--base', missing, '--base-with-spec', pred(50)])
    unknown = tmp / 'unknown.json'
    d = json.loads(pred(20).read_text()); d['other'] = '{}'; unknown.write_text(json.dumps(d))
    run('unknown id', 'HOLD', ['--base', unknown, '--base-with-spec', pred(50)])
    dup = tmp / 'dup.jsonl'
    lines = [json.dumps({'id': k, 'prediction': v}) for k, v in json.loads(pred(20).read_text()).items()]
    dup.write_text(''.join(l + '\n' for l in lines))
    run('complete jsonl', 'ELIGIBLE_FOR_APPROVAL', ['--base', dup, '--base-with-spec', pred(50)])
    dup.write_text(''.join(l + '\n' for l in lines + lines[:1]))
    run('duplicate prediction', 'HOLD', ['--base', dup, '--base-with-spec', pred(50)])

    text = memo.read_text() if memo.exists() else ''
    checks.append(('memo labeled synthetic', 'labeled', 'labeled' if 'SYNTHETIC TEST OUTPUT' in text else 'missing', True))
    pair = res.get('paired', {}).get('b_vs_c', {})
    okpair = pair.get('first_only_correct') == 10 and pair.get('second_only_correct') == 0
    checks.append(('paired counts', '10/0', f"{pair.get('first_only_correct')}/{pair.get('second_only_correct')}", okpair))

    ch.write_text(ch.read_text() + ' ')
    run('changed data', 'HOLD', ['--check-only'])

    bad = [x for x in checks if x[1] != x[2] or not x[3]]
    for x in checks:
        print(('BAD ' if x in bad else 'ok  ') + ' | '.join(map(str, x[:3])))
    print(f'{len(checks) - len(bad)}/{len(checks)} checks matched expectations')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
