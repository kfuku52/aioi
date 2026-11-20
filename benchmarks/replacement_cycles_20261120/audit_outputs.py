"""Independent split distances, event-count arithmetic, engine and budget inventory."""
from collections import Counter
import gzip
import json
from pathlib import Path
import dendropy
from dendropy.calculate.treecompare import symmetric_difference
from study import OUT,BASE_SHA,sha

def main():
    checks=Counter();roots_changed=Counter()
    for stage in ('search','cycles'):
        def read(part):
            return map(json.loads,gzip.open(OUT/(stage+part+'.jsonl.gz'),'rt'))
        inputs={c['family']:c for c in read('')}
        receipt=json.loads((OUT/(stage+'-receipt.json')).read_text())
        assert receipt['binaries']['aioi']['sha256']==BASE_SHA
        for r in read('-results'):
            c=inputs[r['family']]
            ns=dendropy.TaxonNamespace()
            def ind(nwk):
                n=dendropy.Tree.get(data=nwk,schema='newick',rooting='force-rooted',taxon_namespace=ns,preserve_underscores=True)
                root=min(tuple(sorted(i.taxon.label for i in k.leaf_iter())) for k in n.seed_node.child_nodes())
                n.is_rooted=False
                n.encode_bipartitions()
                return n,root
            truth,correct=ind(c['truth_root'])
            for m,v in r.get('methods',{}).items():
                if m=='pulse' or v['status']!='success':continue
                gene,root=ind(v['tree'])
                assert abs(symmetric_difference(gene,truth)/(2*(len(ns)-3))-v['rf'])<1e-12
                assert int(correct==root)==v['root']
                assert v['cost']['wall']<=120
                if 'evaluations' in v:assert v['evaluations']+29<=500000
                if m in ['GeneRax_DL','aioi_DL','aioi_DLX']: assert not v['pred']['T2']
                checks['normal_trees']+=1
                if 'mixed' in v:
                    assert len(v['mixed'])==len(set(v['mixed']))
                    for item in v['mixed']:
                        donor,recipient,sp_d,sp_r=json.loads(item)
                        assert all([donor,recipient,sp_d,sp_r]) and not set(donor).intersection(recipient)
                        assert set(donor+recipient)<=set(c['mapping'])
                    checks['mixed_reports']+=1
            if stage=='cycles':
                for a in r.get('fixed',{}).values():
                    if a['status']=='success':
                        assert 0<=a['root']<=1 and a['cost']['wall']<=120
                        checks['fixed_root_evaluations']+=1
                x,y=(r['methods'][k] for k in ['aioi_DTLX','three'])
                if x['status']==y['status']=='success':
                    count=lambda calls:Counter(calls)
                    roots_changed['families_with_changed_mixed_calls']+=count(x['mixed'])!=count(y['mixed'])
                    roots_changed['families_with_changed_RF']+=x['rf']!=y['rf']
    record=dict(status='verified',checks=checks,paired_cycles=roots_changed)
    (OUT/'output-audit.json').write_text(json.dumps(record,indent=2)+'\n')
if __name__=='__main__':main()
