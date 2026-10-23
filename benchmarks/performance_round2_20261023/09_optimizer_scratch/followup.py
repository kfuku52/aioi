#!/usr/bin/env python3
"""Registered actual-model/CLI equivalence and uninstrumented process measurements."""
from pathlib import Path
import hashlib,json,os,statistics,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/performance-round2-20261023/09_optimizer_scratch';BASE=OUT.parent/'baseline-build';BUILD=OUT/'build'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py'
sys.path.insert(0,str(ROOT/'benchmarks/generax'));import fair_compare as fair
series=sys.argv[1] if len(sys.argv)>1 else 'followup-first';folder=OUT/series;folder.mkdir(exist_ok=False)
inputs=folder/'inputs';inputs.mkdir()
(inputs/'species.nwk').write_text('((A,B),(C,D));\n')
(inputs/'gene.nwk').write_text('(((a:.1,c:.1):.1,b:.1):.1,(d:.1,(e:.1,f:.1):.1):.1);\n')
(inputs/'mapping.tsv').write_text('gene\tspecies\na\tA\nb\tB\nc\tC\nd\tD\ne\tA\nf\tB\n')
(inputs/'alignment.fasta').write_text('>a\nACGTACGTACGT\n>b\nTCGTACGTTCGT\n>c\nGGGTATGTCCGT\n>d\nACGTATGCACGT\n>e\nTCGTTCGCTCGT\n>f\nGGGTTCGCGGGT\n')
registry=dict(created_before_processes=True,series=series,planned_processes=32,planned_measured_processes=28,warmup_processes=4,per_process_ceiling_seconds=120,hashes={str(p.relative_to(ROOT)):fair.sha(p) for p in [HERE/'followup.py',HERE/'real_model.cpp',HERE/'real_build.py',BUILD/'real-baseline',BUILD/'real-candidate',BASE/'aioi',OUT/'aioi']+list(inputs.iterdir())},host=fair.host())
fair.dump(folder/'registry.json',registry)
rows=[];pairs=[]
for workload in ['real-model','cli-gtr-ml']:
    for repeat in range(-1,7):
        pair={}
        for variant in (['baseline','candidate'] if repeat%2==0 else ['candidate','baseline']):
            runfolder=folder/(workload+'-'+str(repeat)+'-'+variant)
            if workload=='real-model': command=[str(BUILD/('real-'+variant))]
            else:
                binary=BASE/'aioi' if variant=='baseline' else OUT/'aioi'
                command=[str(binary),'infer','--species-tree',str(inputs/'species.nwk'),'--gene-tree',str(inputs/'gene.nwk'),'--alignment',str(inputs/'alignment.fasta'),'--mapping',str(inputs/'mapping.tsv'),'--datatype','dna','--model','GTR','--parameter-mode','ml','--reconciliation','none','--root-search','fixed','--root-support','off','--branch-optimization','off','--topology-moves','nni','--candidate-refinements','2','--max-rounds','100','--max-evaluations','100000','--sequence-seed','off','--threads','1','--seed','0','--prefix',str(runfolder/'aioi')]
            result=fair.execute(command,runfolder,time.perf_counter()+120)
            row=dict(workload=workload,repeat=repeat,warmup=repeat<0,variant=variant,**result);rows.append(row);pair[variant]=row;fair.dump(folder/'raw.json',rows)
            print(workload,repeat,variant,row['status'],row['wall_seconds'],flush=True)
        exact=False;differences=[]
        if all(x['status']=='success' for x in pair.values()):
            if workload=='real-model': exact=(Path(pair['baseline']['folder'])/'stdout.log').read_bytes()==(Path(pair['candidate']['folder'])/'stdout.log').read_bytes()
            else:
                records=[fair.read(Path(pair[v]['folder'])/'aioi.run.json') for v in ['baseline','candidate']]
                for record in records:
                    for k in ['runtime','arguments','outputs','local_msc_profile_seconds','git_commit']: record.pop(k,None)
                differences=[k for k in set(records[0])|set(records[1]) if records[0].get(k)!=records[1].get(k)]
                exact=records[0]==records[1]
                for suffix in ['gene_tree.nwk','search.jsonl']:
                    ps=[Path(pair[v]['folder'])/('aioi.'+suffix) for v in ['baseline','candidate']]
                    if ps[0].exists()!=ps[1].exists() or ps[0].exists() and ps[0].read_bytes()!=ps[1].read_bytes(): exact=False;differences.append(suffix)
        p=dict(workload=workload,repeat=repeat,warmup=repeat<0,completed_both=all(x['status']=='success' for x in pair.values()),exact=exact,differences=differences)
        if p['completed_both']:
            for k in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']: p[k+'_ratio']=pair['candidate'][k]/pair['baseline'][k] if pair['candidate'].get(k) is not None and pair['baseline'].get(k) else None
        pairs.append(p);fair.dump(folder/'pairs.json',pairs)
summaries=[]
for workload in ['real-model','cli-gtr-ml']:
    selected=[p for p in pairs if p['workload']==workload and not p['warmup']];valid=[p for p in selected if p['completed_both']]
    summary=dict(workload=workload,planned_pairs=7,completed_pairs=len(valid),exact_pairs=sum(p['exact'] for p in selected))
    for k in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']:
        values=[p[k+'_ratio'] for p in valid if p[k+'_ratio'] is not None];summary['median_paired_'+k+'_ratio']=statistics.median(values) if values else None
    summaries.append(summary)
fair.dump(folder/'summary.json',dict(processes=len(rows),failures=sum(r['status']!='success' for r in rows),workloads=summaries));print(json.dumps(summaries,indent=2))
