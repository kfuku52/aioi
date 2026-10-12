"""Fresh dense CLI / SciPy / DendroPy replays and preservation audits."""
import hashlib
import json
import math
import subprocess
import sys
import zipfile
from pathlib import Path

import dendropy
import jsonschema
from dendropy.calculate import treecompare

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from conditions_verify import independent_sequence
from dtlx_identifiability import sha

EXE=ROOT/'install-dtlx-improved/bin/aioi'
OUT=ROOT/'benchmarks/results/dtlx-roadmap-verification'
OUT.mkdir(parents=True,exist_ok=True)
assert not (OUT/'verification.json').exists(), 'Preserve completed verification.'
schema=json.loads((ROOT/'schemas/run.schema.json').read_text())
seqmax=recmax=jointmax=0.;replays=rfchecks=sequencechecks=profilechecks=0


def fresh(d,tree,model,p,eta,folder):
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'rates.json').write_text(json.dumps(p)+'\n')
    command=[str(EXE),'evaluate','--species-tree',str(Path(d['directory'])/'species.nwk'),
        '--gene-tree',str(tree),'--alignment',d['alignment'],'--mapping',str(Path(d['directory'])/'mapping.tsv'),
        '--datatype','dna','--model','JC','--parameter-mode','fixed','--reconciliation',model,
        '--root-support','off']
    if model!='none': command+=['--dtl-parameters',str(folder/'rates.json')]
    if model=='DTLX':command+=['--x-rate',f'fixed:{eta:.17g}']
    result=subprocess.run(command,capture_output=True,text=True,timeout=60)
    assert result.returncode==0,(command,result.stderr)
    record=json.loads(result.stdout);jsonschema.validate(record,schema)
    (folder/'replay.json').write_text(json.dumps(dict(command=command,record=record),indent=2)+'\n')
    return record


preservation={}
profilebase=ROOT/'benchmarks/results/dtlx-identifiability'
protocol=json.loads((profilebase/'protocol.json').read_text())
for field in ['frozen_files','input_sha256','diagnostic_source_sha256']:
    assert all(sha(p)==h for p,h in protocol[field].items()),field
    preservation[field]=len(protocol[field])
assert sha(ROOT/'.validation/dtlx-identifiability/aioi_diagnostic')==protocol['diagnostic_executable_sha256']
datasets=json.loads((profilebase/'datasets.json').read_text())
for d in datasets:
    folder=Path(d['candidates']).parent
    profiles=[json.loads(line) for line in (folder/'profiles.jsonl').read_text().splitlines()]
    for row in profiles:
        for model in ['DL','DTL','DLX','DTLX']:
            winner=max(row['roots'],key=lambda r:r['profiles'][model]['log_reconciliation'] if r['profiles'][model]['log_reconciliation'] is not None else -math.inf)
            p=winner['profiles'][model]; work=OUT/'profiles'/d['id']/row['id']/model;work.mkdir(parents=True,exist_ok=True)
            tree=work/'tree.nwk';tree.write_text(winner['tree']+'\n')
            config=dict(d,alignment=d['alignments']['100'])
            record=fresh(config,tree,'DTLX' if model.endswith('X') else 'DTL',
                dict(duplication=p['D'],transfer=p['T'],loss=p['L']),p['eta'],work)
            delta=abs(record['scores']['log_reconciliation']-p['log_reconciliation']);recmax=max(recmax,delta)
            assert delta<1e-7;profilechecks+=1
    for n,alignment in d['alignments'].items():
        for row in [json.loads(line) for line in (folder/f'branches-{n}.jsonl').read_text().splitlines()]:
            work=OUT/'branches'/d['id']/n/row['id'];work.mkdir(parents=True,exist_ok=True)
            tree=work/'tree.nwk';tree.write_text(row['tree']+'\n')
            record=fresh(dict(d,alignment=alignment),tree,'none',{},0,work)
            delta=abs(record['scores']['log_sequence']-row['log_sequence']);assert delta<1e-7
            independent=independent_sequence(record,tree);seqdelta=abs(independent-row['log_sequence'])
            seqmax=max(seqmax,seqdelta);assert seqdelta<1e-7;sequencechecks+=1
    print('verified profiles',d['id'],flush=True)

