"""Replay the two native loss reports through ordinary search on the sealed families."""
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'loss_roots_20261120'))
from common import OUT as STUDY, ROOT, boundaries, lines, read, save_rows, sha, triple, write
from fair_compare import engine, host
from latest_six_refresh import command
from resources import measure

OUT = ROOT/'docs/validation/loss-root-default-20261120'
CONDITIONING = {
    'fixed': 'returned_rooted_tree_and_fitted_parameters',
    'mixed': 'unrooted_tree_and_fitted_parameters_equal_root_prior',
}


def paired(index, family, reference, expected, binary, config):
    row = {'family': family['family'], 'arms': {}}
    with TemporaryDirectory(prefix='aioi-loss-root-default-') as tmp:
        root = Path(tmp)
        paths = {key: str(root/key) for key in ('species', 'initial', 'alignment', 'mapping')}
        (root/'species').write_text(family['species']+'\n')
        (root/'initial').write_text(family['initial'])
        (root/'alignment').write_text(family['fasta'])
        (root/'mapping').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(family['mapping'].items())))
        for mode in (('fixed','mixed') if index%2 else ('mixed','fixed')):
            dest = root/mode
            dest.mkdir()
            args = command({'paths': paths, 'model': 'JC'}, 'aioi_DTLX', {'path': str(binary)}, config, dest)
            if mode == 'fixed':
                args += ['--loss-support-roots','fixed']
            arm = row['arms'][mode] = {}
            try:
                arm['resources'] = measure(args, dest/'out', dest/'err')
                record = read(dest/'aioi.run.json')
                arm['status'] = record['status']
                if record['status'] != 'success':
                    continue
                for key in ('model', 'scores', 'reconciliation_state', 'reconciliation_state_sha256'):
                    if record[key] != reference[key]:
                        raise ValueError(f'Changed {key}')
                for key in ('gene_tree_newick','latent_tree','representative_reconciliation','reconciliation_document'):
                    if record['outputs'][key] != reference['outputs'][key]:
                        raise ValueError(f'Changed {key}')
                if record['search']['evaluations'] != reference['search']['evaluations']:
                    raise ValueError('Changed search evaluations')
                report = record['outputs']['observable_loss_support']
                assert report['conditioning'] == CONDITIONING[mode] and report['seed'] == 0
                assert report['draws_completed'] == (256 if reference['reconciliation_state']['loss']>0 else 0)
                assert report['calls'] == expected[mode+'_calls'], 'Changed occurrence calls or vote counts'
                arm['counts'] = triple(family['truth']['Lobs'],boundaries(report))
                assert arm['counts'] == expected[mode]
            except TimeoutError as error:
                arm.update(status='timeout',error=str(error))
            except (RuntimeError, ValueError, KeyError, AssertionError) as error:
                partial = dest/'aioi.run.json'
                status = read(partial)['status'] if partial.exists() else 'failed'
                arm.update(status=status if status!='success' else 'verification_failed',error=repr(error))
    return row


def main(binary):
    protocol = read(STUDY/'protocol.json')
    hashes = read(STUDY/'checks.json')['data_sha256']
    baseline = read(STUDY/'summary.json')['methods']['aioi_DTLX']
    assert all(sha(STUDY/name)==digest for name,digest in hashes.items())
    families = list(lines(STUDY/'inputs.jsonl.gz'))
    random.Random(2026112007).shuffle(families)
    expected = {r['family']:r for r in lines(STUDY/'family-scores.jsonl.gz') if r['method']=='aioi_DTLX'}
    reference = {}
    for fit in sorted(STUDY.glob('fits-*.jsonl.gz')):
        for row in lines(fit):
            if row['method']=='aioi_DTLX':
                reference[row['family']] = row['raw']
    assert len(families)==len(expected)==len(reference)==600
    def run(pair):
        index, case = pair
        name = case['family']
        return paired(index,case,reference[name],expected[name],binary,protocol['cfg'])

    warmup = run(next((i,c) for i,c in enumerate(families) if reference[c['family']]['reconciliation_state']['loss']>0))
    if any(r['status']!='success' for r in warmup['arms'].values()):
        raise RuntimeError(warmup)
    rows = []
    with ThreadPoolExecutor(8) as pool:
        for row in pool.map(run,enumerate(families)):
            rows.append(row)
            if len(rows)%100==0:
                print('Families finished',len(rows),flush=True)
    output = OUT/'native-families.jsonl.gz'
    save_rows(output,rows)
    summary = {'families':len(rows),'binary':engine(binary),'host':host(),'modes':{},
               'protocol_sha256':sha(STUDY/'protocol.json'),'rows_sha256':sha(output),
               'design_sha256':sha(HERE/'design.md'),'runner_sha256':sha(Path(__file__))}
    for mode in CONDITIONING:
        arms = [r['arms'][mode] for r in rows]
        successes = [a for a in arms if a['status']=='success']
        summary['modes'][mode] = result = {'statuses':dict(Counter(a['status'] for a in arms))}
        if successes:
            result['counts'] = list(map(sum,zip(*(a['counts'] for a in successes))))
            result['median_resources'] = {name:median(a['resources'][name] for a in successes) for name in ('wall','cpu','rss')}
            result['total_wall_seconds'] = sum(a['resources']['wall'] for a in successes)
            if len(successes)==600:
                assert result['counts']==baseline[mode]['counts']
    write(OUT/'native-summary.json',summary)
    print(summary['modes'],flush=True)
    if any(r['statuses']!={'success':600} for r in summary['modes'].values()):
        raise RuntimeError('Incomplete native validation; see family records')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('binary',type=Path)
    main(parser.parse_args().binary.resolve())
