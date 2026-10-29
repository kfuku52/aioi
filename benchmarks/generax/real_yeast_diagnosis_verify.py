"""Independent count identities, weighted bootstrap, quartiles and BLOB checks."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import statistics
import itertools
import xml.etree.ElementTree as ET
import zlib

import numpy as np

from real_yeast_data import read,dump,sha,stamp
from real_yeast_diagnose import METHODS


def pairwise_event_check(db,old,tree):
    p=json.loads(db.execute('SELECT value FROM metadata WHERE key=?',('protocol',)).fetchone()[0]);data={r['family']:r for r in p['datasets']}
    receipts=json.loads(db.execute('SELECT value FROM metadata WHERE key=?',('receipts',)).fetchone()[0]);checks=0
    for r in receipts:
        if r['profile']!='full' or r['method']=='IQTree_ML':continue
        source=old/data[r['family']]['directory'];reference=read(source/'reference.json');mapping=reference['mapping'];tracks=reference['tracks']
        stem=Path(r['measurement']['folder']).name
        name='aioi.run.json' if r['method'].startswith('aioi') else 'generax/reconciliations/family_reconciliated.xml'
        blob=db.execute('SELECT data_zlib FROM files WHERE kind=? AND path=?',('runs',stem+'/'+name)).fetchone()[0];text=zlib.decompress(blob)
        parents={};leaves={};speciations=set()
        if r['method'].startswith('aioi'):
            doc=json.loads(text);h=next(t for t in doc['outputs']['reconciliation_document']['trees'] if t['id']=='H');nodes={n['id']:n for n in h['nodes']}
            for n in h['nodes']:
                if not n['children']:leaves[n['label']]=n['id']
                for c in n['children']:parents[c]=n['id']
            events=[e for e in doc['outputs']['reconciliation_document']['reconciliations'][0]['events'] if e.get('annotations',{}).get('observed_arity')==2]
            assert {e['lower_node'] for e in events}=={n['id'] for n in h['nodes'] if n['children']}
            speciations={e['lower_node'] for e in events if e['type']=='speciation'}
        else:
            xml=ET.fromstring(text)
            for n in xml.iter():n.tag=n.tag.split('}')[-1]
            def walk(n):
                events=n.find('eventsRec');types=[] if events is None else [e.tag for e in events]
                if 'loss' in types:return
                if 'speciation' in types:speciations.add(id(n))
                children=n.findall('clade')
                if not children:leaves[n.findtext('name')]=id(n)
                for child in children:parents[id(child)]=id(n);walk(child)
            walk(xml.find('.//recGeneTree/phylogeny/clade'))
        assert set(leaves)==set(mapping);counts=dict(TP=0,FP=0,FN=0,TN=0)
        for a,b in itertools.combinations(mapping,2):
            if mapping[a]==mapping[b]:continue
            ancestors=set();node=leaves[a]
            while True:
                ancestors.add(node)
                if node not in parents:break
                node=parents[node]
            node=leaves[b]
            while node not in ancestors:node=parents[node]
            predicted=node in speciations;gold=tracks[a]==tracks[b]
            counts['TP' if predicted and gold else 'FP' if predicted else 'FN' if gold else 'TN']+=1
        assert all(counts[k]==tree[r['family'],r['method'],'native_events'][k] for k in counts),(r['family'],r['method'])
        checks+=1
    assert checks==1200;return checks


def verify_probe(base):
    path=base/'boundary-probe.sqlite'
    if not path.exists():return None
    db=sqlite3.connect('file:'+str(path.resolve())+'?mode=ro&immutable=1',uri=True);assert db.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
    meta={k:json.loads(v) for k,v in db.execute('SELECT key,value FROM metadata')};assert meta['validation']['status']=='passed'
    selected={(r['family'],r['profile']):r for r in meta['selection']};actual={};calls=0
    for f,profile,model,cmd,stdout,stderr in db.execute('SELECT * FROM evaluations'):
        args=json.loads(cmd);assert args[1]=='evaluate' and '--prefix' not in args and args[args.index('--parameter-mode')+1]=='fixed'
        doc=json.loads(zlib.decompress(stdout));assert doc['model']['reconciliation']==model and doc['model']['dtl_parameters']['transfer']==0
        score=doc['scores'];assert abs(score['objective_value']-score['log_sequence']-score['log_reconciliation'])<1e-8
        actual[f,profile,model]=score;calls+=1
    replay={(r['family'],r['profile'],r['method']):r for r in read(base/'fits.json')};negative=0;maximum=0.
    for (f,profile),selection in selected.items():
        a,b=actual[f,profile,'DL'],actual[f,profile,'DTL'];assert a['objective_value']==b['objective_value']
        saved=replay[f,profile,'aioi_DL']['joint'];err=abs(a['objective_value']-saved);maximum=max(maximum,err);assert err<1e-8
        gap=replay[f,profile,'aioi_DTL']['joint']-saved;assert gap==selection['original_gap']
        if selection['negative']:assert b['objective_value']>replay[f,profile,'aioi_DTL']['joint']+1e-8;negative+=1
    assert calls==388 and len(selected)==194 and negative==174
    return dict(status='passed',fixed_evaluate_calls=calls,independent_boundary_identity_cases=len(selected),recoverable_negative_fits=negative,
        maximum_original_replay_error=maximum,all_commands_stdout_only=True,database_sha256=sha(path))


def verify(base,database):
    fits=read(base/'fits.json');trees=read(base/'tree-metrics.json');summary=read(base/'summary.json');paired=read(base/'paired-family-values.json')
    by={(r['family'],r['profile'],r['method']):r for r in fits};families=sorted({r['family'] for r in fits});assert len(families)==200 and len(fits)==8400 and len(trees)==6200
    tree={(r['family'],r['method'],r['view']):r for r in trees};checks=0
    for r in trees:
        tp,fp,fn,tn=[r[k] for k in ('TP','FP','FN','TN')]
        assert all(isinstance(x,int) and x>=0 for x in (tp,fp,fn,tn))
        assert r['reference_pairs']==tp+fn and r['predicted_pairs']==tp+fp
        assert abs(r['F1']-2*tp/(2*tp+fp+fn))<1e-12
        assert abs(r['recall']-tp/(tp+fn))<1e-12
        assert r['precision'] is None and tp+fp==0 or tp+fp>0 and abs(r['precision']-tp/(tp+fp))<1e-12
        if r['method'] in ('GeneRax_DL','GeneRax_DTL','aioi_DL','aioi_DTL') and r['view']=='H_common':
            assert all(r[k]==tree[r['family'],r['method'],'G_common'][k] for k in ('TP','FP','FN','TN','F1'))
        checks+=1
    old=base.parent/'real-yeast-20261027-v1';original={(r['family'],r['method']):r for r in read(old/'analysis/family-metrics.json')}
    for f in families:
        for m in METHODS:
            for k in ('TP','FP','FN','TN','F1','precision','recall'):
                a,b=tree[f,m,'G_common'][k],original[f,m]['pair_'+k]
                assert a is None and b is None or a is not None and b is not None and abs(a-b)<1e-12
    rng=np.random.default_rng(summary['bootstrap']['seed']);groups=[[i for i,f in enumerate(families) if by[f,'full',METHODS[0]]['stratum']==s] for s in ('single_copy','multi_copy')]
    ix=np.concatenate([rng.choice(g,size=(10000,len(g))) for g in groups],axis=1)
    assert hashlib.sha256(ix.tobytes()).hexdigest()==summary['bootstrap']['indices_sha256']
    weights=np.zeros((10000,200));np.add.at(weights,(np.arange(10000)[:,None],ix),1)
    maximum_error=0.;interval_checks=0
    def check(values,record):
        nonlocal maximum_error,interval_checks
        v=np.asarray(values,float);good=np.isfinite(v);assert int(good.sum())==record['n']
        if not good.any():assert record['mean'] is None and record['ci95'] is None;return
        scalar=statistics.fmean(float(x) for x in v if math.isfinite(x));assert abs(scalar-record['mean'])<1e-12
        den=weights@good.astype(float);samples=(weights@np.nan_to_num(v))/den
        ci=np.quantile(samples,[.025,.975]);error=float(np.max(np.abs(ci-record['ci95'])));assert error<1e-12
        maximum_error=max(maximum_error,error);interval_checks+=1
    for s in summary['estimates']:check([tree.get((f,s['method'],s['view']),{}).get(s['metric'],np.nan) for f in families],s)
    pby={(r['family'],r['first'],r['second']):r for r in paired}
    for c in summary['contrasts']:
        cv=c['metric'].startswith('native_') or c['metric'] in ('common_train','common_test','generalization_gap')
        check([pby[f,c['first'],c['second']][c['metric']] if not cv or pby[f,c['first'],c['second']]['strict_prediction'] else np.nan for f in families],c)
    fold_count_checks=0
    for record in summary['boundary_diagnostics']:
        differences=[by[f,p,record['model']]['boundary_joint']-by[f,p,record['baseline']]['joint'] for f in families for p in record['profiles']]
        assert len(differences)==record['fits'] and max(abs(x) for x in differences)==record['maximum_absolute_boundary_difference']
        assert sum(abs(x)<=1e-8 for x in differences)==record['boundary_equal_to_standalone']
        assert record['boundary_lower_than_standalone']==record['final_joint_below_own_boundary']==0
    for f in families:
        for m in METHODS:
            rr=[by[f,'cv'+str(k),m] for k in range(5)];n=by[f,'full',m]['sites']
            assert sum(r['test_sites'] for r in rr)==n and sum(r['train_sites'] for r in rr)==4*n
            fold_count_checks+=1
    boxes=read(base/'box-statistics.json')
    for box in boxes:
        v=sorted(tree[f,box['method'],box['view']]['F1'] for f in families);a,b,c=statistics.quantiles(v,n=4,method='inclusive');iqr=c-a
        expected=dict(q1=a,median=b,q3=c,whislo=min(x for x in v if x>=a-1.5*iqr),whishi=max(x for x in v if x<=c+1.5*iqr))
        assert box['n']==200 and all(abs(box[k]-x)<1e-12 for k,x in expected.items())
    db=sqlite3.connect('file:'+str(database.resolve())+'?mode=ro&immutable=1',uri=True);assert db.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
    event_checks=pairwise_event_check(db,old,tree)
    blobs=0
    for h,size,compressed in db.execute('SELECT sha256,size,data_zlib FROM files'):
        value=zlib.decompress(compressed);assert len(value)==size and hashlib.sha256(value).hexdigest()==h;blobs+=1
    assert blobs==66800
    for axis in read(base/'figure-validation.json')['axes']:assert axis['individual_points']==axis['outlier_markers']==0 and axis['scale']=='linear'
    result=dict(status='passed',finished_at=stamp(),count_identity_groups=checks,original_common_G_family_checks=1400,
        independent_weighted_intervals=interval_checks,maximum_interval_error=maximum_error,independent_box_groups=len(boxes),
        fold_aggregation_checks=fold_count_checks,compressed_original_BLOB_hash_checks=blobs,database_sha256=sha(database),
        independently_decoded_speciation_pair_families=event_checks,boundary_probe=verify_probe(base),
        archive_members_extracted=0,raw_original_paths_read=False,script_sha256=sha(Path(__file__)))
    dump(base/'independent-verification.json',result);print(result,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,required=True);p.add_argument('--database',type=Path,required=True)
    args=p.parse_args();verify(args.directory.resolve(),args.database.resolve())
