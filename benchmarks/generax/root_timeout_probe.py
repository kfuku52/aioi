"""Separate macOS stack-sampling diagnosis; never primary timing evidence.

Uses the same frozen1000species/1000gene input. Samples own native child at
1/20/50s, with2s/5ms sampling. Includes sampling interference; do not compare
these elapsed times to unprofiled timings. Preserve stdout/stderr and stacks.
"""
import argparse,json,os,signal,subprocess,time
from pathlib import Path
from root_stream_study import ROOT,EXE,ENV,read,dump,sha,frozen,scale_command

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);o=p.parse_args();base=o.directory.resolve();frozen(base)
    c=next(c for c in read(base/'scales.json') if c['species']==1000)
    protocol=dict(source_sha256=sha(Path(__file__)),primary_protocol_sha256=sha(base/'protocol.json'),
                  cases=['baseline-fixed-root-only','stream-fixed-root-only','stream-ML-normal'],
                  watchdog=60,sample_at_seconds=[1,20,50],sampling_duration_seconds=2,sampling_interval_ms=5,
                  purpose='Actual stacks at selected times, not complete phase accounting or primary performance. Fixed-root-only uses the same32-trial case; ML normal restores branch optimization/free rates/auto eta. No fabricated incumbent.')
    target=base/'timeout-probe';assert not target.exists();target.mkdir();dump(target/'protocol.json',protocol);rows=[]
    for method,mode in [('baseline','fixed-root-only'),('stream','fixed-root-only'),('stream','ML-normal')]:
        folder=target/f'{method}-{mode}';folder.mkdir();args=scale_command(c,method,folder)
        if mode=='ML-normal':
            args[args.index('--branch-optimization')+1]='on';args[args.index('--parameter-mode')+1]='ml';args[args.index('--x-rate')+1]='auto'
        dump(folder/'command.json',args);began=time.perf_counter();samples=[]
        with (folder/'stdout.log').open('w') as stdout,(folder/'stderr.log').open('w') as stderr:
            process=subprocess.Popen(args,stdout=stdout,stderr=stderr,env=ENV,start_new_session=True)
            for at in protocol['sample_at_seconds']:
                delay=max(0,at-(time.perf_counter()-began))
                try:process.wait(timeout=delay);break
                except subprocess.TimeoutExpired:pass
                path=folder/f'stack-{at}.txt';sample_args=['/usr/bin/sample',str(process.pid),'2','5','-mayDie','-file',str(path)]
                sample=subprocess.run(sample_args,capture_output=True,text=True,timeout=10)
                (folder/f'sample-{at}.stdout').write_text(sample.stdout);(folder/f'sample-{at}.stderr').write_text(sample.stderr)
                samples.append(dict(at=at,returncode=sample.returncode,command=sample_args,path=str(path),sha256=sha(path) if path.exists() else None))
            timeout=False
            try:code=process.wait(timeout=max(0,60-(time.perf_counter()-began)))
            except subprocess.TimeoutExpired:
                timeout=True
                try:os.killpg(process.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                code=process.wait()
        r=dict(method=method,mode=mode,timeout=timeout,exit_code=code,elapsed_seconds=time.perf_counter()-began,samples=samples)
        dump(folder/'result.json',r);rows.append(r);dump(target/'results.json',rows);print(json.dumps(r),flush=True)
    frozen(base)

if __name__=='__main__':main()
