"""Build both independent, truth-labelled cohorts before inference."""
import argparse
import copy
import gzip
import json
import sys
from collections import Counter
from importlib.metadata import version
from pathlib import Path

import msprime
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = REPO / 'docs/validation/manuscript-confirmation-20261119'
sys.path.insert(0, str(HERE.parent / 'generax'))
from dtlx_generate import jc_sequences, nested, newick
from event_accuracy import key
import fair_compare as fair
from rf_power_generate import family, normalize
from trees import nj_start, parse, summary

def input_record(fid, panel, mechanism, regime, seed, species, mapping, tree, truth, **details):
    seq = jc_sequences(tree, 1000, np.random.default_rng(seed + 701))
    return dict(family=fid, panel=panel, generator=mechanism, regime=regime, seed=seed,
                species=species, mapping=mapping, true_tree=newick(tree), truth=truth,
                fasta=''.join(f'>{g}\n{v}\n' for g,v in sorted(seq.items())),
                initial=nj_start(seq, seed + 1000), **details)

def standard(design, gi, ri, index):
    r = family(design, 'confirmation', gi, ri, index)
    tree = copy.deepcopy(r['g'])
    def scale(n):
        n['length'] *= 0.5
        for child in n['children']:
            scale(child)
    scale(tree)
    return input_record('ind-'+r['family'], 'main', r['generator'], r['regime'], r['seed'],
                        r['species_text'], r['mapping'], tree, r['event_truth'],
                        copy_tree=newick(r['h']), history=r['history'], rejections=r['rejections'])

def coalescent(ne, pulse, idx):
    seed = 1900000000 + (1000000 if ne == 1.0 else 0) + pulse*100000 + idx
    rng = np.random.default_rng(seed)
    tips = list(rng.permutation(list('ABCDEFGH')))
    pairs = [f'({a}:1,{b}:1)' for a,b in zip(tips[::2], tips[1::2])]
    st = f'(({pairs[0]}:0.2,{pairs[1]}:0.2):1.3,({pairs[2]}:0.2,{pairs[3]}:0.2):1.3);'
    dem = msprime.Demography.from_species_tree(st, initial_size=ne)
    donor, recip = str(rng.choice(tips[:4])), str(rng.choice(tips[4:]))
    if idx % 2:
        donor, recip = recip, donor
    if pulse:
        dem.add_mass_migration(time=.4, source=recip, dest=donor, proportion=1)
        dem.sort_events()
    ts = msprime.sim_ancestry(samples={t:1 for t in sorted(tips)}, demography=dem,
            ploidy=1, sequence_length=1, recombination_rate=0, record_migrations=True, random_seed=seed)
    tr = ts.first()
    labels = {n:ts.population(ts.node(n).population).metadata['name'] for n in ts.samples()}
    pulse_rows = [m for m in ts.migrations() if abs(m.time-.4)<1e-9]
    assert len(pulse_rows) == pulse and tr.num_roots == 1
    truth = {k:[] for k in ('D','T','T2','Lobs','X')}
    if pulse:
        jump = pulse_rows[0]
        assert ts.population(jump.source).metadata['name'] == recip
        assert ts.population(jump.dest).metadata['name'] == donor
        assert [labels[n] for n in tr.samples(jump.node)] == [recip]
        event = key(([f'g{donor}'],[f'g{recip}'],[donor],[recip]))
        truth['T'] = [event]
        truth['T2'] = [event]
    g = nested(tr.as_newick(node_labels={n:'g'+t for n,t in labels.items()}))
    normalize(g, .2)
    gene_species = tr.as_newick(node_labels=labels)
    discordant = summary(parse(gene_species))[1] != summary(parse(st))[1]
    regime = 'transfer' if pulse else 'vertical'
    return input_record(f'msc-{ne}-{regime}-{idx:03d}', 'msc', f'Ne{ne}', regime, seed,
                        st, {'g'+t:t for t in tips}, g, truth, discordant=discordant,
                        donor=donor if pulse else None, recipient=recip if pulse else None,
                        pulse_time=.4 if pulse else None, population_size=ne)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--aioi', required=True,type=Path)
    ap.add_argument('--generax',required=True,type=Path)
    args=ap.parse_args()
    legacy=REPO/'docs/validation/manuscript-length-20261119'
    expected=fair.read(legacy/'release-panel-protocol.json')['binaries']
    engines={m:fair.engine(p.resolve()) for m,p in [('aioi',args.aioi),('GeneRax',args.generax)]}
    assert {m:e['executable_sha256'] for m,e in engines.items()} == expected
    assert version('asymmetree')=='2.3.2'
    design=fair.read(HERE.parent/'generax/rf_power_design_20261027.json')
    prior_seeds={design['seeds']['master']+design['seeds'][stage+'_offset']+gi*10000000+ri*100000+i*1000 for stage,n in [('pilot',2),('confirmation',10)] for gi in range(2) for ri in range(6) for i in range(n)}
    design['seeds']['master']=1100000000
    OUT.mkdir(exist_ok=True,parents=True)
    target=OUT/'inputs.jsonl.gz'
    if target.exists(): raise FileExistsError(target)
    # Generation is single-threaded because the historical generator uses NumPy's global seed.
    seen=set()
    counts=Counter()
    def all_inputs():
        for gi in range(2):
            for ri in range(6):
                for i in range(100):
                    yield standard(design,gi,ri,i)
        for ne in (.1,1.):
            for pulse in (0,1):
                for i in range(100):
                    yield coalescent(ne,pulse,i)
    staging=OUT/'preparing.jsonl.gz'
    with gzip.open(staging,'wt') as f:
        for r in all_inputs():
            assert r['seed'] not in seen | prior_seeds
            seen.add(r['seed']);counts[r['panel'],r['generator'],r['regime']]+=1
            f.write(json.dumps(r,separators=(',',':'))+'\n')
    assert len(seen)==1600 and len(counts)==16 and set(counts.values())=={100}
    assert standard(design,0,0,0)==standard(design,0,0,0)
    assert standard(design,1,2,0)==standard(design,1,2,0)
    assert coalescent(.1,1,0)==coalescent(.1,1,0)
    staging.rename(target)
    bootstrap=fair.read(legacy/'protocol.json')
    fair.dump(OUT/'protocol.json',dict(engines=engines,cfg=bootstrap['cfg'],host=fair.host(),
        methods=bootstrap['methods'],input_sha256=fair.sha(target),design_sha256=fair.sha(HERE/'design.md'),
        generator_sha256=fair.sha(Path(__file__)),engine_version='0.1.35-dev',
        source_hashes={p.name:fair.sha(p) for p in (HERE.parent/'generax'/name for name in ('rf_power_generate.py','dtlx_generate.py','event_confidence_study.py','trees.py','event_accuracy.py','fair_compare.py','latest_six_refresh.py'))},
        versions={k:version(k) for k in ('numpy','scipy','asymmetree','tralda','dendropy','msprime','tskit')},
        seed_disjoint=True,cell_sizes={'/'.join(k):v for k,v in counts.items()}))
    print('Prepared and checked',len(seen),'families',flush=True)
if __name__=='__main__':main()
