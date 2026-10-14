"""Independent post-measurement audit; never run beside timed processes."""
import collections, hashlib, json, re, sys, tarfile, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import dendropy, jsonschema
from dendropy.calculate import treecompare
from fair_compare import read,dump,sha
from ml_gradient_study import frozen,command

base=ROOT/'benchmarks/results/ml-gradient-heldout';frozen(base);checks=collections.Counter()
protocol=read(base/'protocol.json')
with tarfile.open(base/'source-snapshot.tar.gz') as archive:
    for member in archive.getmembers():
        if member.isfile():assert hashlib.sha256(archive.extractfile(member).read()).hexdigest()==protocol['source_sha256'][member.name];checks['source_snapshot']+=1
orig=ROOT/'aioi_codex_spec_v0.3.0'
for name,h in read(orig/'manifest_sha256.json')['files'].items():assert sha(orig/name)==h;checks['original_manifest']+=1
with zipfile.ZipFile(ROOT/'aioi_codex_spec_v0.3.0.zip') as archive:
    for name in archive.namelist():
        if not name.endswith('/'):assert archive.read(name)==(orig/Path(name).relative_to('aioi_codex_spec_v0.3.0')).read_bytes();checks['original_zip']+=1
data={d['id']:d for d in read(base/'five-datasets.json')};large={d['id']:d for d in read(base/'large-cases.json')}
old=set()
for previous in [ROOT/'benchmarks/results/full-ml-heldout',Path('/opt/benchmark/user/repos/aioi/benchmarks/results/recipient-nni-heldout')]:
    for d in read(previous/'five-datasets.json'):old.add(sha(Path(d['alignment'])))
assert len(data)==112 and len({d['family'] for d in data.values()})==20
for d in data.values():assert sha(Path(d['alignment'])) not in old;checks['unused_alignment_inputs']+=1
for d in large.values():
    p=Path(d['directory']);mapping=dict(x.split() for x in (p/'mapping.tsv').read_text().splitlines()[1:])
    assert mapping=={f'g{i}':f'S{7*i%1000}' for i in range(1000)};checks['modulo7_cases']+=1
rows=read(base/'paired-results.json')+read(base/'large-results.json');assert len(rows)==336+15
schema=read(ROOT/'schemas/run.schema.json')
for r in rows:
    folder=Path(r['folder']);inv=read(folder/'output-sha256.json')
    assert set(inv)=={str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file() and p.name!='output-sha256.json'}
    for n,h in inv.items():assert sha(folder/n)==h
    checks['native_inventories']+=1
    expected=command((large if r['family'] is None else data)[r['dataset']],r['method'],r['total_cap'],folder,r['family'] is None)
    assert read(folder/'command.json')==expected;checks['actual_full_ML_commands']+=1
    rss=re.search(r'([0-9]+)\s+maximum resident set size',(folder/'stderr.log').read_text());assert rss and int(rss[1])==r['process_peak_rss_bytes']
    checks['exact_RSS']+=1
    if not r['returned_verified']:
        assert not r['converged'] and 'metrics' not in r;checks['no_fabricated_missing_accuracy']+=1;continue
    v=read(folder/'aioi.run.json');jsonschema.validate(v,schema)
    total=v['search']['evaluations']+1+(v['parameter_diagnostics'] or {}).get('diagnostic_evaluations',0)
    assert total==r['total_counted']<=r['total_cap'] and v['scores']['feasible'] and r['finished_before_deadline']
    assert r['converged']==(r['exit_code']==0 and v['search']['stop_reason']=='no-improving-tested-move')
    assert v['model']['criterion']=='ml' and v['model']['reconciliation']=='DTLX'
    checks['schema_actual_counts_convergence']+=1
    if r['method']=='analytic':assert v['parameter_diagnostics']['analytic_rate_optimizer']
    if r['family'] is not None:
        ns=dendropy.TaxonNamespace();a=dendropy.Tree.get(path=data[r['dataset']]['truth'],schema='newick',taxon_namespace=ns,rooting='force-unrooted');b=dendropy.Tree.get(path=str(folder/'aioi.gene_tree.nwk'),schema='newick',taxon_namespace=ns,rooting='force-unrooted')
        a.encode_bipartitions();b.encode_bipartitions();rf=treecompare.symmetric_difference(a,b)/(2*(len(ns)-3))
        assert abs(rf-r['metrics']['unrooted_rf_normalized'])<1e-12;checks['independent_DendroPy_RF']+=1
diagnosis=ROOT/'benchmarks/results/ml-gradient-diagnosis-v2'
for n,h in read(diagnosis/'inventory.json').items():assert sha(diagnosis/n)==h;checks['diagnosis_inventory']+=1
for r in read(diagnosis/'results.json'):
    assert r['status']=='success' and r['fit']['branches_complete'] and r['fit']['all_root_fits_complete'];checks['stationary_fixed_topology_fits']+=1
    source=r['command'][4];ns=dendropy.TaxonNamespace()
    a=dendropy.Tree.get(path=source,schema='newick',taxon_namespace=ns,rooting='force-unrooted');b=dendropy.Tree.get(path=str(Path(r['folder'])/'fit.nwk'),schema='newick',taxon_namespace=ns,rooting='force-unrooted');a.encode_bipartitions();b.encode_bipartitions()
    assert treecompare.symmetric_difference(a,b)==0;checks['diagnosis_preserved_topology']+=1
for location in [ROOT/'benchmarks/results/full-ml-heldout',ROOT/'benchmarks/results/full-ml-root-agreement']:
    for n,h in read(location/'inventory.json').items():assert sha(location/n)==h;checks['previous_evidence_preserved']+=1
dump(ROOT/'docs/validation/ml-gradient-independent-verification.json',dict(checks=dict(checks),success=True))
print(dict(checks),flush=True)
