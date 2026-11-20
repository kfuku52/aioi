"""Verify sealed inputs, strata, alignment and start inventories and seed separation."""
from collections import Counter
from importlib.metadata import version
import gzip
import json
from pathlib import Path
from inputs_study import HERE,OUT,ROOT,cycles,pulse,parse,summary
from study import sha

def main():
    seeds=set(); names=set(); cells={}; repeated=0
    for stage,n in [('gate',324),('search',324),('cycles',540)]:
        entries=list(map(json.loads,gzip.open(OUT/(stage+'.jsonl.gz'),'rt')))
        assert len(entries)==n
        counts=Counter();unrooted_starts=set()
        for i,c in enumerate(entries):
            assert c['seed'] not in seeds and c['family'] not in names
            seeds.add(c['seed']);names.add(c['family'])
            assert summary(parse(c['initial']))[0]==summary(parse(c['truth_root']))[0]==set(c['mapping'])
            lines=c['fasta'].splitlines()
            assert set(h[1:] for h in lines[::2])==set(c['mapping'])
            assert all(len(s)==1000 and set(s)<=set('ACGT') for s in lines[1::2])
            unrooted_starts.add(c['initial'])
            counts[c['condition']]+=1
            if stage=='cycles':
                if i%45==7:
                    assert cycles((i//270,(i//45)%6,7))==c
                    repeated+=1
            elif i%108==7:
                assert pulse((0 if stage=='gate' else 10000,i//108,7))==c
                repeated+=1
        assert set(counts.values())=={108} and len(unrooted_starts)==n
        cells[stage]=counts
    disjoint={}
    for study in ['nonreversible-nni-20261120','circulation-default-20261120','native-event-support-20261120','manuscript-confirmation-20261119']:
        file=ROOT/'docs/validation'/study/'inputs.jsonl.gz'
        if not file.exists(): continue
        prior={r.get('history_seed',r['seed']) for r in map(json.loads,gzip.open(file,'rt'))}
        assert not seeds.intersection(prior)
        disjoint[study]=len(prior)
    pub=json.loads((ROOT/'aioi_codex_spec_v0.3.0/manifest_sha256.json').read_text())['files']
    assert all(sha(ROOT/'aioi_codex_spec_v0.3.0'/k)==v for k,v in pub.items())
    data=dict(families=len(seeds),cells=cells,identical_regenerations=repeated,prior_seedsets_disjoint=disjoint,
              packages={k:version(k) for k in ['numpy','scipy','msprime','tskit','asymmetree','tralda','dendropy']},
              original_bundle_files_verified=len(pub),design=sha(HERE/'design.md'))
    (OUT/'input-audit.json').write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':main()
