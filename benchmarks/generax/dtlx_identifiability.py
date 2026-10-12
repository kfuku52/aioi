"""Posthoc true-tree / inferred-tree profiles; never retunes frozen inference."""
import argparse
import hashlib
import json
import math
import subprocess
import time
from pathlib import Path

from trees import parse, summary
from conditions_metrics import metrics

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'benchmarks/results/dtlx-identifiability'
OLD = ROOT / 'benchmarks/results/dtlx-improved-heldout'
EXE = ROOT / '.validation/dtlx-identifiability/aioi_diagnostic'


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def key(text):
    return tuple(sorted(tuple(sorted(s)) for s in summary(parse(text))[2]))


def setup():
    assert not (BASE / 'protocol.json').exists(), 'Preserve existing diagnostics.'
    BASE.mkdir(parents=True, exist_ok=True)
    data = json.loads((OLD / 'datasets.json').read_text())
    results = json.loads((OLD / 'results.json').read_text())
    rows = []
    inputs = {}
    for d in data:
        if d['sites'] != 100 or d['start'] != 'NJ':
            continue
        if d['suite'] == 'X1' and d['eta_true'] not in [0, .5]:
            continue
        folder = BASE / 'data' / d['id']
        folder.mkdir(parents=True)
        truth = Path(d['truth']).read_text().strip()
        texts = {'truth': truth}
        aliases = []
        for r in results:
            if r['family'] != d['family'] or r['method'] not in ['DTL', 'X']:
                continue
            other = next(v for v in data if v['id'] == r['dataset'])
            if other['eta_true'] != d['eta_true']:
                continue
            text = Path(r['tree_path']).read_text().strip()
            name = next((k for k, v in texts.items() if key(v) == key(text)), None)
            if name is None:
                name = 'candidate' + str(len(texts))
                texts[name] = text
            aliases.append(dict(dataset=r['dataset'], method=r['method'], candidate=name,
                                output_directory=r['output_directory'], tree_path=r['tree_path'],
                                fitted_T=r['estimated_model']['dtl_parameters']['transfer'],
                                fitted_eta=r['estimated_model']['eta'],
                                original_RF=r['metrics']['unrooted_rf_normalized']))
            inputs[r['tree_path']] = sha(r['tree_path'])
        candidates = folder / 'candidates.tsv'
        candidates.write_text(''.join(f'{name}\t{text}\n' for name, text in texts.items()))
        rows.append(dict(id=d['id'], family=d['family'], suite=d['suite'], eta_true=d['eta_true'],
                         directory=d['directory'], truth=d['truth'], candidates=str(candidates),
                         alignments={str(n): next(v['alignment'] for v in data
                                                  if v['family'] == d['family'] and v['eta_true'] == d['eta_true']
                                                  and v['sites'] == n and v['start'] == 'NJ') for n in [100, 500]},
                         aliases=aliases, genes=d['genes'], candidate_count=len(texts)))
        for path in [Path(d['directory']) / 'species.nwk', Path(d['directory']) / 'mapping.tsv',
                     Path(d['truth']), candidates, *(Path(p) for p in rows[-1]['alignments'].values())]:
            inputs[str(path)] = sha(path)
    frozen = [ROOT / 'install-dtlx-improved/bin/aioi', ROOT / 'install-dtlx/bin/aioi',
              ROOT / 'install-optimized-final/bin/aioi', ROOT / 'build-dtlx-improved/libaioi_core.a',
              ROOT / 'build/libaioi_core.a', OLD / 'results.json', OLD / 'input-sha256.json',
              OLD / 'provenance.json', ROOT / 'AIOI_SPEC.md', ROOT / 'CODEX_PROMPT.md']
    frozen += [p for p in (ROOT / 'aioi_codex_spec_v0.3.0').rglob('*') if p.is_file()]
    dump(BASE / 'protocol.json', dict(posthoc=True, new_accuracy_claim=False,
         scope='All 28 prior families; X1 eta0/.5, MSC, joint; true U plus all distinct inferred U at 100/500 sites, NJ/random.',
         roots='all 2n-3 root positions', models=['DL', 'DTL', 'DLX', 'DTLX'],
         fit='Three fixed starts plus nested incumbents; bounded simplex and coordinate refinement; continuous global optimum not certified.',
         bounds=dict(DTL=[0, 20], eta=[0, 1]), observation='rho1, uniform origin, N>=1',
         gene_tree_fixed=True, transfer_positive_threshold=1e-5, likelihood_gain_threshold=1e-4,
         time_cap_per_scenario=300, T_eta_surface='six T values x five eta values; D/L reoptimized at selected true-U DTLX root',
         sequence_fit='JC, same fixed U, supplied/.1/.3 branch starts; up to 60 coordinate passes',
         limits=['T positivity is not transfer-event detection.',
                 'Roots and continuous parameters are fitted; undated propensities are not timed generating rates.',
                 'Known past outcomes may be diagnosed but are not an unseen test.'],
         frozen_files={str(p): sha(p) for p in frozen}, input_sha256=inputs,
         diagnostic_source_sha256={str(p): sha(p) for p in [ROOT / 'benchmarks/dtlx_identifiability.cpp', Path(__file__)]},
         diagnostic_executable_sha256=sha(EXE)))
    dump(BASE / 'datasets.json', rows)
    print(json.dumps(dict(scenarios=len(rows), families=len({r['family'] for r in rows}),
                          topologies=sum(r['candidate_count'] for r in rows))))


