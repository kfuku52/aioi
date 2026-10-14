"""Independent all-output RF/root audit and sampled fixed-final likelihood replay."""
import argparse
import collections
import json
import math
from pathlib import Path
import re
import subprocess

import dendropy
from dendropy.calculate import treecompare
import jsonschema

from dated_budget_ladder import CAPS, check_freeze, command, dump, identity, read
from fair_compare import sha


def frozen_check(root, binary):
    # Match the recorded timing interpreter's macOS SDK/platform fingerprint.
    code = ('import sys; from pathlib import Path; sys.path.insert(0, ' +
            repr(str(Path(__file__).resolve().parent)) +
            '); from dated_budget_ladder import check_freeze; check_freeze(Path(' +
            repr(str(root)) + '), Path(' + repr(str(binary.resolve())) + '))')
    subprocess.run([read(root / 'provenance.json')['python'], '-c', code], check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--aioi', type=Path, required=True)
    a = p.parse_args()
    root = a.directory.resolve()
    frozen_check(root, a.aioi)
    rows, plan = read(root / 'results.json'), read(root / 'execution-plan.json')
    protocol, v = read(root / 'protocol.json'), read(root / 'provenance.json')
    assert len(rows) == len(plan) == 1944
    assert [(r['family'], r['cap'], r['method']) for r in rows] == [(r['family'], r['cap'], r['method']) for r in plan]
    assert len({(r['family'], r['cap'], r['method']) for r in rows}) == len(rows)
    source = Path(protocol['source'])
    for name, checksum in read(root / 'input-sha256.json').items():
        assert sha(source / name) == checksum, name
    schema = read(Path(__file__).resolve().parents[2] / 'schemas/run.schema.json')
    checks = collections.Counter()
    replays, replayed = [], set()
    output = root / 'verification'
    output.mkdir(exist_ok=True)
    maximum_replay = 0.
    for i, row in enumerate(rows):
        folder = Path(row['folder'])
        measurement = read(folder / 'measurement.json')
        assert all(row[k] == value for k, value in measurement.items())
        assert all(sha(folder / name) == h for name, h in measurement['inventory'].items())
        checks['inventories'] += 1
        args, out = command(root, row, a.aioi.resolve())
        assert out == folder and args == measurement['command'] == read(folder / 'command.json')
        assert identity(root, v, protocol, args) == measurement['key']
        assert args[args.index('--max-evaluations') + 1] == str(row['cap'] - 29)
        assert args[args.index('--max-rounds') + 1] == '200'
        checks['keys_commands_limits'] += 1
        err = (folder / 'stderr.log').read_text()
        rss = re.search(r'([0-9]+)\s+maximum resident set size', err)
        assert rss and int(rss[1]) == row['process_peak_rss_bytes']
        assert not row['resource_fallback']
        checks['process_RSS'] += 1
        if row['status'] not in ('success', 'partial'):
            assert row['metrics'] is None and row['evaluations'] is None
            checks['nonoutput_statuses_retained'] += 1
            continue
        assert row['finished_before_deadline'] and row['wall_seconds'] <= 300
        record = read(folder / 'result.run.json')
        jsonschema.validate(record, schema)
        checks['schemas'] += 1
        variant, model = row['method'].split('_')
        assert record['model']['reconciliation'] == model and record['model']['parameter_mode'] == 'ml'
        assert record['model']['criterion'] == 'ml'
        assert record['runtime']['species'] == row['species'] and record['runtime']['sequences'] == row['copies']
        assert record['runtime']['threads'] == 1
        assert record['model']['dtl_mode'] == ('dated' if variant == 'dated' else 'undated')
        assert record['undated_branch_model'] == ('scaled' if variant == 'scaled' else 'constant')
        assert record['model']['species_units'] == ('time' if variant == 'dated' else 'substitutions')
        assert record['status'] == ('success' if row['status'] == 'success' else 'budget_exhausted')
        assert record['exit_code'] == row['exit_code']
        assert math.isfinite(record['scores']['objective_value'])
        assert abs(record['final_reconciliation_log_difference']) <= 1e-7
        assert record['scores']['objective_value'] == row['objective']
        assert record['search'] == row['search'] and record['dtlx_initialization'] == row['dtlx_initialization']
        total = record['search']['evaluations'] + 1 + record['parameter_diagnostics']['diagnostic_evaluations']
        assert total == row['evaluations'] <= row['cap']
        checks['native_models_budgets'] += 1
        trace = [json.loads(x) for x in (folder / 'result.search.jsonl').read_text().splitlines()]
        numeric = lambda x: -math.inf if x is None else x
        assert all(numeric(b['objective']) >= numeric(a['objective']) - 1e-7 and b['evaluation'] >= a['evaluation'] for a, b in zip(trace, trace[1:]))
        assert abs(trace[-1]['objective'] - record['scores']['objective_value']) < 1e-7
        checks['monotone_within_run_trace'] += 1
        tax = dendropy.TaxonNamespace()
        t = dendropy.Tree.get(path=str((root / row['path']).parent / 'truth.nwk'),
                             schema='newick', taxon_namespace=tax, rooting='force-rooted')
        g = dendropy.Tree.get(data=record['outputs']['gene_tree_newick'],
                             schema='newick', taxon_namespace=tax, rooting='force-rooted')
        t.encode_bipartitions()
        g.encode_bipartitions()
        assert treecompare.symmetric_difference(t, g) == row['metrics']['rooted_rf']
        checks['independent_rooted_RF'] += 1
        partition = lambda z: min(tuple(sorted(x.taxon.label for x in child.leaf_iter())) for child in z.seed_node.child_node_iter())
        assert (partition(t) == partition(g)) == row['metrics']['root_correct']
        checks['independent_root'] += 1
        t.is_rooted = g.is_rooted = False
        t.encode_bipartitions()
        g.encode_bipartitions()
        distance = treecompare.symmetric_difference(t, g)
        assert distance == row['metrics']['unrooted_rf']
        denominator = 2 * (row['copies'] - 3)
        assert abs(distance / denominator - row['metrics']['unrooted_rf_normalized']) < 1e-12
        checks['independent_unrooted_RF'] += 1
        if variant == 'scaled':
            species = dendropy.Tree.get(path=str(root / row['path'] / 'substitutions.nwk'), schema='newick', rooting='force-rooted')
            lengths = [node.edge_length for node in list(species.preorder_node_iter())[1:]]
            mean = sum(lengths) / len(lengths)
            expected = [1.] + [x / mean for x in lengths]
            assert max(abs(x - y) for x, y in zip(expected, record['species_branch_weights'])) < 1e-10
            checks['independent_scaled_weights'] += 1
        group = (row['species'], row['cap'], row['method'])
        if group not in replayed:
            replayed.add(group)
            gene, rates = output / f'{i}.nwk', output / f'{i}.rates.json'
            gene.write_text(record['outputs']['gene_tree_newick'])
            dump(rates, {k: record['model']['dtl_parameters'][k] for k in ['duplication', 'transfer', 'loss']})
            replay = [str(a.aioi.resolve()), 'evaluate']
            for name in ['--species-tree', '--alignment', '--mapping', '--datatype', '--model',
                         '--species-units', '--reconciliation', '--origin', '--stem-length', '--undated-branch-model']:
                if name in args:
                    replay += [name, args[args.index(name) + 1]]
            replay += ['--gene-tree', str(gene), '--dtl-parameters', str(rates), '--parameter-mode', 'fixed', '--root-support', 'off']
            if model == 'DTLX':
                replay += ['--x-rate', 'fixed:' + str(record['model']['eta'])]
            other = subprocess.run(replay, capture_output=True, text=True, timeout=60)
            assert other.returncode == 0, (row['family'], other.stderr)
            score = json.loads(other.stdout)['scores']['objective_value']
            delta = abs(score - record['scores']['objective_value'])
            assert delta < 1e-7
            maximum_replay = max(delta, maximum_replay)
            replays.append(dict(family=row['family'], species=row['species'], cap=row['cap'], method=row['method'], joint_error=delta))
            (output / f'{i}.replay.json').write_text(other.stdout)
            checks['sampled_fixed_final_replay'] += 1
    frozen_check(root, a.aioi)
    result = dict(status='passed', runs=len(rows), statuses=dict(collections.Counter(r['status'] for r in rows)),
                  checks=dict(checks), replays=replays, max_fixed_final_replay_error=maximum_replay,
                  replay_scope='First emitted output in recorded plan order per species/cap/method; samples, not all-output or independent ODE likelihood validation',
                  verifier_sha256=sha(__file__))
    dump(root / 'verification.json', result)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
