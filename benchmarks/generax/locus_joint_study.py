"""Independent forward locus simulation / dense genealogy sampling and CLI replay.

Development only. No native simulator, reconciliation routine or external
GPL/AGPL simulator is called to generate these validation draws.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import platform
import subprocess

import numpy as np
import scipy

from coalescent_verify import node, raw, oracle
from trees import parse, summary

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ['CMakeLists.txt', 'src/research/coalescent.cpp',
           'src/research/locus_coalescent.cpp', 'benchmarks/locus_msc.cpp',
           'include/aioi/research/coalescent.hpp',
           'include/aioi/research/locus_coalescent.hpp',
           'benchmarks/generax/locus_joint_study.py',
           'benchmarks/generax/coalescent_verify.py',
           'benchmarks/generax/trees.py', 'reference/verify_x1_channel.py']
SOURCES = sorted(set(SOURCES + ['cmake/Beagle.cmake', 'dependencies.lock.json'] +
                     [str(p.relative_to(ROOT)) for base, suffix in [('src', '*.cpp'), ('include', '*.hpp')]
                      for p in (ROOT/base).rglob(suffix)]))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def locus_history(species, rates, rng):
    """Use separate D/T/L competing clocks, then split exact species epochs."""
    sn, sr = species
    ends = [0.] * len(sn)
    starts = [0.] * len(sn)

    def ages(i):
        for c in sn[i]['children']:
            starts[c] = ends[i]
            ends[c] = ends[i] + sn[c]['length']
            ages(c)
    ages(sr)
    height = max(ends)
    epochs = sorted({0., height} | {ends[i] for i, n in enumerate(sn) if n['children']})
    # Each history node marks the END of a locus population interval. Daughter
    # ancestry joins its donor at a birth; a flag bounds that daughter interval.
    history = [dict(children=[], time=0., founder=False)]
    active = [(sr, 0)]
    events = [0, 0, 0]

    def child(parent, population, founder):
        i = len(history)
        history.append(dict(children=[], time=None, founder=founder))
        history[parent]['children'].append(i)
        return population, i

    for begin, end in zip(epochs, epochs[1:]):
        replacement = []
        for pop, cursor in active:
            if sn[pop]['children'] and math.isclose(ends[pop], begin, abs_tol=1e-12):
                history[cursor]['time'] = begin
                replacement.extend(child(cursor, c, False) for c in sn[pop]['children'])
            else:
                replacement.append((pop, cursor))
        active = replacement
        now = begin
        contemporary = [i for i in range(len(sn)) if starts[i] <= (begin+end)/2 < ends[i]]
        while active:
            clocks = [rng.exponential(1/(len(active)*rate)) if rate else math.inf for rate in rates]
            kind = int(np.argmin(clocks))
            now += clocks[kind]
            if now >= end:
                break
            index = int(rng.integers(len(active)))
            pop, cursor = active.pop(index)
            history[cursor]['time'] = now
            events[kind] += 1
            if kind < 2:
                recipient = pop
                if kind == 1:
                    choices = [p for p in contemporary if p != pop]
                    assert choices
                    recipient = choices[int(rng.integers(len(choices)))]
                active += [child(cursor, pop, False), child(cursor, recipient, True)]
            assert len(history) < 8192 and len(active) < 1024, 'whole study aborts on overflow'
    for _, cursor in active:
        history[cursor]['time'] = height
    return history, [(sn[p]['label'], cursor) for p, cursor in active], events


def population(history, active, mapping, ne, rng):
    nodes = [node(children=h['children'], founder=h['founder']) for h in history]
    for i, h in enumerate(history):
        for c in h['children']:
            nodes[c]['length'] = (history[c]['time']-h['time'])/ne
    for species in set(mapping.values()):
        labels = sorted(g for g, s in mapping.items() if s == species)
        rng.shuffle(labels)
        observed = [i for s, i in active if s == species]
        assert len(labels) == len(observed)
        for label, i in zip(labels, observed):
            nodes[i]['samples'] = [label]
    return nodes, 0


def jc_sequences(tree, rng, sites=100):
    nodes, root = parse(tree)
    def text(i, at_root=False):
        token = '('+','.join(text(c) for c in nodes[i]['children'])+')' if nodes[i]['children'] else nodes[i]['label']
        return token + ('' if at_root else ':0.12')
    dated = text(root, True)+';'
    sequences = {}
    def evolve(i, states):
        if not nodes[i]['children']:
            sequences[nodes[i]['label']] = ''.join('ACGT'[s] for s in states)
        else:
            for c in nodes[i]['children']:
                changed = states.copy()
                mutate = rng.random(sites) > math.exp(-4*.12/3)
                changed[mutate] = rng.integers(4, size=int(sum(mutate)))
                evolve(c, changed)
    evolve(root, rng.integers(4, size=sites))
    return dated, sequences


def sequence_log(tree, sequences):
    nodes, root = parse(tree)
    sites = len(next(iter(sequences.values())))
    def visit(i):
        n = nodes[i]
        if not n['children']:
            return np.array([[float(c == s) for c in 'ACGT'] for s in sequences[n['label']]])
        likelihood = np.ones((sites, 4))
        for c in n['children']:
            t = nodes[c]['length']
            decay = math.exp(-4*t/3)
            transition = np.full((4, 4), (1-decay)/4)
            transition[np.diag_indices(4)] += decay
            likelihood *= visit(c) @ transition.T
        return likelihood
    return float(np.log(visit(root).mean(axis=1)).sum())


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--executable', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--draws', type=int, default=20000)
    o = p.parse_args()
    assert not o.output.exists(), 'preserve prior protocols and draws'
    o.output.mkdir(parents=True)
    exe = o.executable.resolve()
    protocol = dict(seed=2026101601, independent_draws_per_cell=o.draws,
                    native_history_draws=32768, inference_history_draws=8192,
                    cells=['DL two species', 'DL three species', 'DTL two species', 'DTL three species'],
                    acceptance_rule='All selected probabilities/count bins within 6 combined Monte Carlo standard errors; no redraws.',
                    source_sha256={s: digest(ROOT/s) for s in SOURCES}, binary_sha256=digest(exe),
                    native_library_sha256={str(p.relative_to(ROOT)): digest(p) for p in sorted((exe.parent/'lib').glob('*')) if p.is_file()},
                    python_version=platform.python_version(), numpy_version=np.__version__, scipy_version=scipy.__version__,
                    genealogy='Independent dense killed CTMC, jointly founder conditioned, then random topology draw.',
                    limits='Fixed generating rates and Ne, complete detection, nonreplacement transfer, no copy-number hemiplasy; numerical validation, not superiority.')
    (o.output/'protocol.json').write_text(json.dumps(protocol, indent=2)+'\n')
    rng = np.random.default_rng(protocol['seed'])
    results = []; inference = []

    def native(folder, species_text, mode, rates, ne, mapping, genes, samples, seed, ascertainment='none'):
        folder.mkdir(exist_ok=True)
        sp = folder/'species.nwk'; mp = folder/'mapping.tsv'; gp = folder/'candidates.tsv'
        sp.write_text(species_text+'\n')
        mp.write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g, s in mapping.items()))
        gp.write_text(''.join(f'{i}\t{g}\n' for i, g in enumerate(genes)))
        command = [str(exe), 'probabilities', str(sp), mode, *map(str, rates), str(ne), str(samples), str(seed), str(mp), str(gp), ascertainment]
        r = subprocess.run(command, capture_output=True, text=True, timeout=180)
        assert r.returncode == 0, (command, r.stderr)
        (folder/'command.json').write_text(json.dumps(command, indent=2)+'\n')
        (folder/'output.jsonl').write_text(r.stdout)
        records = [json.loads(line) for line in r.stdout.splitlines()]
        return records[0], records[1:]

    for cell, (mode, ns) in enumerate((m, s) for m in ['DLMSC_MC', 'DTLMSC_MC'] for s in [2, 3]):
        species_text = '(A:1,B:1);' if ns == 2 else '((A:.4,B:.4):.6,C:1);'
        rates = (.25, .2 if mode.startswith('DTL') else 0., .2)
        ne = .5
        mapping = dict(a0='A', a1='A', b0='B') if ns == 2 else dict(a0='A', b0='B', c0='C')
        wanted = Counter(mapping.values())
        labels = sorted(n['label'] for n in parse(species_text)[0] if not n['children'])
        genes = [oracle.key(t)+';' for t in oracle.trees(tuple(mapping))]
        folder = o.output/f'{cell}-{mode}-{ns}-species'
        info, scores = native(folder, species_text, mode, rates, ne, mapping, genes, 32768, 8100+cell)
        counts = Counter(); topologies = Counter(); retained = []
        event_totals = np.zeros(3, dtype=np.int64)
        for draw in range(o.draws):
            history, active, events = locus_history(parse(species_text), rates, rng)
            event_totals += events
            observed = Counter(s for s, _ in active)
            key = ','.join(f'{s}:{observed[s]}' for s in labels)
            counts[key] += 1
            if observed != wanted:
                continue
            pop = population(history, active, mapping, ne, rng)
            values = np.array([raw(pop, g) for g in genes])
            assert values.sum() > 0
            values /= values.sum()
            index = int(rng.choice(len(genes), p=values))
            topologies[index] += 1
            if len(retained) < 3:
                retained.append((genes[index], history, active, events))
        maximum_count_z = 0.
        for key in counts.keys() | info['copy_count_distribution'].keys():
            a = counts[key]/o.draws
            b = info['copy_count_distribution'].get(key, 0)
            pooled = (counts[key]+b*32768)/(o.draws+32768)
            variance = pooled*(1-pooled)*(1/o.draws+1/32768)
            if variance > 0:
                z = abs(a-b)/math.sqrt(variance)
                maximum_count_z = max(maximum_count_z, z)
                assert z < 6, (cell, key, a, b, z)
        comparison = []
        for i, score in enumerate(scores):
            empirical = topologies[i]/o.draws
            variance = empirical*(1-empirical)/o.draws+score['Monte_Carlo_standard_error']**2
            z = abs(empirical-score['probability'])/math.sqrt(variance)
            assert z < 6, (cell, i, z)
            comparison.append(dict(topology=genes[i], native_probability=score['probability'],
                                   independent_probability=empirical,
                                   native_standard_error=score['Monte_Carlo_standard_error'], combined_z=z))
        results.append(dict(mode=mode, species=ns, independent_draws=o.draws,
                            maximum_count_z=maximum_count_z, selected_count_draws=sum(topologies.values()),
                            mean_events_D_T_L=(event_totals/o.draws).tolist(), probabilities=comparison))
        # Three actual JC inference inputs per cell; these are smoke/likelihood
        # tests, not an accuracy study. Triplets have only one unrooted topology.
        for j, (truth, history, active, events) in enumerate(retained):
            run_folder = folder/f'inference-{j}';run_folder.mkdir()
            dated, sequences = jc_sequences(truth, rng)
            (run_folder/'truth.nwk').write_text(dated+'\n')
            (run_folder/'history.json').write_text(json.dumps(dict(history=history, active=active, events=events), indent=2)+'\n')
            fasta = run_folder/'alignment.fasta'; fasta.write_text(''.join(f'>{g}\n{s}\n' for g, s in sequences.items()))
            prefix = run_folder/'result'
            command = [str(exe), 'infer', str(folder/'species.nwk'), mode, *map(str, rates), str(ne), '8192', str(9100+cell), str(folder/'mapping.tsv'), str(fasta), str(prefix), 'at-least-one']
            r = subprocess.run(command, capture_output=True, text=True, timeout=180)
            assert r.returncode == 0, (command, r.stderr)
            (run_folder/'command.json').write_text(json.dumps(command, indent=2)+'\n')
            record = json.loads(prefix.with_suffix('.run.json').read_text())
            tree = prefix.with_suffix('.gene_tree.nwk').read_text()
            ll = sequence_log(tree, sequences)
            assert abs(ll-record['log_sequence']) < 2e-8
            assert abs(record['objective']-record['log_sequence']-record['log_reconciliation']) < 1e-9
            assert record['candidates'] == 3 and record['all_rooted_topologies_enumerated']
            assert all(b > a for a, b in zip(record['trace'], record['trace'][1:]))
            assert record['alignment_sha256'] == digest(fasta)
            _, replay = native(run_folder/'replay', species_text, mode, rates, ne, mapping, [tree.strip()], 8192, 9100+cell, 'at-least-one')
            assert abs(math.log(replay[0]['probability'])-record['log_reconciliation']) < 1e-11
            inference.append(dict(mode=mode, species=ns, replicate=j, independent_sequence_error=abs(ll-record['log_sequence']),
                                  reconciliation=record['log_reconciliation'], objective=record['objective'],
                                  truth_root_recovered=summary(parse(truth))[3] == summary(parse(tree))[3],
                                  Monte_Carlo_standard_error=record['Monte_Carlo_standard_error']))
        print(f'{mode} {ns} species: independent simulation, counts, topologies and 3 inference replays passed', flush=True)
    assert all(digest(ROOT/s) == h for s, h in protocol['source_sha256'].items())
    assert digest(exe) == protocol['binary_sha256']
    assert all(digest(ROOT/s) == h for s, h in protocol['native_library_sha256'].items())
    record = dict(status='passed', cells=results, inference=inference, protocol_verified=True)
    (o.output/'summary.json').write_text(json.dumps(record, indent=2)+'\n')
    manifest = {str(p.relative_to(o.output)): digest(p) for p in sorted(o.output.rglob('*')) if p.is_file()}
    (o.output/'sha256.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
