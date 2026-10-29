"""Separate latent-history evaluation, root/decoder effects and predictive fit."""
import argparse
from collections import Counter
from decimal import Decimal
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import sqlite3
import statistics
import xml.etree.ElementTree as ET
import zlib

import dendropy
import numpy as np

from real_yeast_data import read,dump,sha,stamp
from real_yeast_metrics import common_G,rf
from rf_power_dcs_inputs import reconciled_G
from event_accuracy import native_events,tree_clades

METHODS=('GeneRax_DL','GeneRax_DTL','aioi_DL','aioi_DLX','aioi_DTL','aioi_DTLX','IQTree_ML')
CONTRASTS=(('GeneRax_DTL','GeneRax_DL'),('aioi_DTL','aioi_DL'),('aioi_DLX','aioi_DL'),('aioi_DTLX','aioi_DTL'))


class Evidence:
    def __init__(self,path):
        self.db=sqlite3.connect('file:'+str(path.resolve())+'?mode=ro&immutable=1',uri=True)
        assert self.db.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
        self.metadata={k:json.loads(v) for k,v in self.db.execute('SELECT key,value FROM metadata')}
        assert self.metadata['export_validation']['status']=='passed'
        self.reads=0
    def get(self,kind,path):
        row=self.db.execute('SELECT sha256,size,data_zlib FROM files WHERE kind=? AND path=?',(kind,path)).fetchone()
        if row is None:raise KeyError((kind,path))
        value=zlib.decompress(row[2]);assert len(value)==row[1] and hashlib.sha256(value).hexdigest()==row[0]
        self.reads+=1;return value.decode()


def document_tree(tree):
    nodes={n['id']:n for n in tree['nodes']};seen=set()
    def visit(i):
        assert i not in seen;seen.add(i);node=nodes[i]
        if not node['children']:
            assert re.fullmatch(r'g\d+',node['label']);return node['label']
        assert len(node['children'])==2
        return '('+','.join(visit(c) for c in node['children'])+')'
    text=visit(tree['root'])+';';assert len(seen)==len(nodes);return text


def clades(text):
    t=dendropy.Tree.get(data=text,schema='newick',preserve_underscores=True,rooting='force-rooted')
    return {frozenset(n.taxon.label for n in node.leaf_iter()) for node in t.preorder_node_iter()}


def score_pairs(predicted,mapping,tracks):
    universe={tuple(sorted(pair)) for pair in itertools.combinations(mapping,2) if mapping[pair[0]]!=mapping[pair[1]]}
    gold={p for p in universe if tracks[p[0]]==tracks[p[1]]};assert predicted<=universe
    tp,fp,fn,tn=len(predicted&gold),len(predicted-gold),len(gold-predicted),len(universe-gold-predicted)
    return dict(TP=tp,FP=fp,FN=fn,TN=tn,F1=2*tp/(2*tp+fp+fn),precision=tp/(tp+fp) if tp+fp else None,
        recall=tp/(tp+fn),predicted_pairs=tp+fp,reference_pairs=len(gold))


def rooted_lca(text,mapping,species):
    """Independent postorder decoder; does not reuse common_G's Species class."""
    sp=dendropy.Tree.get(data=species,schema='newick',preserve_underscores=True)
    descendants={n:frozenset(x.taxon.label for x in n.leaf_iter()) for n in sp.preorder_node_iter()}
    ordered=sorted(descendants,key=lambda n:len(descendants[n]));depth={sp.seed_node:0}
    for n in sp.preorder_node_iter():
        if n.parent_node is not None:depth[n]=depth[n.parent_node]+1
    t=dendropy.Tree.get(data=text,schema='newick',rooting='force-rooted',preserve_underscores=True)
    genes={};locations={};pairs=set();D=L=0
    for n in t.postorder_node_iter():
        if n.is_leaf():
            genes[n]=frozenset([n.taxon.label]);locations[n]=next(s for s in ordered if descendants[s]==frozenset([mapping[n.taxon.label]]));continue
        a,b=n.child_nodes();genes[n]=genes[a]|genes[b]
        spp={mapping[g] for g in genes[n]};locations[n]=next(s for s in ordered if spp<=descendants[s])
        dup=locations[n] in (locations[a],locations[b]);D+=dup
        L+=depth[locations[a]]+depth[locations[b]]-2*depth[locations[n]]-(0 if dup else 2)
        if not dup:pairs.update(tuple(sorted((x,y))) for x in genes[a] for y in genes[b] if mapping[x]!=mapping[y])
    assert genes[t.seed_node]==frozenset(mapping)
    return pairs,int(D),int(L)


