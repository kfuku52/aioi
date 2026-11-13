"""Re-run the sealed MAD cohort and pair the old binary against the new one."""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import traceback

from common import command
from mad_rooting_study import capture, engine, init_db, score, THREADS
from mad_rooting_readout import normalize_command
from common import execute
from common import dump, sha


def run(original, work, phase, binary, design, previous=None):
    work.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((original / 'manifest.json').read_bytes())
    plan = manifest['plan']
    settings = json.loads(design.read_bytes())
    methods = settings['methods']
    newton = settings.get('newton_candidate',False)
    path = original / 'cohort.sqlite3'
    assert sha(path) == manifest['cohort_sha256']
    assert sha(original / 'main.sqlite3') == json.loads((original / 'main-status.json').read_bytes())['results_sha256']
    with sqlite3.connect(path) as db:
        rows = db.execute('SELECT id,input_json,truth_json FROM families WHERE phase=? ORDER BY id',
                          ('pilot' if phase == 'pilot' else 'main',)).fetchall()
    with sqlite3.connect(original / 'main.sqlite3') as db:
        prior = {(r['family'], r['condition']): r for raw, in db.execute("SELECT record_json FROM results WHERE method LIKE '%:0'")
                 for r in [json.loads(raw)]}
    if phase == 'profile-cohort':
        assert newton
        methods = ['before_on','aioi_on']
    elif phase.startswith('profile'):
        rows = [row for s in plan['simulation']['strata'] for row in sorted(
            (r for r in rows if json.loads(r[2])['stratum'] == s),
            key=lambda r: hashlib.sha256(r[0].encode()).digest())[:4]]
        methods = ['aioi_off', 'aioi_on'] if phase == 'profile-before' else ['aioi_on']
    baseline = manifest['engines']['aioi']
    previous_sha = None
    if previous:
        previous_sha = sha(previous/'main.sqlite3')
        assert previous_sha == json.loads((previous/'main-status.json').read_bytes())['sha256']
        previous_manifest = json.loads((previous/'main-manifest.json').read_bytes())
        assert previous_manifest['cohort_sha256'] == manifest['cohort_sha256']
        baseline = previous_manifest['engines']['aioi']
    engines = manifest['engines'] | {'before': baseline, 'aioi': engine(binary)}
    if phase == 'profile-cohort':
        engines['before'] = engines['aioi']
    assert all(engine(Path(e['path'])) == e for e in engines.values())
    dump(work / f'{phase}-manifest.json', dict(plan=plan, methods=methods, cohort_sha256=sha(path),
         design_sha256=sha(design), script_sha256=sha(Path(__file__)), engines=engines,
         families=[r[0] for r in rows], original_results_sha256=sha(original / 'main.sqlite3'),
         previous_results_sha256=previous_sha, newton_candidate=newton))
    db = init_db(work / f'{phase}.sqlite3')
    counts = Counter()
    for index, (family, raw_inputs, raw_truth) in enumerate(rows):
        inputs, truth = json.loads(raw_inputs), json.loads(raw_truth)
        for rep in range(plan['repetitions'] if phase == 'main' else 1):
            offset = (index + rep) % len(methods)
            for condition in methods[offset:] + methods[:offset]:
                name, switch = condition.split('_')
                mad = switch == 'on'
                native = name != 'generax'
                method = 'aioi_DTL' if native else 'GeneRax_DTL'
                with tempfile.TemporaryDirectory(prefix='aioi-mad-speed-') as temp:
                    root = Path(temp)
                    inp, out = root/'inputs', root/'output'
                    inp.mkdir()
                    texts = {'species.nwk':inputs['species_tree'], 'initial.nwk':inputs['initial'],
                             'alignment.fasta':inputs['alignment'], 'mapping.json':json.dumps(inputs['mapping']),
                             'mapping.tsv':'gene\tspecies\n' + ''.join(f'{g}\t{s}\n' for g,s in sorted(inputs['mapping'].items()))}
                    for filename, value in texts.items():
                        (inp/filename).write_text(value)
                    argv = command(method, Path(engines[name]['path']), inp, out, model='JC')
                    if not native:
                        argv.append('--unrooted-gene-tree')
                    if mad:
                        argv.append('--mad-rooting')
                    input_hashes = {filename:sha(inp/filename) for filename in texts}
                    previous = prior.get((family, ('aioi_' + switch) if native else condition))
                    if previous:
                        assert input_hashes == previous['input_sha256']
                        current = normalize_command({'measurement':{'argv':argv}})
                        assert current[1:] == normalize_command(previous)[1:]
                    candidate = newton and condition == 'aioi_on'
                    if candidate:
                        argv.append('--mad-branch-newton')
                    if phase.startswith('profile'):
                        argv.extend(['--profile-timing',str(out/'timing.json')])
                    measurement = execute(argv, root, plan['limits']['wall_seconds'], env=dict(os.environ, **THREADS))
                    code = measurement['exit_code']
                    status = ('timeout' if measurement['timed_out'] else 'success' if code == 0
                              else 'partial' if native and code == 6 else 'failed')
                    if measurement['peak_RSS_bytes'] > plan['limits']['rss_postcheck_bytes']:
                        status = 'memory-budget-exceeded'
                    result = dict(family=family, stratum=truth['stratum'], condition=condition, repetition=rep,
                                  status=status, measurement=measurement, true_T2=len(truth['T2']), input_sha256=input_hashes)
                    if status in ('success','partial'):
                        try:
                            result['science'] = json.loads(json.dumps(score(out, method, mad, inputs, truth)))
                            if previous and 'science' in previous:
                                result['matches_original_science'] = result['science'] == previous['science']
                            if phase.startswith('profile'):
                                result['timing'] = json.loads((out/'timing.json').read_bytes())
                        except Exception:
                            result.update(status='validation-failed', error=traceback.format_exc())
                            result.pop('science',None)
                    key = f'{condition}:{rep}'
                    capture(db, family, key, root)
                    db.execute('INSERT INTO results VALUES(?,?,?)', (family,key,json.dumps(result)))
                    db.commit()
                    counts[result['status']] += 1
                    if result['status'] != 'success' or (not candidate and result.get('matches_original_science') is False):
                        print(json.dumps(result), flush=True)
        if index % 10 == 0 or index + 1 == len(rows):
            print(json.dumps(dict(phase=phase, families_complete=index+1, statuses=counts)), flush=True)
    assert db.execute('PRAGMA integrity_check').fetchone() == ('ok',)
    db.close()
    assert sha(path) == manifest['cohort_sha256']
    assert all(engine(Path(e['path'])) == e for e in engines.values())
    dump(work/f'{phase}-status.json', dict(statuses=counts, sha256=sha(work/f'{phase}.sqlite3')))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['profile-before','profile-after','profile-cohort','pilot','main'])
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--aioi', type=Path, required=True)
    parser.add_argument('--design', type=Path, default=Path(__file__).with_name('mad-speed-plan-v1.json'))
    parser.add_argument('--previous', type=Path, help='Use the latest sealed rerun as the timing baseline')
    args = parser.parse_args()
    run(args.original, args.work, args.phase, args.aioi, args.design, args.previous)
