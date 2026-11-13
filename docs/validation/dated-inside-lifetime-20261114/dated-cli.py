from pathlib import Path
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import time

work,before,after=map(Path,sys.argv[1:])
output=work/'dated-cli'
output.mkdir(exist_ok=True)
results={}
for n,row_index in [(24,0),(48,2)]:
    species,gene,origin,condition,stem,eta,step,dup,tra,loss=(work/f'input-{n}.txt').read_text().splitlines()[row_index].split()
    folder=output/str(n)
    folder.mkdir(exist_ok=True)
    names=sorted(re.findall(r'g\d+',gene))
    sites=random.Random(12855+n)
    files={
        'species.nwk':species,
        'gene.nwk':re.sub(r'[,);]',lambda m:':.1'+m.group(),gene).replace('):.1;',');'),
        'align.fa':''.join(f'>{name}\n'+''.join(sites.choices('ACGT',k=80))+'\n' for name in names),
        'mapping.tsv':'gene\tspecies\n'+''.join(f'{name}\ts{int(name[1:])%n:02d}\n' for name in names),
        'rates.json':json.dumps(dict(duplication=float(dup),transfer=float(tra),loss=float(loss))),
    }
    for name,data in files.items():
        (folder/name).write_text(data)
    reconciliation='DTLX' if float(eta) else 'DTL'
    x_options=['--x-rate','fixed:'+eta] if reconciliation=='DTLX' else []
    rows={}
    for arm,exe in [('before',before),('after',after)]:
        cmd=[exe,'evaluate','--species-tree',folder/'species.nwk','--gene-tree',folder/'gene.nwk',
             '--alignment',folder/'align.fa','--mapping',folder/'mapping.tsv','--datatype','dna','--model','JC',
             '--parameter-mode','fixed','--reconciliation',reconciliation,*x_options,
             '--dtl-parameters',folder/'rates.json','--species-units','time',
             '--dated-max-step','0.00125','--origin',origin,'--stem-length',stem,'--threads','1',
             '--ascertainment','at-least-one' if condition=='1' else 'none',
             '--prefix',folder/arm,'--force']
        start=time.monotonic()
        with (folder/f'{arm}.log').open('wb') as log, subprocess.Popen(cmd,stdout=log,stderr=log) as child:
            _,status,usage=os.wait4(child.pid,0)
            child.returncode=os.waitstatus_to_exitcode(status)
        wall=time.monotonic()-start
        assert child.returncode==0,(cmd,(folder/f'{arm}.log').read_text())
        run=json.loads((folder/f'{arm}.run.json').read_text())
        science={k:run[k] for k in ['status','scores','model','numerical_reconciliation','time_metadata']}
        science['gene_tree_sha256']=hashlib.sha256((folder/f'{arm}.gene_tree.nwk').read_bytes()).hexdigest()
        rows[arm]={'exit':child.returncode,'wall_seconds':wall,'cpu_seconds':usage.ru_utime+usage.ru_stime,
                   'peak_rss_bytes':usage.ru_maxrss,'science':science}
    assert rows['before']['science']==rows['after']['science']
    results[n]=dict(exact=True,model=reconciliation,arms=rows)
(output/'cli-results.json').write_text(json.dumps(results,indent=2)+'\n')
print({n:{'exact':r['exact'],'model':r['model']} for n,r in results.items()})
