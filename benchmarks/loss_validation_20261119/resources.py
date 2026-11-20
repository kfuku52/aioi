"""Measure native search and each sequential loss-support pass on the same families."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import signal
import statistics
import subprocess
from tempfile import TemporaryDirectory
import threading
import time

from histories import BASE, HERE, OUT, ROOT, lines, records, sha
from latest_six_refresh import command
from fair_compare import ENV, OVERRIDES
from event_accuracy import native_events

WORKERS = 8
ARMS = (256, 1024)
TIME_LIMIT = 120


def measure(args, stdout, stderr):
    with stdout.open('wb') as out, stderr.open('wb') as err:
        started = time.monotonic_ns()
        proc = subprocess.Popen(args, stdout=out, stderr=err, env=ENV, start_new_session=True)
        expired = threading.Event()

        def timeout():
            try:
                os.killpg(proc.pid, signal.SIGKILL)
                expired.set()
            except ProcessLookupError:
                pass

        timer = threading.Timer(TIME_LIMIT, timeout)
        timer.start()
        try:
            pid, status, usage = os.wait4(proc.pid, 0)
            end = time.monotonic_ns()
            assert pid == proc.pid
            proc.returncode = os.waitstatus_to_exitcode(status)
        finally:
            timer.cancel()
    if expired.is_set():
        raise TimeoutError('120 second deadline exceeded')
    if proc.returncode:
        raise RuntimeError(f'exit {proc.returncode}: {stderr.read_text()[-400:]}')
    return dict(wall=(end-started)/1e9, cpu=usage.ru_utime+usage.ru_stime, rss=usage.ru_maxrss)


def bench(item, number, expected, protocol, probe):
    case, state, pred = item
    family = case['family']
    row = dict(family=family, generator=case['generator'], regime=case['regime'],
               genes=len(case['mapping']), loss=state['loss'])
    try:
        with TemporaryDirectory(prefix='aioi-loss-time-') as t:
            root=Path(t)
            paths={k:str(root/name) for k,name in [('species','S.nwk'),('initial','NJ.nwk'),('mapping','map.tsv'),('alignment','a.fa')]}
            Path(paths['species']).write_text(case['species']+'\n')
            Path(paths['initial']).write_text(case['initial'])
            Path(paths['alignment']).write_text(case['fasta'])
            Path(paths['mapping']).write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(case['mapping'].items())))
            engine=protocol['engines']['aioi']
            args=command(dict(paths=paths,model='JC'),'aioi_DTLX',engine,protocol['cfg'],root)
            log,err=root/'stdout',root/'stderr'
            row['search']=measure(args,log,err)
            run_path=root/'aioi.run.json'
            doc=json.loads(run_path.read_text())
            assert doc['status']=='success' and doc['reconciliation_state']==state
            assert native_events(doc['outputs']['reconciliation_document'])==pred
            seed=int.from_bytes(hashlib.sha256(('confirmation'+family).encode()).digest()[:4],'big')
            row['support']={str(n):[] for n in ARMS}
            for rep in range(3):
                for n in ARMS if (number+rep)%2==0 else reversed(ARMS):
                    path=root/'loss-support.json'
                    row['support'][str(n)].append(measure(
                        [probe,str(run_path),str(n),str(seed+(3098597 if n==1024 else 0)),str(path)],log,err))
                    support=json.loads(path.read_text())
                    assert support['votes']==expected[n][family]
                    assert Counter(support['calls'])==Counter({
                        key:sum(count/n>=.35 for count in levels)
                        for key,levels in expected[n][family].items() if any(count/n>=.35 for count in levels)})
                    path.unlink()
        row['status']='success'
    except (AssertionError,KeyError,OSError,RuntimeError,ValueError) as exc:
        row.update(status='timeout' if isinstance(exc,TimeoutError) else 'failed',error=repr(exc))
    return row


def main(probe):
    assert platform.system()=='Darwin', 'wait4 peak RSS in bytes requires Darwin'
    protocol=json.loads((BASE/'protocol.json').read_text())
    engine=protocol['engines']['aioi']
    assert sha(Path(engine['path']))==engine['executable_sha256']
    assert all(sha(Path(lib))==h for lib,h in engine['libraries'].items())
    for name in ('fair_compare.py','latest_six_refresh.py','event_accuracy.py'):
        assert sha(HERE.parent/'generax'/name)==protocol['source_hashes'][name]
    verification=json.loads((OUT/'verification.json').read_text())
    expected={}
    for n,name in [(256,'confirmation.jsonl.gz'),(1024,'confirmation-audit.jsonl.gz')]:
        assert sha(OUT/name)==verification['inventories'][name]
        expected[n]={r['family']:r['votes'] for r in lines(OUT/name) if r['status']=='success'}
    items=list(records('confirmation'))
    assert len(items)==1200 and set(expected[256])==set(expected[1024])=={c['family'] for c,_,_ in items}
    random.Random(2026112001).shuffle(items)
    warm=next(x for x in items if x[1]['loss']>0)
    w=bench(warm,0,expected,protocol,probe)
    if w['status']!='success':raise RuntimeError(f'warm-up failed {w}')
    meta=dict(started=datetime.now(timezone.utc).isoformat(),machine=platform.platform(),
              processor=subprocess.check_output(['sysctl','-n','machdep.cpu.brand_string'],text=True).strip(),
              ram_bytes=int(subprocess.check_output(['sysctl','-n','hw.memsize'])),workers=WORKERS,env=OVERRIDES,
              warmup=warm[0]['family'],search_sha256=engine['executable_sha256'],
              probe_sha256=sha(Path(probe)),protocol_sha256=sha(BASE/'protocol.json'),
              input_sha256=protocol['input_sha256'],source_sha256={p:sha(HERE/p) for p in
                ('resource-design.md','resources.py','resource_support.cpp','probe.cpp')})
    start=time.monotonic()
    rows=[]
    tmp=OUT/'resource-families.pending.gz'
    with ThreadPoolExecutor(WORKERS) as pool,gzip.open(tmp,'wt') as outf:
        for row in pool.map(lambda pair:bench(pair[1],pair[0],expected,protocol,probe),enumerate(items)):
            rows.append(row)
            outf.write(json.dumps(row,separators=(',',':'))+'\n')
            if len(rows)%120==0:
                outf.flush()
                print(f'{len(rows)}/1200',dict(Counter(r['status'] for r in rows)),flush=True)
    tmp.replace(OUT/'resource-families.jsonl.gz')
    meta.update(batch_elapsed=time.monotonic()-start,finished=datetime.now(timezone.utc).isoformat(),
                statuses=dict(Counter(r['status'] for r in rows)),measurement_sha256=sha(OUT/'resource-families.jsonl.gz'))
    (OUT/'resource-protocol.json').write_text(json.dumps(meta,indent=2)+'\n')
    if meta['statuses']!={'success':1200}:raise RuntimeError(meta['statuses'])

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('probe');main(parser.parse_args().probe)

