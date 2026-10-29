"""Audit all real-data receipts and collect family-level evidence, never synthetic truth."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import itertools
from pathlib import Path
import statistics

from real_yeast_data import read,dump,sha,stamp
from real_yeast_metrics import scientific,heldout_value,rf,pruned,fasta,self_test
from real_yeast_run import METHODS,final_tree,dataset,iqargs,reconciliation_command
import fair_compare as f


def analyze(base,phase,output=None):
    self_test();p=read(base/'protocol.json');target=base/'execution'/phase
    assert sha(base/'registration.json')==p['registration_sha256'] and sha(base/'selection.json')==p['selection_sha256']
    for path,h in p['input_sha256'].items():assert sha(base/path)==h,path
    for name,h in p['pipeline_sha256'].items():assert sha(Path(__file__).parent/name)==h,name
    receipts=read(target/'results.json');rows=[];lookup={};checks=Counter();held=[]
    def inventory_check(r):
        assert f.digest(r['key'])==r['key_sha256']
        assert f.inventory(Path(r['measurement']['folder']))==r['inventory']
    # Every byte is still checked; overlap independent filesystem waits.
    with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(inventory_check,receipts))
    for r in receipts:
        folder=Path(r['measurement']['folder']);key=r['key'];assert key['command']==read(folder/'command.json')
        assert f.digest(key)==r['key_sha256']
        original=next(d for d in p['datasets'] if d['family']==r['family'])
        d=dataset(base,original,r['profile'])
        assert key['inputs']=={name:sha(path) for name,path in d['paths'].items()}
        engine=p['engines']['IQTree' if r['method']=='IQTree_ML' else 'aioi' if r['method'].startswith('aioi') else 'GeneRax']
        assert key['engine']==engine and key['host']==p['host'] and key['budget_seconds']==p['config']['budget_seconds']
        if r['method']=='IQTree_ML':expected=iqargs(engine,d['paths']['alignment'],folder/'iqtree')+['-t',d['paths']['initial']]
        else:
            expected=reconciliation_command(d,r['method'],engine,p['config'],folder)
            if r['method'].startswith('GeneRax'):
                config=Path(key['command'][key['command'].index('--families')+1])
                assert config.read_text()==f.families_text(d,config.with_name('mapping.link'))
                assert config.with_name('mapping.link').read_text()==d['mapping_link']
                expected[expected.index('--families')+1]=str(config)
        assert expected==key['command']
        for name,h in key['generated_configs'].items():assert sha(name)==h
        checks['inventories_and_keys']+=1
        rec={k:r[k] for k in ('family','stratum','profile','method','repetition','warmup')}
        rec.update(status=r['measurement']['status'],wall=r['measurement']['wall_seconds'],rss=r['measurement']['process_peak_rss_bytes'],cpu=r['measurement'].get('cpu_seconds'))
        if rec['status']=='success' and not r['measurement']['finished_before_deadline']:rec['status']='late-output'
        if rec['status']=='success':
            try:rec.update(scientific(base,p,r));checks['scientific_outputs']+=1
            except (ValueError,AssertionError,OSError,KeyError,IndexError) as e:rec.update(status='output-error',error=type(e).__name__+': '+str(e))
        rows.append(rec);lookup[r['family'],r['profile'],r['method'],r['repetition']]=rec
    data=[d for d in p['datasets'] if d['phase']==phase];family_records=[]
    def check_heldout(job):
        d,m,k=job;cv=lookup[d['family'],'cv'+str(k),m,0]
        h=dict(family=d['family'],method=m,fold=k,status='missing')
        path=target/p.get('heldout_directory','heldout')/(d['family']+'-cv'+str(k)+'-'+m)
        if cv['status']=='success' and (path/'receipt.json').exists():
            try:h.update(heldout_value(path,base,d,k),status='success')
            except (ValueError,AssertionError,OSError,KeyError,IndexError) as e:h.update(status='evaluation-error',error=type(e).__name__+': '+str(e))
        elif cv['status']!='success':h['status']='inference-'+cv['status']
        return h
    jobs=[(d,m,k) for d in data for m in METHODS for k in range(5)]
    with ThreadPoolExecutor(max_workers=8) as pool:heldout_checks=list(pool.map(check_heldout,jobs))
    heldout_lookup={(h['family'],h['method'],h['fold']):h for h in heldout_checks}
    for d in data:
        for m in METHODS:
            full=lookup[d['family'],'full',m,0]
            record=dict(family=d['family'],pillar=d['pillar'],stratum=d['stratum'],method=m,genes=d['genes'],sites=d['sites'],full_status=full['status'])
            for k in ('pair_TP','pair_FP','pair_FN','pair_TN','pair_precision','pair_recall','pair_F1','pair_disagreement','pair_paralog_recall','reference_RF','reference_raw_probability','DCS_G','DCS_low_fraction','G_positive_overlap_nodes','common_DL_D','common_DL_L','reported_DCS','reported_events','eta'):
                record[k]=full.get(k)
            reps=[lookup[d['family'],'full',m,k] for k in ((0,) if phase=='pilot' else (0,1,2))]
            record['wall']=statistics.median(r['wall'] for r in reps) if all(r['status']=='success' for r in reps) else None
            record['rss']=max(r['rss'] for r in reps if r['rss'] is not None) if all(r['status']=='success' for r in reps) else None
            tests=[];cv_trees=[]
            for k in range(5):
                cv=lookup[d['family'],'cv'+str(k),m,0]
                h=heldout_lookup[d['family'],m,k]
                if h['status']=='success':tests.append(h);checks['heldout_frozen_train_test']+=1
                held.append(h)
                if cv['status']=='success':cv_trees.append(cv['G_newick'])
            record['heldout_complete_folds']=len(tests)
            record['heldout_per_site']=sum(h['log_likelihood'] for h in tests)/sum(h['sites'] for h in tests) if len(tests)==5 else None
            record['sequence_instability_RF']=statistics.fmean(rf(a,b) for a,b in itertools.combinations(cv_trees,2)) if len(cv_trees)==5 else None
            alt=lookup[d['family'],'alternative',m,0];drop=lookup[d['family'],'drop',m,0]
            record['initial_instability_RF']=rf(full['G_newick'],alt['G_newick']) if full['status']==alt['status']=='success' else None
            keep=set(fasta((base/d['directory']/'drop.fasta').read_text()))
            record['taxon_instability_RF']=rf(pruned(full['G_newick'],keep),drop['G_newick']) if full['status']==drop['status']=='success' else None
            family_records.append(record)
    analysis=output or base/('pilot-analysis-'+p.get('heldout_directory','heldout') if phase=='pilot' else 'analysis');analysis.mkdir(exist_ok=False)
    dump(analysis/'parsed.json',rows);dump(analysis/'family-metrics.json',family_records);dump(analysis/'heldout.json',held)
    with (analysis/'family-metrics.csv').open('w',newline='') as s:
        writer=csv.DictWriter(s,fieldnames=list(family_records[0]));writer.writeheader();writer.writerows(family_records)
    audit=dict(status='passed',finished_at=stamp(),checks=dict(checks),rows=len(rows),family_rows=len(family_records),planned_families=len(data),
        measured_statuses=dict(Counter(r['status'] for r in rows if not r['warmup'])),warmup_statuses=dict(Counter(r['status'] for r in rows if r['warmup'])),
        heldout_statuses=dict(Counter(r['status'] for r in held)),all_expected_rows_visible=True,inputs_verified=len(p['input_sha256']),
        pipeline_files_verified=len(p['pipeline_sha256']),raw_results_sha256=sha(target/'results.json'),script_sha256=sha(Path(__file__)),
        inventory_workers=8,heldout_verification_workers=8,
        scope='External reference agreement; no real-data event truth, T/X recall or whole-event FPR asserted')
    dump(analysis/'validation.json',audit)
    if phase=='pilot':
        passed=all(r['status']=='success' for r in rows) and all(r['status']=='success' for r in held)
        if passed:dump(target/'validated.json',dict(status='passed',checks=dict(checks),execution_compatibility_only=True,accuracy_not_used_for_design=True,finished_at=stamp()))
        else:raise RuntimeError('Pilot format/execution validation failed; confirmation not authorized by seal')
    print(audit,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,required=True);p.add_argument('--phase',choices=['pilot','confirmation'],default='confirmation')
    a=p.parse_args();analyze(a.directory.resolve(),a.phase)
