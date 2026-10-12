"""Fresh, prespecified single-copy mechanism experiment, not a DTL+MSC product."""
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import subprocess
from pathlib import Path

import msprime
import numpy as np
from trees import parse, summary, nj_start
from conditions_metrics import metrics
from conditions_generate import random_start
from dtlx_generate import nested, newick, jc_sequences
from dtlx_improved_run import run as native_run
from conditions_run import run as external_run
from dtlx_identifiability import command_run

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'benchmarks/results/msc-mechanism-study'
DIAG = ROOT / '.validation/dtlx-identifiability/aioi_diagnostic'
MSC = ROOT / '.validation/dtlx-identifiability/aioi_msc_reference'
AIOI = ROOT / 'install-dtlx-improved/bin/aioi'
GEN = ROOT / '.bench-deps/GeneRax-2.1.3/build-assert/bin/generax'


def dump(path, value): path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def uk(text): return tuple(sorted(tuple(sorted(v)) for v in summary(parse(text))[2]))


def setup():
    assert not (BASE / 'protocol.json').exists(), 'Preserve this study.'
    BASE.mkdir(parents=True, exist_ok=True)
    seed = 20261109
    dump(BASE / 'protocol.json', dict(seed=seed, independent_families=48, species=4, sites=[100, 500],
        starts=['NJ', 'random'], intervals=[.05, .5, 2], shapes=['balanced', 'ladder'],
        families_per_interval_and_shape=8, sequence_scale=.1, native_caps=dict(seconds=60, evaluations=500000, threads=1),
        primary='Current DTL/DTLX and GeneRax free-DTL infer on identical alignments/initial U, serial rotated order.',
        diagnostics='All three U with locally fitted JC branches and all 15 rooted topologies; native DTL/X profiles and known-MSC probabilities.',
        MSC_information='Known coalescent-unit species branches, one haploid sample per species, true D/T/L zero. This is extra information.',
        MSC_objectives=['sequence+log max_root P_MSC(rooted G|known S)', 'sequence+log sum_root P_MSC(rooted G|known S)'],
        no_general_superiority_claim=True, no_selection_on_realized_discordance=True,
        statistics='paired bootstrap over independent genealogies; sites/starts share the same genealogy',
        model_limits='No D/T/L, CNH, demographic estimation, gene-time/sequence joint integration, or product MSC CLI.',
        source_sha256={str(p): sha(p) for p in [Path(__file__), ROOT / 'benchmarks/msc_reference.cpp',
             ROOT / 'include/aioi/research/msc.hpp', ROOT / 'benchmarks/dtlx_identifiability.cpp']},
        executables_sha256={str(p): sha(p) for p in [AIOI, GEN, DIAG, MSC]}))
    spec = importlib.util.spec_from_file_location('x1_reference', ROOT / 'reference/verify_x1_channel.py')
    oracle = importlib.util.module_from_spec(spec); spec.loader.exec_module(oracle)
    rooted = [oracle.key(t) + ';' for t in oracle.trees(tuple('abcd'))]
    unrooted = {}
    for tree in rooted: unrooted.setdefault(uk(tree), tree)
    assert len(rooted) == 15 and len(unrooted) == 3
    rows = []
    for interval in [.05, .5, 2]:
        for shape in ['balanced', 'ladder']:
            stratum = f'{shape}-t{interval}'; shared = BASE / 'strata' / stratum; shared.mkdir(parents=True)
            species = f'((A:.1,B:.1):{interval},(C:.1,D:.1):{interval});' if shape == 'balanced' else \
                      f'(((A:.1,B:.1):{interval},C:{.1+interval}):{interval},D:{.1+2*interval});'
            (shared / 'species.nwk').write_text(species + '\n')
            (shared / 'mapping.tsv').write_text('gene\tspecies\na\tA\nb\tB\nc\tC\nd\tD\n')
            (shared / 'rooted.tsv').write_text(''.join(f'R{i}\t{tree}\n' for i, tree in enumerate(rooted)))
            (shared / 'unrooted.tsv').write_text(''.join(f'U{i}\t{tree}\n' for i, tree in enumerate(unrooted.values())))
            demography = msprime.Demography.from_species_tree(species, initial_size=1, generation_time=1, time_units='yr')
            for replicate in range(8):
                index = len(rows) // 4; family = f'msc4-{index:03d}'; folder = BASE / 'data' / family; folder.mkdir(parents=True)
                simulation_seed = seed + index * 1000
                sequence = msprime.sim_ancestry(samples={s: 1 for s in 'ABCD'}, demography=demography, ploidy=1,
                    recombination_rate=0, sequence_length=1, random_seed=simulation_seed)
                labels = {u: sequence.population(sequence.node(u).population).metadata['name'].lower() for u in sequence.samples()}
                text = sequence.first().as_newick(node_labels=labels); tree = nested(text)
                def scale(n):
                    n['length'] *= .1
                    for c in n['children']: scale(c)
                scale(tree)
                (folder / 'species.nwk').write_text(species + '\n')
                (folder / 'mapping.tsv').write_text((shared / 'mapping.tsv').read_text())
                (folder / 'mapping.link').write_text('a A\nb B\nc C\nd D\n')
                truth = folder / 'truth.nwk'; truth.write_text(newick(tree) + '\n')
                sequence.dump(str(folder / 'ancestry.trees'))
                dna = jc_sequences(tree, 500, np.random.default_rng(simulation_seed + 500))
                dump(folder / 'history.json', dict(seed=simulation_seed, stratum=stratum, population_size=1,
                    ploidy=1, true_DTL=dict(D=0, T=0, L=0), genealogy=text, selection='none'))
                for n in [100, 500]:
                    short = {g: s[:n] for g, s in dna.items()}; fasta = folder / f'n{n}.fasta'
                    fasta.write_text(''.join(f'>{g}\n{s}\n' for g, s in short.items()))
                    for start in ['NJ', 'random']:
                        initial = folder / f'n{n}.{start}.nwk'
                        initial.write_text(nj_start(short, simulation_seed+n) if start == 'NJ' else random_start(short, simulation_seed+555))
                        rows.append(dict(id=f'{family}-n{n}-{start}', family=family, stratum=stratum,
                            suite='MSC-mechanism', condition=f'{stratum}:n{n}:{start}', eta_true=None,
                            directory=str(folder), truth=str(truth), alignment=str(fasta), initial=str(initial),
                            species=4, genes=4, sites=n, start=start, regime='DTL', model='JC', scale=.1))
    dump(BASE / 'datasets.json', rows)
    dump(BASE / 'input-sha256.json', {str(p.relative_to(BASE)): sha(p) for p in BASE.rglob('*') if p.is_file() and p.name != 'input-sha256.json'})
    print(json.dumps(dict(families=48, inputs=len(rows), native_and_GeneRax_runs=len(rows)*3)))


