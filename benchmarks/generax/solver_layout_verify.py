"""Independent post-timing RF/schema/trace/peak-RSS and preservation audit."""
import argparse, collections, json, re
from pathlib import Path
import dendropy
from dendropy.calculate import treecompare
import jsonschema
from solver_layout_study import ROOT, read, dump, sha, frozen, scientific

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);o=p.parse_args();base=o.directory.resolve();cfg=frozen(base)
    data={d['id']:d for d in read(base/'datasets.json')};schema=read(ROOT/'schemas/run.schema.json');checks=collections.Counter()
    outputs={};rss_rows=[]
    for r in read(base/'equal-work-results.json'):
        rss_rows.append(r)
        if r['exit_code'] in [0,6]:outputs[Path(r['folder'])]=(data[r['dataset']],r['total_cap'],r)
    for r in read(base/'equal-time-results.json'):
        attempts=r['attempts'];rss_rows.extend(attempts)
        assert r['process_peak_rss_bytes']==max(a['process_peak_rss_bytes'] for a in attempts)
        for a in attempts:
            if a['exit_code'] in [0,6]:outputs[Path(a['folder'])]=(data[r['dataset']],a['total_cap'],r if a['folder']==r['selected_folder'] else None)
        checks['portfolio_max_RSS']+=1
    for folder,(d,cap,row) in outputs.items():
        v=read(folder/'aioi.run.json');jsonschema.validate(v,schema);m=v['model'];s=v['search'];count=s['evaluations']+1+(v['parameter_diagnostics'] or {}).get('diagnostic_evaluations',0)
        assert count<=cap and s['evaluations']<=cap-29 and s['final_verification_evaluations']==1
        assert m['reconciliation']=='DTLX' and m['criterion']=='ml' and m['x_penalty']==0 and v['msc_eta'] is None and v['local_msc'] is None
        trace=[json.loads(line) for line in (folder/'aioi.search.jsonl').read_text().splitlines()]
        assert all(b['objective']>=a['objective']-1e-7 and b['evaluation']>=a['evaluation'] for a,b in zip(trace,trace[1:]))
        assert abs(trace[-1]['objective']-v['scores']['objective_value'])<1e-7
        checks['native_schema_budget_trace']+=1
        if row is None:continue
        assert row['total_counted']==count and row['eta']==m['eta']
        assert row['eta_absolute_error']==(abs(m['eta']-d['eta_true']) if d['eta_true'] is not None else None)
        for rooted,field in [(False,'unrooted_rf'),(True,'rooted_rf')]:
            ns=dendropy.TaxonNamespace();kw=dict(schema='newick',taxon_namespace=ns,rooting='force-rooted' if rooted else 'force-unrooted')
            a=dendropy.Tree.get(path=d['truth'],**kw);b=dendropy.Tree.get(path=str(folder/'aioi.gene_tree.nwk'),**kw)
            assert treecompare.symmetric_difference(a,b)==row['metrics'][field]
            checks['independent_RF']+=1
    rss_rows+=read(base/'kernel-results.json')+read(base/'scale-results.json')
    for r in rss_rows:
        match=re.search(r'([0-9]+)\s+maximum resident set size',(Path(r['folder'])/'stderr.log').read_text())
        assert match and int(match[1])==r['process_peak_rss_bytes'] and not r['resource_fallback']
        checks['exact_process_peak_RSS']+=1
    for r in read(base/'scale-results.json'):
        if r['exit_code'] not in [0,6]:continue
        v=read(Path(r['folder'])/'aioi.run.json');jsonschema.validate(v,schema)
        assert v['search']['evaluations']<=32 and v['search']['root_candidates']==32 and v['search']['branch_updates']==0 and r['total_counted']==33
        checks['large_prefix_contracts']+=1
    protocol=read(base/'protocol.json')
    for kind in ['source_sha256','binary_sha256','original_sha256']:checks[kind]=len(protocol[kind])
    checks['input_sha256']=len(read(base/'input-sha256.json'))
    dump(base/'verification.json',dict(status='verified',checks=dict(checks)))
    print(json.dumps(dict(status='verified',checks=dict(checks))))

if __name__=='__main__':main()
