"""Fresh fixed-protocol X1 / MSC / joint DTL+ILS cohort for the improved engine."""
import copy
import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path

import msprime
import numpy as np
from asymmetree import treeevolve as te
from asymmetree.utils.phylogenetic_trees import remove_planted_root

from conditions_generate import random_start
from conditions_metrics import metrics
from dtlx_generate import dump, forward_x1, jc_sequences, nested, newick, rename, undated_history
from generate import export
from trees import nj_start, parse, summary

root = Path.cwd()
base = root / 'benchmarks/results/dtlx-improved-heldout'
assert not (base / 'datasets.json').exists(), 'Use a new workspace for reproduction; preserve frozen results.'
base.mkdir(parents=True, exist_ok=True)
selection = json.loads((root / 'benchmarks/results/dtlx-improved-calibration/selection.json').read_text())
penalty = selection['selected_penalty']
seed = 20261091
design = dict(seed=seed, x1_families=12, x1_eta=[0, .2, .5], species=[8, 16], sites=[100, 500],
              starts=['NJ', 'random'], x1_rates=[[.03, .01, .1], [.12, .06, .2], [.05, .2, .15], [.2, .1, .3]],
              internal_branch_scales=[.25, 1], MSC_populations=[.05, .5, 2], MSC_families=[3, 3, 2],
              MLMSC_II_coalescent_rates=[1, 10], MLMSC_II_families_per_rate=4,
              MLMSC_II_timed_DTL_rates=[.05, .2], gene_count_selection=[6, 24],
              wall_cap=60, evaluation_cap=500000, threads=1, calibrated_penalty=penalty)
methods = {
    'DTL': dict(executable=str(root / 'install-dtlx-improved/bin/aioi'), model='DTL', arguments=['--root-support', 'off']),
    'X_before': dict(executable=str(root / 'install-dtlx/bin/aioi'), model='DTLX'),
    'X': dict(executable=str(root / 'install-dtlx-improved/bin/aioi'), model='DTLX', arguments=['--root-support', 'off']),
    'X_penalty': dict(executable=str(root / 'install-dtlx-improved/bin/aioi'), model='DTLX', penalty=penalty,
                      arguments=['--x-penalty', str(penalty), '--root-support', 'off']),
}
dump(base / 'evaluation-protocol.json', dict(design=design, posthoc=False, frozen_before_generation=True,
                                           comparison='same inputs, starting trees, free D/T/L, [0,20] bounds, '
                                           'JC, uniform origin, rho1, at-least-one, SPR5/K24/all roots',
                                           timing='serial rotated order; no builds/verification overlapping primary timing; '
                                           'new root support disabled to match old diagnostic output cost',
                                           truth='Observed G; latent H recorded separately only for X1',
                                           statistics='10000 family-paired bootstrap; all statuses retained; '
                                           'complete-pair metrics cannot establish overall superiority after failures',
                                           selection='no selection on realized X, inference, event recovery or method outcome',
                                           training='lambda fixed solely by conditional parametric null sequence bootstrap',
                                           uncertainty='conditional root weights are separately checked, not inferred-parameter posterior',
                                           rates='MLMSC timed rates are not native undated propensities',
                                           simulator_failure_policy='exclude whole joint cohort on any simulator failure'))