def run():
    protocol = json.loads((BASE / 'protocol.json').read_text())
    assert all(sha(p) == h for p, h in protocol['executables_sha256'].items())
    assert all(sha(BASE / p) == h for p, h in json.loads((BASE / 'input-sha256.json').read_text()).items())
    rows = []
    methods = ['DTL', 'DTLX', 'GeneRax_DTL']
    for i, d in enumerate(json.loads((BASE / 'datasets.json').read_text())):
        offset = i % 3
        for method in methods[offset:] + methods[:offset]:
            if method == 'GeneRax_DTL':
                row = external_run(d, method, 0, BASE, AIOI, GEN, 60)
            else:
                row = native_run(d, method, dict(executable=str(AIOI), model=method, arguments=['--root-support', 'off']), BASE)
            rows.append(row); dump(BASE / 'results.json', rows)


def diagnostics():
    for folder in sorted((BASE / 'strata').iterdir()):
        for tag, command in [
            ('profiles', [str(DIAG), 'profiles', str(folder / 'species.nwk'), str(folder / 'mapping.tsv'), str(folder / 'unrooted.tsv')]),
            ('MSC', [str(MSC), 'probabilities', str(folder / 'species.nwk'), str(folder / 'mapping.tsv'), str(folder / 'rooted.tsv'), 'coalescent'])]:
            output = folder / (tag + '.jsonl')
            if not output.exists(): assert command_run(command, output)['status'] == 'success'
    data = json.loads((BASE / 'datasets.json').read_text())
    for d in data:
        if d['start'] != 'NJ': continue
        folder = Path(d['directory']); shared = BASE / 'strata' / d['stratum']
        output = folder / f'branches-{d["sites"]}.jsonl'
        if not output.exists():
            assert command_run([str(DIAG), 'branches', d['alignment'], str(shared / 'unrooted.tsv')], output)['status'] == 'success'
        print('diagnosed', d['id'], flush=True)


