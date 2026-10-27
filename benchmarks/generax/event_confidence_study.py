"""Frozen, paired five-method event-count/duplication-confidence experiment.

Development only. Primary inference uses fair_compare unchanged. Reconstruction
is a separate measurement: native saved state, or deterministic GeneRax rerun
with history enabled (its exported rates are rounded). Final tree/statistics
must match. A missing primary inferred tree is never replaced by the rerun.
"""
import argparse
from collections import Counter
import copy
import datetime
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import numpy as np
import fair_compare as f
from event_counts import CountInside, EVENTS, shape, tips, signature, confidence, native_history
from trees import parse, nj_start, summary

PYTHON = sys.executable
_metadata = None


def begin_measurements():
    global _metadata
    _metadata=dict(host=f.host(),engines={})


def measured_engine(path):
    path=Path(path).resolve()
    if _metadata is None:return f.engine(path)
    if str(path) not in _metadata['engines']:
        _metadata['engines'][str(path)]=f.engine(path)
    return _metadata['engines'][str(path)]


def finish_measurements(output):
    for path,engine in _metadata['engines'].items():
        if f.engine(Path(path))!=engine:
            raise ValueError('Executable/library changed during collection; invalidate phase')
    f.dump(output,dict(status='passed',host=_metadata['host'],engines=_metadata['engines'],
                       policy='snapshot before first use, revalidate all executable/library inventories after phase'))


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def frozen(path, value):
    value=json.loads(json.dumps(value))
    if path.exists():
        if f.read(path) != value:
            raise ValueError(f'Frozen file changed: {path}')
    else:
        f.dump(path, value)


def forward(species, rates, rng, rho=1.):
    """Event tree retained BEFORE extinction pruning; no event-based selection."""
    n, root = parse(species); desc = {}
    def descend(i):
        desc[i] = {i}.union(*(descend(c) for c in n[i]['children'])); return desc[i]
    descend(root)
    recipients = [[j for j in range(len(n)) if j not in desc[i] and i not in desc[j]] for i in range(len(n))]
    events = []; mapping = {}
    def evolve(s, parent=None):
        if len(events) >= 100000:
            raise RuntimeError('simulation_resource_limit')
        d, t, l = rates['duplication'], rates['transfer'] if recipients[s] else 0., rates['loss']
        kind = str(rng.choice(['S','D','T','L'], p=np.array([1,d,t,l])/(1+d+t+l)))
        eid = len(events); ev = dict(id=eid, parent=parent, species_node=s, event=kind, children=[])
        events.append(ev)
        length = float(rng.uniform(.025, .15))
        if kind == 'L':
            ev['observed_genes'] = []; return None
        if kind == 'S' and not n[s]['children']:
            if rng.random() > rho:
                ev['observed_genes'] = []; ev['detected'] = False; return None
            gene = f'g{len(mapping):03d}'; mapping[gene] = n[s]['label']
            ev['observed_genes'] = [gene]; ev['detected'] = True
            return dict(id=eid, label=gene, length=length, children=[])
        if kind == 'S':
            states = n[s]['children']
        elif kind == 'D':
            states = [s,s]
        else:
            recipient = int(rng.choice(recipients[s])); ev['recipient'] = recipient; states = [s,recipient]
        children = []
        for state in states:
            ev['children'].append(len(events)); children.append(evolve(state, eid))
        ev['observed_genes'] = sorted(g for child in children if child for g in child_tips(child))
        ev['observed_children'] = sum(c is not None for c in children)
        kept = [c for c in children if c]
        if not kept:
            return None
        if len(kept) == 1:
            kept[0]['length'] += length; return kept[0]
        return dict(id=eid, label='', length=length, children=kept)
    origin = int(rng.integers(len(n)))
    return evolve(origin), events, mapping, origin


def child_tips(n):
    return [n['label']] if not n['children'] else sum((child_tips(c) for c in n['children']), [])