def native_orthologs(document,mapping):
    tree=next(t for t in document['trees'] if t['id']=='H');desc=tree_clades(tree);predicted=set()
    for event in document['reconciliations'][0]['events']:
        ann=event.get('annotations',{})
        if event['type']!='speciation' or ann.get('observed_arity')!=2:continue
        a,b=[desc[c] for c in ann['ordered_gene_children']]
        assert set(a).isdisjoint(b) and set(a)|set(b)==set(desc[event['lower_node']])
        predicted.update(tuple(sorted((x,y))) for x in a for y in b if mapping[x]!=mapping[y])
    return predicted


def generax_orthologs(xml,mapping):
    root=ET.fromstring(xml)
    for n in root.iter():n.tag=n.tag.split('}')[-1]
    predicted=set()
    def visit(n):
        events=n.find('eventsRec');types=[] if events is None else [e.tag for e in events]
        if 'loss' in types:return set()
        children=n.findall('clade')
        if not children:
            label=n.findtext('name');assert label in mapping;return {label}
        values=[visit(c) for c in children]
        if 'speciation' in types and len(values)==2:
            predicted.update(tuple(sorted((x,y))) for x in values[0] for y in values[1] if mapping[x]!=mapping[y])
        return set().union(*values)
    assert visit(root.find('.//recGeneTree/phylogeny/clade'))==set(mapping)
    return predicted


def report_likelihood(text,site_text):
    found=re.search(r'Log-likelihood of the tree:\s*([-\d.]+)',text);assert found
    score=float(found[1]);lines=site_text.splitlines();header=list(map(int,lines[0].split()));assert header[0]==1
    values=list(map(float,lines[1].split()[1:]));assert len(values)==header[1] and math.isfinite(score)
    assert abs(sum(values)-score)<max(.002,len(values)*1e-5)
    return score,len(values),half_print_unit(found[1])


def half_print_unit(token):
    value=Decimal(token)
    return float(Decimal(1).scaleb(value.as_tuple().exponent)/2) if value else 0.


