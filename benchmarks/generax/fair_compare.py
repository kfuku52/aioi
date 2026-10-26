"""Development-only five-method comparison; immutable, verified execution cache.

No native dependency or model fallback. A cache key identifies inference, not
truth/metrics; reports recompute metrics from verified output trees. Historical
imports are narrow and fail closed. Measurements run serially on macOS or Linux.
"""
import argparse
import ast
import collections
import contextlib
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import re
import shutil
import signal
import statistics
import subprocess
import sys
import time
import uuid

from conditions_metrics import metrics
from trees import parse, summary

ROOT = Path(__file__).resolve().parents[2]
METHODS = ('GeneRax_DL', 'GeneRax_DTL', 'aioi_DL', 'aioi_DTL', 'aioi_DTLX')
AA_MODELS = ('LG+G4+I', 'WAG')
SUBSTITUTION_MODELS = ('JC', *AA_MODELS)
OVERRIDES = dict(OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
ENV = dict(os.environ, **OVERRIDES)


def read(p):
    return json.loads(Path(p).read_text())


def dump(p, v):
    p.write_text(json.dumps(v, indent=2, allow_nan=False) + '\n')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def digest(v):
    return hashlib.sha256(json.dumps(v, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def function_hash(path, name):
    tree = ast.parse(Path(path).read_text())
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    return hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()


def execute(args,folder,deadline):
    # macOS libproc.h: list only children of our time wrapper. Keep that
    # wrapper alive to reap its child and report exact wait4 peak RSS on timeout.
    import ctypes
    lib=ctypes.CDLL('/usr/lib/libproc.dylib')
    lib.proc_listchildpids.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.c_int]
    lib.proc_listchildpids.restype=ctypes.c_int
    assert not folder.exists(),'inspect interrupted run directory';folder.mkdir(parents=True);dump(folder/'command.json',args)
    started=time.perf_counter();expired=False;resource_fallback=False
    process=subprocess.Popen(['/usr/bin/time','-l',*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=ENV,start_new_session=True)
    try:out,err=process.communicate(timeout=max(0,deadline-time.perf_counter()))
    except subprocess.TimeoutExpired:
        expired=True;pids=(ctypes.c_int*64)();lib.proc_listchildpids(process.pid,pids,ctypes.sizeof(pids));killed=0
        for pid in pids:
            if pid<=0:continue
            try:
                if os.getpgid(pid)==process.pid:os.kill(pid,signal.SIGKILL);killed+=1
            except ProcessLookupError:pass
        try:out,err=process.communicate(timeout=1)
        except subprocess.TimeoutExpired:
            resource_fallback=True
            try:os.killpg(process.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            out,err=process.communicate()
    finished=time.perf_counter();(folder/'stdout.log').write_text(out);(folder/'stderr.log').write_text(err)
    r=dict(folder=str(folder),exit_code=process.returncode,status='timeout' if expired else 'success' if process.returncode==0 else 'partial' if process.returncode==6 else 'failed',wall_seconds=finished-started,finished_before_deadline=finished<=deadline,resource_fallback=resource_fallback)
    cpu=re.search(r'([.\d]+)\s+real\s+([.\d]+)\s+user\s+([.\d]+)\s+sys',err)
    if cpu:r['cpu_seconds']=float(cpu[2])+float(cpu[3])
    memory=re.search(r'([0-9]+)\s+maximum resident set size',err)
    r['process_peak_rss_bytes']=int(memory[1]) if memory else None
    return r


def host():
    if platform.system() != 'Darwin':
        raise RuntimeError('Only the validated macOS time -l/libproc monitor is supported')
    execution_env = dict(OVERRIDES)
    for name in ['DYLD_LIBRARY_PATH', 'DYLD_FALLBACK_LIBRARY_PATH', 'DYLD_INSERT_LIBRARIES',
                 'DYLD_FRAMEWORK_PATH', 'LD_LIBRARY_PATH', 'LD_PRELOAD', 'BEAGLE_RESOURCE_LIST',
                 'BEAGLE_PRECISION', 'OMP_DYNAMIC', 'OMP_PROC_BIND', 'OMP_PLACES', 'OMP_THREAD_LIMIT']:
        if name in ENV:
            execution_env[name] = ENV[name]
    return dict(platform=platform.platform(), processor=subprocess.check_output(
        ['/usr/sbin/sysctl', '-n', 'machdep.cpu.brand_string'], text=True).strip(),
        threads=1, environment=execution_env, collector=function_hash(__file__, 'execute'))


def engine(path):
    """Hash executable and non-system libraries, including dynamically loaded BEAGLE.

    System shared-cache libraries are represented by the exact OS fingerprint.
    Reject unresolved dependencies rather than silently omitting them.
    """
    path = path.resolve()
    if not path.is_file():
        return dict(available=False, path=str(path))
    libs = set()
    for directory in [path.parent / 'lib', path.parent.parent / 'lib']:
        if directory.is_dir():
            libs.update(p.resolve() for p in directory.glob('libhmsbeagle*') if p.is_file())
    pending = [path, *sorted(libs)]
    visited = set()
    while pending:
        p = pending.pop()
        if p in visited:
            continue
        visited.add(p)
        linked = subprocess.check_output(['/usr/bin/otool', '-L', str(p)], text=True)
        for line in linked.splitlines()[1:]:
            name = line.strip().split(' (compatibility')[0]
            if name.startswith(('/usr/lib/', '/System/Library/')):
                continue
            if name.startswith('@rpath/'):
                candidates = [p.parent / name[7:], path.parent / 'lib' / name[7:],
                              path.parent.parent / 'lib' / name[7:]]
            elif name.startswith('@loader_path/'):
                candidates = [p.parent / name[13:]]
            elif name.startswith('@executable_path/'):
                candidates = [path.parent / name[17:]]
            else:
                candidates = [Path(name)]
            found = next((v.resolve() for v in candidates if v.is_file()), None)
            if found is None:
                raise RuntimeError(f'Unresolved dependency: {p}: {name}')
            if found != path:
                libs.add(found)
                pending.append(found)
    return dict(available=True, path=str(path), executable_sha256=sha(path),
                libraries={str(p): sha(p) for p in sorted(libs)})


def relocated(p, base):
    """Relocate historical names while preserving verified cohort file links."""
    p = Path(p)
    base = Path(base).resolve()

    def current_cohort(path):
        try:
            return base / path.relative_to(base)
        except ValueError:
            pass
        # Resolve only a cohort-directory alias. Keep the remaining lexical
        # tail, whose file or directory links are checked against saved hashes.
        for prefix in (path, *path.parents):
            if prefix.resolve() == base:
                return base / path.relative_to(prefix)
        return None

    if p.is_absolute():
        current = current_cohort(p)
        if current is not None:
            return current
    marker = '/benchmarks/results/'
    if marker in str(p):
        p = ROOT / 'benchmarks/results' / str(p).rsplit(marker, 1)[1]
    p = p if p.is_absolute() else base / p
    current = current_cohort(p)
    return p if current is None else current


def datasets(recipe):
    allowed = recipe.get('substitution_models', ['JC'])
    if not allowed or any(m not in SUBSTITUTION_MODELS for m in allowed):
        raise ValueError('Unsupported registered substitution-model scope')
    rows = []
    for source in recipe['sources']:
        base = (ROOT / source['directory']).resolve()
        manifest = source.get('manifest', 'datasets.json')
        if Path(manifest).name != manifest or not manifest.endswith('.json'):
            raise ValueError('Dataset manifest must be a JSON filename in its source directory')
        data = read(base / manifest)
        if source['select'] == 'DL-first-four-families':
            families = sorted({d['family'] for d in data if d.get('regime') == 'DL'})[:4]
            data = [d for d in data if d['family'] in families]
        elif source['select'] != 'all':
            raise ValueError('Unknown selection policy')
        if 'dataset_ids' in source:
            ids = set(source['dataset_ids'])
            data = [d for d in data if d['id'] in ids]
            if {d['id'] for d in data} != ids:
                raise ValueError('Requested dataset not present in source')
        saved = read(base / 'input-sha256.json')
        for original in data:
            d = dict(original)
            folder = relocated(d['directory'], base)
            paths = dict(species=folder / 'species.nwk', mapping=folder / 'mapping.tsv',
                         initial=relocated(d['initial'], base), alignment=relocated(d['alignment'], base),
                         truth=relocated(d.get('truth', folder / 'truth.nwk'), base))
            for p in paths.values():
                relative = str(p.relative_to(base))
                if sha(p) != saved[relative]:
                    raise ValueError(f'Input mutation: {p}')
            mapping = [line.split() for line in paths['mapping'].read_text().splitlines()[1:] if line.strip()]
            if not mapping or any(len(v) != 2 for v in mapping):
                raise ValueError('Expected gene/species TSV with header')
            # Both formats are derived from the same map, without touching frozen data.
            d.update(id=source['namespace'] + ':' + d['id'], original_id=d['id'],
                     family=source['namespace'] + ':' + d['family'], paths={k: str(v) for k, v in paths.items()},
                     suite=d.get('suite', d.get('regime')), model=d.get('model', 'JC'),
                     species=len(summary(parse(paths['species'].read_text()))[0]),
                     mapping_link=''.join(f'{g} {s}\n' for g, s in mapping),
                     eta_true=d.get('eta_true', 0 if d.get('regime') == 'DL' else None))
            if d['model'] not in allowed:
                raise ValueError('Substitution model outside registered suite; no substitution fallback')
            datatype = d.get('datatype', 'dna')
            if datatype != ('aa' if d['model'] in AA_MODELS else 'dna'):
                raise ValueError('Registered datatype and substitution model disagree')
            rows.append(d)
    if len({d['id'] for d in rows}) != len(rows):
        raise ValueError('Duplicate dataset identifiers')
    return rows


def command(d, method, binary, cfg, folder):
    model = method.split('_', 1)[1]
    p = d['paths']
    if method.startswith('aioi'):
        args = [str(binary), 'infer', '--species-tree', p['species'], '--gene-tree', p['initial'],
                '--alignment', p['alignment'], '--mapping', p['mapping'], '--datatype', d.get('datatype', 'dna'), '--model', d.get('model', 'JC'),
                '--parameter-mode', 'ml', '--reconciliation', model]
        if model == 'DTLX':
            args += ['--x-rate', 'auto']
        args += ['--root-search', 'all', '--root-support', 'off', '--topology-moves', 'spr',
                 '--spr-radius', str(cfg['spr_radius']), '--candidate-refinements', '24',
                 '--max-evaluations', str(cfg['aioi_total_cap'] - 29), '--max-rounds', str(cfg.get('aioi_max_rounds', 100)),
                 '--threads', '1', '--seed', str(cfg['seed']), '--prefix', str(folder / 'aioi')]
        if 'progress_interval_seconds' in cfg:
            args += ['--progress-log', str(folder / 'progress.jsonl'),
                     '--progress-interval', str(cfg['progress_interval_seconds'])]
        return args
    return [str(binary), '--families', str(folder / 'families.txt'), '--species-tree', p['species'],
            '--strategy', 'SPR', '--rec-model', 'Undated' + model, '--prefix', str(folder / 'generax'),
            '--seed', str(cfg['seed']), '--max-spr-radius', str(cfg['spr_radius']),
            '--dup-rate', '0.1', '--loss-rate', '0.2', '--transfer-rate', '0.1', '--do-not-reconcile']


def families_text(d, mapping):
    return '[FAMILIES]\n- family\n' + f"starting_gene_tree = {d['paths']['initial']}\nalignment = {d['paths']['alignment']}\nmapping = {mapping}\nsubst_model = {d.get('model', 'JC')}\n"


def generax_trees(d, cfg):
    adapter = cfg.get('generax_newick_adapter')
    if adapter is None:
        return {}
    from generax_newick import IDENTIFIER, safe_unquote
    if adapter != IDENTIFIER:
        raise ValueError('Unsupported registered GeneRax Newick adapter')
    derived = {}
    for role in ('species', 'initial'):
        original = Path(d['paths'][role]).read_text()
        converted = safe_unquote(original)
        if converted != original:
            derived[role] = converted
    return derived


def identity(d, method, binary, cfg, machine, rep):
    """Truth, dataset aliases and analysis code are intentionally outside run keys."""
    folder = Path('/OUTPUT')
    args = command(d, method, Path('/ENGINE'), cfg, folder)
    for i, value in enumerate(args):
        for name, path in d['paths'].items():
            if name != 'truth' and value == path:
                args[i] = '/INPUT/' + name
    value = dict(schema='aioi-fair-execution-1', method=method, repetition=rep,
                executable=binary['executable_sha256'], libraries=sorted(binary['libraries'].values()),
                inputs={k: sha(p) for k, p in d['paths'].items() if k != 'truth'},
                mapping_link_sha256=hashlib.sha256(d['mapping_link'].encode()).hexdigest() if method.startswith('GeneRax') else None,
                argv=args, budget_seconds=cfg['budget_seconds'], host=json.loads(json.dumps(machine)), timing_epoch=cfg['timing_epoch'])
    if method.startswith('GeneRax'):
        normalized = dict(d, paths={name: '/INPUT/' + name for name in d['paths']})
        value['families_config'] = families_text(normalized, '/INPUT/mapping.link')
        derived = generax_trees(d, cfg)
        if derived:
            value['input_derivation'] = dict(
                adapter=cfg['generax_newick_adapter'],
                source_sha256=sha(Path(__file__).with_name('generax_newick.py')),
                original_inputs={name: value['inputs'][name] for name in derived})
            for name, text in derived.items():
                value['inputs'][name] = hashlib.sha256(text.encode()).hexdigest()
    if 'shared_parallel_scope' in cfg:
        value['shared_parallel_scope'] = json.loads(json.dumps(cfg['shared_parallel_scope'], allow_nan=False))
    return value


def inventory(folder):
    return {str(p.relative_to(folder)): sha(p) for p in sorted(folder.rglob('*'))
            if p.is_file() and p != folder / 'cache-entry.json'}


def seal(folder, key, measurement, provenance):
    dump(folder / 'cache-entry.json', dict(identity=key, key=digest(key), measurement=measurement,
                                          provenance=provenance, files=inventory(folder)))


def cached(folder, key):
    entry = read(folder / 'cache-entry.json')
    if entry['key'] != digest(key) or entry['identity'] != key:
        raise ValueError('Cache identity mismatch')
    if inventory(folder) != entry['files']:
        raise ValueError('Cache output missing, added or mutated')
    return entry


def prior_config_cache_import(d, key, folder, cfg):
    """Upgrade this study's early keys only after verifying the exact config bytes.

    Never change the original entry. The new key adds the generated file body;
    normalized arguments, engine, input, collector and host must already agree.
    """
    if 'families_config' not in key:
        return False
    previous = dict(key)
    del previous['families_config']
    old = folder.parent / digest(previous)
    if not old.exists():
        return False
    entry = cached(old, previous)
    args = read(old / 'command.json')
    family_arg = args[args.index('--families') + 1]
    text = (old / 'input-config/families.txt').read_text()
    map_line = re.search(r'^mapping = (.*)$', text, re.MULTILINE)
    if not map_line or text != families_text(d, map_line[1]) or (old / 'input-config/mapping.link').read_text() != d['mapping_link']:
        return False
    expected = command(d, key['method'], Path(args[0]), cfg, old)
    expected[expected.index('--families') + 1] = family_arg
    if args != expected:
        return False
    shutil.copytree(old, folder)
    seal(folder, key, entry['measurement'], dict(kind='verified-cache-import', source=str(old), prior_provenance=entry['provenance']))
    return True


def legacy_import(d, key, folder, cfg, machine):
    """Only audited inside equal-work DTLX, repetition 0, exact recorded settings."""
    if not (key['method'] == 'aioi_DTLX' and key['repetition'] == 0 and
            d['id'].startswith('inside:') and cfg['timing_epoch'] == 'recorded-host-v1'):
        return False
    base = ROOT / 'benchmarks/results/inside-reuse-heldout'
    protocol = read(base / 'protocol.json')
    if (protocol['host'] != machine['platform'] or protocol['processor'] != machine['processor'] or
            machine['environment'] != OVERRIDES or
            function_hash(ROOT / 'benchmarks/generax/inside_reuse_study.py', 'execute') != machine['collector'] or
            cfg['budget_seconds'] != protocol['design']['process_watchdog_seconds'] or
            cfg['aioi_total_cap'] != protocol['design']['equal_total_evaluations']):
        return False
    hashes = protocol['binary_sha256']
    if key['executable'] != hashes['build-inside-reuse/aioi']:
        return False
    oldlibs = {h for p, h in hashes.items() if p.startswith('build-inside-reuse/lib/')}
    if set(key['libraries']) != oldlibs:
        return False
    old = base / 'equal-work' / d['original_id'] / 'reuse'
    args = read(old / 'command.json')
    expected = command(d, 'aioi_DTLX', Path(args[0]), cfg, old)
    if args != expected:
        return False
    saved = read(base / 'result-sha256.json')
    # Verify every archived output in the selected run, not just its final tree.
    for p in old.rglob('*'):
        if p.is_file() and sha(p) != saved[str(p.relative_to(base))]:
            raise ValueError(f'Historical output mutation: {p}')
    raw = read(old / 'result.json')
    if raw['total_cap'] != cfg['aioi_total_cap'] or raw['resource_fallback']:
        return False
    shutil.copytree(old, folder)
    measurement = {k: raw[k] for k in ['exit_code', 'status', 'wall_seconds', 'finished_before_deadline',
                                      'resource_fallback', 'cpu_seconds', 'process_peak_rss_bytes']}
    seal(folder, key, measurement, dict(kind='historical-import', source=str(old),
         protocol_sha256=sha(base / 'protocol.json'), output_manifest_sha256=sha(base / 'result-sha256.json'),
         note='Same recorded OS/CPU/one-thread environment and identical collector/command; historical timing, not contemporaneous.'))
    return True


def external_aa_model(folder, substitution_model):
    """Check the last saved empirical model, beyond the requested config text."""
    if substitution_model not in AA_MODELS:
        raise ValueError('Unsupported registered AA model')
    checkpoints = list(folder.glob('generax/gene_optimization_*/checkpoints/family'))
    if not checkpoints:
        raise ValueError('Missing GeneRax saved AA model')
    checkpoint = max(checkpoints, key=lambda p: int(p.parent.parent.name.rsplit('_', 1)[1]))
    lines = checkpoint.read_text().splitlines()
    if len(lines) < 2:
        raise ValueError('Incomplete GeneRax saved AA model')
    model = lines[1]
    expected_complex = substitution_model == 'LG+G4+I'
    if (model.split('+', 1)[0] != ('LG' if expected_complex else 'WAG') or
            (expected_complex and ('+G4m{' not in model or not re.search(r'\+I[UO]?\{', model))) or
            (not expected_complex and ('+G' in model or '+I' in model))):
        raise ValueError('GeneRax saved AA model violates registered contract')
    return model


def outputs(folder, method, cfg, substitution_model='JC'):
    """Validate method identity and budget before making any result eligible."""
    path = folder / 'aioi.gene_tree.nwk' if method.startswith('aioi') else folder / 'generax/results/family/geneTree.newick'
    if not path.is_file():
        raise ValueError('Missing emitted final tree')
    value = dict(tree_path=str(path), tree_sha256=sha(path), eta=None, objective=None)
    if method.startswith('aioi'):
        r = read(folder / 'aioi.run.json')
        m, s = r['model'], r['search']
        if not (m.get('datatype', 'dna') == ('aa' if substitution_model in AA_MODELS else 'dna') and
                m['reconciliation'] == method.split('_')[1] and m['substitution'] == substitution_model and
                m['parameter_mode'] == 'ml' and m['criterion'] == 'ml' and m['x_penalty'] == 0 and
                r['runtime']['threads'] == 1 and r['msc_eta'] is None and r['local_msc'] is None and
                s['final_verification_evaluations'] == 1):
            raise ValueError('Native output violates method contract')
        count = s['evaluations'] + s['final_verification_evaluations'] + (r['parameter_diagnostics'] or {}).get('diagnostic_evaluations', 0)
        if count > cfg['aioi_total_cap']:
            raise ValueError('Native total allowance exceeded')
        value.update(eta=m['eta'], objective=r['scores']['objective_value'], counted_evaluations=count,
                     stop_reason=s['stop_reason'], estimated_parameters=m)
    else:
        config = (folder / 'input-config/families.txt').read_text()
        if re.findall(r'^subst_model = (.+)$', config, re.MULTILINE) != [substitution_model]:
            raise ValueError('GeneRax substitution model violates registered contract')
        log = (folder / 'stdout.log').read_text()
        if 'GeneRax 2.1.3' not in log or 'compiled without MPI' not in log + (folder / 'stderr.log').read_text():
            raise ValueError('Expected audited single-process GeneRax 2.1.3')
        if not (f"Reconciliation model: Undated{method.split('_')[1]}" in log and
                'Infer ML reconciliation: OFF' in log and 'Enforcing gene tree root: OFF' in log):
            raise ValueError('GeneRax output violates model/ML/root contract')
        stats = folder / 'generax/results/family/stats.txt'
        if not stats.is_file():
            raise ValueError('Missing GeneRax final statistics')
        value['external_stats'] = stats.read_text()
        rates = re.search(r'Reconciliation rates = (.*)', value['external_stats'])
        if not rates or len(rates[1].split()) != (2 if method == 'GeneRax_DL' else 3):
            raise ValueError('GeneRax final rate dimensions do not match model')
        if substitution_model in AA_MODELS:
            value['external_substitution_model'] = external_aa_model(folder, substitution_model)
    return value


def row(d, method, rep, folder, entry, cfg, reuse):
    m = entry['measurement']
    r = dict(dataset=d['id'], family=d['family'], suite=d['suite'], sites=d['sites'], genes=d['genes'],
             species=d['species'], method=method, repetition=rep, reused=reuse, key=entry['key'],
             provenance=entry['provenance'], **m, metrics=None, eta=None, eta_absolute_error=None)
    # A late output is never an incumbent. Partial exit 6 is explicit, never success.
    eligible = m['status'] in ('success', 'partial') and m['finished_before_deadline']
    if not m['finished_before_deadline'] and m['status'] in ('success', 'partial'):
        r['status'] = 'late-output'
    if eligible:
        try:
            r.update(outputs(folder, method, cfg, d.get('model', 'JC')))
            r['metrics'] = metrics(parse(Path(d['paths']['truth']).read_text()), parse(Path(r['tree_path']).read_text()))
            if method == 'aioi_DTLX' and d['eta_true'] is not None:
                r['eta_absolute_error'] = abs(r['eta'] - d['eta_true'])
        except (ValueError, KeyError, AssertionError, OSError, IndexError) as error:
            r.update(status='output-error', error=str(error), metrics=None)
    return r


@contextlib.contextmanager
def cache_lock(base):
    base.mkdir(parents=True, exist_ok=True)
    p = base / 'writer.lock'
    fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        os.write(fd, json.dumps(dict(pid=os.getpid(), started=time.time())).encode())
        os.close(fd)
        yield
    finally:
        p.unlink()


def aggregate(rows, data):
    """Equal family weighting; repeats/prefixes never create biological replication."""
    families = {d['id']: d['family'] for d in data}
    available = {(r['dataset'], r['repetition'], r['method']): r for r in rows if r['metrics'] is not None}
    common = {(d, rep) for d, rep, _ in available if all((d, rep, m) in available for m in METHODS)}
    complete = {(d, rep) for d, rep in common if all(available[d, rep, m]['status'] == 'success' for m in METHODS)}

    def family_values(method, pairs, field):
        values = collections.defaultdict(list)
        for d, rep in sorted(pairs):
            r = available[d, rep, method]
            v = r['metrics'].get(field) if field in r['metrics'] else r.get(field)
            if v is not None:
                values[families[d]].append(v)
        return {f: statistics.mean(v) for f, v in values.items()}

    methods = []
    for method in METHODS:
        selected = [r for r in rows if r['method'] == method]
        r = dict(method=method, runs=len(selected), statuses=dict(collections.Counter(x['status'] for x in selected)),
                 reused=sum(x['reused'] for x in selected), imported=sum(x.get('provenance', {}).get('kind') == 'historical-import' for x in selected),
                 eligible=sum(x['metrics'] is not None for x in selected), common_pairs=len(common), complete_pairs=len(complete))
        for field in ['unrooted_rf_normalized', 'quartet_error', 'root_correct', 'wall_seconds', 'process_peak_rss_bytes', 'eta_absolute_error']:
            v = family_values(method, common, field)
            r[field] = statistics.mean(v.values()) if v else None
        v = family_values(method, complete, 'unrooted_rf_normalized')
        r['complete_only_rf'] = statistics.mean(v.values()) if v else None
        methods.append(r)
    comparisons = []
    for first, second in [('aioi_DL', 'GeneRax_DL'), ('aioi_DTL', 'GeneRax_DTL'), ('aioi_DTLX', 'aioi_DTL')]:
        a = family_values(first, common, 'unrooted_rf_normalized')
        b = family_values(second, common, 'unrooted_rf_normalized')
        differences = [a[f] - b[f] for f in sorted(a.keys() & b.keys())]
        rng = random.Random(2026101301)
        draws = sorted(statistics.mean(rng.choices(differences, k=len(differences))) for _ in range(5000)) if differences else []
        comparisons.append(dict(first=first, second=second, families=len(differences),
                                rf_delta=statistics.mean(differences) if differences else None,
                                exploratory_95_ci=[draws[124], draws[4874]] if draws else None))
    return dict(methods=methods, comparisons=comparisons, datasets=len(data), families=len(set(families.values())),
                common_pairs=len(common), complete_pairs=len(complete),
                common_pair_ids=sorted([list(v) for v in common]),
                strata={suite: aggregate([r for r in rows if r['suite'] == suite], [d for d in data if d['suite'] == suite])
                        for suite in sorted({d['suite'] for d in data})} if len({d['suite'] for d in data}) > 1 else {})


def render(cfg, result, session):
    def number(v):
        return '—' if v is None else f'{v:.4f}'
    models = cfg.get('substitution_models', ['JC'])
    datatype = 'DNA' if models == ['JC'] else 'AA' if all(m in AA_MODELS for m in models) else 'DNA/AA'
    model_text = datatype + ' ' + ', '.join(models)
    initial = cfg.get('initial_tree_description', 'NJ初期木' if models == ['JC'] else '登録済み初期木')
    lines = ['# 5手法の共通比較', '', f"{result['datasets']}入力 / {result['families']}独立family。各入力 {cfg['budget_seconds']:g}秒上限、CPU 1 worker。",
             '同じ種樹・配列・対応表・'+initial+'、'+model_text+'、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。',
             f"aioiは全尤度計算の上限{cfg['aioi_total_cap']}（探索は29回分を予約）、{cfg.get('aioi_max_rounds', 100)} rounds/K24。GeneRaxは固有の停止規則。",
             '共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。', '',
             'GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。', '',
             f"5手法の出力が揃った共通組 {result['common_pairs']}、全手法successの組 {result['complete_pairs']}。",
             '平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。', '',
             '| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |',
             '|---|---:|---:|---:|---:|---:|---:|---:|']
    for r in result['methods']:
        s = r['statuses']; other = r['runs'] - s.get('success', 0) - s.get('partial', 0)
        lines.append(f"| {r['method']} | {s.get('success',0)} / {s.get('partial',0)} / {other} | {r['reused']} ({r['imported']}) | {number(r['unrooted_rf_normalized'])} | {number(r['quartet_error'])} | {number(r['wall_seconds'])} | {number(r['process_peak_rss_bytes']/2**20 if r['process_peak_rss_bytes'] is not None else None)} | {number(r['eta_absolute_error'])} |")
    lines += ['', '各条件の共通組RF（全体と同じfamily重み）:', '', '| 条件 | 共通組 | ' + ' | '.join(METHODS) + ' |', '|---|---:|' + '---:|' * 5]
    for name, v in result['strata'].items():
        lines.append(f"| {name} | {v['common_pairs']} | " + ' | '.join(number(r['unrooted_rf_normalized']) for r in v['methods']) + ' |')
    lines += ['', '対応付きRF差（左−右、family bootstrap探索的95%区間、5000再標本、多重比較補正なし）:', '']
    for v in result['comparisons']:
        ci = v['exploratory_95_ci']
        lines.append(f"- {v['first']} − {v['second']}: {number(v['rf_delta'])}, " + (f"[{number(ci[0])}, {number(ci[1])}]" if ci else '—') + f" ({v['families']} families)")
    lines += ['', '入力suite: ' + cfg.get('description', '事前指定した入力cohort。精度で選択しない。'),
              f"測定は各入力{cfg['repetitions']}反復。共通組は入力×反復の数であり、独立family数とは異なる。",
              '転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。',
              'ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。',
              '終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。',
              '時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。',
              '旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。',
              '旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。',
              '実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。',
              'JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。', '',
              f'保存session: `{session}`', '']
    return '\n'.join(lines)


def main():
    if platform.system() == 'Linux':
        from fair_compare_linux import install
        install(globals())
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--suite', type=Path, default=ROOT / 'benchmarks/generax/fair_suite.json')
    p.add_argument('--aioi', type=Path, required=True, help='Explicit measured binary; never silently select a historical build')
    p.add_argument('--generax', type=Path, default=ROOT / '.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax')
    p.add_argument('--cache', type=Path, default=ROOT / 'benchmarks/results/fair-cache')
    p.add_argument('--directory', type=Path, default=ROOT / 'benchmarks/results/fair-current')
    p.add_argument('--budget-seconds', type=float)
    p.add_argument('--aioi-total-cap', type=int)
    p.add_argument('--repetitions', type=int)
    p.add_argument('--timing-epoch')
    p.add_argument('--report-only', action='store_true', help='Display missing methods without starting inference')
    p.add_argument('--no-import', action='store_true')
    o = p.parse_args()
    cfg = read(o.suite)
    selected_methods = cfg.get('methods', METHODS)
    if not selected_methods or len(set(selected_methods)) != len(selected_methods) or any(m not in METHODS for m in selected_methods):
        p.error('Registered methods must be a nonempty unique subset of the five methods')
    for field in ['budget_seconds', 'aioi_total_cap', 'repetitions', 'timing_epoch']:
        if getattr(o, field) is not None:
            cfg[field] = getattr(o, field)
    if not math.isfinite(cfg['budget_seconds']) or cfg['budget_seconds'] <= 0 or cfg['aioi_total_cap'] <= 29 or cfg['repetitions'] < 1:
        p.error('Positive finite budget, cap >29 and repetitions >=1 required')
    if type(cfg.get('aioi_max_rounds', 100)) is not int or cfg.get('aioi_max_rounds', 100) < 1:
        p.error('aioi_max_rounds must be a positive integer')
    if 'progress_interval_seconds' in cfg and (type(cfg['progress_interval_seconds']) not in (int, float) or not math.isfinite(cfg['progress_interval_seconds']) or cfg['progress_interval_seconds'] <= 0):
        p.error('progress_interval_seconds must be positive and finite')
    machine = host()
    engines = dict(aioi=engine(o.aioi), GeneRax=engine(o.generax))
    data = datasets(cfg)
    base, cache = o.directory.resolve(), o.cache.resolve()
    session = base / 'sessions' / (time.strftime('%Y%m%dT%H%M%S') + '-' + uuid.uuid4().hex[:8])
    session.mkdir(parents=True)
    protocol = dict(config=cfg, host=machine, engines=engines, datasets=data, source_sha256=sha(__file__),
                    analysis_sha256={name: sha(ROOT / 'benchmarks/generax' / name) for name in ['conditions_metrics.py', 'trees.py']},
                    wall_protocol='Single process, common deadline; convergence allowed; no extraction from killed/late runs',
                    reuse='Exact execution key and complete output checksum inventory. Analysis/true tree excluded from inference identity.',
                    input_selection=cfg.get('admission', cfg.get('description', 'Prespecified source selection; no outcome selection')))
    if cfg.get('generax_newick_adapter') is not None:
        protocol['adapter_sha256'] = sha(Path(__file__).with_name('generax_newick.py'))
    dump(session / 'protocol.json', protocol)
    shutil.copy(__file__, session / 'fair_compare.py')
    rows = []
    with cache_lock(cache):
        for rep in range(cfg['repetitions']):
            for index, d in enumerate(data):
                offset = (index + rep) % 5
                order = [m for m in METHODS[offset:] + METHODS[:offset] if m in selected_methods]
                for method in order:
                    binary = engines[method.split('_')[0]]
                    r = dict(dataset=d['id'], family=d['family'], suite=d['suite'], sites=d['sites'], genes=d['genes'], species=d['species'],
                             method=method, repetition=rep, reused=False, metrics=None, eta=None, eta_absolute_error=None)
                    if not binary['available']:
                        r.update(status='unavailable', error='Executable missing: ' + binary['path'])
                    else:
                        key = identity(d, method, binary, cfg, machine, rep)
                        folder = cache / 'runs' / digest(key)
                        reused = folder.exists()
                        try:
                            if reused:
                                entry = cached(folder, key)
                            elif o.report_only:
                                r.update(status='missing', key=digest(key))
                                entry = None
                            else:
                                imported = not o.no_import and (prior_config_cache_import(d, key, folder, cfg) or legacy_import(d, key, folder, cfg, machine))
                                if not imported:
                                    args = command(d, method, Path(binary['path']), cfg, folder)
                                    # execute creates the immutable folder; GeneRax needs its config first.
                                    if method.startswith('GeneRax'):
                                        # A separate input directory is fully prepared outside timed inference.
                                        inputs = cache / 'inputs' / digest(key)
                                        inputs.mkdir(parents=True, exist_ok=True)
                                        (inputs / 'mapping.link').write_text(d['mapping_link'])
                                        effective = dict(d, paths=dict(d['paths']))
                                        for role, text in generax_trees(d, cfg).items():
                                            derived = inputs / (role + '.nwk')
                                            derived.write_text(text)
                                            effective['paths'][role] = str(derived)
                                        text = families_text(effective, inputs / 'mapping.link')
                                        (inputs / 'families.txt').write_text(text)
                                        args = command(effective, method, Path(binary['path']), cfg, folder)
                                        args[args.index('--families') + 1] = str(inputs / 'families.txt')
                                    measurement = execute(args, folder, time.perf_counter() + cfg['budget_seconds'])
                                    if method.startswith('GeneRax'):
                                        if measurement['status'] == 'partial':
                                            measurement['status'] = 'failed'
                                        shutil.copytree(inputs, folder / 'input-config')
                                    seal(folder, key, measurement, dict(kind='measured', timestamp=time.strftime('%Y-%m-%dT%H:%M:%S%z'), session=str(session)))
                                entry = cached(folder, key)
                                reused = imported
                            if entry is not None:
                                r = row(d, method, rep, folder, entry, cfg, reused)
                        except (ValueError, KeyError, OSError) as exc:
                            r.update(status='cache-error', error=str(exc), key=digest(key))
                    rows.append(r)
                    dump(session / 'results.json', rows)
                    print(json.dumps(dict(dataset=d['id'], method=method, repetition=rep, status=r['status'], reused=r['reused'])), flush=True)
    # Changes during a long run must not quietly become a valid final report.
    if engine(o.aioi) != engines['aioi'] or engine(o.generax) != engines['GeneRax']:
        raise RuntimeError('Executable/library changed during measurement; inspect session')
    if cfg.get('generax_newick_adapter') is not None and sha(Path(__file__).with_name('generax_newick.py')) != protocol['adapter_sha256']:
        raise RuntimeError('GeneRax Newick adapter changed during measurement')
    datasets(cfg)  # Recheck frozen source inputs.
    result = aggregate(rows, data)
    dump(session / 'summary.json', result)
    (session / 'comparison.md').write_text(render(cfg, result, session))
    fields = ['dataset', 'family', 'suite', 'method', 'repetition', 'status', 'reused', 'key', 'wall_seconds', 'process_peak_rss_bytes', 'eta', 'eta_absolute_error', 'rf']
    with (session / 'results.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            v = {k: r.get(k) for k in fields}
            v['rf'] = r['metrics']['unrooted_rf_normalized'] if r['metrics'] else None
            writer.writerow(v)
    for name in ['protocol.json', 'results.json', 'results.csv', 'summary.json', 'comparison.md']:
        shutil.copy(session / name, base / name)
    dump(base / 'latest.json', dict(session=str(session), protocol_sha256=sha(session / 'protocol.json')))
    print(json.dumps(dict(report=str(base / 'comparison.md'), runs=len(rows), reused=sum(r['reused'] for r in rows), statuses=dict(collections.Counter(r['status'] for r in rows)))))


if __name__ == '__main__':
    main()
