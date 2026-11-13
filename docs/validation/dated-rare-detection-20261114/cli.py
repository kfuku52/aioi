import json
import math
from pathlib import Path
import sys
import subprocess
import os
import time

work,before,after=map(Path,sys.argv[1:])
work.mkdir(parents=True,exist_ok=True)
cases={
    'singleton':('A;','A',(1,),'A',1.,(1.,)),
    'independent':('((A:.25,B:.25):.75,C:1);','ABC',(0,1,9),'B',.5,(1.5,1.5,1.5)),
    'zero':('A;','A',(0,),'A',1.,(1.,)),
}
results={}
for label,(tree,species,multipliers,target,stem,path_lengths) in cases.items():
    folder=work/label
    folder.mkdir(exist_ok=True)
    data={
        'species.nwk':tree+'\n',
        'gene.nwk':'a;\n',
        'alignment.fa':'>a\nACGTACGT\n',
        'mapping.tsv':'gene\tspecies\na\t'+target+'\n',
        'quality.tsv':'species\tdetection_prob\n'+''.join(f'{sp}\t{math.ldexp(m,-1074)}\n' for sp,m in zip(species,multipliers)),
        'rates.json':'{"duplication":0,"transfer":0,"loss":0}\n',
    }
    for name,body in data.items():
        (folder/name).write_text(body)
    members={}
    for arm,exe in [('before',before),('after',after)]:
        prefix=folder/arm
        command=[exe,'evaluate','--species-tree',folder/'species.nwk','--gene-tree',folder/'gene.nwk',
                 '--alignment',folder/'alignment.fa','--mapping',folder/'mapping.tsv','--species-quality',folder/'quality.tsv',
                 '--datatype','dna','--model','JC','--species-units','time','--origin','uniform','--stem-length',str(stem),
                 '--parameter-mode','fixed','--reconciliation','DL','--dtl-parameters',folder/'rates.json','--prefix',prefix,'--force']
        start=time.monotonic()
        with (folder/f'{arm}.log').open('wb') as log, subprocess.Popen(command,stdout=log,stderr=log) as child:
            _,status,usage=os.wait4(child.pid,0)
            child.returncode=os.waitstatus_to_exitcode(status)
        output=folder/f'{arm}.run.json'
        members[arm]={'exit':child.returncode,'wall_seconds':time.monotonic()-start,
                      'cpu_seconds':usage.ru_utime+usage.ru_stime,'peak_rss_bytes':usage.ru_maxrss,
                      'scores':json.loads(output.read_text())['scores'] if output.exists() else None,
                      'error':(folder/f'{arm}.log').read_text().strip() if child.returncode else None}
    if label=='zero':
        assert members['before']['exit']==members['after']['exit']==2
    else:
        assert members['after']['exit']==0,members
        expected=math.log(path_lengths[species.index(target)]*multipliers[species.index(target)]/sum(p*m for p,m in zip(path_lengths,multipliers)))
        assert math.isclose(members['after']['scores']['log_reconciliation'],expected,rel_tol=0,abs_tol=2e-12)
        members['expected_log_likelihood']=expected
    results[label]=members
(work/'cli-results.json').write_text(json.dumps(results,indent=2)+'\n')
print({n:(r['before']['exit'],r['after']['exit'],r.get('expected_log_likelihood')) for n,r in results.items()})