def collect(base,evidence):
    old=base.parent/'real-yeast-20261027-v1';p=read(old/'protocol.json');assert sha(old/'protocol.json')==evidence.metadata['export_validation']['source_protocol_sha256']
    assert p==evidence.metadata['protocol'];data={d['family']:d for d in p['datasets'] if d['phase']=='confirmation'}
    original=read(old/'analysis/parsed.json');parsed={(r['family'],r['profile'],r['method']):r for r in original if r['repetition']==0}
    receipt={(r['family'],r['profile'],r['method']):r for r in evidence.metadata['receipts']}
    oldheld={(r['family'],r['method'],r['fold']):r for r in read(old/'analysis/heldout.json')}
    rounding={(r['family'],r['method'],r['fold']):r for r in read(old/'analysis/heldout-rounding-audit.json')['evidence']}
    records=[];trees=[];checks=Counter()
    for f in sorted(data):
        d=data[f];source=old/d['directory'];reference=read(source/'reference.json');mapping=reference['mapping'];tracks=reference['tracks'];species=(source/'species.nwk').read_text()
        masks=read(source/'folds.json');assert sorted(i for mask in masks for i in mask)==list(range(d['sites']))
        for profile,m in itertools.product(('full','cv0','cv1','cv2','cv3','cv4'),METHODS):
            oldrow=parsed[f,profile,m];r=receipt[f,profile,m];stem=Path(r['measurement']['folder']).name
            item=dict(family=f,stratum=d['stratum'],profile=profile,method=m,sites=d['sites'],eta=None,transfer=None)
            rootedG=oldrow['G_newick'];rootedH=None;event_pairs=None
            if m.startswith('aioi'):
                doc=json.loads(evidence.get('runs',stem+'/aioi.run.json'));assert doc['status']=='success'
                assert doc['model']['reconciliation']==m.split('_')[1] and doc['model']['substitution']=='WAG'
                scores=doc['scores'];assert scores['log_parameter_prior']==0 and scores['objective_kind']=='joint_tree_ml'
                assert abs(scores['objective_value']-scores['log_sequence']-scores['log_reconciliation'])<1e-8+abs(scores['objective_value'])*1e-12
                item.update(log_sequence=scores['log_sequence'],log_reconciliation=scores['log_reconciliation'],joint=scores['objective_value'],
                    eta=doc['model']['eta'],transfer=doc['model']['dtl_parameters']['transfer'],duplication=doc['model']['dtl_parameters']['duplication'],
                    loss=doc['model']['dtl_parameters']['loss'],stop_reason=doc['search']['stop_reason'],evaluations=doc['search']['evaluations'])
                item.update(sequence_rounding=0.,reconciliation_rounding=0.,joint_rounding=0.)
                init=doc.get('dtlx_initialization') or {}
                item['boundary_joint']=init.get('boundary_objective');item['boundary_stop_reason']=init.get('boundary_stop_reason')
                if item['boundary_joint'] is not None:assert item['joint']>=item['boundary_joint']-1e-8
                assert clades(rootedG)==clades(doc['outputs']['gene_tree_newick'])
                if profile=='full':
                    history=doc['outputs']['reconciliation_document'];htree=next(t for t in history['trees'] if t['id']=='H');gtree=next(t for t in history['trees'] if t['id']=='G')
                    rootedH=document_tree(htree);assert clades(rootedH)==clades(doc['outputs']['latent_tree'])
                    assert clades(rootedG)==clades(document_tree(gtree));event_pairs=native_orthologs(history,mapping)
                    events=native_events(history);assert oldrow['reported_events']=={k:len(v) for k,v in events.items()}
                    item['X_events']=len(events['X']);item['T_events']=len(events['T'])
                    if item['eta']==0:assert rf(rootedG,rootedH)==0
                checks['native_scores_and_contracts']+=1
            elif m.startswith('GeneRax'):
                text=evidence.get('runs',stem+'/generax/results/family/stats.txt');tokens=text.splitlines()[0].split();values=list(map(float,tokens));assert len(values)==2
                item.update(log_sequence=values[0],log_reconciliation=values[1],joint=sum(values),score_precision='GeneRax text stats rounded')
                item.update(sequence_rounding=half_print_unit(tokens[0]),reconciliation_rounding=half_print_unit(tokens[1]),joint_rounding=sum(half_print_unit(t) for t in tokens))
                rates=list(map(float,re.search(r'Reconciliation rates = (.*)',text)[1].split()))
                assert len(rates)==(3 if m=='GeneRax_DTL' else 2)
                # GeneRax's three free parameters are D,L,T (not D,T,L).
                item.update(transfer=rates[2] if m=='GeneRax_DTL' else 0.,duplication=rates[0],loss=rates[1])
                if profile=='full':
                    xml=evidence.get('runs',stem+'/generax/reconciliations/family_reconciliated.xml');rootedG=reconciled_G(xml);rootedH=rootedG
                    assert rf(rootedG,oldrow['G_newick'])==0;event_pairs=generax_orthologs(xml,mapping)
                    checks['GeneRax_reported_root_verified']+=1
            else:
                report=evidence.get('runs',stem+'/iqtree.iqtree');item['log_sequence']=float(re.search(r'Log-likelihood of the tree:\s*([-\d.]+)',report)[1])
            if profile!='full':
                k=int(profile[2:]);hstem=f+'-cv'+str(k)+'-'+m
                for stage in ('train','test'):
                    value,n,error=report_likelihood(evidence.get('heldout',hstem+'/'+stage+'/eval.iqtree'),evidence.get('heldout',hstem+'/'+stage+'/eval.sitelh'))
                    item['common_'+stage+'_LL']=value;item[stage+'_sites']=n;item['common_'+stage+'_rounding']=error
                assert item['train_sites']+item['test_sites']==d['sites']
                assert item['test_sites']==len(masks[k])
                oldh=oldheld[f,m,k];item['historical_strict_status']=oldh['status']
                if oldh['status']=='success':assert oldh['log_likelihood']==item['common_test_LL'] and oldh['sites']==item['test_sites']
                else:
                    repair=rounding[f,m,k];assert repair['log_likelihood']==item['common_test_LL'] and repair['sites']==item['test_sites']
                checks['common_train_test_site_likelihoods']+=1
            else:
                common=common_G(rootedG,mapping,species);scores=score_pairs(common['orth'],mapping,tracks)
                assert abs(scores['F1']-oldrow['pair_F1'])<1e-12
                independent,dup,loss=rooted_lca(common['text'],mapping,species)
                assert independent==common['orth'] and dup==common['D'] and loss==common['L'];checks['common_G_reproduced']+=1
                views={'G_common':scores}
                if m!='IQTree_ML':views['G_reported']=score_pairs(rooted_lca(rootedG,mapping,species)[0],mapping,tracks)
                if rootedH is not None:
                    h=common_G(rootedH,mapping,species);pairs,hd,hl=rooted_lca(h['text'],mapping,species)
                    assert pairs==h['orth'] and hd==h['D'] and hl==h['L']
                    views.update(H_common=score_pairs(pairs,mapping,tracks),H_reported=score_pairs(rooted_lca(rootedH,mapping,species)[0],mapping,tracks),native_events=score_pairs(event_pairs,mapping,tracks))
                    item['H_G_RF']=rf(rootedH,rootedG);checks['H_or_nonX_history_checked']+=1
                for view,v in views.items():trees.append(dict(family=f,stratum=d['stratum'],method=m,view=view,**v))
            records.append(item)
    assert len(records)==8400 and checks['common_train_test_site_likelihoods']==7000
    dump(base/'fits.json',records);dump(base/'tree-metrics.json',trees)
    with (base/'tree-metrics.csv').open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(trees[0]));w.writeheader();w.writerows(trees)
    proof=dict(status='passed',finished_at=stamp(),checks=dict(checks),database_file_reads=evidence.reads,
        source_protocol_sha256=sha(old/'protocol.json'),database_export=evidence.metadata['export_validation'],
        historical_strict_heldout_errors=len(rounding),native_inference_changed=False,old_raw_paths_read=False,archive_members_extracted=0)
    dump(base/'collection-validation.json',proof);return records,trees


