"""Audit the mandatory standing five-method regression after all timing ends."""
import argparse
from collections import Counter
from pathlib import Path
import numpy as np
import dendropy
from dendropy.calculate import treecompare
import jsonschema
import fair_compare as f
from conditions_verify import independent_sequence


def verify(panel,output):
    protocol=f.read(panel/'protocol.json');rows=f.read(panel/'results.json');data={d['id']:d for d in f.datasets(protocol['config'])}
    if len(data)!=112 or len(rows)!=560 or {(r['dataset'],r['method']) for r in rows}!={(d,m) for d in data for m in f.METHODS}:raise ValueError('Standing matrix differs')
    schema=f.read(f.ROOT/'schemas/run.schema.json');validator=jsonschema.Draft202012Validator(schema);checks=Counter();maximum=0.
    for engine in protocol['engines'].values():
        if f.engine(Path(engine['path']))!=engine:raise ValueError('Measured engine changed')
    for r in rows:
        d=data[r['dataset']];engine=protocol['engines'][r['method'].split('_')[0]]
        key=f.identity(d,r['method'],engine,protocol['config'],protocol['host'],r['repetition']);folder=Path(r['folder']);entry=f.cached(folder,key)
        if not entry or f.digest(key)!=r['key'] or f.row(d,r['method'],r['repetition'],folder,entry,protocol['config'],False)!=r:raise ValueError('Cache key/inventory/row differs')
        checks['execution_key_inventory_row']+=1
        if r['resource_fallback'] or r['process_peak_rss_bytes'] is None:raise ValueError('Resource measurement unavailable')
        checks['resource_receipt']+=1
        if r['status']!='success':continue
        namespace=dendropy.TaxonNamespace()
        for rooted,field in [(False,'unrooted_rf'),(True,'rooted_rf')]:
            opts=dict(schema='newick',taxon_namespace=namespace,preserve_underscores=True,rooting='force-rooted' if rooted else 'force-unrooted')
            truth,estimated=[dendropy.Tree.get(path=p,**opts) for p in (d['paths']['truth'],r['tree_path'])]
            if treecompare.symmetric_difference(truth,estimated)!=r['metrics'][field]:raise ValueError('Independent RF differs')
            checks['independent_RF']+=1
        if r['method'].startswith('aioi'):
            doc=f.read(folder/'aioi.run.json');validator.validate(doc)
            if 'event_inference' in doc or doc['model']['x_penalty']!=0 or doc['model']['criterion']!='ml':raise ValueError('Standing default changed')
            if abs(doc['final_reconciliation_log_difference'])>1e-7:raise ValueError('Native final dense verification differs')
            error=abs(independent_sequence(doc,r['tree_path'])-doc['scores']['log_sequence']);maximum=max(maximum,error)
            if error>1e-7:raise ValueError('Independent JC differs')
            checks['native_schema_default_JC_final_DTL']+=1
        else:checks['GeneRax_output_contract']+=1
    summary=f.aggregate(rows,list(data.values()))
    if summary!=f.read(panel/'summary.json'):raise ValueError('Aggregate differs')
    result=dict(status='passed',rows=len(rows),inputs=len(data),families=len({d['family'] for d in data.values()}),statuses=dict(Counter(r['status'] for r in rows)),
                reused=sum(r['reused'] for r in rows),checks=dict(checks),maximum_independent_JC_error=maximum,protocol_sha256=f.sha(panel/'protocol.json'))
    f.dump(output,result);print(result)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--panel',type=Path,required=True);p.add_argument('--output',type=Path,required=True);o=p.parse_args();verify(o.panel.resolve(),o.output)
