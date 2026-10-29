"""Independent family generation and NJ-only difficulty selection; no inference."""
import argparse
from collections import Counter
import copy
import hashlib
import importlib.metadata
import json
from pathlib import Path
import random

import numpy as np
from asymmetree import treeevolve as te
from asymmetree.utils.phylogenetic_trees import remove_planted_root
import fair_compare as f
from generate import export
from event_confidence_study import forward, child_tips
from dtlx_generate import forward_x1, jc_sequences, newick
from event_accuracy import truth_events, species_clades, Universe
from event_counts import shape
from trees import parse, summary, nj_start


def rf(truth, estimate):
    a,b=[summary(parse(x)) for x in (truth,estimate)]
    if a[0]!=b[0]:raise ValueError('RF taxon sets differ')
    raw=len(a[2]^b[2])
    return dict(raw=raw,normalized=raw/(2*(len(a[0])-3)))


def finite_history(species_tree,species_text,rates):
    """Convert the independent simulator's full event tree, retaining losses.

    HGT children are oriented by the simulator's transferred-edge annotation.
    Reconciliation edges map through descendant species sets, never node order.
    """
    gene=te.dated_gene_tree(species_tree,dupl_rate=rates['duplication'],loss_rate=rates['loss'],
        hgt_rate=rates['transfer'],prohibit_extinction=False,replace_prob=0.,gc_rate=0.)
    clades=species_clades(species_text);by_clade={c:i for i,c in clades.items()};raw_species={}
    def spvisit(v):
        leaves=tuple(sorted(x for c in v.children for x in spvisit(c))) if v.children else ('S'+str(v.label),)
        raw_species[v.label]=by_clade[leaves];return leaves
    spvisit(species_tree.root)
    def state(v):
        label=v.reconc[-1] if isinstance(v.reconc,(tuple,list)) else v.reconc
        return raw_species[label]
    events=[];mapping={};label_map={}
    def visit(v,parent=None):
        if v.event is None and len(v.children)==1:
            return visit(v.children[0],parent)
        eid=len(events);kind='T' if v.event=='H' else v.event
        if kind not in ('S','D','T','L'):raise ValueError('Unsupported simulator event: '+str(kind))
        e=dict(id=eid,parent=parent,species_node=state(v),event=kind,children=[],observed_genes=[],observed_children=0)
        events.append(e);length=float(v.dist)
        if kind=='L':return None
        if not v.children:
            name='g'+format(len(mapping),'03d');mapping[name]='S'+str(v.reconc);label_map[v.label]=name
            e['observed_genes']=[name]
            return dict(id=eid,label=name,length=length,children=[])
        children=list(v.children)
        if len(children)!=2:raise ValueError('Nonbinary full simulator event')
        if kind=='T':
            transferred=[c for c in children if c.transferred]
            if len(transferred)!=1:raise ValueError('HGT orientation ambiguous')
            target=transferred[0];children=[c for c in children if c is not target]+[target];e['recipient']=state(target)
        result=[]
        for c in children:
            e['children'].append(len(events));result.append(visit(c,eid))
        e['observed_genes']=sorted(x for c in result if c for x in child_tips(c))
        e['observed_children']=sum(c is not None for c in result)
        kept=[c for c in result if c]
        if not kept:return None
        if len(kept)==1:
            kept[0]['length']+=length;return kept[0]
        return dict(id=eid,label='',length=length,children=kept)
    h=visit(gene.root)
    observed=te.prune_losses(gene)
    if h:
        def observed_text(v):
            return '('+','.join(observed_text(c) for c in v.children)+')' if v.children else label_map[v.label]
        if shape(newick(h))!=shape(observed_text(observed.root)+';'):
            raise ValueError('Independent loss pruning disagrees with adapter')
    elif observed.root is not None:
        raise ValueError('Simulator extinction projection disagrees')
    return h,events,mapping,events[0]['species_node'] if events else None


def normalize(g,target):
    depths=[]
    def visit(n,depth,root=False):
        if not root:depth+=n['length']
        if not n['children']:depths.append(depth)
        for c in n['children']:visit(c,depth)
    visit(g,0.,True);factor=target/float(np.mean(depths))
    def scale(n):
        n['length']*=factor
        for c in n['children']:scale(c)
    scale(g);return factor


