"""Fixed-tree rate-domain probes; failures do not replace primary measurements."""
import argparse
import json
from pathlib import Path
import time
from fair_compare import execute,engine,host,sha

def main():
 p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--resource',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);a=p.parse_args();root=a.directory.resolve();assert not root.exists();root.mkdir(parents=True);source=a.resource.resolve()/'s8';binary=a.aioi.resolve();cases=[('initial',dict(duplication=.1,transfer=.1,loss=.2))]
 # The calibration input is chosen by species count, not RF or a new family outcome.
 for k in ('duplication','transfer','loss'):
  rates=dict(duplication=.1,transfer=.1,loss=.2);rates[k]=100.;cases.append((k+'-100',rates))
 protocol=dict(scope='fixed balanced8-species calibration input; initial rates and each single-axis100 bound; no primary rerun substitution',engine=engine(binary),host=host(),inputs={str(source/name):sha(source/name) for name in ['species.nwk','initial.nwk','alignment.fa','mapping.tsv']},script_sha256=sha(__file__),cases=cases,step_probes=[.005,.0025,.00125,.0001,.00005],eta=.05,wall_seconds=60)
 (root/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n');rows=[]
 for name,rates in cases:
  ratefile=root/(name+'.rates.json');ratefile.write_text(json.dumps(rates));steps=protocol['step_probes'] if name=='transfer-100' else [.005]
  for step in steps:
   cmd=[str(binary),'evaluate','--species-tree',str(source/'species.nwk'),'--gene-tree',str(source/'initial.nwk'),'--alignment',str(source/'alignment.fa'),'--mapping',str(source/'mapping.tsv'),'--species-units','time','--datatype','dna','--model','JC','--reconciliation','DTLX','--origin','uniform','--stem-length','.5','--dtl-parameters',str(ratefile),'--parameter-mode','fixed','--x-rate','fixed:.05','--root-support','off','--dated-max-step',str(step),'--threads','1'];folder=root/(name+'-step'+str(step));r=execute(cmd,folder,time.perf_counter()+60);r.update(case=name,rates=rates,max_step=step,command=cmd,inventory={str(q.relative_to(folder)):sha(q) for q in folder.iterdir() if q.is_file()});rows.append(r);print(json.dumps({k:r[k] for k in ['case','max_step','status','exit_code','wall_seconds']}),flush=True)
 (root/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':main()