dump(base / 'methods.json', methods)
source_files = [p for folder in ['src', 'include', 'cmake', 'tests', 'reference', 'schemas']
                for p in (root / folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
source_files += [root / f for f in ['CMakeLists.txt', 'CMakePresets.json', 'AIOI_SPEC.md', 'CODEX_PROMPT.md', 'AGENTS.md']]
source_files += list((root / 'benchmarks/generax').glob('dtlx_improved*.py'))
snapshot = base / 'source-snapshot.tar.gz'
with tarfile.open(snapshot, 'w:gz') as archive:
    for p in source_files:
        archive.add(p, arcname=str(p.relative_to(root)))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
executables = [Path(m['executable']) for m in methods.values()]
libraries = [p for prefix in ['install-dtlx', 'install-dtlx-improved']
             for p in (root / prefix / 'lib').rglob('*') if p.is_file()]
external = root / '.bench-deps/MLMSC-II'
dump(base / 'provenance.json', dict(source_sha256={str(p.relative_to(root)): sha(p) for p in source_files},
                                  source_snapshot_sha256=sha(snapshot),
                                  executables_and_libraries_sha256={str(p): sha(p) for p in executables + libraries},
                                  calibration_sha256=sha(root / 'benchmarks/results/dtlx-improved-calibration/selection.json'),
                                  MLMSC_II=dict(commit=subprocess.check_output(['git', '-C', str(external), 'rev-parse', 'HEAD'], text=True).strip(),
                                                 source_sha256={str(p.relative_to(external)): sha(p) for p in external.rglob('*.py')},
                                                 license='GPL-3.0 external development only; no native linkage')))
rows = []
families = []
rejections = []


def emit(family, species, h, mapping, metadata, etas):
    folder = base / 'data' / family
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'species.nwk').write_text(species + '\n')
    (folder / 'mapping.tsv').write_text('gene\tspecies\n' + ''.join(f'{g}\t{s}\n' for g, s in sorted(mapping.items())))
    latent = folder / 'H.nwk'; latent.write_text(newick(h) + '\n')
    dump(folder / 'history.json', metadata)
    families.append(dict(family=family, **metadata))
    for index, eta in enumerate(etas):
        sample_seed = seed + len(families) * 100000 + index * 1000
        blocks = []
        g = forward_x1(h, eta, np.random.default_rng(sample_seed), blocks) if eta is not None else copy.deepcopy(h)
        consumed = [n for b in blocks for n in [b['u'], b['v']]]
        assert len(set(consumed)) == len(consumed)
        truth = folder / f'eta-{eta}.G.nwk'; truth.write_text(newick(g) + '\n')
        dump(folder / f'eta-{eta}.x1.json', dict(eta=eta, blocks=blocks,
                                               H_vs_G=metrics(parse(newick(h)), parse(newick(g)))))
        sequences = jc_sequences(g, 500, np.random.default_rng(sample_seed + 123))
        for sites in design['sites']:
            short = {gene: dna[:sites] for gene, dna in sequences.items()}
            alignment = folder / f'eta-{eta}.n{sites}.fasta'
            alignment.write_text(''.join(f'>{gene}\n{dna}\n' for gene, dna in sorted(short.items())))
            for start in design['starts']:
                initial = folder / f'eta-{eta}.n{sites}.{start}.nwk'
                initial.write_text(nj_start(short, sample_seed + sites) if start == 'NJ' else random_start(short, sample_seed + 555))
                rows.append(dict(id=f'{family}-eta{eta}-n{sites}-{start}', family=family, suite=metadata['suite'],
                                 condition=f'{metadata["suite"]}:eta{eta}:n{sites}:{start}',
                                 stratum=metadata['stratum'], eta_true=eta, realized_X_blocks=len(blocks),
                                 species=sum(not n['children'] for n in parse(species)[0]), genes=len(mapping),
                                 sites=sites, start=start, directory=str(folder), alignment=str(alignment),
                                 initial=str(initial), truth=str(truth), latent=str(latent), seed=sample_seed))


for f in range(design['x1_families']):
    count = 8 if f % 2 == 0 else 16
    np.random.seed(seed + f)
    species = export(remove_planted_root(te.species_tree_n_age(count, 1, model='yule'), inplace=False), species=True).strip()
    rng = np.random.default_rng(seed + 50000 + f)
    rates = design['x1_rates'][f // 3]
    for attempt in range(10000):
        try:
            h, events, origin = undated_history(species, rng, rates)
        except RuntimeError:
            rejections.append(dict(family=f, reason='event_cap')); continue
        copies = len(summary(parse(newick(h)))[0]) if h and h['children'] else 0
        if 6 <= copies <= 24:
            break
        rejections.append(dict(family=f, reason='gene_count', copies=copies))
    else:
        raise RuntimeError('X1 copy-count selection exhausted')
    internal_scale = .25 if (f // 2) % 2 == 0 else 1

    def scale_internal(n):
        if n['children']:
            n['length'] *= internal_scale
        for child in n['children']:
            scale_internal(child)

    scale_internal(h)
    mapping, old = rename(h)
    emit(f'new-x1-{f:02d}-s{count}', species, h, mapping,
         dict(suite='X1', stratum=f'phi{f//3}:internal{internal_scale}', rates=rates,
              internal_branch_scale=internal_scale, origin=origin, events=events,
              old_labels=old, attempt=attempt), design['x1_eta'])

for pop, number in zip(design['MSC_populations'], design['MSC_families']):
    for f in range(number):
        simulation_seed = seed + 2000000 + int(pop * 1000) * 100 + f
        n = 16 if f == 1 else 8
        np.random.seed(simulation_seed)
        species = export(remove_planted_root(te.species_tree_n_age(n, 1, model='yule'), inplace=False), species=True).strip()
        demography = msprime.Demography.from_species_tree(species, initial_size=pop, generation_time=1, time_units='yr')
        samples = {node['label']: 1 for node in parse(species)[0] if not node['children']}
        sequence = msprime.sim_ancestry(samples=samples, demography=demography, ploidy=1,
                                       recombination_rate=0, sequence_length=1, random_seed=simulation_seed)
        labels = {u: sequence.population(sequence.node(u).population).metadata['name'] for u in sequence.samples()}
        h = nested(sequence.first().as_newick(node_labels=labels))

        def scale(n):
            n['length'] *= .1
            for child in n['children']:
                scale(child)

        scale(h); mapping, old = rename(h)
        family = f'new-msc-N{pop}-{f:02d}'
        emit(family, species, h, mapping, dict(suite='MSC', stratum=f'N{pop}', population_size=pop,
                                             ploidy=1, sequence_scale=.1, old_labels=old,
                                             demography=demography.asdict(), seed=simulation_seed), [None])
        sequence.dump(str(base / 'data' / family / 'ancestry.trees'))

joint_rows = len(rows)
joint_failure = None
for rate in design['MLMSC_II_coalescent_rates']:
    for f in range(4):
        family = f'new-joint-c{rate}-{f:02d}'
        simulation_seed = seed + rate * 100000 + f * 1000 + 5000000
        np.random.seed(simulation_seed)
        species_tree = remove_planted_root(te.species_tree_n_age(8, 1, model='yule'), inplace=False)
        for i, node in enumerate(species_tree.leaves()):
            node.label = 'ABCDEFGH'[i]
        species = export(species_tree).strip()
        simulation = base / 'simulation' / family
        simulation.mkdir(parents=True)
        species_path = simulation / 'species.nwk'; species_path.write_text(species + '\n')
        timed_rate = design['MLMSC_II_timed_DTL_rates'][f % 2]
        for attempt in range(100):
            trial = simulation / f'attempt-{attempt}'; trial.mkdir()
            command = [sys.executable, str(root / 'benchmarks/generax/mlmsc_compat.py'),
                       str(external / 'MLMSC.py'), '-i', str(species_path), '-s', str(simulation_seed + attempt),
                       '-c', str(rate), '-d', str(timed_rate), '-t', str(timed_rate), '-l', str(timed_rate),
                       '-u', '1', '-r', '0', '-h', '1']
            dump(trial / 'command.json', command)
            env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(Path(p).resolve()) for p in os.environ.get('PYTHONPATH', '').split(os.pathsep) if p))
            try:
                process = subprocess.run(command, cwd=trial, env=env, capture_output=True, text=True, timeout=60)
            except subprocess.TimeoutExpired:
                joint_failure = dict(family=family, reason='simulator_timeout'); break
            (trial / 'stdout.log').write_text(process.stdout); (trial / 'stderr.log').write_text(process.stderr)
            if process.returncode:
                joint_failure = dict(family=family, reason='simulator_error', returncode=process.returncode); break
            files = list((trial / 'output').glob('gene_tree_*.newick'))
            assert len(files) == 1
            try:
                h = nested(files[0].read_text().strip()); mapping = {}; old = {}

                def relabel(n):
                    if not n['children']:
                        gene = f'g{len(mapping):03d}'; old[gene] = n['label']; mapping[gene] = n['label']
                        assert n['label'] in 'ABCDEFGH'; n['label'] = gene
                    n['length'] *= .15
                    for child in n['children']:
                        relabel(child)

                relabel(h)
                assert 6 <= len(summary(parse(newick(h)))[0]) <= 24
            except (AssertionError, ValueError, IndexError):
                rejections.append(dict(family=family, attempt=attempt, reason='gene_count_or_nonbinary')); continue
            break
        else:
            joint_failure = dict(family=family, reason='selection_exhausted')
        if joint_failure:
            break
        emit(family, species, h, mapping, dict(suite='MLMSC-II', stratum=f'c{rate}:DTL{timed_rate}',
                                             coalescent_rate=rate, timed_DTL_rate=timed_rate, old_labels=old,
                                             seed=simulation_seed, attempt=attempt, command=command), [None])
    if joint_failure:
        break
if joint_failure:
    rows = rows[:joint_rows]
    families = [f for f in families if f['suite'] != 'MLMSC-II']
dump(base / 'datasets.json', rows)
dump(base / 'protocol.json', dict(design=design, families=families, rejections=rejections,
                                 joint_failure=joint_failure, versions={p: importlib.metadata.version(p)
                                                                       for p in ['numpy', 'scipy', 'msprime', 'asymmetree']}))
dump(base / 'input-sha256.json', {str(p.relative_to(base)): sha(p) for p in base.rglob('*') if p.is_file()
                                and p.name not in ['input-sha256.json', 'source-snapshot.tar.gz', 'provenance.json']})
print(json.dumps(dict(inputs=len(rows), families=len(families), planned_runs=len(rows) * len(methods), joint_failure=joint_failure)))
