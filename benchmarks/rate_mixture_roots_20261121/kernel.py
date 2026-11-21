"""Isolate shared matrix-power reuse from the primary biological comparison."""
import argparse
import json
from pathlib import Path
import random
import tempfile

import numpy as np
from panel import TYPES,ROOT_MODELS,RATES,WEIGHTS,csv,inputs,records,sha
from compare import run

def main():
    p=argparse.ArgumentParser()
    for arg in ('original','optimized','cases','output'):p.add_argument(arg,type=Path)
    a=p.parse_args()
    cases=records(a.cases);output={};rng=random.Random(70311)
    for dt in TYPES:
        group=sorted((c for c in cases if c['type']==dt),key=lambda c:(len(c['mapping']),c['family']))
        rows=[]
        for c in [group[0],group[len(group)//2],group[-1]]:
            costs={k:[] for k in ('original','optimized')};peak=0.
            with tempfile.TemporaryDirectory() as tmp:
                d=Path(tmp);args=['evaluate',*inputs(d,c),'--parameter-mode','fixed','--x-rate','fixed:.2',
                    '--free-rate-rates',csv(RATES),'--free-rate-weights',csv(WEIGHTS),
                    '--root-evidence','joint','--root-model',ROOT_MODELS[dt],
                    '--event-support','off','--support-draws','0','--traceback-mode','off']
                for i in range(6):
                    order=list(costs);rng.shuffle(order);scores={}
                    for k in order:
                        doc,cost=run(getattr(a,k),args,d,k+str(i))
                        if i:costs[k].append(cost)
                        scores[k]=[(r['gene_tree_newick'],r['log_sequence_'+ROOT_MODELS[dt].replace('.','_').replace('-','_')],r['weight']) for r in doc['root_support']['roots']]
                    assert len(scores['original'])==len(scores['optimized'])==2*len(c['mapping'])-3
                    for x,y in zip(scores['original'],scores['optimized']):
                        assert x[0]==y[0]
                        peak=max(peak,abs(x[1]-y[1]),abs(x[2]-y[2]))
                assert peak<1e-8
            rows.append(dict(family=c['family'],tips=len(c['mapping']),costs=costs,max_error=peak))
        ratios=[o['wall']/b['wall'] for r in rows for o,b in zip(r['costs']['optimized'],r['costs']['original'])]
        output[dt]=dict(rows=rows,median_wall_ratio=float(np.median(ratios)))
    output['executable_sha256']={k:sha(getattr(a,k)) for k in ('original','optimized')}
    a.output.write_text(json.dumps(output,indent=2)+'\n')
if __name__=='__main__':main()
