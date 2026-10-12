"""Fresh matched-search one/two-layer X comparison, four observed copies only."""
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import subprocess
import time
from pathlib import Path

import msprime
import numpy as np
from asymmetree import treeevolve as te
from asymmetree.utils.phylogenetic_trees import remove_planted_root
from generate import export
from dtlx_generate import undated_history, forward_x1, rename, nested, newick, jc_sequences
from trees import parse, summary, nj_start
from conditions_metrics import metrics
from dtlx_identifiability import command_run

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'benchmarks/results/x-layers-heldout'
EXE=ROOT/'.validation/dtlx-identifiability/aioi_x_layers_reference'
DIAG=ROOT/'.validation/dtlx-identifiability/aioi_diagnostic'
KERNEL=ROOT/'benchmarks/results/x2-reference-study/kernel-4.tsv'
spec=importlib.util.spec_from_file_location('x1',ROOT/'reference/verify_x1_channel.py')
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
def dump(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rk(t):return tuple(sorted(tuple(sorted(c)) for c in summary(parse(t))[1]))
def uk(t):return tuple(sorted(tuple(sorted(c)) for c in summary(parse(t))[2]))


def setup():
    assert not (BASE/'protocol.json').exists(),'Preserve this held-out experiment.'
    BASE.mkdir(parents=True,exist_ok=True);seed=20261123
    rates=[[.03,0,.1],[.12,.06,.2],[.05,.2,.15]]
    dump(BASE/'protocol.json',dict(seed=seed,independent_H=48,observed_genealogies=72,inputs=144,
        DTL_histories=24,DTL_histories_per_phi=8,phi=rates,DTL_eta=[0,.5],
        MSC_genealogies=24,MSC_populations=[.05,.5,2],species=4,observed_copies=4,
        selection='DTL history count exactly four; no selection on realized X, shape discordance, inferred RF or outcome. MSC has one haploid sample per species.',
        models=['one X1 layer','two identical X1 layers with shared eta'],
        fairness='Same actual native DTL backend, molecular branch fits, all three U/all 15 roots, four parameters, [0,20]/[0,1] bounds, starts, 240 simplex iterations, five coordinate passes, 15000 objective calls/root and 60 seconds/profile process. Serial rotated model order.',
        objective='JC optimized branch likelihood + actual summed native DTL composed with normalized X channel(s). Root point ML.',
        initialization='Identical all-root DTL fits used as seeds; no true root/tree/parameters used.',
        limits=['Small-tree enumeration only, not a production model or scaling claim.',
                'Same-root local continuous optimization is not globally certified.',
                'Copy-count selector differs from native N>=1; shared across methods.',
                'Reconciliation profiles depend on species/mapping/topology, not DNA; shared across 100/500 prefixes.',
                'No model was selected from held-out RF.'],
        statistics='Paired bootstrap over the 24 independent genealogies in each condition; shared prefixes and paired eta keep the same H identifier.',
        source_sha256={str(p):sha(p) for p in [Path(__file__),ROOT/'benchmarks/x_layers_reference.cpp',ROOT/'benchmarks/dtlx_identifiability.cpp']},
        executables_sha256={str(p):sha(p) for p in [EXE,DIAG,ROOT/'install-dtlx-improved/bin/aioi']},
        kernel_sha256=sha(KERNEL)))
    rows=[];histories=[];rejected=[]
    def emit(family,species,h,mapping,meta,etas):
        folder=BASE/'data'/family;folder.mkdir(parents=True)
        (folder/'species.nwk').write_text(species+'\n')
        (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(mapping.items())))
        (folder/'H.nwk').write_text(newick(h)+'\n');dump(folder/'history.json',meta)
        labels=tuple(sorted(mapping));rooted=oracle.trees(labels)
        (folder/'rooted.tsv').write_text(''.join(f'R{i}\t{oracle.key(t)};\n' for i,t in enumerate(rooted)))
        unrooted={}
        for t in rooted:unrooted.setdefault(uk(oracle.key(t)+';'),oracle.key(t)+';')
        assert len(unrooted)==3
        (folder/'unrooted.tsv').write_text(''.join(f'U{i}\t{text}\n' for i,text in enumerate(unrooted.values())))
        histories.append(dict(family=family,**meta))
        for index,eta in enumerate(etas):
            simulation_seed=meta['seed']+index*1000;blocks=[]
            gene=forward_x1(h,eta,np.random.default_rng(simulation_seed+20),blocks) if eta else copy.deepcopy(h)
            truth=folder/f'eta{eta}.truth.nwk';truth.write_text(newick(gene)+'\n')
            dump(folder/f'eta{eta}.channel.json',dict(eta=eta,blocks=blocks))
            dna=jc_sequences(gene,500,np.random.default_rng(simulation_seed+100))
            for n in [100,500]:
                short={g:s[:n] for g,s in dna.items()};alignment=folder/f'eta{eta}.n{n}.fasta'
                alignment.write_text(''.join(f'>{g}\n{s}\n' for g,s in sorted(short.items())))
                initial=folder/f'eta{eta}.n{n}.NJ.nwk';initial.write_text(nj_start(short,simulation_seed+n))
                rows.append(dict(id=f'{family}-eta{eta}-n{n}',family=family,suite=meta['suite'],stratum=meta['stratum'],
                    eta_true=eta,realized_X_blocks=len(blocks),species=4,genes=4,sites=n,start='NJ',directory=str(folder),
                    truth=str(truth),alignment=str(alignment),initial=str(initial)))
    for stratum,phi in enumerate(rates):
        for replicate in range(8):
            index=stratum*8+replicate;simulation_seed=seed+index*10000
            np.random.seed(simulation_seed)
            species=export(remove_planted_root(te.species_tree_n_age(4,1,model='yule'),inplace=False),species=True).strip()
            rng=np.random.default_rng(simulation_seed+1)
            for attempt in range(10000):
                try:h,events,origin=undated_history(species,rng,phi)
                except RuntimeError:rejected.append(dict(index=index,attempt=attempt,reason='event_cap'));continue
                count=len(summary(parse(newick(h)))[0]) if h and h['children'] else 0
                if count==4:break
                rejected.append(dict(index=index,attempt=attempt,reason='copy_count',count=count))
            else:raise RuntimeError('Four-copy selection exhausted.')
            mapping,old=rename(h)
            emit(f'dtl4-{index:02d}',species,h,mapping,dict(suite='DTL-X1',stratum=f'phi{stratum}',seed=simulation_seed,
                phi=phi,events=events,origin=origin,old_labels=old,accepted_attempt=attempt),[0,.5])
    for stratum,pop in enumerate([.05,.5,2]):
        for replicate in range(8):
            index=stratum*8+replicate;simulation_seed=seed+1000000+index*10000;np.random.seed(simulation_seed)
            species=export(remove_planted_root(te.species_tree_n_age(4,1,model='yule'),inplace=False),species=True).strip()
            demography=msprime.Demography.from_species_tree(species,initial_size=pop,generation_time=1,time_units='yr')
            samples={n['label']:1 for n in parse(species)[0] if not n['children']}
            ancestry=msprime.sim_ancestry(samples=samples,demography=demography,ploidy=1,recombination_rate=0,sequence_length=1,random_seed=simulation_seed)
            labels={u:ancestry.population(ancestry.node(u).population).metadata['name'] for u in ancestry.samples()}
            h=nested(ancestry.first().as_newick(node_labels=labels))
            def scale(n):
                n['length']*=.1
                for c in n['children']:scale(c)
            scale(h);mapping,old=rename(h)
            emit(f'msc4-{index:02d}',species,h,mapping,dict(suite='MSC',stratum=f'N{pop}',seed=simulation_seed,
                population_size=pop,ploidy=1,true_T=0,old_labels=old),[None])
    dump(BASE/'datasets.json',rows);dump(BASE/'histories.json',histories);dump(BASE/'rejections.json',rejected)
    dump(BASE/'input-sha256.json',{str(p.relative_to(BASE)):sha(p) for p in BASE.rglob('*') if p.is_file() and p.name!='input-sha256.json'})
    print(json.dumps(dict(histories=len(histories),inputs=len(rows))))


