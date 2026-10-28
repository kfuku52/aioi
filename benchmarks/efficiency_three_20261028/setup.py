"""Register an isolated three-proposal experiment before measurement."""
import hashlib
import io
import json
import random
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = Path('/opt/benchmark/user/repos/aioi')
OUT = DATA / 'benchmarks/results/efficiency-three-20261028'
BASELINE = '57670f94d4bc2aec668311aa9eae6cab9502b4d7'

def dump(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')

def balanced(labels, length=.02):
    if len(labels) == 1:
        return labels[0] + ':' + str(length)
    middle = len(labels) // 2
    return '(' + balanced(labels[:middle], length) + ',' + balanced(labels[middle:], length) + '):' + str(length)

if __name__ == '__main__':
    assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip() == BASELINE
    OUT.mkdir(parents=True, exist_ok=True)
    for variant in ['baseline', 'experimental']:
        destination = OUT / (variant + '-source')
        destination.mkdir(exist_ok=False)
        with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git', 'archive', BASELINE], cwd=ROOT))) as archive:
            for item in archive:
                if item.isfile():
                    path = destination / item.name
                    assert path.resolve().is_relative_to(destination.resolve())
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(archive.extractfile(item).read())
                    path.chmod(item.mode)
    cells = []
    for genes, sites, limit in [(8, 256, '48MiB'), (64, 1000, '192MiB'), (128, 1000, '384MiB'), (256, 1000, '768MiB'), (64, 5000, '256MiB'), (2000, 5000, '2GiB')]:
        ns = min(genes, 64)
        folder = OUT / 'inputs' / f'aa-g{genes}-n{sites}'
        folder.mkdir(parents=True, exist_ok=False)
        paths = {name: folder / filename for name, filename in [('species', 'species.nwk'), ('initial', 'initial.nwk'), ('mapping', 'mapping.tsv'), ('alignment', 'alignment.fasta')]}
        species = ['S' + str(i) for i in range(ns)]
        labels = ['g' + str(i) for i in range(genes)]
        paths['species'].write_text(balanced(species) + ';\n')
        paths['initial'].write_text(balanced(labels) + ';\n')
        paths['mapping'].write_text('gene\tspecies\n' + ''.join(g + '\t' + species[i % ns] + '\n' for i, g in enumerate(labels)))
        rng = random.Random(2026102800 + genes + sites)
        alphabet = 'ACDEFGHIKLMNPQRSTVWY'
        root = [rng.randrange(20) for _ in range(sites)]
        rows = []
        def descend(names, parent):
            state = [rng.randrange(20) if rng.random() < .02 else c for c in parent]
            if len(names) == 1:
                rows.append('>' + names[0] + '\n' + ''.join(alphabet[c] for c in state) + '\n')
            else:
                mid = len(names) // 2
                descend(names[:mid], state)
                descend(names[mid:], state)
        descend(labels, root)
        paths['alignment'].write_text(''.join(rows))
        cells.append(dict(id=folder.name, genes=genes, species=ns, sites=sites, memory_limit=limit,
            paths={k: str(v) for k, v in paths.items()}, sha256={k: hashlib.sha256(v.read_bytes()).hexdigest() for k, v in paths.items()}))
    protocol = dict(baseline=BASELINE, cells=cells, variants=['baseline', 'stream', 'means', 'adaptive'],
        hypotheses=dict(stream='Bounded block-specific native partial retention for unchanged internal subtrees; exact ordered arithmetic.',
            means='Only positive-eta repeated operands retain recipient means in a separately bounded slice of the existing inside allowance.',
            adaptive='After an observed root scan with low directional reuse, reclaim its allowance for inside retention. No extra likelihood trials.'),
        environment='Apple M2 Max/macOS, CPU1, same compiler/BEAGLE, common serial lock, shared host; no Shirokane files/jobs required initially.',
        generation='Synthetic hierarchical 20-state mutation control, p(change)=.02 per branch, balanced input, not an accuracy cohort or exact LG simulation.',
        correctness='Exact root/edge/first/second derivative transcripts, tree/scientific output/search trace and trial/stop equivalence; variable cache metadata separately inventoried.',
        adoption=dict(primary='At least 3% geometric-mean complete inference wall reduction independently confirmed for the affected model; every cell <=1.05 wall ratio, <=1.15 peak RSS ratio and within memory budget.',
            exceptions='RAM tradeoffs may be reported as an explicit option, never adopted merely on kernel speed. Preserve all failures/partial/timeout rows.'),
        stages=dict(fixed='Identical fixed native and reconciliation work, warmup1 + measured3 paired repeats; separate timing-enabled diagnostics.',
            complete='AA8x256, DTL/DTLX ML, all roots/SPR5/K24, 100 rounds/500000 evaluations, seed0/CPU1, 180s wall; warmup1 + measured3 paired repeats.',
            scale='AA64/128/256 x1000 and AA64x5000: DTL/DTLX full ML attempt, 120s wall, one descriptive repeat per variant. Preserve censored rows.',
            prefix='All five larger cells: DTL/DTLX fixed rates .1/.04/.2, eta .3, fixed root, 1 round/40 evaluations; 180s wall, three paired repeats; explicitly not completion times.',
            large_sequence='2000x5000 AA sequence-only evaluate, fixed parameters, 2GiB, 180s wall, two paired repeats.',
            five='Existing standing112 inputs/20families, GeneRax DL/DTL and aioi DL/DTL/DTLX, 60s wall/500000 native evaluations. Exact reuse only with verified inventories.'))
    dump(OUT / 'protocol.json', protocol)
    dump(Path(__file__).with_name('protocol.json'), protocol)
    print(OUT, flush=True)