def command_run(command, path, timeout=300):
    start = time.monotonic()
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
        path.write_text(result.stdout)
        path.with_suffix('.stderr.log').write_text(result.stderr)
        record = dict(command=command, exit_code=result.returncode,
                      wall_seconds=time.monotonic() - start, status='success' if result.returncode == 0 else 'failed')
    except subprocess.TimeoutExpired as error:
        path.write_text((error.stdout or b'').decode() if isinstance(error.stdout, bytes) else (error.stdout or ''))
        record = dict(command=command, status='timeout', wall_seconds=time.monotonic() - start)
    dump(path.with_suffix('.command.json'), record)
    return record


def run():
    rows = json.loads((BASE / 'datasets.json').read_text())
    log = []
    for i, d in enumerate(rows):
        folder = Path(d['candidates']).parent
        profile_path = folder / 'profiles.jsonl'
        if not profile_path.exists():
            c = [str(EXE), 'profiles', str(Path(d['directory']) / 'species.nwk'),
                 str(Path(d['directory']) / 'mapping.tsv'), d['candidates']]
            record = command_run(c, profile_path)
            if record['status'] != 'success':
                log.append(dict(scenario=d['id'], **record)); dump(BASE / 'execution.json', log)
                raise RuntimeError(record)
        profiles = [json.loads(line) for line in profile_path.read_text().splitlines()]
        assert len(profiles) == d['candidate_count']
        true = next(p for p in profiles if p['id'] == 'truth')
        winner = max(true['roots'], key=lambda v: v['profiles']['DTLX']['log_reconciliation']
                     if v['profiles']['DTLX']['log_reconciliation'] is not None else -math.inf)
        surface = folder / 'surface.tsv'; surface.write_text('truth_best_X_root\t' + winner['tree'] + '\n')
        for mode, command, output in [('surface', [str(EXE), 'surface', str(Path(d['directory']) / 'species.nwk'),
                                                  str(Path(d['directory']) / 'mapping.tsv'), str(surface)], folder / 'surface.jsonl')]:
            if not output.exists():
                record = command_run(command, output); log.append(dict(scenario=d['id'], mode=mode, **record))
                if record['status'] != 'success':
                    dump(BASE / 'execution.json', log); raise RuntimeError(record)
        for n, alignment in d['alignments'].items():
            output = folder / ('branches-' + n + '.jsonl')
            if not output.exists():
                record = command_run([str(EXE), 'branches', alignment, d['candidates']], output)
                log.append(dict(scenario=d['id'], mode='branches-' + n, **record))
                if record['status'] != 'success':
                    dump(BASE / 'execution.json', log); raise RuntimeError(record)
        dump(BASE / 'execution.json', log)
        print(f'completed {i+1}/{len(rows)} {d["id"]}: {d["candidate_count"]} U', flush=True)