def truth_summary(events, blocks):
    all_counts = Counter(e['event'] for e in events)
    retained = [e for e in events if e['observed_genes']]
    ds = []
    for e in retained:
        if e['event'] == 'D' and e.get('observed_children') == 2:
            sides = [tuple(events[c]['observed_genes']) for c in e['children']]
            ds.append(dict(signature=sorted(sides), species_node=e['species_node']))
    projected = dict(D=len(ds), T=sum(e['event']=='T' for e in retained), L=None, X=len(blocks))
    frontier = sum(sum(not events[c]['observed_genes'] for c in e['children'])
                   for e in retained if e['event'] in ('S','D','T'))
    return dict(full={k: len(blocks) if k=='X' else all_counts[k] for k in EVENTS},
                projected=projected, frontier_nonobservations=frontier, duplications=ds)


def generate(base, families, seed, sizes, sites, rho=1., sequence_gamma=0.):
    from dtlx_generate import newick, forward_x1, jc_sequences
    from asymmetree import treeevolve as te
    from asymmetree.utils.phylogenetic_trees import remove_planted_root
    from generate import export
    base = base.resolve()
    if (base/'datasets.json').exists():
        raise FileExistsError('Preserve existing cohort')
    base.mkdir(parents=True, exist_ok=True)
    design = dict(schema='event-confidence-1', frozen_at=stamp(), seed=seed, families_per_regime=families,
                  regimes=['DL','DTL','pureX'], sizes=sizes, sites=sites, etas=[0.,.2,.5],
                  rates=dict(DL=dict(duplication=.25,transfer=0.,loss=.35),
                             DTL=dict(duplication=.25,transfer=.12,loss=.35),
                             pureX=dict(duplication=0.,transfer=0.,loss=0.)),
                  admission='4..12 observed copies and >=4 observed species; no event/accuracy selection',
                  resource_abort='100000 events aborts entire generation, never resampled',
                  detection=rho, sequence='JC on G; nested prefixes',sequence_gamma_shape=sequence_gamma,
                  estimator='native full-history conditional means at fitted parameters; representative counts separately',
                  primary='family-weighted paired differences; family bootstrap 5000; continuous confidence selectivity',
                  confirmation='new seed; size chosen from pilot paired variance before confirmation generation',
                  limitations=['X1 is not biological ILS','shared ceilings are not equal consumed time/evaluations'])
    frozen(base/'design.json', design)
    rows = []; rejects = []
    for regime_index, regime in enumerate(design['regimes']):
        for family in range(families):
            n = sizes[family % len(sizes)]; family_seed = seed+regime_index*1000000+family*10000
            np.random.seed(family_seed)
            species = export(remove_planted_root(te.species_tree_n_age(n,1.,model='yule'), inplace=False), species=True).strip()
            rng = np.random.default_rng(family_seed)
            for attempt in range(10000):
                h, events, mapping, origin = forward(species, design['rates'][regime], rng,rho)
                count = len(mapping)
                if h is not None and 4 <= count <= 12 and len(set(mapping.values())) >= 4:
                    break
                rejects.append(dict(regime=regime, family=family, attempt=attempt, genes=count,
                                    observed_species=len(set(mapping.values()))))
            else:
                raise RuntimeError('Cohort selection exhausted')
            fid = f'{regime}-{family:03d}-s{n}'; folder = base/'data'/fid; folder.mkdir(parents=True)
            (folder/'species.nwk').write_text(species+'\n'); (folder/'latent-H.nwk').write_text(newick(h)+'\n')
            (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(mapping.items())))
            f.dump(folder/'history.json',dict(events=events, origin=origin, rates=design['rates'][regime],
                                            seed=family_seed, accepted_attempt=attempt,detection=rho))
            for eta_index, eta in enumerate(design['etas']):
                blocks = []; g = forward_x1(h, eta, np.random.default_rng(family_seed+eta_index+100), blocks)
                consumed = [x for b in blocks for x in (b['u'], b['v'])]
                if len(consumed) != len(set(consumed)):
                    raise ValueError('Overlapping X1 blocks')
                prefix = folder/f'eta{eta}'; truth = Path(str(prefix)+'.G.nwk'); truth.write_text(newick(g)+'\n')
                f.dump(Path(str(prefix)+'.truth.json'), dict(**truth_summary(events,blocks), blocks=blocks))
                sequence_rng=np.random.default_rng(family_seed+eta_index+1000)
                if sequence_gamma:
                    seq=gamma_sequences(g,max(sites),sequence_rng,sequence_gamma)
                else:seq = jc_sequences(g,max(sites),sequence_rng)
                for length in sites:
                    short = {g:s[:length] for g,s in seq.items()}; stem = Path(str(prefix)+f'.n{length}')
                    fasta, initial = Path(str(stem)+'.fasta'), Path(str(stem)+'.NJ.nwk')
                    fasta.write_text(''.join(f'>{g}\n{s}\n' for g,s in sorted(short.items())))
                    initial.write_text(nj_start(short,family_seed+length))
                    rows.append(dict(id=f'{fid}-eta{eta}-n{length}', family=fid, regime=regime,
                                     suite=f'{regime}:eta{eta}', species=n, genes=count, sites=length, model='JC',
                                     eta_true=eta,detection_true=rho,sequence_gamma_true=sequence_gamma,
                                     directory=str(folder),alignment=str(fasta),initial=str(initial),
                                     truth=str(truth),event_truth=str(Path(str(prefix)+'.truth.json'))))
    f.dump(base/'datasets.json', rows); f.dump(base/'rejections.json', rejects)
    f.dump(base/'input-sha256.json',{str(p.relative_to(base)):f.sha(p) for p in base.rglob('*') if p.is_file()})
    suite = dict(schema='aioi-five-method-suite-1',sources=[dict(directory=str(base),select='all',namespace='events')],
                 budget_seconds=60.,aioi_total_cap=500000,repetitions=1,seed=0,spr_radius=5,
                 timing_epoch=base.name+'-v1',description='Prespecified event/confidence cohort; all five methods, histories separately at fixed final state')
    f.dump(base/'five-suite.json',suite)
    print(json.dumps(dict(generated=len(rows),families=len({d['family'] for d in rows}),rejections=len(rejects))),flush=True)