def summarize(base,records,trees):
    families=sorted({r['family'] for r in records});fit={(r['family'],r['profile'],r['method']):r for r in records}
    tr={(r['family'],r['method'],r['view']):r for r in trees};rng=np.random.default_rng(2026102731)
    groups=[[i for i,f in enumerate(families) if fit[f,'full',METHODS[0]]['stratum']==s] for s in ('single_copy','multi_copy')]
    ix=np.concatenate([rng.choice(g,size=(10000,len(g))) for g in groups],axis=1)
    def stat(values):
        v=np.asarray(values,float);n=int(np.isfinite(v).sum())
        if not n:return dict(n=0,mean=None,ci95=None)
        b=np.nanmean(v[ix],axis=1);return dict(n=n,mean=float(np.nanmean(v)),ci95=np.quantile(b,[.025,.975]).tolist())
    estimates=[];contrasts=[];family_rows=[];groups_out=[]
    strict={f for f in families if all(fit[f,'cv'+str(k),m]['historical_strict_status']=='success' for m in METHODS for k in range(5))};assert len(strict)==198
    for m,view in itertools.product(METHODS,('G_common','G_reported','H_common','H_reported','native_events')):
        for metric in ('F1','precision','recall'):
            v=[tr.get((f,m,view),{}).get(metric,np.nan) for f in families]
            estimates.append(dict(method=m,view=view,metric=metric,**stat(v)))
    for a,b in CONTRASTS:
        rows=[]
        for f in families:
            fulla,fullb=fit[f,'full',a],fit[f,'full',b]
            r=dict(family=f,stratum=fulla['stratum'],first=a,second=b,strict_prediction=f in strict,
                G_F1=tr[f,a,'G_common']['F1']-tr[f,b,'G_common']['F1'],
                H_F1=tr[f,a,'H_common']['F1']-tr[f,b,'H_common']['F1'],
                H_rescue=tr[f,a,'H_common']['F1']-tr[f,a,'G_common']['F1'],
                event_F1=tr[f,a,'native_events']['F1']-tr[f,b,'native_events']['F1'],
                decoder_rescue=tr[f,a,'native_events']['F1']-tr[f,a,'H_reported']['F1'],
                eta=fulla.get('eta'),transfer=fulla.get('transfer'),
                full_native_joint=(fulla['joint']-fullb['joint'])/fulla['sites'],
                full_native_sequence=(fulla['log_sequence']-fullb['log_sequence'])/fulla['sites'],
                full_native_reconciliation=(fulla['log_reconciliation']-fullb['log_reconciliation'])/fulla['sites'])
            for component in ('joint','sequence','reconciliation'):
                r['full_native_'+component+'_rounding']=(fulla[component+'_rounding']+fullb[component+'_rounding'])/fulla['sites']
            folds={m:[fit[f,'cv'+str(k),m] for k in range(5)] for m in (a,b)}
            for label,field,nfield in [('common_train','common_train_LL','train_sites'),('common_test','common_test_LL','test_sites'),
                ('native_joint','joint','train_sites'),('native_sequence','log_sequence','train_sites'),('native_reconciliation','log_reconciliation','train_sites')]:
                r[label]=sum(x[field] for x in folds[a])/sum(x[nfield] for x in folds[a])-sum(x[field] for x in folds[b])/sum(x[nfield] for x in folds[b])
                rounding_field=label+'_rounding' if label.startswith('common') else label.removeprefix('native_')+'_rounding'
                r[label+'_rounding']=sum(x[rounding_field] for m in (a,b) for x in folds[m])/sum(x[nfield] for x in folds[a])
            r['generalization_gap']=r['common_train']-r['common_test']
            r['positive_eta_fold_fraction']=sum((x.get('eta') or 0)>0 for x in folds[a])/5
            rows.append(r);family_rows.append(r)
        for metric in ('G_F1','H_F1','H_rescue','event_F1','decoder_rescue','full_native_joint','full_native_sequence','full_native_reconciliation','native_joint','native_sequence','native_reconciliation','common_train','common_test','generalization_gap'):
            cv_metric=metric.startswith('native_') or metric in ('common_train','common_test','generalization_gap')
            primary=[r[metric] if not cv_metric or r['strict_prediction'] else np.nan for r in rows]
            contrasts.append(dict(first=a,second=b,metric=metric,**stat(primary)))
        nrows=[r for r in rows if r['strict_prediction']]
        def up(r,k):return r[k]>max(1e-8,r[k+'_rounding'])
        def down(r,k):return r[k]<-max(1e-8,r[k+'_rounding'])
        signs=dict(native_joint_up=sum(up(r,'native_joint') for r in nrows),native_joint_down=sum(down(r,'native_joint') for r in nrows),
            train_sequence_up_test_down=sum(up(r,'common_train') and down(r,'common_test') for r in nrows),
            reconciliation_up_native_sequence_down=sum(up(r,'native_reconciliation') and down(r,'native_sequence') for r in nrows),
            joint_up_test_down=sum(up(r,'native_joint') and down(r,'common_test') for r in nrows),n=len(nrows))
        groups_out.append(dict(first=a,second=b,signs=signs,all200_common_test=stat([r['common_test'] for r in rows])))
    # Full eta groups explain full-tree agreement only; CV uses its own fit above.
    eta_groups=[]
    for m,b in [('aioi_DLX','aioi_DL'),('aioi_DTLX','aioi_DTL')]:
        for label,predicate in [('eta_zero',lambda x:x==0),('eta_positive',lambda x:x>0)]:
            fs=[f for f in families if predicate(fit[f,'full',m]['eta'])]
            changes=[tr[f,m,'G_common']['F1']-tr[f,b,'G_common']['F1'] for f in fs]
            eta_groups.append(dict(method=m,group=label,n=len(fs),mean_G_F1_change=statistics.fmean(changes),
                lower=sum(x<-1e-12 for x in changes),equal=sum(abs(x)<=1e-12 for x in changes),higher=sum(x>1e-12 for x in changes),
                mean_H_rescue=statistics.fmean(tr[f,m,'H_common']['F1']-tr[f,m,'G_common']['F1'] for f in fs)))
    cv_eta_groups=[]
    for m,b in [('aioi_DLX','aioi_DL'),('aioi_DTLX','aioi_DTL')]:
        for label,predicate in [('eta_zero',lambda x:x==0),('eta_positive',lambda x:x>0)]:
            train=[];test=[];folds=0
            for f in families:
                selected=[k for k in range(5) if f in strict and predicate(fit[f,'cv'+str(k),m]['eta'])];folds+=len(selected)
                for target,stage in ((train,'train'),(test,'test')):
                    delta=[(fit[f,'cv'+str(k),m]['common_'+stage+'_LL']-fit[f,'cv'+str(k),b]['common_'+stage+'_LL'])/fit[f,'cv'+str(k),m][stage+'_sites'] for k in selected]
                    target.append(statistics.fmean(delta) if delta else np.nan)
            cv_eta_groups.append(dict(method=m,group=label,folds=folds,families=sum(math.isfinite(x) for x in test),
                train=stat(train),test=stat(test),scope='Within-family mean over qualifying training-fit eta folds; not independent fold replicates or causal groups'))
    boundary=[]
    for model,baseline in [('aioi_DLX','aioi_DL'),('aioi_DTLX','aioi_DTL')]:
        for profiles in [('full',),tuple('cv'+str(k) for k in range(5))]:
            differences=[fit[f,profile,model]['boundary_joint']-fit[f,profile,baseline]['joint'] for f in families for profile in profiles]
            improvements=[fit[f,profile,model]['joint']-fit[f,profile,model]['boundary_joint'] for f in families for profile in profiles]
            boundary.append(dict(model=model,baseline=baseline,profiles=list(profiles),fits=len(differences),families=200,boundary_lower_than_standalone=sum(x<-1e-8 for x in differences),
                boundary_equal_to_standalone=sum(abs(x)<=1e-8 for x in differences),boundary_higher_than_standalone=sum(x>1e-8 for x in differences),
                final_joint_below_own_boundary=sum(x<-1e-8 for x in improvements),final_joint_above_own_boundary=sum(x>1e-8 for x in improvements),
                mean_boundary_minus_standalone=statistics.fmean(differences),maximum_absolute_boundary_difference=max(abs(x) for x in differences)))
    result=dict(scope='Exploratory paired200-family diagnostics; strict198 prediction, representative-H evaluation is not latent-history truth',
        families=200,strict_prediction_families=len(strict),estimates=estimates,contrasts=contrasts,sign_groups=groups_out,eta_groups=eta_groups,
        cv_eta_groups=cv_eta_groups,boundary_diagnostics=boundary,
        bootstrap=dict(draws=10000,seed=2026102731,unit='family',strata=['single_copy','multi_copy'],indices_sha256=hashlib.sha256(ix.tobytes()).hexdigest()),
        native_search_stop_reasons=dict(Counter(r['stop_reason'] for r in records if r['method'].startswith('aioi'))))
    dump(base/'summary.json',result);dump(base/'paired-family-values.json',family_rows)
    with (base/'paired-family-values.csv').open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(family_rows[0]));w.writeheader();w.writerows(family_rows)
    return result


