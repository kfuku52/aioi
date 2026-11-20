"""Re-evaluate exactly the sealed IQ-TREE midpoint panel using native UNREST."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import random
import sys
import tempfile
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'unrest_root_20261120'))
from compare import invoke, midpoint_roots, parse, summary
from panel import OLD, OUT, records, sha


def run(case, ref, exe):
    row = {'family': case['family'], 'condition': case['condition']}
    try:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            for name, key in [('fa','fasta'), ('gene','initial'), ('species','species')]:
                (d / name).write_text(case[key])
            (d / 'mapping').write_text('gene\tspecies\n' + ''.join(
                f'{g}\t{s}\n' for g,s in sorted(case['mapping'].items())))
            (d / 'rates').write_text('{"duplication":0.1,"transfer":0.1,"loss":0.2}')
            row['cost'] = invoke([exe, 'evaluate', '--gene-tree', d/'gene', '--species-tree', d/'species',
                '--alignment', d/'fa', '--mapping', d/'mapping', '--datatype', 'dna', '--model', 'JC',
                '--dtl-parameters', d/'rates', '--parameter-mode', 'fixed', '--reconciliation','DTLX',
                '--x-rate','fixed:.2','--origin','uniform','--ascertainment','at-least-one',
                '--root-evidence','joint','--root-model','unrest','--support-draws','0',
                '--event-support','off','--traceback-mode','off'], d)
            doc = json.loads((d/'out').read_text())
            assert doc['status']=='success'
            edges = {summary(parse(e['gene_tree_newick']))[3]:e for e in doc['root_support']['roots']}
            expected = {tuple(e['split']) for e in ref['edges']}
            assert edges.keys()==expected==midpoint_roots(case['initial']).keys()
            row['edges'] = []
            for old in ref['edges']:
                e = edges[tuple(old['split'])]
                assert old['rec']==e['log_reconciliation'] and len(e['unrest_relative_rates'])==12
                row['edges'].append([e['log_sequence_unrest'], e['unrest_projected_gradient'], e['unrest_evaluations']])
            row['status']='success'
    except Exception as error:
        row.update(status='timeout' if isinstance(error,TimeoutError) else 'failed', error=traceback.format_exc(limit=2))
    return row


def main():
    p = argparse.ArgumentParser()
    p.add_argument('binary', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--smoke', action='store_true')
    p.add_argument('--workers', default=7,type=int)
    args=p.parse_args()
    receipt=json.loads((OUT/'input-receipt.json').read_text())
    ref_path=OUT/'root-profiles.jsonl.gz'
    assert sha(OLD)==receipt['old'] and sha(OUT/'general.jsonl.gz')==receipt['new']
    assert sha(ref_path)==json.loads((OUT/'root-run.json').read_text())['results']
    cases=records(OLD)+records(OUT/'general.jsonl.gz')
    ref={r['family']:r for r in records(ref_path)}
    assert len(cases)==len(ref)==len({c['family'] for c in cases})==660
    assert all(r['status']=='success' for r in ref.values())
    if args.smoke:
        for i in [0,540]:
            row=run(cases[i],ref[cases[i]['family']],args.binary)
            print({k:v for k,v in row.items() if k!='edges'},flush=True)
            if row['status']=='success':
                print('first three native/IQ',[(e[0],o['unrest']) for e,o in zip(row['edges'][:3],ref[row['family']]['edges'])],flush=True)
        return
    random.Random(119).shuffle(cases)
    args.output.mkdir(parents=True,exist_ok=True)
    output=args.output/'native-roots.jsonl.gz'
    statuses=Counter()
    with gzip.open(output.with_suffix('.pending'),'xt') as stream,ThreadPoolExecutor(args.workers) as pool:
        for n,row in enumerate(pool.map(lambda c:run(c,ref[c['family']],args.binary),cases),1):
            stream.write(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n')
            statuses[row['status']]+=1
            if n%25==0:print(n,dict(statuses),flush=True)
    output.with_suffix('.pending').rename(output)
    (args.output/'receipt.json').write_text(json.dumps(dict(binary=sha(args.binary),reference=sha(ref_path),
        inputs=[receipt['old'],receipt['new']],workers=args.workers,inventory=statuses,results=sha(output)),indent=2)+'\n')

if __name__=='__main__':
    main()
