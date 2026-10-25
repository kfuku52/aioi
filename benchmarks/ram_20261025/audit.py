#!/usr/bin/env python3
"""Recheck every execution inventory, independent RF/pruning, and final-state replay."""
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'benchmarks/results/ram-20261025-main-0.1.8'
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f
from conditions_verify import independent_sequence
import dendropy
from dendropy.calculate import treecompare
import jsonschema
import importlib.metadata
import numpy
import scipy

def main():
    assert os.environ.get('AIOI_RAM_LOCK_HELD')=='1'
    panel=OUT/'five';protocol=f.read(panel/'protocol.json');rows=f.read(panel/'results.json')
    data={d['id']:d for d in protocol['datasets']};cfg=protocol['config'];checks=Counter();errors={'sequence':0.,'fixed_state':0.}
    assert len(rows)==len(data)*5*cfg['repetitions']
    assert len({(r['dataset'],r['method'],r['repetition']) for r in rows})==len(rows)
    for engine in protocol['engines'].values():assert f.engine(Path(engine['path']))==engine
    schema=f.read(ROOT/'schemas/run.schema.json');work=OUT/'audit-replays';work.mkdir(exist_ok=False)
    for row in rows:
        d=data[row['dataset']];engine=protocol['engines'][row['method'].split('_')[0]]
        key=f.identity(d,row['method'],engine,cfg,protocol['host'],row['repetition'])
        assert f.digest(key)==row['key']
        if row['status'] in ('missing','unavailable','cache-error'):continue
        cached=f.cached(Path(row['folder']),key);assert cached['measurement']['status']==row['status'];checks['execution_keys_and_inventories']+=1
        if row['status'] not in ('success','partial'):continue
        folder=Path(row['folder']);f.outputs(folder,row['method'],cfg);tree=Path(row['tree_path']);assert f.sha(tree)==row['tree_sha256']
        for rooted,field in ((True,'rooted_rf'),(False,'unrooted_rf')):
            namespace=dendropy.TaxonNamespace()
            opts=dict(schema='newick',taxon_namespace=namespace,preserve_underscores=True,
                      rooting='force-rooted' if rooted else 'force-unrooted')
            truth=dendropy.Tree.get(path=d['paths']['truth'],**opts)
            actual=dendropy.Tree.get(path=str(tree),**opts)
            assert treecompare.symmetric_difference(truth,actual)==row['metrics'][field]
            checks['independent_RF']+=1
        if not row['method'].startswith('aioi'):checks['external_method_contract']+=1;continue
        record=f.read(folder/'aioi.run.json');jsonschema.validate(record,schema)
        trace=[json.loads(line) for line in (folder/'aioi.search.jsonl').read_text().splitlines()]
        assert all(b['objective']>=a['objective']-1e-7 and b['evaluation']>=a['evaluation'] for a,b in zip(trace,trace[1:]))
        assert abs(record['final_reconciliation_log_difference'])<1e-7
        assert abs(trace[-1]['objective']-record['scores']['objective_value'])<1e-7
        checks['native_schema_trace_and_final_DTL']+=1
        error=abs(independent_sequence(record,tree)-record['scores']['log_sequence'])
        errors['sequence']=max(errors['sequence'],error);assert error<1e-7;checks['independent_JC_pruning']+=1
        model=record['model'];rates=work/(row['key']+'-rates.json')
        f.dump(rates,{k:model['dtl_parameters'][k] for k in ('duplication','transfer','loss')})
        command=[engine['path'],'evaluate','--parameter-mode','fixed','--datatype','dna','--model','JC',
                 '--species-tree',d['paths']['species'],'--gene-tree',str(tree),'--alignment',d['paths']['alignment'],
                 '--mapping',d['paths']['mapping'],'--reconciliation',model['reconciliation'],
                 '--dtl-parameters',str(rates),'--origin',model['origin']['mode'],'--ascertainment',model['ascertainment']]
        if model['reconciliation']=='DTLX':command+=['--x-rate','fixed:'+format(model['eta'],'.17g')]
        result=subprocess.run(command,capture_output=True,text=True)
        (work/(row['key']+'.stdout')).write_text(result.stdout);(work/(row['key']+'.stderr')).write_text(result.stderr)
        assert result.returncode==0
        replay=json.loads(result.stdout)
        for field in ('log_sequence','log_reconciliation','objective_value'):
            error=abs(replay['scores'][field]-record['scores'][field]);errors['fixed_state']=max(errors['fixed_state'],error);assert error<1e-7
        checks['fresh_fixed_state_replay']+=1
    original=ROOT/'aioi_codex_spec_v0.3.0'
    import subprocess as sp
    changed=sp.check_output(['git','diff','--name-only','HEAD','--',str(original)],cwd=ROOT,text=True)
    assert not changed;checks['original_bundle_changed_files']=0
    manifest=f.read(original/'manifest_sha256.json')
    for path,digest in manifest['files'].items():
        assert f.sha(original/path)==digest
        checks['original_bundle_verified_files']+=1
    f.dump(OUT/'audit.json',dict(status='pass',checks=dict(checks),maximum_absolute_error=errors,
        statuses=dict(Counter(r['status'] for r in rows)),scheduled=len(rows),datasets=len(data),
        development_environment=dict(python=sys.version,executable=sys.executable,
            numpy=dict(version=numpy.__version__,path=numpy.__file__),
            scipy=dict(version=scipy.__version__,path=scipy.__file__),
            jsonschema=dict(version=importlib.metadata.version('jsonschema'),path=jsonschema.__file__),
            dendropy=dict(version=dendropy.__version__,path=dendropy.__file__)),
        binary_sha256=f.sha(Path(protocol['engines']['aioi']['path']))))
    print(json.dumps(f.read(OUT/'audit.json')),flush=True)
if __name__=='__main__':main()