def analyze():
    data = json.loads((BASE / 'datasets.json').read_text()); rows = json.loads((BASE / 'results.json').read_text())
    diagnostics = []
    for d in data:
        if d['start'] != 'NJ': continue
        folder = Path(d['directory']); shared = BASE / 'strata' / d['stratum']
        profiles = [json.loads(line) for line in (shared / 'profiles.jsonl').read_text().splitlines()]
        roots = dict(line.split('\t', 1) for line in (shared / 'rooted.tsv').read_text().splitlines())
        coalescent = [json.loads(line) for line in (shared / 'MSC.jsonl').read_text().splitlines()]
        branches = {v['id']: v for v in [json.loads(line) for line in (folder / f'branches-{d["sites"]}.jsonl').read_text().splitlines()]}
        candidates = []
        for p in profiles:
            matching = [v for v in coalescent if uk(roots[v['id']]) == uk(p['roots'][0]['tree'])]
            msc_max = max(matching, key=lambda v: v['log_probability'])
            high = msc_max['log_probability']; msc_sum = high + math.log(sum(math.exp(v['log_probability']-high) for v in matching))
            sequence = branches[p['id']]['log_sequence']
            candidate = dict(id=p['id'], U=branches[p['id']]['tree'], sequence=sequence,
                MSC_max_root=sequence+high, MSC_sum_roots=sequence+msc_sum, sequence_only=sequence)
            for model in ['DTL', 'DTLX']:
                winner = max(p['roots'], key=lambda r: r['profiles'][model]['log_reconciliation'])
                candidate['exhaustive_' + model] = sequence + winner['profiles'][model]['log_reconciliation']
            candidates.append(candidate)
        truth = Path(d['truth']).read_text()
        for method in ['MSC_max_root', 'MSC_sum_roots', 'sequence_only', 'exhaustive_DTL', 'exhaustive_DTLX']:
            winner = max(candidates, key=lambda c: c[method])
            diagnostics.append(dict(dataset=d['id'], family=d['family'], sites=d['sites'], stratum=d['stratum'],
                method=method, metrics=metrics(parse(truth), parse(winner['U'])), candidates=candidates,
                winner=winner['id'], diagnostic_not_product=True))
    dump(BASE / 'diagnostics.json', diagnostics)
    def mean(group): return sum(r['metrics']['unrooted_rf_normalized'] for r in group) / len(group)
    report = {}
    rng = np.random.default_rng(20261108)
    for n in [100, 500]:
        native = [r for r in rows if r['sites'] == n and r['start'] == 'NJ' and 'metrics' in r]
        ds = [r for r in diagnostics if r['sites'] == n]
        subset = native + ds; entry = {}
        for method in ['DTL', 'DTLX', 'GeneRax_DTL', 'sequence_only', 'exhaustive_DTL', 'exhaustive_DTLX', 'MSC_max_root', 'MSC_sum_roots']:
            group = [r for r in subset if r['method'] == method]
            entry[method] = dict(inputs=len(group), RF=mean(group), perfect=sum(r['metrics']['unrooted_rf']==0 for r in group))
        pairs = {}
        for method, comparator in [('DTLX', 'DTL'), ('MSC_max_root', 'exhaustive_DTLX'), ('MSC_sum_roots', 'exhaustive_DTLX')]:
            a = {r['family']: r for r in subset if r['method'] == method}; b = {r['family']: r for r in subset if r['method'] == comparator}
            families = sorted(a.keys() & b.keys()); delta = np.array([a[f]['metrics']['unrooted_rf_normalized'] - b[f]['metrics']['unrooted_rf_normalized'] for f in families])
            samples = delta[rng.integers(0, len(delta), size=(10000, len(delta)))].mean(axis=1)
            pairs[method+'-'+comparator] = dict(families=len(delta), delta=float(delta.mean()), CI95=[float(x) for x in np.quantile(samples,[.025,.975])],
                wins=int((delta<0).sum()), ties=int((delta==0).sum()), losses=int((delta>0).sum()))
        report[str(n)] = dict(methods=entry, pairs=pairs)
    dump(BASE / 'analysis.json', dict(no_general_superiority_claim=True, known_MSC_parameters=True,
        results=report, execution_status={s: sum(r['status']==s for r in rows) for s in sorted({r['status'] for r in rows})}))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('action', choices=['setup','run','diagnostics','analyze'])
    o = p.parse_args(); globals()[o.action]()
