#!/usr/bin/env python3
"""Prove unchanged registered inputs across a cohort-path repair.

Run before timing through the shared run_serial.py gateway. Both collectors read
the original frozen assets; only the control collector's ROOT is overridden.
No inference, input rewriting, or source modification is performed.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys


METHODS = ('GeneRax_DL', 'GeneRax_DTL', 'aioi_DL', 'aioi_DTL', 'aioi_DTLX')
ROLES = ('species', 'mapping', 'initial', 'alignment', 'truth')
DOCUMENTARY_FIELDS = ('description', 'timing_epoch', 'admission')
HELPERS = ('fair_compare.py', 'conditions_metrics.py', 'trees.py')
SUITES = (
    ('standing', 'five_suite.json', 'benchmarks/generax/fair_suite.json', 112, 20, 'JC', 'dna'),
    ('aa', 'five_aa_suite.json', 'benchmarks/performance_round2_20261023/fair_aa_suite.json',
     2, 2, 'LG+G4+I', 'aa'),
)


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest_bytes(value):
    return hashlib.sha256(value).hexdigest()


def sha(path):
    return digest_bytes(Path(path).read_bytes())


def read(path):
    return json.loads(Path(path).read_text())


def value_sha(value):
    return digest_bytes(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                  allow_nan=False).encode())


def load_collector(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    check(spec is not None and spec.loader is not None, f'Cannot import {path}')
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def inference_contract(config):
    # Retain every field except these three explicitly documentary fields.
    contract = {key: value for key, value in config.items() if key not in DOCUMENTARY_FIELDS}
    for key, default in [('methods', list(METHODS)), ('substitution_models', ['JC']),
                         ('aioi_threads', 1), ('aioi_max_rounds', 100)]:
        contract.setdefault(key, default)
    return contract


def verify(args, receipt):
    source, control, assets = [getattr(args, key).resolve() for key in ('source', 'control', 'assets')]
    check(source != control, 'Candidate and published control must be distinct source exports')
    new_helpers = source / 'benchmarks/generax'
    old_helpers = control / 'benchmarks/generax'
    receipt['roots'] = dict(source=str(source), control=str(control), assets=str(assets))
    receipt['helper_sha256'] = {
        'candidate': {name: sha(new_helpers / name) for name in HELPERS},
        'published_control': {name: sha(old_helpers / name) for name in HELPERS},
    }
    for name in HELPERS[1:]:
        check(receipt['helper_sha256']['candidate'][name] ==
              receipt['helper_sha256']['published_control'][name],
              f'Shared static helper differs from published control: {name}')

    # The two static modules are shared only after byte equality is established.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(new_helpers))
    candidate = load_collector('aioi_candidate_input_collector', new_helpers / 'fair_compare.py')
    published = load_collector('aioi_published_input_collector', old_helpers / 'fair_compare.py')
    check(candidate.ROOT == source, 'Candidate collector ROOT is not its natural source export')
    published.ROOT = assets
    check(tuple(candidate.METHODS) == tuple(published.METHODS) == METHODS,
          'Five-method order or membership changed')
    for name in ('conditions_metrics', 'trees'):
        check(Path(sys.modules[name].__file__).resolve() == new_helpers / (name + '.py'),
              f'Unexpected preloaded static helper: {name}')
    receipt['function_sha256'] = {}
    for name in ('datasets', 'command'):
        before = published.function_hash(old_helpers / 'fair_compare.py', name)
        after = candidate.function_hash(new_helpers / 'fair_compare.py', name)
        check(before == after, f'Unexpected change beyond path resolution in {name}()')
        receipt['function_sha256'][name] = dict(candidate=after, published_control=before)

    receipt['suites'] = []
    receipt['original_manifests_and_inventories'] = []
    frozen_documents = {}
    role_checks = 0
    for name, suite_name, old_recipe_name, count, families, model, datatype in SUITES:
        config_path = source / 'benchmarks/candidate_selection_20261026' / suite_name
        reference_path = control / old_recipe_name
        config, reference = read(config_path), read(reference_path)
        contract, original_contract = inference_contract(config), inference_contract(reference)
        check(contract == original_contract, f'{name}: registered inference/cohort contract changed')
        required = dict(methods=list(METHODS), budget_seconds=60, aioi_total_cap=500000,
                        repetitions=1, seed=0, spr_radius=5, aioi_threads=1, aioi_max_rounds=100,
                        substitution_models=[model])
        for field, expected in required.items():
            check(contract[field] == expected, f'{name}: unexpected {field}: {contract[field]!r}')
        for document in (config_path, reference_path):
            frozen_documents[str(document)] = sha(document)
        suite = dict(name=name, candidate_config_path=str(config_path),
                     candidate_config_sha256=sha(config_path), candidate_config=config,
                     published_config_path=str(reference_path),
                     published_config_sha256=sha(reference_path), published_config=reference,
                     inference_contract=contract, datasets=[])
        receipt['suites'].append(suite)
        inventories = []
        for registered in config['sources']:
            directory = registered['directory']
            original_base = (assets / directory).resolve()
            candidate_base = (source / directory).resolve()
            check(candidate_base == original_base,
                  f'{name}: candidate cohort alias does not name the original assets: {directory}')
            manifest = original_base / registered.get('manifest', 'datasets.json')
            inventory = original_base / 'input-sha256.json'
            for document in (manifest, inventory):
                frozen_documents[str(document)] = sha(document)
            inventory_row = dict(suite=name, namespace=registered['namespace'],
                                 source_registration=registered, original_base=str(original_base),
                                 candidate_alias=str(source / directory), manifest_path=str(manifest),
                                 manifest_sha256=sha(manifest), inventory_path=str(inventory),
                                 inventory_sha256=sha(inventory))
            receipt['original_manifests_and_inventories'].append(inventory_row)
            inventories.append((original_base, read(inventory)))

        actual_rows, original_rows = candidate.datasets(config), published.datasets(config)
        check(len(actual_rows) == len(original_rows) == count, f'{name}: input count changed')
        check(len({row['family'] for row in actual_rows}) == families,
              f'{name}: family count changed')
        check(actual_rows == original_rows,
              f'{name}: complete ordered dataset rows differ; no metadata/path normalization is allowed')
        for row, original in zip(actual_rows, original_rows):
            check(row['model'] == model and row.get('datatype', 'dna') == datatype,
                  f'{name}: registered model/datatype changed for {row["id"]}')
            check(set(row['paths']) == set(original['paths']) == set(ROLES),
                  f'{name}: input roles changed for {row["id"]}')
            evidence = dict(id=row['id'], family=row['family'], complete_row=row,
                            complete_row_sha256=value_sha(row), roles={})
            suite['datasets'].append(evidence)
            for role in ROLES:
                path, original_path = Path(row['paths'][role]), Path(original['paths'][role])
                # A verified lexical input link may refer to shared bytes
                # outside the cohort; do not resolve individual input paths.
                matching = []
                for base, saved in inventories:
                    try:
                        relative = str(original_path.relative_to(base))
                    except ValueError:
                        continue
                    if relative in saved:
                        matching.append((base, relative, saved[relative]))
                check(len(matching) == 1, f'{name}: ambiguous/unregistered original role: {original_path}')
                base, relative, expected = matching[0]
                actual_bytes, original_bytes = path.read_bytes(), original_path.read_bytes()
                actual_hash, original_hash = digest_bytes(actual_bytes), digest_bytes(original_bytes)
                check(actual_bytes == original_bytes and actual_hash == original_hash == expected,
                      f'{name}: changed input bytes/hash for {row["id"]}/{role}')
                evidence['roles'][role] = dict(path=str(path), published_path=str(original_path),
                                              sha256=actual_hash, published_sha256=original_hash,
                                              original_inventory_base=str(base),
                                              original_inventory_key=relative,
                                              original_inventory_sha256_value=expected,
                                              bytes=len(actual_bytes))
                role_checks += 1
        suite.update(inputs=count, families=families, complete_ordered_rows_equal=True,
                     role_byte_and_hash_checks=count * len(ROLES),
                     all_ids=[row['id'] for row in actual_rows],
                     all_families=sorted({row['family'] for row in actual_rows}))

    check(role_checks == 570, f'Expected 570 role byte/hash comparisons, observed {role_checks}')
    for path, expected in frozen_documents.items():
        check(sha(path) == expected, f'Original manifest, inventory, or suite changed during proof: {path}')
    receipt.update(status='pass', total_inputs=114, total_role_byte_and_hash_checks=role_checks,
                   methods=list(METHODS), ordered_rows_normalization='none',
                   documentary_config_fields_excluded_from_contract=list(DOCUMENTARY_FIELDS),
                   frozen_document_sha256=frozen_documents,
                   completed_utc=datetime.now(timezone.utc).isoformat())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'control', 'assets', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    check(os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1', 'Use the shared run_serial.py gateway')
    check(not args.output.exists(), 'Output exists; preserve the prior proof')
    check(args.output.parent.is_dir(), 'Output parent must already exist')
    receipt = dict(schema='aioi-input-relocation-equivalence-1', status='incomplete',
                   driver_sha256=sha(Path(__file__)),
                   started_utc=datetime.now(timezone.utc).isoformat())
    try:
        verify(args, receipt)
    except Exception as error:
        receipt.update(status='failed', error_type=type(error).__name__, error=str(error))
        with args.output.open('x') as stream:
            json.dump(receipt, stream, indent=2, allow_nan=False)
            stream.write('\n')
        raise
    with args.output.open('x') as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps(dict(status=receipt['status'], inputs=receipt['total_inputs'],
                          role_byte_and_hash_checks=receipt['total_role_byte_and_hash_checks'],
                          output=str(args.output)), indent=2))


if __name__ == '__main__':
    main()
