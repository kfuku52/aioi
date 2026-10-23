#!/usr/bin/env python3
"""Run full frozen-optimizer observable checks and keep the exact tool outputs."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;OUT=ROOT/'benchmarks/results/performance-round2-20261023/09_optimizer_scratch'
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use run_serial.py'
p=argparse.ArgumentParser();p.add_argument('--sanitizers',action='store_true');args=p.parse_args();build=OUT/('sanitizer-build' if args.sanitizers else 'build')
folder=OUT/'verification-attempts'/str(time.time_ns());folder.mkdir(parents=True)
command=[str(build/'verify')];started=time.perf_counter();r=subprocess.run(command,text=True,capture_output=True)
(folder/'stdout.log').write_text(r.stdout);(folder/'stderr.log').write_text(r.stderr)
record=dict(command=command,exit_code=r.returncode,wall_seconds=time.perf_counter()-started,binary_sha256=hashlib.sha256((build/'verify').read_bytes()).hexdigest(),source_sha256=hashlib.sha256((HERE/'driver.cpp').read_bytes()).hexdigest(),sanitizers=args.sanitizers)
try:record['metrics']=json.loads(r.stdout)
except Exception:record['metrics']=None
(folder/'result.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2));raise SystemExit(r.returncode)
