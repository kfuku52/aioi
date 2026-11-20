"""Check all scaffold scores via independently verified production CLI evaluation."""
import argparse
import json
import tempfile
from pathlib import Path
import subprocess

from oracles import trees,scaffold
from inputs_study import OUT

def with_length(t):
    return (t if isinstance(t,str) else '('+','.join(map(with_length,t))+')')+':.15'

def check(native,probe):
    labels=list('ABCD')
    maximum=0.
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);g=d/'G';s=d/'S';fa=d/'fa';mp=d/'map';p=d/'rates'
        fa.write_text(''.join('>'+v+'\nACGTGTACACGTAACG\n' for v in labels))
        mp.write_text('gene\tspecies\n'+''.join(v+'\t'+v+'\n' for v in labels))
        p.write_text('{"duplication":0.1,"transfer":0.1,"loss":0.2}')
        top=list(trees(labels))
        inventory=[scaffold(t)+';' for t in top]
        cmd=[native,'evaluate','--alignment',fa,'--gene-tree',g,'--mapping',mp,'--species-tree',s,
            '--model','JC','--datatype','dna','--reconciliation','DTLX','--dtl-parameters',p,'--parameter-mode','fixed',
            '--x-rate','fixed:.2','--event-support','off','--support-draws','0','--root-support','off']
        for t in top:
            g.write_text(with_length(t).removesuffix(':.15')+';')
            ll=list(map(float,subprocess.check_output([probe,g,mp,'.1','.1','.2','.2'],
                input='\n'.join(inventory)+'\n',text=True).splitlines()))
            for txt,pred in zip(inventory,ll,strict=True):
                s.write_text(txt)
                row=json.loads(subprocess.check_output(cmd))
                assert row['status']=='success'
                maximum=max(maximum,abs(row['scores']['log_reconciliation']-pred))
    assert maximum<1e-7
    return dict(status='pass',scaffold_gene_pairs=len(top)**2,maximum_absolute_error=maximum)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('native',type=Path);a.add_argument('probe',type=Path)
    args=a.parse_args()
    (OUT/'scaffold-public-reference.json').write_text(json.dumps(check(args.native,args.probe),indent=2)+'\n')