def analyze():
    rows = json.loads((BASE / 'datasets.json').read_text())
    output = []
    for d in rows:
        folder = Path(d['candidates']).parent
        profiles = [json.loads(line) for line in (folder / 'profiles.jsonl').read_text().splitlines()]
        candidates = {}
        truth = Path(d['truth']).read_text()
        for p in profiles:
            winners = {model: max(p['roots'], key=lambda v: v['profiles'][model]['log_reconciliation']
                                  if v['profiles'][model]['log_reconciliation'] is not None else -math.inf)
                       for model in ['DL', 'DTL', 'DLX', 'DTLX']}
            candidates[p['id']] = {model: dict(tree=w['tree'], **w['profiles'][model]) for model, w in winners.items()}
            candidates[p['id']]['RF'] = metrics(parse(truth), parse(p['roots'][0]['tree']))['unrooted_rf_normalized']
        item = dict(id=d['id'], family=d['family'], suite=d['suite'], eta_true=d['eta_true'],
                    genes=d['genes'], candidates=candidates, true_T_positive=candidates['truth']['DTL']['T'] >= 1e-5,
                    true_DTL_gain_over_DL=candidates['truth']['DTL']['log_reconciliation'] - candidates['truth']['DL']['log_reconciliation'],
                    true_X_gain_over_DTL=candidates['truth']['DTLX']['log_reconciliation'] - candidates['truth']['DTL']['log_reconciliation'],
                    true_X_T_positive=candidates['truth']['DTLX']['T'] >= 1e-5,
                    true_X_eta=candidates['truth']['DTLX']['eta'], aliases=d['aliases'], sequence=[]) 
        for n in d['alignments']:
            branches = {v['id']: v for v in [json.loads(line) for line in (folder / ('branches-' + n + '.jsonl')).read_text().splitlines()]}
            for model in ['DTL', 'DTLX']:
                joint = {name: branches[name]['log_sequence'] + p[model]['log_reconciliation'] for name, p in candidates.items()}
                winner = max(joint, key=joint.get)
                actual = [a for a in d['aliases'] if a['method'] == ('X' if model == 'DTLX' else model) and '-n' + n + '-' in a['dataset']]
                item['sequence'].append(dict(sites=int(n), model=model, restricted_candidate_winner=winner,
                                             winner_RF=candidates[winner]['RF'], truth_joint_gap=joint[winner] - joint['truth'],
                                             true_sequence=branches['truth']['log_sequence'], joint=joint,
                                             actual_aliases=actual))
        output.append(item)
    aggregate = {}
    for suite in ['MSC', 'MLMSC-II', 'X1']:
        sets = [('all', [v for v in output if v['suite'] == suite])] if suite != 'X1' else [
            ('eta0', [v for v in output if v['suite'] == suite and v['eta_true'] == 0]),
            ('eta0.5', [v for v in output if v['suite'] == suite and v['eta_true'] == .5])]
        for label, group in sets:
            aggregate[suite + ':' + label] = dict(scenarios=len(group), independent_families=len({v['family'] for v in group}),
                truth_positive_T_DTL=sum(v['true_T_positive'] for v in group),
                truth_positive_T_X=sum(v['true_X_T_positive'] for v in group),
                truth_positive_eta_X=sum(v['true_X_eta'] >= 1e-5 for v in group),
                truth_X_gain_over_DTL=sum(v['true_X_gain_over_DTL'] > 1e-4 for v in group),
                DTL_wrong_candidate_preferred=sum(s['winner_RF'] > 0 for v in group for s in v['sequence'] if s['model'] == 'DTL'),
                X_wrong_candidate_preferred=sum(s['winner_RF'] > 0 for v in group for s in v['sequence'] if s['model'] == 'DTLX'))
    dump(BASE / 'analysis.json', dict(posthoc=True, continuous_global_optimum_certified=False,
                                    candidate_set_global_optimum_certified=False, aggregate=aggregate, scenarios=output))
    print(json.dumps(aggregate, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('action', choices=['setup', 'run', 'analyze'])
    o = p.parse_args(); globals()[o.action]()