for study in ['msc-mechanism-study','dtlx-process-calibration']:
    base=ROOT/'benchmarks/results'/study;data={d['id']:d for d in json.loads((base/'datasets.json').read_text())}
    inputs=json.loads((base/'input-sha256.json').read_text());assert all(sha(base/p)==h for p,h in inputs.items())
    preservation[study+'_inputs']=len(inputs)
    for row in json.loads((base/'results.json').read_text()):
        assert row['status'] in ['success','partial'] and 'metrics' in row
        d=data[row['dataset']];tree=Path(row['tree_path'])
        for rooted,key in [(True,'rooted_rf'),(False,'unrooted_rf')]:
            ns=dendropy.TaxonNamespace();options=dict(schema='newick',taxon_namespace=ns,rooting='force-rooted' if rooted else 'force-unrooted')
            a=dendropy.Tree.get(path=d['truth'],**options);b=dendropy.Tree.get(path=str(tree),**options)
            a.encode_bipartitions();b.encode_bipartitions()
            assert treecompare.symmetric_difference(a,b)==row['metrics'][key];rfchecks+=1
        if row['method']=='GeneRax_DTL':continue
        old=json.loads((Path(row['output_directory'])/'aioi.run.json').read_text());jsonschema.validate(old,schema)
        assert old['search']['evaluations']<=500000
        m=old['model'];p={k:m['dtl_parameters'][k] for k in ['duplication','transfer','loss']}
        record=fresh(d,tree,m['reconciliation'],p,m['eta'] or 0,OUT/'inference'/study/row['dataset']/row['method'])
        delta=abs(record['scores']['objective_value']-old['scores']['objective_value']);jointmax=max(jointmax,delta);assert delta<1e-7
        independent=independent_sequence(record,tree);delta=abs(independent-old['scores']['log_sequence']);seqmax=max(seqmax,delta);assert delta<1e-7
        replays+=1;sequencechecks+=1
        if replays%100==0:print('verified native inference',replays,flush=True)
    protocol=json.loads((base/'protocol.json').read_text())
    assert all(sha(p)==h for p,h in protocol['source_sha256'].items())
    if 'executables_sha256' in protocol:assert all(sha(p)==h for p,h in protocol['executables_sha256'].items())
    else:assert sha(EXE)==protocol['executable_sha256']

# Independent checks of the known-MSC diagnostic DNA fits and native probabilities.
from msc_reference_verify import dense_msc
base=ROOT/'benchmarks/results/msc-mechanism-study'
for shared in (base/'strata').iterdir():
    species=(shared/'species.nwk').read_text();mapping=dict(line.split() for line in (shared/'mapping.tsv').read_text().splitlines()[1:])
    trees=dict(line.split('\t',1) for line in (shared/'rooted.tsv').read_text().splitlines())
    for row in [json.loads(line) for line in (shared/'MSC.jsonl').read_text().splitlines()]:
        independent=dense_msc(species,trees[row['id']],mapping)
        assert abs(row['log_probability']-math.log(independent))<2e-10
mscprobchecks=6*15
data=json.loads((base/'datasets.json').read_text())
for d in data:
    if d['start']!='NJ':continue
    folder=Path(d['directory'])
    for row in [json.loads(line) for line in (folder/f'branches-{d["sites"]}.jsonl').read_text().splitlines()]:
        work=OUT/'mechanism-branches'/d['id']/row['id'];work.mkdir(parents=True,exist_ok=True)
        tree=work/'tree.nwk';tree.write_text(row['tree']+'\n')
        record=fresh(d,tree,'none',{},0,work);delta=abs(independent_sequence(record,tree)-row['log_sequence'])
        seqmax=max(seqmax,delta);assert delta<1e-7;sequencechecks+=1

bundle=ROOT/'aioi_codex_spec_v0.3.0';original=json.loads((bundle/'manifest_sha256.json').read_text())['files']
assert all(sha(bundle/p)==h for p,h in original.items());preservation['original_spec_files']=len(original)
with zipfile.ZipFile(ROOT/'aioi_codex_spec_v0.3.0.zip') as archive:
    entries=[name for name in archive.namelist() if not name.endswith('/')]
    assert all((ROOT/p).read_bytes()==archive.read(p) for p in entries);preservation['original_zip_files']=len(entries)
for study in ['dtlx-heldout','dtlx-mlmsc2-heldout','dtlx-cause-diagnostics','dtlx-improved-heldout']:
    base=ROOT/'benchmarks/results'/study;manifest=json.loads((base/'result-sha256.json').read_text())
    assert all(sha(base/p)==h for p,h in manifest.items());preservation[study+'_files']=len(manifest)
record=dict(status='passed',native_inference_dense_replays=replays,native_profile_dense_replays=profilechecks,
    independent_sequence_checks=sequencechecks,independent_RF_checks=rfchecks,known_MSC_dense_checks=mscprobchecks,
    maximum_profile_dense_delta=recmax,maximum_inference_dense_delta=jointmax,maximum_SciPy_sequence_delta=seqmax,
    preservation=preservation,continuous_global_optimum_certified=False)
(OUT/'verification.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
