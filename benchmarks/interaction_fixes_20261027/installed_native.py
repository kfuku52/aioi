"""Exercise installed DNA/AA commands with an empty executable search path."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]


def main():
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1', 'Use run_serial.py'
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--binary',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--version',required=True)
    a=p.parse_args();binary=a.binary.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    suite=json.loads((ROOT/'benchmarks/sequence_performance_20261026/cli/suite.json').read_text())
    env=dict(os.environ,PATH='')
    for key in ['PYTHONPATH','LD_LIBRARY_PATH','LD_PRELOAD','DYLD_LIBRARY_PATH']:
        env.pop(key,None)
    rows=[]
    def run(name,args):
        command=[str(binary),*args]
        result=subprocess.run(command,cwd=out,env=env,capture_output=True,text=True,timeout=60)
        (out/(name+'.stdout')).write_text(result.stdout)
        (out/(name+'.stderr')).write_text(result.stderr)
        row=dict(name=name,command=command,exit_code=result.returncode)
        rows.append(row)
        (out/'receipt.json').write_text(json.dumps(dict(status='incomplete',version=a.version,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
            environment=dict(PATH='',removed=['PYTHONPATH','LD_LIBRARY_PATH','LD_PRELOAD','DYLD_LIBRARY_PATH']),commands=rows),indent=2)+'\n')
        assert result.returncode==0, row
        if args==['--version']:
            assert result.stdout.startswith('aioi '+a.version+' ')
        else:
            doc=json.loads(result.stdout)
            assert doc['software_version']==a.version
            if name not in ['resources']:
                assert doc['status']=='success' and doc['exit_code']==0
    run('version',['--version']);run('resources',['resources'])
    for datatype in ['dna','aa']:
        cell=next(c for c in suite['cells'] if c['datatype']==datatype and c['reconciliation']=='none')
        paths={k:str((ROOT/v).resolve()) for k,v in cell['paths'].items()}
        inputs=['--species-tree',paths['species'],'--gene-tree',paths['initial'],
                '--alignment',paths['alignment'],'--mapping',paths['mapping'],
                '--datatype',datatype,'--model',cell['model'],'--reconciliation','none']
        run(datatype+'-evaluate',['evaluate',*inputs,'--parameter-mode','fixed','--prefix',str(out/(datatype+'-evaluate'))])
        run(datatype+'-infer',['infer',*inputs,'--parameter-mode','ml','--root-search','fixed','--root-support','off',
            '--topology-moves','nni','--candidate-refinements','8','--max-evaluations','499971','--max-rounds','100',
            '--branch-optimization','on','--threads','1','--seed','0','--prefix',str(out/(datatype+'-infer'))])
    receipt=json.loads((out/'receipt.json').read_text());receipt['status']='pass'
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print('Installed empty-PATH commands passed: '+str(len(rows)))


if __name__=='__main__':main()
