"""Apply the locked convergence rule without consulting truth or performance scores."""
from concurrent.futures import ThreadPoolExecutor
import fcntl
import gzip
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import time
import fit

def extend(c,short,paths):
    fam=c['family']
    if short['status']!='convergence-flag':
        return dict(family=fam,source='short',status=short['status'])
    start=time.monotonic()
    cpu_start=time.thread_time()
    due=start+fit.LIMIT-short['wall']
    out=dict(family=fam,source='extended',stages={})
    with TemporaryDirectory(prefix='aioi-al-long-') as name:
        root=Path(name)
        try:
            seed=fit.write_inputs(root,c)
            nex=root/'input.nex'
            program=nex.read_text()
            assert program.count('samplefreq=50 ')==1 and 'ngen=96000 ' in program
            nex.write_text(program.replace('samplefreq=50 ','samplefreq=400 '))
            out['stages']['MrBayes']=fit.stage([paths[0],'input.nex'],root,due)
            out['diagnostic'],out['sampler']=fit.posterior(root,c)
            out['stages']['AleRax']=fit.stage([paths[1],'-f','families','-s','species','--species-tree-search','SKIP',
                '--rec-model','UndatedDTL','--gene-tree-rooting','UNIFORM','--seed',str(seed),'-g',str(fit.DRAWS),'-p','ale'],root,due)
            out['history']=fit.sample_history(root)
            out['ale_log']=(root/'stdout').read_text(errors='replace')
            out['status']='success' if out['diagnostic']['qualified'] else 'convergence-flag'
        except subprocess.TimeoutExpired:out['status']='timeout'
        except Exception as e:
            out.update(status='failed',error=repr(e))
            if (root/'stdout').exists():out['log']=(root/'stdout').read_text(errors='replace')[-1700:]
        out['wall']=short['wall']+time.monotonic()-start
        if out['wall']>fit.LIMIT and out['status'] in ('success','convergence-flag'):out['status']='timeout'
        out['cpu_completed_stages']=short['cpu_completed_stages']+time.thread_time()-cpu_start+sum(s['cpu'] for s in out['stages'].values())
        out['rss_completed_stages']=max([short['rss_completed_stages']]+[s['rss_bytes'] for s in out['stages'].values()])
    return out

def main():
    protocol=json.loads((fit.OUT/'protocol.json').read_text())
    assert protocol['runner']==fit.sha(fit.HERE/'fit.py') and protocol['design']==fit.sha(fit.HERE/'design.md')
    assert all(fit.sha(fit.BASE/k)==v for k,v in protocol['inputs'].items())
    paths=protocol['tool_paths']
    assert list(map(lambda p:fit.sha(Path(p)),paths))==[protocol['mb'],protocol['ale']]
    short_key=hashlib.sha256(json.dumps(protocol,sort_keys=True).encode()).hexdigest()
    cases={c['family']:c for c in map(json.loads,gzip.open(fit.BASE/'inputs.jsonl.gz','rt'))}
    directory=fit.OUT/'extended';directory.mkdir(exist_ok=True)
    fit.NGEN=96000  # Fixed for this process, including burn-in and parameter-trace selection.
    with (fit.OUT/'lock').open('a') as lock,ThreadPoolExecutor(max_workers=8) as pool:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        blocks=sorted(fit.OUT.glob('block-*.jsonl.gz'));assert len(blocks)==50
        seen=set()
        for path in blocks:
            source_sha=fit.sha(path);orig=json.loads(path.with_suffix('.receipt.json').read_text())
            assert orig['key']==short_key and orig['sha256']==source_sha
            with gzip.open(path,'rt') as f:short=list(map(json.loads,f))
            names=[r['family'] for r in short];assert names==orig['families'] and not seen.intersection(names)
            seen.update(names)
            dest=directory/path.name;receipt=dest.with_suffix('.receipt.json')
            identity=dict(extension=fit.sha(fit.HERE/'extension.md'),runner=fit.sha(Path(__file__)),short_key=short_key,short_sha256=source_sha,families=names)
            if dest.exists():
                assert json.loads(receipt.read_text())==dict(identity,sha256=fit.sha(dest))
                continue
            assert not receipt.exists()
            tmp=dest.with_suffix('.active')
            with gzip.open(tmp,'wt',compresslevel=3) as f:
                for r in pool.map(lambda s:extend(cases[s['family']],s,paths),short):
                    f.write(json.dumps(r,separators=(',',':'))+'\n')
            os.replace(tmp,dest)
            receipt.write_text(json.dumps(dict(identity,sha256=fit.sha(dest)))+'\n')
            print('resolved',len(seen),flush=True)
        assert seen==set(cases)
if __name__=='__main__':main()