def self_test():
    species='((A,B),(C,D));';mapping=dict(a='A',b='B',c='C',d='D');tracks={g:1 for g in mapping}
    h='((a,b),(c,d));';g='((a,c),(b,d));'
    good=score_pairs(rooted_lca(h,mapping,species)[0],mapping,tracks)
    bad=score_pairs(rooted_lca(g,mapping,species)[0],mapping,tracks)
    assert good['F1']==1 and bad['F1']<1 and good['FN']==0 and bad['FN']>0
    for text in (h,g):
        common=common_G(text,mapping,species);pred,d,l=rooted_lca(common['text'],mapping,species)
        assert pred==common['orth'] and (d,l)==(common['D'],common['L'])
    doc=dict(nodes=[dict(id='r',children=['a','b'],label=''),dict(id='a',children=[],label='g0000'),dict(id='b',children=[],label='g0001')],root='r')
    assert document_tree(doc)=='(g0000,g0001);'
    print('Independent rooted-decoder / H-serialization checks passed',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--directory',type=Path);parser.add_argument('--database',type=Path);parser.add_argument('--test',action='store_true')
    args=parser.parse_args();self_test()
    if not args.test:
        base=args.directory.resolve();base.mkdir(exist_ok=True);evidence=Evidence(args.database);records,trees=collect(base,evidence);summarize(base,records,trees)
        print(dict(status='passed',families=200,fits=len(records),views=len(trees),files_read=evidence.reads),flush=True)
