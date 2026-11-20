"""Independently recount held-out predictions, compare standing trees, and archive verification."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from inputs import HERE,OLD,OUT,ROOT,lines,read,sha,write
from event_accuracy import native_events

def audit_representatives(binary):
    cases={r['family']:r for r in lines(OLD/'inputs.jsonl.gz')}
    alternate={r['family']:r['votes'] for r in lines(ROOT/'docs/validation/dtx-root-support-20261120/families.jsonl.gz')
               if r['family'].endswith('-000')}
    assert len(alternate)==12
    def check(task):
        c,raw=task
        s=raw['raw']['reconciliation_state']
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'s').write_text(s['species_tree'])
            (root/'g').write_text(s['gene_tree'])
            (root/'a').write_text(c['fasta'])
            (root/'m').write_text('gene\tspecies\n'+''.join(f'{g}\t{p}\n' for g,p in sorted(s['mapping'].items())))
            (root/'r').write_text(json.dumps({k:s[k] for k in ('loss','duplication','transfer')}))
            result=subprocess.run([str(binary),'evaluate','--species-tree',str(root/'s'),'--gene-tree',str(root/'g'),
                '--alignment',str(root/'a'),'--mapping',str(root/'m'),'--reconciliation','DTLX','--datatype','dna',
                '--model','JC','--parameter-mode','fixed','--x-rate','fixed:'+str(s['eta']),'--dtl-parameters',str(root/'r'),
                '--origin',s['origin'],'--ascertainment','at-least-one' if s['ascertainment'] else 'none',
                '--traceback-mode','viterbi_derivation','--root-support','off'],capture_output=True,text=True,timeout=120,check=True)
            if c['family'] in alternate:
                for mode in ('mixed','fixed'):
                    test=subprocess.run([*result.args,'--event-support','dtx','--support-draws','1024',
                        '--support-seed','17','--support-roots',mode],capture_output=True,text=True,timeout=120,check=True)
                    record=json.loads(test.stdout)['outputs']['observable_event_support']
                    assert record['seed']==17 and record['draws_requested']==1024
                    observed={json.dumps(e['feature'],separators=(',',':')):e['votes'] for e in record['calls']}
                    expected={json.dumps(f,separators=(',',':')):n for f,n in alternate[c['family']][mode+'1024'] if n>=359}
                    assert observed==expected
        run=json.loads(result.stdout)
        for field in ('log_reconciliation','log_sequence','objective_value'):
            assert abs(run['scores'][field]-raw['scores'][field])<1e-7,(c['family'],field)
        hist=native_events(run['outputs']['reconciliation_document'])
        assert all(Counter(v)==Counter(raw['pred'][k]) for k,v in hist.items())
        return c['family']
    with ThreadPoolExecutor(8) as pool:
        names=[]
        for path in sorted(OLD.glob('fits-*.jsonl.gz')):
            names.extend(pool.map(check,[(cases[r['family']],r) for r in lines(path) if r['method']=='aioi_DTLX']))
    assert len(names)==len(set(names))==600
    return len(names)


def main(run,previous):
    benchmark=run/'five'
    new=read(OUT/'independent.json')
    assert new['binary']==read(benchmark/'protocol.json')['engines']['aioi']
    assert sha(run/'build/aioi')==new['binary']['executable_sha256']
    assert new['statuses']==read(OUT/'replay.json')['statuses']=={'success':600}
    archive_checks=audit_representatives(run/'build/aioi')
    cases={r['family']:r for r in lines(OUT/'inputs.jsonl.gz')}
    rows=list(lines(OUT/'independent-families.jsonl.gz'))
    assert len(cases)==len(rows)==len({r['family'] for r in rows})==600
    sums=Counter()
    for r in rows:
        truth=cases[r['family']]['truth']
        for mode in ('fixed','mixed'):
            for tag,minimum in [('contrast',90),('majority',128)]:
                selected=[json.loads(f) for f,n in r[mode+'_votes'].items() if n>=minimum]
                for k in ('D','T2','X'):
                    pred=Counter(json.dumps(f[1:],separators=(',',':')) for f in selected if f[0]==k)
                    gold=Counter(truth[k]); tp=sum((pred&gold).values())
                    counts=[tp,sum(pred.values())-tp,sum(gold.values())-tp]
                    assert counts==r[mode if tag=='contrast' else mode+'_50'][k]
                    for i,val in enumerate(counts):sums[tag,mode,k,i]+=val
    for tag in ('contrast','majority'):
        for k,info in new[tag].items():
            for mode,key in [('fixed','baseline_counts'),('mixed','candidate_counts')]:
                assert [sums[tag,mode,k,i] for i in range(3)]==info[key]
    base={(r['dataset'],r['method'],r['repetition']):r for r in read(previous/'five/results.json')}
    runs=read(benchmark/'results.json')
    assert len(base)==len(runs)==560
    reused=0
    for r in runs:
        old=base[r['dataset'],r['method'],r['repetition']]
        assert r['status']==old['status']=='success'
        assert (r['tree_sha256'],r['metrics'],r['objective'])==(old['tree_sha256'],old['metrics'],old['objective'])
        if r['reused']:
            assert old['key']==r['key']
            reused+=1
    assert reused==224
    spec=ROOT/'aioi_codex_spec_v0.3.0'
    manifest=read(spec/'manifest_sha256.json')['files']
    assert all(sha(spec/p)==v for p,v in manifest.items())
    for k in ('protocol','results','summary'):
        p=benchmark/(k+'.json');o=OUT/('standing-'+k+'.json.gz')
        o.write_bytes(gzip.compress(p.read_bytes(),mtime=0))
        assert gzip.decompress(o.read_bytes())==p.read_bytes()
    tests={}
    for name,file in [('release_reference','ctest.log'),('asan_ubsan','asan-tests.log')]:
        p=run/file
        match=re.search(r'100% tests passed(?:, 0 tests failed)? out of ([0-9]+)',p.read_text())
        assert match
        tests[name]={'passed':int(match[1]),'log_sha256':sha(p)}
    write(OUT/'verification.json',dict(tests=tests,spec_file_count=len(manifest),replayed_representative_families=archive_checks,alternate_seed_and_depth_replays=24,
        independent_recounted=len(rows),standing_identical_trees_and_metrics=560,standing_reused=reused,
        release_binary_sha256=sha(run/'build/aioi'),asan_options='detect_leaks=0:halt_on_error=1',
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [
            ROOT/'src/reconciliation/event_decision.cpp',ROOT/'src/cli/analysis.cpp',ROOT/'src/cli/main.cpp',
            ROOT/'include/aioi/event_decision.hpp',ROOT/'include/aioi/analysis.hpp',ROOT/'schemas/run.schema.json',
            ROOT/'tests/integration/event_decision_contract.cmake',ROOT/'tests/unit/event_decision_tests.cpp',
            ROOT/'tests/integration/memory_budget_contract.cmake',*sorted(HERE.glob('*.py')),HERE/'design.md']},
        results_sha256={p.name:sha(p) for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='verification.json'}))

if __name__=='__main__': main(*map(Path,sys.argv[1:]))