def family(design,stage,generator_index,regime_index,index):
    sd=design['seeds'];seed=sd['master']+sd[stage+'_offset']+generator_index*sd['generator_stride']+regime_index*sd['regime_stride']+index*sd['family_stride']
    np.random.seed(seed);random.seed(seed)
    s=te.species_tree_n_age(design['species'],1.,model='yule')
    species=export(remove_planted_root(s,inplace=False),species=True).strip()
    mechanism=design['generators'][generator_index];regime=design['regimes'][regime_index]
    p=design['undated_rates' if mechanism=='undated_forward' else 'finite_time_rates']
    rates=dict(duplication=p['D'] if 'D' in regime else 0.,loss=p['L'] if 'D' in regime else 0.,transfer=p['T'] if 'T' in regime else 0.)
    rng=np.random.default_rng(seed);admit=design['admission'];rejected=[]
    for attempt in range(admit['max_attempts']):
        if mechanism=='undated_forward':h,events,mapping,origin=forward(species,rates,rng)
        else:h,events,mapping,origin=finite_history(s,species,rates)
        reason=None
        if not admit['genes_min']<=len(mapping)<=admit['genes_max']:reason='gene_count'
        elif len(set(mapping.values()))<admit['observed_species_min']:reason='observed_species_count'
        if reason:
            rejected.append(dict(attempt=attempt,reason=reason,genes=len(mapping),observed_species=len(set(mapping.values()))));continue
        break
    else:raise RuntimeError('Prespecified family admission exhausted')
    eta=design['eta'] if 'X' in regime else 0.;blocks=[]
    g=forward_x1(h,eta,np.random.default_rng(seed+301),blocks)
    factor=normalize(g,design['sequence']['base_mean_root_tip_substitutions'])
    history=dict(events=events,origin=origin,rates=rates,seed=seed,attempt=attempt,eta=eta,blocks=blocks,generator=mechanism)
    truth=truth_events(species,history,blocks);universe=Universe(species,shape(newick(h)))
    for kind,values in truth.items():
        if any(not universe.contains(kind,x) for x in values):raise ValueError('Adapter truth outside common candidate universe: '+kind)
    return dict(id=f'{mechanism}-{regime}-{index:03d}',family=f'{mechanism}-{regime}-{index:03d}',generator=mechanism,regime=regime,
        seed=seed,genes=len(mapping),species=design['species'],species_text=species,mapping=mapping,h=h,g=g,history=history,
        event_truth=truth,rejections=rejected,molecular_scale=factor)


def generate(base,stage):
    design=f.read(base/'design.json');target=base/stage
    target.mkdir(parents=True,exist_ok=False)
    count=design[stage+'_families_per_generator_regime'];families=[]
    for gi in range(len(design['generators'])):
        for ri in range(len(design['regimes'])):
            for index in range(count):
                item=family(design,stage,gi,ri,index);folder=target/'families'/item['id'];folder.mkdir(parents=True)
                f.dump(folder/'source.json',item);families.append(dict(id=item['id'],family=item['family'],generator=item['generator'],regime=item['regime'],genes=item['genes'],seed=item['seed'],source=str(folder/'source.json')))
    f.dump(target/'families.json',families)
    f.dump(target/'generation.json',dict(families=len(families),versions={p:importlib.metadata.version(p) for p in ('asymmetree','numpy','scipy')},source_sha256=f.sha(__file__),admission='counts/species only; no event-presence or RF selection'))
    if stage=='pilot':pilot(base,families)
    else:inputs(base,families)