def gamma_sequences(g,sites,rng,alpha):
    """Independent analytic JC with continuous mean-one Gamma site rates."""
    if not alpha>0:raise ValueError('Positive generating Gamma shape required')
    rates=rng.gamma(alpha,1/alpha,size=sites);states=rng.integers(4,size=sites);out={}
    def visit(n,ancestor,root=False):
        x=ancestor if root else np.where(rng.random(sites)<np.exp(-4*n['length']*rates/3),ancestor,rng.integers(4,size=sites))
        if not n['children']:out[n['label']]=''.join(np.array(list('ACGT'))[x])
        for c in n['children']:visit(c,x)
    visit(g,states,True);return out


def generax_history(xml, counts_file):
    root = ET.parse(xml).getroot()
    for e in root.iter():
        e.tag = e.tag.split('}')[-1]
    species_locations={}
    def species_visit(c):
        children=c.findall('clade')
        leaves=tuple(sorted(x for child in children for x in species_visit(child))) if children else (c.findtext('name'),)
        species_locations[c.findtext('name')]=leaves;return leaves
    sp=root.find('./spTree/phylogeny/clade')
    if sp is not None:species_visit(sp)
    ds = [];locations={}
    def visit(c):
        children = [visit(x) for x in c.findall('clade')]
        children = [x for x in children if x is not None]
        es = c.find('eventsRec'); events = [] if es is None else list(es)
        if any(x.tag=='loss' for x in events):
            return None
        if not children:
            return c.findtext('name')
        if len(children)==1:
            return children[0]
        if len(children)!=2:
            raise ValueError('Nonbinary GeneRax observed reconciliation')
        g = tuple(sorted(children,key=str))
        if any(x.tag=='duplication' for x in events):
            ds.append(g)
            location=next(x.attrib['speciesLocation'] for x in events if x.tag=='duplication')
            locations[json.dumps(signature(g))]=species_locations.get(location,(location,))
        return g
    gene = root.find('./recGeneTree/phylogeny/clade')
    if gene is None:
        raise ValueError('Missing GeneRax gene history')
    g = visit(gene)
    c = {line.split(':')[0]:int(line.split(':')[1]) for line in Path(counts_file).read_text().splitlines()}
    if len(ds)!=c['D']:
        raise ValueError('GeneRax XML/count duplication disagreement')
    return dict(counts=dict(D=c['D'],T=c['T']+c['TL'],L=None,X=0),
                frontier_nonobservations=c['SL']+c['TL']+c['L'],
                reported_loss_markers=c['SL']+c['TL']+c['L'],duplications=ds,duplication_species=locations,tree=g)


