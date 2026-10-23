#!/usr/bin/env python3
from pathlib import Path
import collections,hashlib,json,os,random,statistics,sys,time
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
r=Path(__file__).resolve().parents[3];here=Path(__file__).resolve().parent;out=r/'benchmarks/results/performance-round2-20261023/04_transition_storage';sys.path.insert(0,str(r/'benchmarks/generax'));import fair_compare as fair

def shape(a,b,prefix):
 if b-a==1:return prefix+str(a)+':0.1'
 m=(a+b)//2;return '('+shape(a,m,prefix)+','+shape(m,b,prefix)+'):0.1'
def dump(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
series=sys.argv[1] if len(sys.argv)>1 else 'cli-initial'
inputs=out/'cli-inputs';inputs.mkdir(exist_ok=True)
(inputs/'species.nwk').write_text(shape(0,8,'s')+';\n');(inputs/'initial.nwk').write_text(shape(0,8,'g')+';\n');(inputs/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'g{i}\ts{i}\n' for i in range(8)))
for dt,alphabet in [('dna','ACGT'),('aa','ARNDCQEGHILKMFPSTWYV')]:
 rng=random.Random(2026102304);fasta=''
 for taxon in range(8):
  fasta+=f'>g{taxon}\n'+''.join('X' if dt=='aa' and site%13==0 else 'N' if dt=='dna' and site%13==0 else rng.choice(alphabet) for site in range(32))+'\n'
 (inputs/(dt+'.fasta')).write_text(fasta)
binaries={'baseline':out/'baseline-aioi','candidate':out/'candidate-aioi'}
registry=dict(binary_hashes={str(p):fair.sha(p) for p in binaries.values()},input_hashes={str(p):fair.sha(p) for p in inputs.iterdir()},source_hashes={str(p):fair.sha(p) for p in [here/'cli.py',here/'cli-protocol.json']},host=fair.host(),planned_measured_processes=28,planned_warmup_processes=4)
dump(out/(series+'-registry.json'),registry)
rows=[];summaries=[]
for dt,model in [('dna','GTR+G4+I'),('aa','LG+G4+I')]:
 for rep in range(-1,7):
  for mode in (['baseline','candidate'] if rep%2==0 else ['candidate','baseline']):
   folder=out/series/(dt+f'-r{rep}-'+mode)
   command=[str(binaries[mode]),'infer','--species-tree',str(inputs/'species.nwk'),'--gene-tree',str(inputs/'initial.nwk'),'--alignment',str(inputs/(dt+'.fasta')),'--mapping',str(inputs/'mapping.tsv'),'--datatype',dt,'--model',model,'--parameter-mode','fixed','--reconciliation','none','--root-search','fixed','--root-support','off','--threads','1','--seed','0','--topology-moves','nni','--candidate-refinements','8','--max-rounds','100','--max-evaluations','500000','--sequence-seed','off','--prefix',str(folder/'aioi')]
   measurement=fair.execute(command,folder,time.perf_counter()+60);row=dict(datatype=dt,model=model,rep=rep,mode=mode,warmup=rep==-1,**measurement);run=folder/'aioi.run.json'
   if run.exists():
    record=fair.read(run);row['objective']=record['scores']['objective_value'];row['evaluations']=record['search']['evaluations'];row['stop_reason']=record['search']['stop_reason']
   rows.append(row);dump(out/(series+'-raw.json'),rows);print(dt,rep,mode,row['status'],row['wall_seconds'],flush=True)
 ratios=[];equivalent=True;differences=[]
 excluded=['runtime','arguments','outputs','local_msc_profile_seconds','git_commit']
 for rep in range(7):
  pair={x['mode']:x for x in rows if x['datatype']==dt and x['rep']==rep}
  if not all(x['status']=='success' for x in pair.values()):equivalent=False;continue
  a,b=pair['baseline'],pair['candidate'];ratios.append(b['wall_seconds']/a['wall_seconds']);records=[fair.read(Path(pair[v]['folder'])/'aioi.run.json') for v in ['baseline','candidate']]
  for d in records:
   for key in excluded:d.pop(key,None)
  if records[0]!=records[1]:equivalent=False;differences.append(dict(rep=rep,fields=[k for k in set(records[0])|set(records[1]) if records[0].get(k)!=records[1].get(k)]))
  for suffix in ['gene_tree.nwk','search.jsonl']:
   paths=[Path(pair[v]['folder'])/('aioi.'+suffix) for v in ['baseline','candidate']]
   if paths[0].exists()!=paths[1].exists() or paths[0].exists() and paths[0].read_bytes()!=paths[1].read_bytes():equivalent=False;differences.append(dict(rep=rep,file=suffix))
 summary=dict(datatype=dt,model=model,measured_processes=14,status_counts=dict(collections.Counter(x['status'] for x in rows if x['datatype']==dt)),paired_ratios=ratios,median_paired_ratio=statistics.median(ratios) if ratios else None,science_tree_trace_identical=equivalent,differences=differences)
 for mode in ['baseline','candidate']:
  selected=[x for x in rows if x['datatype']==dt and x['mode']==mode and not x['warmup'] and x['status']=='success'];summary[mode]={k:statistics.median(x[k] for x in selected) if selected else None for k in ['wall_seconds','cpu_seconds','process_peak_rss_bytes']}
 summaries.append(summary);dump(out/(series+'-results.json'),summaries)
dump(out/(series+'-manifest.json'),dict(binary_hashes={str(p):fair.sha(p) for p in binaries.values()},input_hashes={str(p):fair.sha(p) for p in inputs.iterdir()},host=fair.host(),processes=len(rows),status_counts=dict(collections.Counter(x['status'] for x in rows))))
