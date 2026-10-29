"""Independent scalar, tree and direct-resampling checks of the real-data report."""
import argparse
from collections import Counter
import hashlib
import itertools
import json
import math
from pathlib import Path
import statistics
from datetime import datetime

import dendropy
from dendropy.calculate import treecompare
import numpy as np

from real_yeast_data import read,dump,sha,stamp

METHODS=('GeneRax_DL','GeneRax_DTL','aioi_DL','aioi_DLX','aioi_DTL','aioi_DTLX','IQTree_ML')


def verify_trees(base,p,parsed,families):
    lookup={(r['family'],r['method']):r for r in families};checks=0
    data={r['family']:r for r in p['datasets'] if r['phase']=='confirmation'}
    for r in parsed:
        if r['profile']!='full' or r['repetition']!=0 or r['status']!='success':continue
        source=base/data[r['family']]['directory'];reference=read(source/'reference.json');mapping=reference['mapping'];tracks=reference['tracks']
        st=dendropy.Tree.get(path=str(source/'species.nwk'),schema='newick',preserve_underscores=True)
        ss={};depth={st.seed_node:0}
        for n in st.preorder_node_iter():
            if n.parent_node is not None:depth[n]=depth[n.parent_node]+1
        for n in st.postorder_node_iter():ss[n]=frozenset([n.taxon.label]) if n.is_leaf() else frozenset().union(*(ss[c] for c in n.child_nodes()))
        species_nodes=sorted(ss,key=lambda n:len(ss[n]))
        t=dendropy.Tree.get(data=r['common_root_G'],schema='newick',rooting='force-rooted',preserve_underscores=True)
        genes={};labels={};orth=set();positive=[];D=L=0
        for n in t.postorder_node_iter():
            if n.is_leaf():
                genes[n]=frozenset([n.taxon.label]);labels[n]=next(s for s in species_nodes if ss[s]==frozenset([mapping[n.taxon.label]]));continue
            a,b=n.child_nodes();genes[n]=genes[a]|genes[b]
            spp=frozenset(mapping[g] for g in genes[n]);labels[n]=next(s for s in species_nodes if spp<=ss[s])
            dup=labels[n] in (labels[a],labels[b]);D+=dup
            L+=depth[labels[a]]+depth[labels[b]]-2*depth[labels[n]]-(0 if dup else 2)
            if not dup:orth.update(tuple(sorted((x,y))) for x in genes[a] for y in genes[b] if mapping[x]!=mapping[y])
            x={mapping[g] for g in genes[a]};y={mapping[g] for g in genes[b]};score=len(x&y)/len(x|y)
            if score>0:positive.append(score)
        assert genes[t.seed_node]==frozenset(mapping)
        assert D==r['common_DL_D'] and L==r['common_DL_L']
        pairs={tuple(sorted((a,b))) for a,b in itertools.combinations(mapping,2) if mapping[a]!=mapping[b]}
        gold={pair for pair in pairs if tracks[pair[0]]==tracks[pair[1]]}
        TP,FP,FN,TN=len(orth&gold),len(orth-gold),len(gold-orth),len(pairs-gold-orth)
        for k,v in dict(pair_TP=TP,pair_FP=FP,pair_FN=FN,pair_TN=TN,pair_F1=2*TP/(2*TP+FP+FN)).items():assert abs(r[k]-v)<1e-12,(r['family'],r['method'],k)
        mean=statistics.fmean(positive) if positive else None
        assert mean is None and r['DCS_G'] is None or mean is not None and abs(mean-r['DCS_G'])<1e-12
        rr=lookup[r['family'],r['method']]
        for k in ('pair_TP','pair_FP','pair_FN','pair_TN','pair_F1','DCS_G'):assert rr[k]==r[k]
        ns=dendropy.TaxonNamespace();opts=dict(schema='newick',taxon_namespace=ns,rooting='force-unrooted',preserve_underscores=True)
        a,b=[dendropy.Tree.get(data=r[k],**opts) for k in ('G_newick','common_root_G')]
        assert treecompare.symmetric_difference(a,b)==0
        c=dendropy.Tree.get(data=r['reference_tree'],**opts)
        assert abs(treecompare.symmetric_difference(a,c)/(2*(len(mapping)-3))-r['reference_RF'])<1e-12
        checks+=1
    return checks