def duplication_records(h,truth,mapping,species):
    nodes,root=parse(species);clades={}
    def visit(i):
        n=nodes[i];clades[i]=tuple(sorted(x for c in n['children'] for x in visit(c))) if n['children'] else (n['label'],)
        return clades[i]
    visit(root)
    signatures={json.dumps(x['signature']) for x in truth['duplications']}
    known=all(x['species_node'] is not None for x in truth['duplications']) and all(x is not None for x in truth['full'].values())
    locations={(json.dumps(x['signature']),clades[x['species_node']]) for x in truth['duplications'] if x['species_node'] is not None}
    return [dict(signature=signature(g),confidence=confidence(g,mapping),true_signature=json.dumps(signature(g)) in signatures,
                 species_clade=h['duplication_species'][json.dumps(signature(g))],
                 true_location=(json.dumps(signature(g)),h['duplication_species'][json.dumps(signature(g))]) in locations if known else None)
            for g in h['duplications']]


def measurement(command, folder, seconds, inputs):
    key = dict(command=command,inputs={str(p):f.sha(p) for p in inputs}, engine=measured_engine(Path(command[0])),
               seconds=seconds,collector=f.function_hash(f.__file__,'execute'),host=_metadata['host'] if _metadata else f.host())
    if (folder/'measurement.json').exists():
        old = f.read(folder/'measurement.json'); actual = f.inventory(folder); actual.pop('measurement.json')
        if old['key']!=key or actual!=old['inventory']:
            raise ValueError('Reconstruction key/inventory changed')
        return old
    r = f.execute(command,folder,time.perf_counter()+seconds)
    if r['status'] in ('success','partial') and not r['finished_before_deadline']:
        r['status']='late-output'
    r.update(key=key,measured_at=stamp());r['inventory']=f.inventory(folder)
    f.dump(folder/'measurement.json',r);return r


def histories(base, session, aioi):
    begin_measurements()
    protocol = f.read(session/'protocol.json'); data = {d['id']:d for d in protocol['datasets']}
    results = []; output = base/'histories-v3'; output.mkdir(exist_ok=True)
    for i, r in enumerate(f.read(session/'results.json')):
        d = data[r['dataset']]; source = Path(r['folder']); target = output/f'{i:05d}-{r["method"]}'
        row = dict(dataset=r['dataset'],family=r['family'],method=r['method'],inference_status=r['status'],
                   eta_true=d['eta_true'],regime=d['regime'],sites=d['sites'],species=d['species'],
                   inference_key=r['key'],full_expected_status='unsupported-external-full-history-PGF')
        key = f.identity(d,r['method'],protocol['engines'][r['method'].split('_')[0]],protocol['config'],protocol['host'],r['repetition'])
        if f.digest(key)!=r['key']:
            raise ValueError('Inference key changed')
        f.cached(source,key)
        if r['status'] not in ('success','partial'):
            row['history_status']='missing-inference';results.append(row);continue
        if r['method'].startswith('aioi'):
            command=[str(aioi),'reconcile','--run',str(source/'aioi.run.json'),'--prefix',str(target/'history')]
            rec=measurement(command,target,60.,[source/'aioi.run.json'])
            row['history_measurement']=rec;row['history_status']=rec['status']
            if rec['status']=='success':
                h=native_history(f.read(target/'history.reconciliation.json'))
                state=f.read(source/'aioi.run.json')['reconciliation_state']
                try:
                    kernel=CountInside(state['species_tree'],state['mapping'],
                                       {k:state[k] for k in ('duplication','transfer','loss')},state['detection'],state['origin'])
                    expectation=kernel.evaluate(shape(state['gene_tree']),state['eta'])
                    score=expectation['log_likelihood'] if state['ascertainment'] else expectation['log_unconditional']
                    if abs(score-state['log_reconciliation'])>1e-7:
                        raise ValueError('Independent/native likelihood mismatch')
                    row.update(full_expected=expectation,full_expected_status='available',likelihood_difference=score-state['log_reconciliation'])
                except (ValueError,np.linalg.LinAlgError) as exc:
                    row.update(full_expected_status='count-numerical-error',full_expected_error=str(exc))
        else:
            config=output/f'{i:05d}-families.txt';link=output/f'{i:05d}-mapping.link'
            link.write_text(d['mapping_link']);config.write_text(f.families_text(d,link))
            command=f.command(d,r['method'],Path(protocol['engines']['GeneRax']['path']),protocol['config'],target)
            command.remove('--do-not-reconcile');command[command.index('--families')+1]=str(config)
            rec=measurement(command,target,60.,[config,link,*[Path(d['paths'][x]) for x in ('species','alignment','initial','mapping')]])
            row['history_measurement']=rec;row['history_status']=rec['status']
            row['history_execution']='full deterministic rerun with history enabled; not history-only time'
            if rec['status']=='success':
                if (target/'generax/results/family/stats.txt').read_text()!=r['external_stats']:
                    raise ValueError('GeneRax history-enabled rerun changed fitted statistics')
                prefix=target/'generax/reconciliations/family'
                h=generax_history(Path(str(prefix)+'_reconciliated.xml'),Path(str(prefix)+'_eventCounts.txt'))
                fitted=shape(Path(r['tree_path']).read_text())
                rerun=shape((target/'generax/results/family/geneTree.newick').read_text())
                if rerun!=fitted:
                    raise ValueError('GeneRax history-enabled rerun changed emitted rooted tree')
                def nw(g):return g if isinstance(g,str) else '('+','.join(nw(c) for c in g)+')'
                if summary(parse(nw(h['tree'])+';'))[2]!=summary(parse(nw(fitted)+';'))[2]:
                    raise ValueError('GeneRax history changed unrooted topology')
                row['history_root_differs_from_emitted_tree']=h['tree']!=fitted
        if row['history_status']=='success':
            mapping={v[0]:v[1] for v in (line.split() for line in Path(d['paths']['mapping']).read_text().splitlines()[1:])}
            truth=f.read(d['event_truth'])
            row.update(representative=h['counts'],frontier_nonobservations=h['frontier_nonobservations'],truth=truth,
                       duplications=duplication_records(h,truth,mapping,Path(d['paths']['species']).read_text()),
                       branching_signatures=branching(h['tree']))
        results.append(row)
        if i%25==0:
            f.dump(base/'event-results.json',results)
            print(json.dumps(dict(histories=i+1,total=len(f.read(session/'results.json')))),flush=True)
    f.dump(base/'event-results.json',results)
    finish_measurements(base/'history-engine-verification.json')


