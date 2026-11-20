"""Generate the frozen cohorts, keeping the population jump as an independent label."""
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import sys

import msprime
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'docs/validation/replacement-cycles-20261120'
sys.path[:0] = [str(HERE.parent/'circulation_default_20261120')]
from panel import standard, simulate, nj_start
from prepare import input_record, key, nested, normalize, summary, parse

CONDITIONS = ('reversible', 'circulation', 'alternate_GT', 'alternate_CG', 'gc_shift')
MECHANISMS = ('vertical', 'replacement', 'additive')

def cycles(item):
    g, r, i = item
    cfg = json.loads((HERE.parent/'generax/rf_power_design_20261027.json').read_text())
    cfg['seeds']['master'] = 1740000000
    case = standard(cfg, g, r, i)
    cond = CONDITIONS[i % 5]
    c = simulate(case, 'circulation' if cond.startswith('alternate') else cond, (-1)**(i//5))
    if cond.startswith('alternate'):
        swap = cond[-2:]
        table = str.maketrans(swap, swap[::-1])
        lines = c['fasta'].splitlines()
        seq = {name[1:]: seq.translate(table) for name, seq in zip(lines[::2],lines[1::2])}
        c['fasta'] = ''.join(f'>{name}\n{value}\n' for name,value in seq.items())
        c['initial'] = nj_start(seq, case['seed']+371101)
    c.update(family='cycles-'+c['family'], condition=cond, seed=case['seed'])
    return c

def pulse(item):
    offset, mi, idx = item
    seed = 2031000000 + offset + 1000*mi + idx
    rng = np.random.default_rng(seed)
    tips = list(map(str,rng.permutation(list('ABCDEFGH'))))
    pairs = [f'({a}:1,{b}:1)' for a,b in zip(tips[::2],tips[1::2])]
    species = f'(({pairs[0]}:0.2,{pairs[1]}:0.2):1.3,({pairs[2]}:0.2,{pairs[3]}:0.2):1.3);'
    near = (idx//2)%2
    ne = (0.1, 1.)[idx%2]
    donor = str(rng.choice(tips[:2]))
    recipient = str(rng.choice(tips[2:4] if near else tips[4:]))
    if rng.integers(2):
        donor, recipient = recipient, donor
    dem = msprime.Demography.from_species_tree(species, initial_size=ne)
    samples = {name:1 for name in sorted(tips)}
    if mi==2:
        dem.add_population(name='COPY',initial_size=ne)
        samples['COPY'] = 1
    if mi:
        dem.add_mass_migration(time=.4, source=recipient if mi==1 else 'COPY', dest=donor, proportion=1)
        dem.sort_events()
    ts=msprime.sim_ancestry(samples=samples,demography=dem,ploidy=1,sequence_length=1,
        recombination_rate=0,record_migrations=True,random_seed=seed)
    tr=ts.first()
    pop={n:ts.population(ts.node(n).population).metadata['name'] for n in ts.samples()}
    labels={n:f'g{i:02d}' for n,i in zip(ts.samples(),rng.permutation(len(pop)))}
    mapping={labels[n]:recipient if s=='COPY' else s for n,s in pop.items()}
    migrations=[m for m in ts.migrations() if abs(m.time-.4)<1e-10]
    assert len(migrations)==int(bool(mi)) and tr.num_roots==1
    truth=[]
    if mi:
        m,=migrations
        assert ts.population(m.dest).metadata['name']==donor
        assert ts.population(m.source).metadata['name']==(recipient if mi==1 else 'COPY')
        migrated,=tr.samples(m.node)
        donor_gene,=(labels[n] for n in pop if pop[n]==donor)
        assert mapping[labels[migrated]]==recipient and list(mapping.values()).count(recipient)==mi
        truth=[key([[donor_gene],[labels[migrated]],[donor],[recipient]])]
    tree=nested(tr.as_newick(node_labels=labels))
    normalize(tree,.2)
    c=input_record(f'pulse-{offset}-{mi}-{idx:03d}','pulse','MSC',MECHANISMS[mi],seed,
                   species,mapping,tree,{'T2':truth},population_size=ne,near=near)
    c.update(truth_T2=truth,truth_root=c.pop('true_tree'),condition=MECHANISMS[mi])
    return c

def write(name,fn,items):
    path=OUT/(name+'.jsonl.gz')
    if path.exists():
        raise FileExistsError(path)
    seen=set()
    with ProcessPoolExecutor(4) as pool,gzip.open(path.with_suffix('.pending'),'wt') as f:
        for c in pool.map(fn,items,chunksize=3):
            assert c['seed'] not in seen
            seen.add(c['seed'])
            f.write(json.dumps(c,separators=(',',':'))+'\n')
    path.with_suffix('.pending').rename(path)
    print(name,len(seen),flush=True)

if __name__=='__main__':
    for stage,offset in [('gate',0),('search',10000)]:
        write(stage,pulse,[(offset,m,i) for m in range(3) for i in range(108)])
    write('cycles',cycles,[(g,r,i) for g in range(2) for r in range(6) for i in range(45)])