def pilot(base,families):
    design=f.read(base/'design.json');rows=[]
    for family_record in families:
        item=f.read(family_record['source'])
        for scale in design['pilot_grid']['branch_scale']:
            g=copy.deepcopy(item['g'])
            def apply(n):
                n['length']*=scale
                for c in n['children']:apply(c)
            apply(g);seq=jc_sequences(g,max(design['pilot_grid']['sites']),np.random.default_rng(item['seed']+701))
            for sites in design['pilot_grid']['sites']:
                short={k:v[:sites] for k,v in seq.items()};start=nj_start(short,item['seed']+sites)
                rows.append(dict(family=item['family'],generator=item['generator'],regime=item['regime'],scale=scale,sites=sites,**rf(newick(g),start)))
    f.dump(base/'pilot/nj-results.json',rows)
    cfg=design['difficulty_selection'];cells=[]
    for scale in design['pilot_grid']['branch_scale']:
        for sites in design['pilot_grid']['sites']:
            rr=[r for r in rows if r['scale']==scale and r['sites']==sites];values=np.array([r['normalized'] for r in rr])
            cells.append(dict(scale=scale,sites=sites,median=float(np.median(values)),zero_fraction=float(np.mean(values==0)),extreme_fraction=float(np.mean(values>.8)),
                generator_medians={g:float(np.median([r['normalized'] for r in rr if r['generator']==g])) for g in design['generators']}))
    pairs=[]
    for hard in cells:
        for moderate in cells:
            if hard['scale']!=moderate['scale'] or hard['sites']>=moderate['sites']:continue
            eligible=(cfg['challenging_median_bounds'][0]<=hard['median']<=cfg['challenging_median_bounds'][1] and
                cfg['moderate_median_bounds'][0]<=moderate['median']<=cfg['moderate_median_bounds'][1] and
                hard['median']-moderate['median']>=cfg['minimum_median_gap'] and hard['zero_fraction']<=cfg['challenging_zero_RF_fraction_max'] and
                hard['extreme_fraction']<=cfg['challenging_RF_above_0_8_fraction_max'] and all(cfg['challenging_generator_median_bounds'][0]<=v<=cfg['challenging_generator_median_bounds'][1] for v in hard['generator_medians'].values()))
            loss=abs(hard['median']-.25)+abs(moderate['median']-.1)
            pairs.append(dict(challenging=hard,moderate=moderate,eligible=eligible,loss=loss))
    qualified=[p for p in pairs if p['eligible']]
    if not qualified:
        f.dump(base/'pilot/selection-failed.json',dict(cells=cells,pairs=pairs));raise RuntimeError('No preregistered NJ difficulty pair qualified')
    selected=min(qualified,key=lambda p:(p['loss'],p['challenging']['scale']!=1.,p['challenging']['sites']+p['moderate']['sites']))
    f.dump(base/'selection.json',dict(schema='aioi-nj-only-difficulty-selection-1',design_sha256=f.sha(base/'design.json'),cells=cells,pairs=pairs,selected=selected,
        method_accuracy_used=False,pilot_families=len(families),source_sha256=f.sha(__file__)))
    print(json.dumps(dict(pilot_families=len(families),selected=selected,method_accuracy_used=False)),flush=True)


def inputs(base,families):
    design=f.read(base/'design.json');selection=f.read(base/'selection.json');profiles=selection['selected'];target=base/'confirmation';rows=[]
    for record in families:
        item=f.read(record['source']);scale=profiles['challenging']['scale'];g=copy.deepcopy(item['g'])
        def apply(n):
            n['length']*=scale
            for c in n['children']:apply(c)
        apply(g);seq=jc_sequences(g,profiles['moderate']['sites'],np.random.default_rng(item['seed']+701))
        for profile in ('challenging','moderate'):
            sites=profiles[profile]['sites'];short={k:v[:sites] for k,v in seq.items()};folder=target/'data'/item['id']/profile;folder.mkdir(parents=True)
            (folder/'species.nwk').write_text(item['species_text']+'\n');(folder/'latent-H.nwk').write_text(newick(item['h'])+'\n');(folder/'G.nwk').write_text(newick(g)+'\n')
            (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{k}\t{v}\n' for k,v in sorted(item['mapping'].items())))
            f.dump(folder/'history.json',item['history']);f.dump(folder/'event-truth.json',dict(events=item['event_truth']))
            (folder/'alignment.fasta').write_text(''.join(f'>{k}\n{v}\n' for k,v in sorted(short.items())))
            (folder/'NJ.nwk').write_text(nj_start(short,item['seed']+sites))
            rows.append(dict(id=item['id']+'-'+profile,family=item['family'],generator=item['generator'],regime=item['regime'],suite=profile,profile=profile,
                eta_true=item['history']['eta'],genes=item['genes'],species=item['species'],sites=sites,model='JC',directory=str(folder),
                alignment=str(folder/'alignment.fasta'),initial=str(folder/'NJ.nwk'),truth=str(folder/'G.nwk')))
    f.dump(target/'datasets.json',rows)
    f.dump(target/'input-sha256.json',{str(p.relative_to(target)):f.sha(p) for p in target.rglob('*') if p.is_file() and p.name!='input-sha256.json'})
    pilot_sources=[f.read(r['source']) for r in f.read(base/'pilot/families.json')]
    if {r['seed'] for r in pilot_sources}&{r['seed'] for r in families}:raise ValueError('Pilot/confirmation seed overlap')
    if len({r['family'] for r in rows})!=120 or len(rows)!=240:raise ValueError('Confirmation family/profile matrix differs')
    print(json.dumps(dict(confirmation_families=120,inputs=len(rows),profiles={p:profiles[p]['sites'] for p in ('challenging','moderate')})),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=('pilot','confirmation'));p.add_argument('--directory',type=Path,required=True)
    args=p.parse_args();generate(args.directory.resolve(),args.stage)