def run():
    protocol=json.loads((BASE/'protocol.json').read_text())
    assert all(sha(p)==h for p,h in protocol['source_sha256'].items())
    assert all(sha(p)==h for p,h in protocol['executables_sha256'].items()) and sha(KERNEL)==protocol['kernel_sha256']
    assert all(sha(BASE/p)==h for p,h in json.loads((BASE/'input-sha256.json').read_text()).items())
    for i,history in enumerate(json.loads((BASE/'histories.json').read_text())):
        folder=BASE/'data'/history['family']
        output=folder/'initial-DTL-profiles.jsonl'
        if not output.exists():assert command_run([str(DIAG),'profiles',str(folder/'species.nwk'),str(folder/'mapping.tsv'),str(folder/'unrooted.tsv')],output)['status']=='success'
        profiles=[r for line in output.read_text().splitlines() for r in json.loads(line)['roots']]
        roots=dict(line.split('\t',1) for line in (folder/'rooted.tsv').read_text().splitlines())
        seeds=folder/'seeds.tsv'
        seeds.write_text(''.join(f'{id}\t{text}\t{p["D"]:.17g}\t{p["T"]:.17g}\t{p["L"]:.17g}\t0\n'
            for id,text in roots.items() for p in [next(r['profiles']['DTL'] for r in profiles if rk(r['tree'])==rk(text))]))
        for layers in ([1,2] if i%2==0 else [2,1]):
            output=folder/f'layer{layers}.jsonl'
            if not output.exists():
                record=command_run([str(EXE),'profile',str(folder/'species.nwk'),str(folder/'mapping.tsv'),str(KERNEL),str(seeds),str(layers)],output,timeout=60)
                if record['status']!='success':raise RuntimeError(record)
            values=[json.loads(line) for line in output.read_text().splitlines()]
            assert len(values)==15 and all(v['evaluations']<=15000 for v in values)
        for d in json.loads((BASE/'datasets.json').read_text()):
            if d['family']!=history['family']:continue
            output=folder/f'{d["id"]}.branches.jsonl'
            if not output.exists():assert command_run([str(DIAG),'branches',d['alignment'],str(folder/'unrooted.tsv')],output)['status']=='success'
        print(f'completed {i+1}/48 {history["family"]}',flush=True)


