"""Independent audit after paired large timing; all statuses and denominators."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import statistics

import jsonschema
import fair_compare as f


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--baseline-profiles',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--archived-engine',action='append',default=[],metavar='NAME=PATH',
                   help='Verify an immutable archived copy when the recorded build path was rebuilt; all executable/library hashes must still match')
    a=p.parse_args()
    assert not a.output.exists()
    proto=f.read(a.directory/'protocol.json');rows=f.read(a.directory/'results.json');summary=f.read(a.directory/'summary.json')
    assert f.sha(a.baseline_profiles)==proto['source_sha256']
    assert f.read(a.baseline_profiles)==proto['datasets']
    assert f.sha(Path(__file__).with_name('large_inference_speed.py'))==proto['helper_sha256']
    archives={}
    for value in a.archived_engine:
        name,separator,path=value.partition('=')
        assert separator and name in proto['engines'] and name not in archives
        archives[name]=path
    for name,expected in proto['engines'].items():
        actual=f.engine(Path(archives.get(name,expected['path'])))
        if name in archives:actual['path']=expected['path']
        assert actual==expected
    assert len(rows)==len(proto['datasets'])*len(proto['models'])*2*(proto['repetitions']+1)
    schema=f.read(f.ROOT/'schemas/run.schema.json')
    fields=['scores','model','search','solver','parameter_diagnostics','outputs','reconciliation_state','reconciliation_state_sha256','dtlx_initialization','root_support','seed_diagnostics','substitution_Q','msc_eta','model_id','status','exit_code','warnings']
    checks=collections.Counter();groups=collections.defaultdict(dict)
    for row in rows:
        c=row['case'];index=next(i for i,d in enumerate(proto['datasets']) if d['case']==c);d=proto['datasets'][index]
        m=row['measurement'];folder=Path(m['folder']);argv=f.read(folder/'command.json')
        old=f.read(Path(d['measurement']['folder'])/'command.json')
        i=old.index('--profile-timing');del old[i:i+2]
        old[0]=proto['engines'][row['engine']]['path'];old[old.index('--prefix')+1]=str(folder/'aioi')
        old[old.index('--reconciliation')+1]=row['model'];old[old.index('--dtl-parameters')+1]=str(a.directory/f"rates-{row['model']}.json")
        if row['model']!='DTLX':i=old.index('--x-rate');del old[i:i+2]
        assert argv==old
        data=Path(argv[argv.index('--species-tree')+1]).parent
        assert {v.name:f.sha(v) for v in data.iterdir()}==d['inventory']
        assert f.read(Path(argv[argv.index('--dtl-parameters')+1]))==dict(duplication=.02,transfer=0 if row['model']=='DL' else .01,loss=.3)
        err=(folder/'stderr.log').read_text();rss=re.search(r'([0-9]+)\s+maximum resident set size',err)
        assert rss and int(rss[1])==m['process_peak_rss_bytes'] and not m['resource_fallback']
        expected='timeout' if m['status']=='timeout' else 'success' if m['exit_code']==0 else 'partial' if m['exit_code']==6 else 'failed'
        assert m['status']==expected
        if m['exit_code'] in (0,6):
            assert m['finished_before_deadline']
            run=f.read(folder/'aioi.run.json');jsonschema.validate(run,schema)
            assert run['model']['parameter_mode']==argv[argv.index('--parameter-mode')+1] and run['model']['reconciliation']==row['model']
            assert run['runtime']['threads']==1 and run['search']['evaluations']<=int(argv[argv.index('--max-evaluations')+1])
            assert run['runtime']['species']==c['species'] and run['runtime']['sequences']==c['genes']
            if run['model']['parameter_mode']=='fixed':assert run['parameter_diagnostics'] is None
            else:assert run['parameter_diagnostics']['diagnostic_evaluations']<=28
            assert run['scores']['objective_value']==sum(run['scores'][v] for v in ['log_sequence','log_reconciliation','log_parameter_prior'])
            encoded=json.dumps({k:run[k] for k in fields},sort_keys=True,separators=(',',':'),allow_nan=False).encode()
            assert hashlib.sha256(encoded).hexdigest()==row['scientific_sha256']
            for k,suffix in [('tree_sha256','gene_tree.nwk'),('trace_sha256','search.jsonl')]:assert f.sha(folder/('aioi.'+suffix))==row[k]
            checks['returned_schema_score_budget_hash']+=1
        groups[index,row['model'],row['repetition']][row['engine']]=row
        checks['command_input_inventory_rss_status']+=1
    assert len(groups)==len(proto['datasets'])*len(proto['models'])*(proto['repetitions']+1)
    exact=0
    for key,pair in groups.items():
        assert set(pair)=={'before','after'}
        if all(r['measurement']['exit_code'] in (0,6) for r in pair.values()):
            for k in ['scientific_sha256','tree_sha256','trace_sha256']:assert pair['before'][k]==pair['after'][k]
            exact+=key[-1]>=0
    assert exact==summary['exact_returned_pairs']
    assert summary['measured_processes']==sum(not r['warmup'] for r in rows)
    assert summary['statuses']==dict(collections.Counter(r['measurement']['status'] for r in rows if not r['warmup']))
    for cell in summary['cells']:
        pairs=[v for k,v in groups.items() if k[-1]>=0 and proto['datasets'][k[0]]['case']=={v:cell[v] for v in ['species','genes','shape']} and k[1]==cell['model']]
        valid=[v for v in pairs if all(r['measurement']['exit_code'] in (0,6) for r in v.values())]
        assert cell['pairs']==len(valid)
        assert cell['statuses']==dict(collections.Counter(r['measurement']['status'] for v in pairs for r in v.values()))
        if valid:
            assert cell['median_wall_ratio']==statistics.median(v['after']['measurement']['wall_seconds']/v['before']['measurement']['wall_seconds'] for v in valid)
            for engine in ['before','after']:
                for metric,field in [('wall','wall_seconds'),('cpu','cpu_seconds'),('peak_rss','process_peak_rss_bytes')]:assert cell[f'{engine}_{metric}']==statistics.median(v[engine]['measurement'][field] for v in valid)
    out=dict(status='verified',checks=dict(checks),exact_measured_pairs=exact,processes=len(rows),conditions=len(summary['cells']),limits='fixed-work prefixes; all status/denominators retained; no inference convergence or biological accuracy claim')
    if archives:out['verified_archived_engine_paths']=archives
    f.dump(a.output,out);print(json.dumps(out))


if __name__=='__main__':main()