def verify(base):
    a=base/'analysis';p=read(base/'protocol.json');proof=read(a/'validation.json');assert proof['status']=='passed'
    rows=read(a/'family-metrics.json');parsed=read(a/'parsed.json');families=sorted({r['family'] for r in rows});assert len(families)==200
    lookup={(r['family'],r['method']):r for r in rows};meta=read(a/'bootstrap.json')
    rng=np.random.default_rng(meta['seed']);groups=[[i for i,f in enumerate(families) if lookup[f,METHODS[0]]['stratum']==s] for s in ('single_copy','multi_copy')]
    ix=np.concatenate([rng.choice(g,size=(meta['draws'],len(g))) for g in groups],axis=1)
    assert families==meta['family_order'] and hashlib.sha256(ix.tobytes()).hexdigest()==meta['indices_sha256']
    eligibility=read(a/'eligibility.json');arrays={};maximum_error=0.;ci_checks=0
    def metric_value(f,m,metric):
        r=lookup[f,m]
        if metric=='heldout_delta':
            x,y=r['heldout_per_site'],lookup[f,'IQTree_ML']['heldout_per_site']
            return x-y if x is not None and y is not None else None
        if metric=='rss_MiB':return r['rss']/1048576 if r['rss'] is not None else None
        if metric in ('D','T','Lobs','X'):return (r['reported_events'] or {}).get(metric)
        return r[metric]
    for metric,actual in eligibility.items():
        methods=METHODS[:6] if metric in ('D','T','Lobs','X','reported_DCS') else METHODS
        expected={f for f in families if all(metric_value(f,m,metric) is not None for m in methods)}
        assert set(actual)==expected,metric
    def direct(v,level=.95):
        if not np.isfinite(v).any():return None
        sample=v[ix];den=np.isfinite(sample).sum(axis=1)
        means=np.divide(np.nansum(sample,axis=1),den,out=np.full(len(ix),np.nan),where=den>0);means=means[np.isfinite(means)]
        tail=(1-level)/2
        return np.quantile(means,[tail,1-tail])
    for stat in read(a/'point-estimates.json'):
        metric,m,group=stat['metric'],stat['method'],stat['group'];v=[]
        for f in families:
            r=lookup[f,m];value=None
            if f in eligibility[metric] and (group=='all' or r['stratum']==group):
                if metric=='heldout_delta':value=r['heldout_per_site']-lookup[f,'IQTree_ML']['heldout_per_site']
                elif metric=='rss_MiB':value=r['rss']/1048576
                elif metric in ('D','T','Lobs','X'):value=(r['reported_events'] or {}).get(metric)
                else:value=r[metric]
            v.append(np.nan if value is None else value)
        vector=np.array(v);n=int(np.isfinite(vector).sum());assert n==stat['n']
        if not n:assert stat['mean'] is None and stat['ci'] is None;continue
        scalar=statistics.fsum(x for x in v if math.isfinite(x))/n
        assert abs(scalar-stat['mean'])<1e-12
        ci=direct(vector);error=float(np.max(np.abs(ci-stat['ci'])));maximum_error=max(maximum_error,error);assert error<1e-12
        ci_checks+=1
        if group=='all':arrays[metric,m]=vector
    for c in read(a/'contrasts.json'):
        if not c['n']:
            assert c['delta_mean'] is None and c['ci99_1667'] is None
            continue
        v=arrays[c['metric'],c['first']]-arrays[c['metric'],c['second']]
        assert np.isfinite(v).sum()==c['n'] and abs(np.nanmean(v)-c['delta_mean'])<1e-12
        assert np.max(np.abs(direct(v,1-.05/6)-c['ci99_1667']))<1e-12
    # Reconstruct contiguous positions directly, independently of weighted counts.
    starts=rng.integers(0,4065,size=(meta['draws'],math.ceil(4065/20)))
    positions=np.full(4065,-1,int)
    for i,f in enumerate(families):positions[lookup[f,METHODS[0]]['pillar']]=i
    block_checks=0
    for c in read(a/'contrasts.json'):
        v=arrays[c['metric'],c['first']]-arrays[c['metric'],c['second']];means=[]
        for offset in range(0,meta['draws'],100):
            sites=((starts[offset:offset+100,:,None]+np.arange(20))%4065).reshape(-1,4080)[:,:4065]
            sampled=positions[sites];good=sampled>=0
            values=v[np.maximum(sampled,0)].copy();values[~good]=np.nan
            means.extend(np.nanmean(values,axis=1))
        tail=.05/12
        assert np.max(np.abs(np.quantile(means,[tail,1-tail])-c['block_ci99_1667']))<1e-12
        block_checks+=1
    boxes=read(a/'box-statistics.json')
    for r in boxes:
        v=sorted(x for x in arrays[r['metric'],r['method']] if math.isfinite(x));assert len(v)==r['n']
        def q(frac):
            z=(len(v)-1)*frac;i=int(z)
            return v[i]+(v[min(i+1,len(v)-1)]-v[i])*(z-i)
        lo,med,hi=q(.25),q(.5),q(.75);iqr=hi-lo
        stats=dict(q1=lo,median=med,q3=hi,whislo=min(x for x in v if x>=lo-1.5*iqr),whishi=max(x for x in v if x<=hi+1.5*iqr))
        assert all(abs(r[k]-v)<1e-12 for k,v in stats.items())
    tree_checks=verify_trees(base,p,parsed,rows)
    repeated={};repeat_missing=Counter();repeat_variable=Counter();repeat_checks=0
    for r in parsed:
        if r['profile']=='full' and r['repetition']>=0:repeated[r['family'],r['method'],r['repetition']]=r
    for f,m in itertools.product(families,METHODS):
        rr=[repeated[f,m,k] for k in (0,1,2)]
        if any(r['status']!='success' for r in rr):repeat_missing[m]+=1;continue
        ns=dendropy.TaxonNamespace();opts=dict(schema='newick',taxon_namespace=ns,rooting='force-unrooted',preserve_underscores=True)
        ts=[dendropy.Tree.get(data=r['G_newick'],**opts) for r in rr]
        if any(treecompare.symmetric_difference(ts[0],t)>0 for t in ts[1:]):repeat_variable[m]+=1
        repeat_checks+=1
    fig=read(a/'figure-validation.json')
    for axis in fig['axes']:
        assert axis['individual_points']==axis['outlier_markers']==0
        if axis['metric']=='wall':assert axis['scale']=='linear' and axis['limits'][0]==0
    for name,h in p['pipeline_sha256'].items():assert sha(Path(__file__).parent/name)==h
    for name,h in p['input_sha256'].items():assert sha(base/name)==h
    root=Path(__file__).resolve().parents[2]
    for name,h in p['source_sha256'].items():assert sha(root/name)==h
    receipts=read(base/'execution/confirmation/results.json')
    original={(r['family'],r['profile'],r['method'],r['repetition']):r for r in receipts}
    for r in parsed:
        receipt=original[r['family'],r['profile'],r['method'],r['repetition']]
        name='iqtree.treefile' if r['method']=='IQTree_ML' else 'aioi.gene_tree.nwk' if r['method'].startswith('aioi') else 'generax/results/family/geneTree.newick'
        assert hashlib.sha256(r['G_newick'].encode()).hexdigest()==receipt['inventory'][name]
    allocations=[read(path) for path in (base/'execution/confirmation/allocations').iterdir()]
    assert len(allocations)==200 and {r['family'] for r in allocations}==set(families)
    events=[]
    for r in allocations:
        assert r['node']==p['host']['node']=='node-895a5' and r['slots']==1
        assert len(r['used_affinity'])==1 and set(r['used_affinity'])<=set(r['allocated_affinity']) and len(r['allocated_affinity'])<=2
        assert r['statuses']=={'success':77} and r['job']=='130663385'
        events.extend([(datetime.fromisoformat(r['started_at']),1),(datetime.fromisoformat(r['finished_at']),-1)])
    active=maximum=0
    for time,change in sorted(events):active+=change;maximum=max(maximum,active)
    assert active==0 and maximum<=24
    allocation_proof=dict(families=200,node=p['host']['node'],slots_per_family=1,maximum_concurrent_families=maximum,
        first_start=min(r['started_at'] for r in allocations),last_finish=max(r['finished_at'] for r in allocations),
        all_used_affinities_singleton=True,all_allocated_affinities_at_most_two=True)
    result=dict(status='passed',finished_at=stamp(),independent_full_G_evidence_checks=tree_checks,
        independent_point_interval_checks=ci_checks,maximum_interval_error=maximum_error,independent_box_groups=len(boxes),
        independent_primary_contrasts=6,independent_block_contrasts=block_checks,family_rows=len(rows),unique_families=200,
        parsed_gene_tree_bytes_match_frozen_inventory=len(parsed),allocation_proof=allocation_proof,
        full_repeat_family_checks=repeat_checks,full_repeat_topology_varies=dict(repeat_variable),full_repeat_missing=dict(repeat_missing),
        unchanged_native_source_files=len(p['source_sha256']),
        scope='Independent postorder LCA/pair/support reconstruction, direct family resampling and scalar quartiles; reference agreement is not event truth',
        native_source_changed=False,script_sha256=sha(Path(__file__)))
    dump(a/'independent-verification.json',result);print(result,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,required=True);a=p.parse_args();verify(a.directory.resolve())