def analyze():
    output=[];partial=0
    for d in json.loads((BASE/'datasets.json').read_text()):
        folder=Path(d['directory']);branches=[json.loads(line) for line in (folder/f'{d["id"]}.branches.jsonl').read_text().splitlines()]
        for layers in [1,2]:
            profiles=[json.loads(line) for line in (folder/f'layer{layers}.jsonl').read_text().splitlines()]
            partial+=sum(not p['complete'] for p in profiles)
            candidates=[]
            for b in branches:
                winner=max([p for p in profiles if uk(p['tree'])==uk(b['tree'])],key=lambda p:p['log_reconciliation'])
                candidates.append(dict(id=b['id'],tree=b['tree'],objective=b['log_sequence']+winner['log_reconciliation'],parameters=winner))
            winner=max(candidates,key=lambda c:c['objective'])
            output.append(dict(dataset=d['id'],family=d['family'],suite=d['suite'],stratum=d['stratum'],sites=d['sites'],eta_true=d['eta_true'],
                layers=layers,metrics=metrics(parse(Path(d['truth']).read_text()),parse(winner['tree'])),candidates=candidates,winner=winner['id']))
    dump(BASE/'results.json',output);rng=np.random.default_rng(20261124);report={}
    for suite,eta in [('DTL-X1',0),('DTL-X1',.5),('MSC',None)]:
        for sites in [100,500]:
            group=[r for r in output if r['suite']==suite and r['eta_true']==eta and r['sites']==sites]
            a={r['family']:r for r in group if r['layers']==1};b={r['family']:r for r in group if r['layers']==2}
            families=sorted(a);delta=np.array([b[f]['metrics']['unrooted_rf_normalized']-a[f]['metrics']['unrooted_rf_normalized'] for f in families])
            samples=delta[rng.integers(0,len(delta),size=(10000,len(delta)))].mean(axis=1)
            report[f'{suite}:eta{eta}:n{sites}']=dict(independent_families=len(families),
                X1_RF=float(np.mean([a[f]['metrics']['unrooted_rf_normalized'] for f in families])),
                X2_RF=float(np.mean([b[f]['metrics']['unrooted_rf_normalized'] for f in families])),
                delta=float(delta.mean()),CI95=[float(v) for v in np.quantile(samples,[.025,.975])],
                wins=int((delta<0).sum()),ties=int((delta==0).sum()),losses=int((delta>0).sum()))
    dump(BASE/'analysis.json',dict(frozen_before_generation=True,matched_small_tree_research=True,
        standard_product_or_GeneRax_superiority=False,partial_root_profiles=partial,results=report))
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['setup','run','analyze']);o=p.parse_args();globals()[o.action]()
