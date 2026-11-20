"""Cross-run sanitizer build on all research modes against the release probe."""
from common import BASE,OUT,lines,probe,read,sha,species_clades,write
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

def main(release,sanitized):
    path=OUT/'fits-00.jsonl.gz'
    assert sha(path)==read(path.with_suffix('.receipt.json'))['content']
    cands={c['family']:c for c in lines(OUT/'inputs.jsonl.gz')}
    samples=[r for r in lines(path) if r['method']=='aioi_DTLX' and r['raw']['reconciliation_state']['loss']>0][:4]
    checked=[]
    with TemporaryDirectory() as d:
        for r in samples:
            c=cands[r['family']];st=r['raw']['reconciliation_state']
            for mode in ('fixed','oracle','mixed','known_origin','physical'):
                state=st
                params={}
                if mode=='oracle':params['true_tree']=st['gene_tree']
                if mode=='known_origin':params['origin_clade']=species_clades(c['species'])[c['history']['origin']]
                if mode=='physical':state=dict(st,detection={k:.8 for k in st['detection']})
                a,_=probe(release,Path(d),state,mode,**params);b,_=probe(sanitized,Path(d),state,mode,**params)
                assert a==b,(mode,r['family'])
                checked.append([mode,r['family']])
    write(OUT/'probe-checks.json',dict(release=sha(release),asan_ubsan=sha(sanitized),matches=checked))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
