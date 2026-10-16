#!/usr/bin/env python3
"""Native A2/A3 weights vs exact forward H/channel enumeration; development only."""
import argparse
from collections import defaultdict
from fractions import Fraction as Q
import json
import math
from pathlib import Path
import subprocess
from verify_representative_derivation import processes, evaluators, channel_histories
from verify_x1_channel import trees, node

def parse(text):
    # Only the generated g0..g4 oracle grammar, never product input.
    if not text.startswith('('):
        return text
    depth = 0
    for i, c in enumerate(text[1:-1], 1):
        depth += (c == '(') - (c == ')')
        if c == ',' and depth == 0:
            return node(parse(text[1:i]), parse(text[i+1:-1]))
    raise ValueError(text)

def main():
    p=argparse.ArgumentParser();p.add_argument('--binary',required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--replace-build-output',action='store_true');a=p.parse_args()
    if a.output.resolve().is_relative_to((Path(__file__).resolve().parents[1]/'aioi_codex_spec_v0.3.0').resolve()):p.error('Cannot overwrite the preserved bundle')
    if a.output.exists() and not a.replace_build_output:p.error('Evidence output already exists')
    rows=subprocess.run([a.binary,'--oracle'],text=True,capture_output=True,check=True).stdout.splitlines()
    expected={};max_error=0
    for config,process in enumerate(processes()):
        for n in range(1,6):
            labels=tuple(f'g{i}' for i in range(n));mapping={label:('A' if config==0 else ('A','A','B','B','A')[i]) for i,label in enumerate(labels)}
            for eta in (Q(0),Q(1,4),Q(2,3),Q(1)):
                sum_base,_=evaluators(process,mapping,eta,False);max_base,_=evaluators(process,mapping,eta,True);summed=defaultdict(Q);maximum=defaultdict(Q)
                for h in trees(labels):
                    ss=process.finish(sum_base(h),False);mm=process.finish(max_base(h),True)
                    for g,w,_ in channel_histories(h,eta):
                        summed[g]+=ss*w;maximum[g]=max(maximum[g],mm*w)
                for g in trees(labels):expected[(config,g,float(eta))]=((math.log(float(maximum[g])) if maximum[g] else None),(math.log(float(summed[g])) if summed[g] else None))
    for line in rows:
        row=json.loads(line);key=(row['config'],parse(row['tree']),row['eta']);maximum,summed=expected.pop(key)
        if maximum is None:
            assert row['maximum'] is None and row['sum'] is None;continue
        error=max(abs(maximum-row['maximum']),abs(summed-row['sum']));max_error=max(error,max_error);assert error<1e-10,(key,error)
    assert not expected
    a.output.write_text(json.dumps({'status':'passed','native_cases':len(rows),'reference':'exact Fraction forward enumeration of H and all nonoverlapping X1 channels; independent simple-path enumeration','maximum_absolute_log_error':max_error},indent=2)+'\n')
if __name__=='__main__':main()