def branching(g):
    if isinstance(g,str):return []
    return [signature(g)]+branching(g[0])+branching(g[1])


def fixed_genealogy(base,aioi,generax):
    """All five methods, true rooted G held fixed, rates fitted independently."""
    begin_measurements()
    data=f.read(base/'datasets.json');length=max(d['sites'] for d in data)
    data=[d for d in data if d['sites']==length]
    output=base/'fixed-G-v2';output.mkdir(exist_ok=True);rows=[]
    frozen(output/'protocol.json',dict(frozen_at_rule='before first fixed-G execution',
                                     datasets=[d['id'] for d in data],methods=f.METHODS,
                                     tree='true rooted G; no topology/root optimization',
                                     budget_seconds=60.,native_trial_cap='evaluate default; recorded in output',
                                     aioi=f.engine(aioi),GeneRax=f.engine(generax)))
    for j,d in enumerate(data):
        folder=Path(d['directory']);mapping={v[0]:v[1] for v in (x.split() for x in (folder/'mapping.tsv').read_text().splitlines()[1:])}
        paths=dict(species=str(folder/'species.nwk'),mapping=str(folder/'mapping.tsv'),initial=d['truth'],alignment=d['alignment'])
        for method in f.METHODS[j%5:]+f.METHODS[:j%5]:
            model=method.split('_')[1];target=output/(d['id']+'-'+method)
            if method.startswith('aioi'):
                command=[str(aioi),'evaluate','--species-tree',paths['species'],'--gene-tree',paths['initial'],
                         '--alignment',paths['alignment'],'--mapping',paths['mapping'],'--datatype','dna','--model','JC',
                         '--parameter-mode','ml','--reconciliation',model,'--root-support','off',
                         '--threads','1','--traceback-mode','viterbi_derivation','--prefix',str(target/'aioi')]
                if model=='DTLX':command+=['--x-rate','auto']
                inputs=list(map(Path,paths.values()))
            else:
                config=output/(d['id']+'-'+method+'-families.txt');link=output/(d['id']+'-mapping.link')
                link.write_text(''.join(f'{g} {s}\n' for g,s in sorted(mapping.items())))
                config.write_text(f.families_text(dict(paths=paths,model='JC'),link))
                command=[str(generax),'--families',str(config),'--species-tree',paths['species'],'--strategy','EVAL',
                         '--enforce-gene-tree-root','--rec-model','Undated'+model,'--prefix',str(target/'generax'),
                         '--seed','0','--dup-rate','.1','--loss-rate','.2','--transfer-rate','.1']
                inputs=[config,link,*map(Path,paths.values())]
            rec=measurement(command,target,60.,inputs)
            row=dict(dataset='fixed:'+d['id'],family=d['family'],method=method,inference_status=rec['status'],history_status=rec['status'],
                     eta_true=d['eta_true'],regime=d['regime'],sites=d['sites'],species=d['species'],history_measurement=rec,
                     full_expected_status='unsupported-external-full-history-PGF')
            if rec['status']=='success':
                if method.startswith('aioi'):
                    run=f.read(target/'aioi.run.json');h=native_history(run['outputs']['reconciliation_document']);state=run['reconciliation_state']
                    try:
                        k=CountInside(state['species_tree'],state['mapping'],{x:state[x] for x in ('duplication','transfer','loss')},state['detection'],state['origin'])
                        ex=k.evaluate(shape(state['gene_tree']),state['eta']);delta=ex['log_likelihood']-state['log_reconciliation']
                        if abs(delta)>1e-7:raise ValueError('Fixed-G independent likelihood mismatch')
                        row.update(full_expected=ex,full_expected_status='available',likelihood_difference=delta)
                    except (ValueError,np.linalg.LinAlgError) as exc:
                        row.update(full_expected_status='count-numerical-error',full_expected_error=str(exc))
                    if shape(state['gene_tree'])!=shape(Path(d['truth']).read_text()):raise ValueError('Native fixed-G changed topology/root')
                else:
                    prefix=target/'generax/reconciliations/family'
                    h=generax_history(Path(str(prefix)+'_reconciliated.xml'),Path(str(prefix)+'_eventCounts.txt'))
                    if h['tree']!=shape(Path(d['truth']).read_text()):raise ValueError('GeneRax fixed-G changed topology/root')
                truth=f.read(d['event_truth'])
                row.update(representative=h['counts'],frontier_nonobservations=h['frontier_nonobservations'],truth=truth,
                           duplications=duplication_records(h,truth,mapping,Path(paths['species']).read_text()),
                           branching_signatures=branching(h['tree']))
            rows.append(row)
        f.dump(output/'event-results.json',rows)
        print(json.dumps(dict(fixed_input=j+1,total=len(data))),flush=True)
    f.dump(output/'event-results.json',rows)
    finish_measurements(output/'engine-verification.json')


