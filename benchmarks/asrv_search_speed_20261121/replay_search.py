"""Replay paired native searches from the matched-CDS benchmark on macOS."""
import argparse
import gzip
import hashlib
import json
import platform
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'site_rates_matched_cds_20261121'))
from common import OUT as STUDY, PRIOR_OUT, command, encode_views, records

CASES = [
    ('finite_time_asymmetree-DLX-003', 'codon', 'DTL', 'R4I'),  # development
    ('undated_forward-DLX-000', 'codon', 'DTLX', 'R4'),
    ('finite_time_asymmetree-DTL-007', 'codon', 'DTL', 'R4I'),
    ('undated_forward-DL-007', 'codon', 'DL', 'G4'),
    ('finite_time_asymmetree-S-007', 'codon', 'DLX', 'equal'),
    ('undated_forward-DTLX-005', 'dna', 'DTLX', 'R4I'),
    ('finite_time_asymmetree-DLX-002', 'aa', 'DLX', 'R4I'),
    ('undated_forward-DL-002', 'codon', 'DTLX', 'R4I'),
]
FIELDS = ('model', 'scores', 'search', 'substitution_Q', 'outputs', 'terminal_nni',
          'reconciliation_state', 'reconciliation_state_sha256', 'seed_diagnostics',
          'dtlx_initialization', 'parameter_diagnostics')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def arguments():
    keys = {('ind-' + f, t, 'aioi_' + m, s) for f, t, m, s in CASES}
    selected = {}
    for path in sorted(STUDY.glob('fits-*.jsonl.gz')):
        with gzip.open(path, 'rt') as stream:
            for row in map(json.loads, stream):
                key = tuple(row[k] for k in ('family', 'type', 'method', 'setting'))
                if row['panel'] == 'original' and key in keys:
                    assert key not in selected and len(row['stages']) == 1
                    selected[key] = row['stages'][0]['args'][1:]
    assert selected.keys() == keys
    return selected


def prepare(directory, case, datatype, model):
    directory.mkdir(exist_ok=True, parents=True)
    seq = encode_views(case)[0][datatype]
    assert digest(seq.encode()) == case['view_sha'][datatype]
    files = dict(seq=seq, st=case['species'], nj=case['initial'],
                 dtl=json.dumps(dict(duplication=.1, loss=.2, transfer=.1 if 'T' in model else 0.)),
                 map='gene\tspecies\n' + ''.join(f'{g}\t{s}\n' for g, s in sorted(case['mapping'].items())))
    for name, data in files.items():
        (directory / name).write_text(data)
    return {k: digest(v.encode()) for k, v in files.items()}


def science(doc):
    fields = {k: doc[k] for k in FIELDS}
    fields['traceback'] = {k: v for k, v in doc['traceback'].items() if k != 'seconds'}
    return {k: digest(json.dumps(v, sort_keys=True, separators=(',', ':')).encode()) for k, v in fields.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('before', 'after', 'work', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--repeat-models', action='store_true',
                        help='Repeat the confirmation G4 and R4I DTL/DL controls twice, reversing process order.')
    args = parser.parse_args()
    cases = {c['family']: c for c in records(PRIOR_OUT / 'inputs.jsonl.gz')}
    archive = arguments()
    binaries = {'before': args.before.resolve(), 'after': args.after.resolve()}
    report = dict(host=platform.platform(), binaries={k: digest(v.read_bytes()) for k, v in binaries.items()}, pairs=[])
    schedule = [(i, 0) for i in range(len(CASES))]
    if args.repeat_models:
        schedule = [(i, repeat) for repeat in (1, 2) for i in (2, 3)]
    for idx, repeat in schedule:
        name, datatype, model, setting = CASES[idx]
        family = 'ind-' + name
        d = args.work.resolve() / (f'{idx}-{name}' + (f'-r{repeat}' if repeat else ''))
        inputs = prepare(d, cases[family], datatype, model)
        template = archive[family, datatype, 'aioi_' + model, setting]
        argv = [v.replace('$TMP', str(d)) for v in template]
        pair = dict(family=family, datatype=datatype, model=model, setting=setting,
                    repetition=repeat, split='development' if idx == 0 else 'confirmation', inputs=inputs, args=template)
        for arm in (('before', 'after') if (idx + repeat) % 2 == 0 else ('after', 'before')):
            cost, stdout, stderr = command([binaries[arm], *argv], d, 180)
            (d / (arm + '.stderr')).write_text(stderr)
            if stdout:
                with gzip.open(d / (arm + '.json.gz'), 'wt') as stream:
                    stream.write(stdout)
            if cost['status'] in ('success', 'partial'):
                doc = json.loads(stdout)
                assert (doc['status'] == 'success') == (cost['status'] == 'success')
                cost.update(science=science(doc), stop=doc['search']['stop_reason'],
                            evaluations=doc['search']['evaluations'], objective=doc['scores']['objective_value'])
            pair[arm] = cost
        if all('science' in pair[k] for k in binaries):
            pair['differences'] = [k for k, v in pair['before']['science'].items() if v != pair['after']['science'][k]]
        report['pairs'].append(pair)
        args.output.write_text(json.dumps(report, indent=2) + '\n')
        print(f"{family} {setting}: {[(pair[k]['status'], round(pair[k]['wall'], 2)) for k in binaries]} {pair.get('differences')}", flush=True)
        if pair.get('differences') or any(pair[k]['status'] == 'failed' for k in binaries):
            raise RuntimeError('Inspect differing search outputs in ' + str(d))


if __name__ == '__main__':
    main()
