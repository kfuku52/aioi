"""Rescore the six methods from emitted histories and the sealed insertion labels."""
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile
import csv
import gzip
import json
import sys
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'empirical_ils_20261119'))
from report import S, leaves
V=HERE.parents[1]/'docs/validation'
OUT=V/'manuscript-length-20261119'
METHODS=('GeneRax_DL','GeneRax_DTL','aioi_DL','aioi_DLX','aioi_DTL','aioi_DTLX')

def stream(file):
    with gzip.open(file,'rt') as f: yield from map(json.loads,f)

def ext_clades(xml):
    clades=set()
    def walk(node):
        children=node.findall('{*}clade');label=node.findtext('{*}name')
        tips=frozenset.union(*(walk(c) for c in children)) if children else frozenset([S[label]]) if label in S else frozenset()
        if tips:clades.add(tips)
        return tips
    assert walk(ET.fromstring(xml).find('.//{*}recGeneTree/{*}phylogeny/{*}clade'))==set('HCGO')
    return clades

def main():
    extra={(r['cohort'],r['id']):r for r in stream(OUT/'marker-completion.jsonl.gz')}
    result=[]
    for cohort,folder in [('apes','empirical-ils-20261119'),('birds','avian-ils-20261119')]:
        source=V/folder
        with ZipFile(source/'registry.zip') as z: cases=json.loads(z.read('quartets.json'))
        raws={r['id']:r for r in stream(source/'histories.jsonl.gz')}
        external={} if cohort=='birds' else {r['id']:r for r in stream(source/'generax.jsonl.gz')}
        for q in cases:
            id=q['id']; raw=raws[id]; more=extra[cohort,id]
            a={**raw.get('aioi',raw.get('runs',{})),**more['aioi']}
            gs=external[id]['runs'] if cohort=='apes' else raw['GeneRax']
            for mode in ('normal','fixed') if q['kind']=='positive' else ('normal',):
                pair=set('HG' if q['marker_pattern']=='HG_BCO' else 'CG') if q['kind']=='positive' else set('HC')
                for m in METHODS:
                    eng,model=m.split('_')
                    v=(a[mode+'_'+model] if eng=='aioi' else (more['GeneRax'] if model=='DL' else gs)[mode])
                    d=dict(cohort=cohort,id=id,kind=q['kind'],mode=mode,method=m,status=v['status'])
                    if v['status']=='success':
                        ev=v['events']; strict=False
                        if eng=='aioi':
                            rec=v['document']
                            h,g=[leaves(next(t for t in rec['trees'] if t['id']==tag)) for tag in ('H','G')]
                            clades=set(g.values())
                            blocks=rec['transformations'][0]['blocks']
                            strict=any(h[b['source_nodes'][0]]==set('HCG') and h[b['source_nodes'][1]]==set('HC') and g[b['target_nodes'][1]]==pair for b in blocks)
                            if q['kind']=='positive': assert strict==v['strict_X']
                        else:clades=ext_clades(v['xml'])
                        d.update(T2=int(bool(ev['T2'])),X=int(bool(ev['X'])),strict=int(strict),rooted=int(frozenset(pair) in clades and frozenset('HCG') in clades),unrooted=int(frozenset(pair) in clades or frozenset(set('HCGO')-pair) in clades))
                        if 'T' not in model: assert not d['T2']
                        if 'X' not in model: assert not d['X']
                        if mode=='fixed':assert d['rooted']
                    result.append(d)
    assert len(result)==1698 and len({(r['cohort'],r['id'],r['mode'],r['method']) for r in result})==len(result)
    with gzip.open(OUT/'marker-scores.tsv.gz','wt') as f:
        w=csv.DictWriter(f,delimiter='\t',fieldnames=['cohort','id','kind','mode','method','status','T2','X','strict','rooted','unrooted']);w.writeheader();w.writerows(result)
    print(dict(Counter(r['status'] for r in result)))
    for cohort in ('apes','birds'):
        for m in METHODS:
            rs=[r for r in result if r['cohort']==cohort and r['mode']=='normal' and r['kind']=='positive' and r['method']==m and r['status']=='success']
            print(cohort,m,len(rs),sum(r['strict'] for r in rs),sum(r['T2'] for r in rs))
if __name__=='__main__':main()