def main():
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['generate','histories','fixed']);p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--families',type=int,default=20);p.add_argument('--seed',type=int,default=2026102501)
    p.add_argument('--sizes',type=int,nargs='+',default=[8,16]);p.add_argument('--sites',type=int,nargs='+',default=[100,500])
    p.add_argument('--rho',type=float,default=1.);p.add_argument('--sequence-gamma',type=float,default=0.)
    p.add_argument('--session',type=Path);p.add_argument('--aioi',type=Path)
    p.add_argument('--generax',type=Path,default=f.ROOT/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax');o=p.parse_args()
    if o.stage=='generate':
        if not math.isfinite(o.rho) or not math.isfinite(o.sequence_gamma) or not 0<o.rho<=1 or o.sequence_gamma<0:
            p.error('Require finite 0<rho<=1 and finite nonnegative Gamma shape')
        if o.families<1 or any(x<4 for x in o.sizes) or any(x<1 for x in o.sites):
            p.error('Positive family/site counts and >=4 species required')
        generate(o.directory,o.families,o.seed,o.sizes,o.sites,o.rho,o.sequence_gamma)
    elif o.stage=='histories':histories(o.directory.resolve(),o.session.resolve(),o.aioi.resolve())
    else:fixed_genealogy(o.directory.resolve(),o.aioi.resolve(),o.generax.resolve())


if __name__=='__main__':main()
