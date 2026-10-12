"""Independent dense CTMC, analytic triplets, normalization and sampling tests."""
import argparse
import importlib.util
import itertools
import json
import math
import subprocess
from pathlib import Path

import numpy as np
from scipy.linalg import expm
from trees import parse

ROOT = Path(__file__).resolve().parents[2]


def dense_msc(species, gene, mapping):
    """Clade-mask states and dense matrix exponentials, independent of uniformization."""
    s, sr = parse(species); g, gr = parse(gene)
    tip_bits = {name: 1 << i for i, name in enumerate(sorted(mapping))}
    clades = {}
    pairs = {}

    def gc(i):
        n = g[i]
        if not n['children']:
            clades[i] = tip_bits[n['label']]
        else:
            a, b = (gc(c) for c in n['children']); clades[i] = a | b
            pairs[frozenset([a, b])] = a | b
        return clades[i]

    gc(gr)

    def next_states(state):
        out = []
        for a, b in itertools.combinations(state, 2):
            if frozenset([a, b]) in pairs:
                out.append(tuple(sorted((set(state) - {a, b}) | {pairs[frozenset([a, b])]})))
        return out

    def branch(dist, length):
        states = set(dist); pending = list(states)
        while pending:
            for child in next_states(pending.pop()):
                if child not in states:
                    states.add(child); pending.append(child)
        states = sorted(states); indices = {v: i for i, v in enumerate(states)}
        Q = np.zeros((len(states), len(states)))
        for state in states:
            i = indices[state]; Q[i, i] = -math.comb(len(state), 2)
            for child in next_states(state): Q[i, indices[child]] += 1
        v = np.array([dist.get(state, 0) for state in states]) @ expm(Q * length)
        return {state: float(p) for state, p in zip(states, v) if p > 0}

    species_bits = {species: tip_bits[gene] for gene, species in mapping.items()}

    def visit(i):
        n = s[i]
        if not n['children']: d = {(species_bits[n['label']],): 1.}
        else:
            a, b = (visit(c) for c in n['children']); d = {}
            for x, px in a.items():
                for y, py in b.items():
                    state = tuple(sorted(x + y)); d[state] = d.get(state, 0) + px * py
        return d if i == sr else branch(d, n['length'])

    cache = {}

    def ancestral(state):
        if len(state) == 1: return float(state[0] == clades[gr])
        if state not in cache:
            cache[state] = sum(ancestral(child) / math.comb(len(state), 2) for child in next_states(state))
        return cache[state]

    return sum(p * ancestral(state) for state, p in visit(sr).items())


def native(exe, folder, species, mapping, candidates, tag):
    folder.mkdir(parents=True, exist_ok=True)
    sp = folder / (tag + '.species.nwk'); mp = folder / (tag + '.mapping.tsv'); gp = folder / (tag + '.trees.tsv')
    sp.write_text(species + '\n'); mp.write_text('gene\tspecies\n' + ''.join(f'{g}\t{s}\n' for g, s in mapping.items()))
    gp.write_text(''.join(f'{name}\t{text.strip()}\n' for name, text in candidates.items()))
    command = [str(exe), 'probabilities', str(sp), str(mp), str(gp), 'coalescent']
    result = subprocess.run(command, capture_output=True, text=True, timeout=60)
    if result.returncode: raise RuntimeError((command, result.stderr))
    output = [json.loads(line) for line in result.stdout.splitlines()]
    (folder / (tag + '.output.json')).write_text(json.dumps(dict(command=command, results=output), indent=2) + '\n')
    return {r['id']: r for r in output}


