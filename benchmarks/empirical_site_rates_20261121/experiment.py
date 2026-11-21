"""Run the empirical factorial using the measured simulation search pipelines."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import fcntl
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import random
import sqlite3
import sys
import zlib

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path.insert(0, str(BENCH / 'site_rates_matched_cds_20261121'))
from common import METHODS, SETTINGS, TYPES, as_dict, fair, sha
from panel_input import fasta
from models import ENCODE, DECODE
from verify_shared_cds import STANDARD
from qualify import check
sys.path.insert(0, str(BENCH))
from site_rates_matched_cds_20261121 import run as search_runner

SEAL = 'b7a3761e99d685e927a2df3cee41ce2a2adec1854575809c2423bb6ee42cefed'
KEYS = ('family', 'type', 'method', 'setting')


def load_cases(path):
    assert sha(path) == SEAL, 'unexpected input archive'
    grouped = defaultdict(dict)
    with gzip.open(path, 'rt') as stream:
        for row in map(json.loads, stream):
            if row['matched']:
                group = grouped[row['family']]
                assert row['type'] not in group
                group[row['type']] = row
    cases = {}
    counts = Counter()
    for family, group in grouped.items():
        d, p, c = (group[t] for t in TYPES)
        assert set(group) == set(TYPES) and d['fasta'] == c['fasta']
        assert all({k: r[k] for k in r if k not in ('type', 'fasta')} ==
                   {k: d[k] for k in d if k not in ('type', 'fasta')} for r in (p, c))
        dna, protein = as_dict(d['fasta']), as_dict(p['fasta'])
        assert set(dna) == set(protein) == set(d['mapping'])
        aligned = {}
        multi = {}
        for gene, sequence in dna.items():
            codons = [sequence[i:i+3] for i in range(0, len(sequence), 3)]
            assert len(sequence) == len(protein[gene]) * 3
            assert all('-' not in codon or codon == '---' for codon in codons)
            assert ''.join('-' if t == '---' else STANDARD.get(t, 'X') for t in codons) == protein[gene]
            masked = [t if t in ENCODE or t == '---' else 'NNN' for t in codons]
            counts['ambiguous'] += sum(t == 'NNN' for t in masked)
            counts['changed'] += sum(a != b for a, b in zip(codons, masked))
            counts['cells'] += len(masked)
            multi[gene] = ''.join('-' if t == '---' else ENCODE.get(t, '?') for t in masked)
            aligned[gene] = ''.join(masked)
            assert aligned[gene] == ''.join(DECODE.get(s, '---' if s == '-' else 'NNN') for s in multi[gene])
        views = dict(dna=fasta(aligned), aa=fasta(protein), codon=fasta(aligned), multistate=fasta(multi))
        case = {k: v for k, v in d.items() if k not in ('fasta', 'type')}
        case.update(views=views, view_sha={k: hashlib.sha256(v.encode()).hexdigest() for k,v in views.items()})
        cases['empirical', family] = case
        counts[case['condition']] += 1
        counts['genes'] += len(dna)
    assert (counts['yeast'], counts['grass_positive'], counts['grass_control'], counts['genes']) == (100, 2, 7, 1627)
    return cases, counts


def views(case):
    return case['views'], None


def keys(cases):
    jobs = [('empirical', f, t, m, s) for _, f in sorted(cases)
            for t, m, s in itertools.product(TYPES, METHODS, SETTINGS)]
    random.Random(658113).shuffle(jobs)
    assert len(jobs) == len(set(jobs)) == 11772
    return jobs


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('inputs','aioi','generax','output'):
        parser.add_argument('--' + option, type=Path, required=True)
    return parser.parse_args()


def run(args):
    args.output.mkdir(exist_ok=True, parents=True)
    lock = (args.output / '.running.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    cases, counts = load_cases(args.inputs)
    jobs = keys(cases)
    engines = {'aioi':fair.engine(args.aioi), 'GeneRax':fair.engine(args.generax)}
    assert all(e['available'] for e in engines.values())
    sources = [HERE/'design.md',Path(__file__)]
    for mod in ('site_rates_matched_cds_20261121.run','qualify','common','panel_input','models','measure','search','trees','rf_power_dcs_inputs','event_accuracy','event_counts','fair_compare','latest_six_refresh','verify_shared_cds'):
        sources.append(Path(sys.modules[mod].__file__).resolve())
    protocol = dict(inputs=SEAL, counts=dict(counts), engines=engines, host=fair.host(), workers=8,
                    order=fair.digest(jobs), views=fair.digest([cases[k]['view_sha'] for k in sorted(cases)]),
                    sources={str(p.relative_to(BENCH.parent)):sha(p) for p in sources},
                    fixture=sha(BENCH.parent/'docs/validation/generax-matched-cds-20261121/capability.json'))
    db = sqlite3.connect(args.output/'fits.sqlite')
    db.execute('pragma journal_mode=WAL')
    with db:
        db.execute('create table if not exists metadata(name text primary key, value text not null)')
        db.execute('create table if not exists fits(family text, type text, method text, setting text, status text not null, digest text not null, payload blob not null, primary key(family,type,method,setting))')
    prior = db.execute("select value from metadata where name='protocol'").fetchone()
    if prior:
        assert json.loads(prior[0]) == protocol, 'frozen protocol changed'
    else:
        qualification = check(engines)
        assert len(qualification) == 18
        with db:
            db.executemany('insert into metadata values (?,?)',
                           [('protocol',json.dumps(protocol)),('qualification',json.dumps(qualification))])
    completed = set()
    for *key, digest, blob in db.execute('select family,type,method,setting,digest,payload from fits'):
        raw = zlib.decompress(blob)
        assert hashlib.sha256(raw).hexdigest() == digest
        row = json.loads(raw)
        assert [row[k] for k in KEYS] == key
        completed.add(tuple(key))
    assert completed <= {j[1:] for j in jobs}
    engines = {k: v['path'] for k,v in engines.items()}
    print('verified inputs, engines and 18 likelihoods;', len(completed), 'of', len(jobs), 'already recorded', flush=True)
    with ThreadPoolExecutor(8) as pool:
        futures = {pool.submit(search_runner.work, j, cases, engines, view_builder=views): j for j in jobs if j[1:] not in completed}
        for future in as_completed(futures):
            j = futures[future]
            row = future.result()
            assert tuple(row[k] for k in KEYS) == j[1:]
            raw = json.dumps(row, separators=(',',':'), allow_nan=False).encode()
            with db:
                db.execute('insert into fits values (?,?,?,?,?,?,?)',
                           (*j[1:], row['status'], hashlib.sha256(raw).hexdigest(), zlib.compress(raw, 3)))
            completed.add(j[1:])
            if len(completed) % 100 == 0:
                print(len(completed), dict(db.execute('select status,count(*) from fits group by status')), flush=True)
    assert len(completed) == len(jobs)
    db.execute('pragma wal_checkpoint(truncate)')
    db.close()


if __name__ == '__main__':
    run(options())
