"""Development-only independent forward undated DTL + nonoverlapping X1 / MSC.
Sequences are always generated on the observed G; latent H is separate truth.
"""
import argparse, copy, hashlib, importlib.metadata, json, math, os, subprocess, sys
from collections import Counter
from pathlib import Path
import numpy as np
from asymmetree import treeevolve as te
from asymmetree.utils.phylogenetic_trees import remove_planted_root
from generate import export
from conditions_generate import random_start
from conditions_metrics import metrics
from trees import parse, nj_start, summary


def dump(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')


def topology(n):
    return n['label'] if not n['children'] else tuple(sorted((topology(c) for c in n['children']),key=str))


def newick(n,root=True):
    text=n['label'] if not n['children'] else '('+','.join(newick(c,False) for c in n['children'])+')'
    return text+(';' if root else ':'+format(n['length'],'.17g'))


def nested(text):
    nodes,root=parse(text)
    def visit(i):
        return dict(id=i,label=nodes[i]['label'],length=nodes[i]['length'],children=[visit(c) for c in nodes[i]['children']])
    return visit(root)


def forward_x1(h,eta,rng,blocks):
    """Direct generative sampling; never invoke the inverse likelihood."""
    out={k:v for k,v in h.items() if k!='children'}
    eligible=[i for i,c in enumerate(h['children']) if c['children']]
    if not eligible or rng.random()>=eta:
        out['children']=[forward_x1(c,eta,rng,blocks) for c in h['children']];return out
    vi=int(rng.choice(eligible));v=h['children'][vi];c=h['children'][1-vi]
    a,b=v['children'];alternative=int(rng.integers(2))
    if alternative:a,b=b,a
    blocks.append(dict(u=h['id'],v=v['id'],alternative=alternative,eligible=len(eligible)))
    # u and v are consumed: recurse only into the three boundary subtrees.
    inner={k:value for k,value in v.items() if k!='children'}
    inner['children']=[forward_x1(a,eta,rng,blocks),forward_x1(c,eta,rng,blocks)]
    out['children']=[inner,forward_x1(b,eta,rng,blocks)];return out


def jc_sequences(g,sites,rng):
    states=rng.integers(4,size=sites);out={}
    def visit(n,ancestral,root=False):
        if root:x=ancestral
        else:
            # Independent analytic JC transition: identity/stationary mixture.
            retain=rng.random(sites)<math.exp(-4*n['length']/3)
            x=np.where(retain,ancestral,rng.integers(4,size=sites))
        if not n['children']:out[n['label']]=''.join(np.array(list('ACGT'))[x]);return
        for c in n['children']:visit(c,x)
    visit(g,states,True);return out


def undated_history(species,rng,rates,rho=1):
    """Independent event branching, same stated DTL process, no native calls."""
    nodes,root=parse(species);desc={}
    def descendants(i):
        desc[i]={i}.union(*(descendants(c) for c in nodes[i]['children']));return desc[i]
    descendants(root)
    recipients={i:[j for j in range(len(nodes)) if j not in desc[i] and i not in desc[j]] for i in range(len(nodes))}
    events=[];copies=Counter();visited=0
    def evolve(i):
        nonlocal visited
        visited+=1
        if visited>5000:raise RuntimeError('event_cap')
        d,t,l=rates;t=t if recipients[i] else 0
        choice=rng.choice(4,p=np.array([1,d,t,l])/(1+d+t+l))
        event=['S','D','T','L'][choice];eid=len(events)
        events.append(dict(id=eid,species_node=i,event=event))
        length=float(rng.uniform(.025,.15))
        if event=='L':return None
        if event=='S' and not nodes[i]['children']:
            if rng.random()>rho:return None
            species_label=nodes[i]['label'];copies[species_label]+=1
            return dict(id=eid,label=f'{species_label}_copy{copies[species_label]}',length=length,children=[])
        if event=='S':children=[evolve(c) for c in nodes[i]['children']]
        elif event=='D':children=[evolve(i),evolve(i)]
        else:
            recipient=int(rng.choice(recipients[i]));events[eid]['recipient']=recipient
            children=[evolve(i),evolve(recipient)]
        surviving=[c for c in children if c is not None]
        events[eid]['observed_children']=len(surviving)
        if not surviving:return None
        if len(surviving)==1:
            surviving[0]['length']+=length;return surviving[0]
        return dict(id=eid,label='',length=length,children=surviving)
    origin=int(rng.integers(len(nodes)));return evolve(origin),events,origin


def rename(g):
    mapping={};old={}
    def visit(n):
        if not n['children']:
            label='g'+format(len(mapping),'03d');old[label]=n['label'];mapping[label]=n['label'].split('_')[0];n['label']=label
        for c in n['children']:visit(c)
    visit(g);return mapping,old


def design(development):
    if development:return dict(x1_families=3,x1_sizes=[8],eta=[0,.2,.5],sites=[100,500],starts=['NJ'],msc_per_population=1,mlmsc_families=1)
    return dict(x1_families=8,x1_sizes=[8,16],eta=[0,.05,.2,.5],sites=[100,500,2000],starts=['NJ','random'],msc_per_population=4,mlmsc_families=4)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--seed',type=int,required=True);p.add_argument('--development',action='store_true')
    o=p.parse_args();base=o.output.resolve();assert not (base/'datasets.json').exists();base.mkdir(parents=True,exist_ok=True)
    cfg=design(o.development);rows=[];families=[];rejections=[];mlmsc_outcomes=[];rng=np.random.default_rng(o.seed)
    def emit(fid,species,h,mapping,meta,etas):
        folder=base/'data'/fid;folder.mkdir(parents=True,exist_ok=True)
        (folder/'species.nwk').write_text(species+'\n');(folder/'latent-H.nwk').write_text(newick(h)+'\n')
        (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(mapping.items())))
        dump(folder/'history.json',meta);families.append(dict(family=fid,**meta))
        for eta_index,eta in enumerate(etas):
            seed=o.seed+len(families)*100000+eta_index*1000
            cohort=meta['suite']+(':N'+str(meta['population_size']) if meta['suite']=='MSC' else '')
            blocks=[];g=forward_x1(h,eta,np.random.default_rng(seed),blocks) if eta is not None else copy.deepcopy(h)
            consumed=[n for b in blocks for n in [b['u'],b['v']]];assert len(consumed)==len(set(consumed))
            assert set(summary(parse(newick(g)))[0])==set(mapping)
            if eta==0:assert topology(h)==topology(g)
            prefix=folder/('eta-'+str(eta));truth=Path(str(prefix)+'.G.nwk');truth.write_text(newick(g)+'\n')
            dump(Path(str(prefix)+'.x1.json'),dict(eta=eta,blocks=blocks,truth='G',latent='H',H_vs_G=metrics(parse(newick(h)),parse(newick(g)))))
            sequences=jc_sequences(g,max(cfg['sites']),np.random.default_rng(seed+123))
            for sites in cfg['sites']:
                if meta['suite']!='X1' and sites==2000:continue
                short={g:s[:sites] for g,s in sequences.items()};fasta=Path(str(prefix)+f'.n{sites}.fasta');fasta.write_text(''.join(f'>{g}\n{s}\n' for g,s in sorted(short.items())))
                for start in cfg['starts']:
                    initial=Path(str(prefix)+f'.n{sites}.{start}.nwk');initial.write_text(nj_start(short,seed+sites) if start=='NJ' else random_start(short,seed+555))
                    methods=['DTL','DTLX']
                    # Old auto-X optimizer and known-eta are diagnostics, same budget.
                    if meta['suite']=='X1' and sites==500 and start=='NJ':methods+=['DTLX_before','DTLX_known_eta']
                    rows.append(dict(id=f'{fid}-eta{eta}-n{sites}-{start}',family=fid,suite=meta['suite'],condition=f'{cohort}:s{meta.get("species",8)}:eta{eta}:n{sites}:{start}',eta_true=eta,realized_X_blocks=len(blocks),species=sum(not n['children'] for n in parse(species)[0]),observed_species=len(set(mapping.values())),genes=len(mapping),sites=sites,start=start,model='JC',directory=str(folder),alignment=str(fasta),initial=str(initial),truth=str(truth),latent=str(folder/'latent-H.nwk'),seed=seed,methods=methods,initial_metrics=metrics(parse(newick(g)),parse(initial.read_text()))))
    for f in range(cfg['x1_families']):
        n=cfg['x1_sizes'][f%len(cfg['x1_sizes'])];np.random.seed(o.seed+f)
        species=export(remove_planted_root(te.species_tree_n_age(n,1,model='yule'),inplace=False),species=True).strip()
        for attempt in range(10000):
            try:h,events,origin=undated_history(species,rng,(.12,.06,.2))
            except RuntimeError:rejections.append(dict(family=f,reason='event_cap'));continue
            count=len(summary(parse(newick(h)))[0]) if h and h['children'] else 0
            if 6<=count<= (22 if n==8 else 30):break
            rejections.append(dict(family=f,reason='gene_count',count=count))
        else:raise RuntimeError('cohort selection exhausted')
        mapping,old=rename(h)
        emit(f'x1-{f:02d}-s{n}',species,h,mapping,dict(suite='X1',species=n,origin=origin,origin_prior='uniform_all_species_branches',rates=dict(duplication=.12,transfer=.06,loss=.2),attempt=attempt,events=events,old_labels=old),cfg['eta'])
    import msprime
    for pop in [.05,.5]:
        for f in range(cfg['msc_per_population']):
            seed=o.seed+2000000+int(pop*1000)*100+f;np.random.seed(seed)
            species=export(remove_planted_root(te.species_tree_n_age(8,1,model='yule'),inplace=False),species=True).strip()
            demography=msprime.Demography.from_species_tree(species,initial_size=pop,generation_time=1,time_units='yr')
            samples={n['label']:1 for n in parse(species)[0] if not n['children']}
            ts=msprime.sim_ancestry(samples=samples,demography=demography,ploidy=1,recombination_rate=0,sequence_length=1,random_seed=seed)
            labels={u:ts.population(ts.node(u).population).metadata['name'] for u in ts.samples()}
            h=nested(ts.first().as_newick(node_labels=labels));
            def scale(n):
                n['length']*=.15
                for c in n['children']:scale(c)
            scale(h);mapping,old=rename(h)
            emit(f'msc-N{pop}-{f:02d}',species,h,mapping,dict(suite='MSC',population_size=pop,ploidy=1,seed=seed,old_labels=old,demography=demography.asdict(),recombination=0),[None])
            ts.dump(str(base/'data'/f'msc-N{pop}-{f:02d}'/'ancestry.trees'))
    mlmsc=Path('.bench-deps/MLMSC/MLMSC.py').resolve()
    for f in range(cfg['mlmsc_families']):
        seed=o.seed+3000000+f;np.random.seed(seed)
        species=export(remove_planted_root(te.species_tree_n_age(8,1,model='yule'),inplace=False),species=True).strip()
        folder=base/'simulation'/f'mlmsc-{f:02d}';folder.mkdir(parents=True);(folder/'species.nwk').write_text(species+'\n')
        accepted=False
        for attempt in range(100):
            trial=folder/f'attempt-{attempt}';trial.mkdir()
            command=[sys.executable,str(Path('benchmarks/generax/mlmsc_compat.py').resolve()),str(mlmsc),'-i',str(folder/'species.nwk'),'-s',str(seed+attempt*100),'-c','1','-d','.2','-t','.2','-l','.2','-u','1','-r','0','-h','1']
            env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(Path(x).resolve()) for x in os.environ.get("PYTHONPATH", "").split(os.pathsep) if x))
            result=subprocess.run(command,cwd=trial,capture_output=True,text=True,timeout=60,env=env)
            (trial/'stdout.log').write_text(result.stdout);(trial/'stderr.log').write_text(result.stderr);dump(trial/'command.json',command)
            path=trial/'output/gene_tree.newick'
            if result.returncode:
                mlmsc_outcomes.append(dict(family=f,status='external_simulator_failed',attempt=attempt,exit_code=result.returncode,stderr=str(trial/'stderr.log')));break
            if not path.exists() or not path.read_text().strip():rejections.append(dict(suite='MLMSC',family=f,attempt=attempt,reason='simulator_error_or_extinction',exit_code=result.returncode));continue
            try:
                h=nested(path.read_text().strip());count=len(summary(parse(newick(h)))[0])
                if not 6<=count<=24:raise ValueError('gene_count')
            except (AssertionError,ValueError):rejections.append(dict(suite='MLMSC',family=f,attempt=attempt,reason='gene_count_or_nonbinary'));continue
            def scale(n):
                n['length']*=.15
                for c in n['children']:scale(c)
            scale(h);mapping,old=rename(h)
            assert set(mapping.values())<=set(n['label'] for n in parse(species)[0] if not n['children'])
            emit(f'mlmsc-{f:02d}',species,h,mapping,dict(suite='MLMSC',seed=seed,attempt=attempt,command=command,old_labels=old,coalescent_rate=1,duplication_rate=.2,transfer_rate=.2,loss_rate=.2,hemiplasy=True),[None]);accepted=True;break
        if not accepted:
            # Do not condition a transfer cohort on surviving a simulator bug.
            # Exclude the entire biological DTL+ILS cohort; retain the failure.
            rows=[d for d in rows if d['suite']!='MLMSC'];families=[d for d in families if d['suite']!='MLMSC'];break
    dump(base/'datasets.json',rows)
    dump(base/'protocol.json',dict(seed=o.seed,development=o.development,design=cfg,families=families,rejections=rejections,mlmsc_outcomes=mlmsc_outcomes,versions={p:importlib.metadata.version(p) for p in ['numpy','scipy','msprime','tskit','scikit-bio','asymmetree']},truth='G, including MSC/MLMSC genealogy; H only separate latent reference',X1_lengths='u/v incoming lengths retained; boundary subtree incoming lengths move with subtree. X1 does not specify a molecular clock.',selection='H gene count only (6..22/30), no selection on X realized moves or inference. MSC unselected; MLMSC 6..24 and valid binary only. No visible-HGT selection.',sequences='Independent JC analytic identity/stationary transition on G. Paired prefixes 100/500/2000 within family/eta; distinct eta draws; family cluster for uncertainty.',scope='MSC/MLMSC are independent biological misspecification tests, eta is not ILS rate. MLMSC history not recovered from final tree; do not claim event recall.'))
    dump(base/'input-sha256.json',{str(p.relative_to(base)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(base.rglob('*')) if p.is_file() and p.name not in ['input-sha256.json','provenance.json','source-snapshot.tar.gz','source-sha256.json']})
    print(json.dumps(dict(families=len(families),datasets=len(rows),runs=sum(len(d['methods']) for d in rows),rejections=len(rejections))))

if __name__=='__main__':main()