def main():
    p = argparse.ArgumentParser(); p.add_argument('--executable', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True); p.add_argument('--sample', action='store_true')
    o = p.parse_args(); exe = o.executable.resolve(); folder = o.output.resolve()
    assert not (folder / 'verification.json').exists(), 'Preserve completed verification.'
    folder.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location('x1_reference', ROOT / 'reference/verify_x1_channel.py')
    oracle = importlib.util.module_from_spec(spec); spec.loader.exec_module(oracle)
    checks = []; maximum = 0; normalization = 0
    for t in [0, .01, .2, 2, 20, 100]:
        species = f'((A:0.1,B:0.1):{t},C:{.1+t});'
        # Branch cap includes terminal C: t=100 requires zero terminal lengths.
        if t == 100: species = '((A:0,B:0):100,C:100);'
        genes = {'AB': '((a,b),c);', 'AC': '((a,c),b);', 'BC': '((b,c),a);'}
        m = dict(a='A', b='B', c='C'); got = native(exe, folder, species, m, genes, f'triplet-{t}')
        expected = [1 - 2 / 3 * math.exp(-t), math.exp(-t) / 3, math.exp(-t) / 3]
        for (name, tree), probability in zip(genes.items(), expected):
            delta = abs(got[name]['log_probability'] - math.log(probability)); maximum = max(maximum, delta)
            assert delta < 2e-11, (t, name, delta)
        checks.append(dict(case=f'triplet-{t}', analytic_log_max_delta=max(abs(got[k]['log_probability'] - math.log(v)) for k, v in zip(genes, expected))))
    for name, species, labels in [
        ('four-star', '((A:1,B:1):0,(C:1,D:1):0);', 'abcd'),
        ('four-balanced', '((A:.2,B:.2):.8,(C:.4,D:.4):.6);', 'abcd'),
        ('four-ladder', '(((A:.1,B:.1):.3,C:.4):.6,D:1);', 'abcd'),
        ('five-ladder', '((((A:.1,B:.1):.2,C:.3):.3,D:.6):.4,E:1);', 'abcde')]:
        genes = {f'G{i}': oracle.key(t) + ';' for i, t in enumerate(oracle.trees(tuple(labels)))}
        m = {g: g.upper() for g in labels}; got = native(exe, folder, species, m, genes, name)
        mass = sum(math.exp(v['log_probability']) for v in got.values()); normalization = max(normalization, abs(mass - 1))
        assert abs(mass - 1) < 1e-11
        delta = max(abs(got[k]['log_probability'] - math.log(dense_msc(species, tree, m))) for k, tree in genes.items())
        assert delta < 2e-10; maximum = max(maximum, delta)
        checks.append(dict(case=name, rooted_topologies=len(genes), normalization_mass=mass, dense_log_max_delta=delta))
        if name == 'four-star':
            balanced = got[next(k for k, tree in genes.items() if tree == '((a,b),(c,d));')]
            assert abs(math.exp(balanced['log_probability']) - 1 / 9) < 1e-13
    # Explicit unsupported/input checks; never reinterpret time as coalescent units.
    command = [str(exe), 'probabilities', str(folder / 'four-balanced.species.nwk'),
               str(folder / 'four-balanced.mapping.tsv'), str(folder / 'four-balanced.trees.tsv'), 'time']
    result = subprocess.run(command, capture_output=True, text=True); assert result.returncode == 3
    rejection = dict(time_units_exit_code=result.returncode)
    m = {'a': 'A', 'b': 'A', 'c': 'C', 'd': 'D'}
    mp = folder / 'paralog.mapping.tsv'; mp.write_text('gene\tspecies\n' + ''.join(f'{g}\t{s}\n' for g, s in m.items()))
    command[-1] = 'coalescent'; command[3] = str(mp)
    result = subprocess.run(command, capture_output=True, text=True); assert result.returncode == 3
    rejection['paralog_exit_code'] = result.returncode
    sampling = None
    if o.sample:
        import msprime
        species = '(((A:.1,B:.1):.3,C:.4):.6,D:1);'
        genes = {f'G{i}': oracle.key(t) + ';' for i, t in enumerate(oracle.trees(tuple('abcd')))}
        got = native(exe, folder, species, {g: g.upper() for g in 'abcd'}, genes, 'sampling')
        def rooted_key(text):
            from trees import summary
            return tuple(sorted(tuple(sorted(c)) for c in summary(parse(text))[1]))
        keys = {rooted_key(tree): k for k, tree in genes.items()}; counts = {k: 0 for k in genes}
        demography = msprime.Demography.from_species_tree(species, initial_size=1, generation_time=1, time_units='yr')
        draws = 20000
        for sequence in msprime.sim_ancestry(samples={s: 1 for s in 'ABCD'}, demography=demography, ploidy=1,
            recombination_rate=0, sequence_length=1, random_seed=20261101, num_replicates=draws):
            labels = {u: sequence.population(sequence.node(u).population).metadata['name'].lower() for u in sequence.samples()}
            counts[keys[rooted_key(sequence.first().as_newick(node_labels=labels))]] += 1
        deviations = []
        for k, count in counts.items():
            expected = math.exp(got[k]['log_probability']); z = abs(count / draws - expected) / math.sqrt(expected * (1 - expected) / draws)
            assert z < 7; deviations.append(z)
        sampling = dict(msprime_version=msprime.__version__, draws=draws, counts=counts, maximum_standardized_deviation=max(deviations))
    record = dict(status='passed', executable=str(exe), analytic_and_dense_log_max_delta=maximum,
                  normalization_max_delta=normalization, checks=checks, unsupported=rejection, independent_sampling=sampling)
    (folder / 'verification.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__': main()
