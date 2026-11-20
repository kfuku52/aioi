"""Paired reproduction on the sealed 540-family final-tree panel."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import random
from statistics import median
import sys
from tempfile import TemporaryDirectory
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'docs/validation/three-cycle-default-20261120'
sys.path.insert(0, str(HERE.parent / 'replacement_cycles_20261120'))
from study import CFG, OUT as PANEL, root_accuracy, status
from confirm import by_edge, evaluate, events, host, identity, infer, inputs, parse, sha, summary


def replay(item, binaries, frozen):
    index, case = item
    row = {key: case[key] for key in ('family', 'condition', 'generator', 'regime')}
    try:
        with TemporaryDirectory(prefix='aioi-root-report-') as folder:
            d = Path(folder)
            paths = inputs(d, case)
            fits = {}
            row['cost'] = {}
            for arm in (('new', 'old') if index % 2 else ('old', 'new')):
                work = d / arm
                work.mkdir()
                fits[arm], row['cost'][arm] = infer(work, paths, binaries[arm], CFG)
            old, new = fits['old'], fits['new']
            assert identity(old) == identity(new) and events(old) == events(new)
            assert old['terminal_nni'] == new['terminal_nni']
            assert new['root_support']['circulation_cycles'] == 3
            hist = frozen[row['family']]
            assert old['outputs']['gene_tree_newick'] == hist['methods']['aioi_DTLX']['tree']
            state = old['reconciliation_state']
            (d/'fit').write_text(state['gene_tree'])
            (d/'rates').write_text(json.dumps({k: state[k] for k in ('duplication', 'transfer', 'loss')}))
            ref, row['cost']['prototype_extra'] = evaluate(d, paths, binaries['prototype'], state, 'joint')
            edges, old_edges, reference = map(by_edge, (new, old, ref))
            assert edges.keys() == old_edges.keys() == reference.keys()
            for k, edge in edges.items():
                assert edge['event_sampling_weight'] == old_edges[k]['event_sampling_weight']
            for key in ('weight', 'log_sequence_circulation'):
                error = max(abs(edge[key] - reference[k][key]) for k, edge in edges.items())
                assert error < 1e-7, (key, error)
                row[key + '_error'] = error
            truth = summary(parse(case['truth_root']))[3]
            for arm in ('old', 'new'):
                row[arm] = root_accuracy(fits[arm], truth)
            assert row['old'] == hist['fixed']['one']['root'] and row['new'] == hist['fixed']['three']['root']
            row['primary'] = int(summary(parse(state['gene_tree']))[3] == truth)
            row['edges'] = len(edges)
            row['status'] = 'success'
    except Exception as exc:
        row.update(status=status(exc), error=traceback.format_exc(limit=2))
    return row


def main():
    parser = argparse.ArgumentParser()
    for arm in ('old', 'new', 'prototype'):
        parser.add_argument(arm, type=Path)
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    binaries = {k: getattr(args, k).resolve() for k in ('old', 'new', 'prototype')}
    prior = json.loads((PANEL/'cycles-receipt.json').read_text())
    assert sha(binaries['old']) == prior['binaries']['aioi']['sha256']
    assert sha(binaries['prototype']) == prior['binaries']['aioi-three']['sha256']
    dataset, archive = (PANEL/f for f in ('cycles.jsonl.gz', 'cycles-results.jsonl.gz'))
    assert sha(dataset) == prior['inputs'] and sha(archive) == prior['results']
    cases = list(map(json.loads, gzip.open(dataset, 'rt')))
    frozen = {r['family']: r for r in map(json.loads, gzip.open(archive, 'rt'))}
    assert len(cases) == len(frozen) == 540
    tasks = list(enumerate(cases))
    if args.smoke:
        for item in (tasks[0], tasks[-1]):
            row = replay(item, binaries, frozen)
            print(row, flush=True)
            assert row['status'] == 'success'
        return
    random.Random(3920).shuffle(tasks)
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(lambda x: replay(x, binaries, frozen), tasks))
    with gzip.open(OUT/'families.jsonl.gz', 'wt') as f:
        f.writelines(json.dumps(r, separators=(',', ':'))+'\n' for r in rows)
    complete = [r for r in rows if r['status'] == 'success']
    result = dict(inputs=sha(dataset), baseline_results=sha(archive), design=sha(HERE/'design.md'),
                  driver=sha(Path(__file__)), binaries={k: sha(p) for k,p in binaries.items()},
                  host=host(), workers=6, inventory=dict(Counter(r['status'] for r in rows)),
                  family_rows=sha(OUT/'families.jsonl.gz'), edges=sum(r['edges'] for r in complete))
    if complete:
        result['root_correct'] = {
            cond: {k: sum(r[k] for r in group) for k in ('old','new','primary')}
            for cond, group in [('all', complete)]+[(c,[r for r in complete if r['condition']==c])
                                                   for c in sorted({r['condition'] for r in complete})]}
        result['max_error'] = {k:max(r[k+'_error'] for r in complete) for k in ('weight','log_sequence_circulation')}
        result['median_cost'] = {arm:{metric:median(r['cost'][arm][metric] for r in complete)
                                      for metric in ('wall','cpu','rss')} for arm in ('old','new','prototype_extra')}
        result['paired_ratio'] = {k:median(r['cost']['new'][k]/r['cost']['old'][k] for r in complete)
                                  for k in ('wall','cpu','rss')}
    (OUT/'panel.json').write_text(json.dumps(result,indent=2)+'\n')
    assert len(complete)==540, result['inventory']

if __name__ == '__main__':
    main()
