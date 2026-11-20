"""Archive native release evidence and match every standing fit to the prior binary."""
import argparse
from collections import Counter
import gzip
from pathlib import Path
import re

from validate import HERE, OUT, ROOT, STUDY, read, sha, write


def tests(log):
    text = log.read_text()
    result = re.search(r'100% tests passed(?:, 0 tests failed)? out of (\d+)',text)
    if not result:
        raise ValueError(f'Incomplete test log: {log}')
    return {'passed':int(result[1]),'log_sha256':sha(log)}


def main(run, previous):
    benchmark = run/'five'
    native = read(OUT/'native-summary.json')
    standing = read(benchmark/'protocol.json')
    assert native['binary'] == standing['engines']['aioi']
    assert native['binary']['executable_sha256'] == sha(run/'build/aioi')
    spec = ROOT/'aioi_codex_spec_v0.3.0'
    protected = read(spec/'manifest_sha256.json')['files']
    assert all(sha(spec/name)==digest for name,digest in protected.items())
    old = {(r['dataset'],r['method'],r['repetition']):r for r in read(previous/'five/results.json')}
    new = read(benchmark/'results.json')
    assert len(new)==len(old)==len({(r['dataset'],r['method'],r['repetition']) for r in new})==560
    audit = Counter()
    for row in new:
        before = old[row['dataset'],row['method'],row['repetition']]
        assert before['status']==row['status']=='success'
        assert row['tree_sha256']==before['tree_sha256'] and row['metrics']==before['metrics']
        audit['identical_tree_and_metrics']+=1
        if row['method'].startswith('aioi'):
            assert not row['reused'] and row['objective']==before['objective']
            audit['same_native_objective']+=1
        if row['reused']:
            assert row['key']==before['key']
            audit['reused_exact_prior_keys']+=1

    manifest = {'release_reference':tests(run/'ctest-full.log'),'asan_ubsan_targeted':tests(run/'asan-tests.log'),
                'asan_options':'detect_leaks=0:halt_on_error=1','ubsan_options':'halt_on_error=1',
                'spec_sha256_entries_checked':len(protected),'standing_equivalence':dict(audit),
                'new_binary_sha256':sha(run/'build/aioi'),'previous_binary_sha256':read(STUDY/'protocol.json')['engines']['aioi']['executable_sha256']}
    for name in ('protocol','results','summary'):
        data = (benchmark/f'{name}.json').read_bytes()
        path = OUT/f'standing-{name}.json.gz'
        path.write_bytes(gzip.compress(data,mtime=0))
        assert gzip.decompress(path.read_bytes())==data
    manifest['results_sha256'] = {p.name:sha(p) for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='release-verification.json'}
    manifest['source_sha256'] = {str(p.relative_to(ROOT)):sha(p) for p in (
        ROOT/'src/reconciliation/event_decision.cpp',ROOT/'include/aioi/event_decision.hpp',
        ROOT/'src/cli/analysis.cpp',ROOT/'include/aioi/analysis.hpp',ROOT/'src/cli/main.cpp',
        ROOT/'schemas/run.schema.json',ROOT/'tests/unit/event_decision_tests.cpp',
        ROOT/'tests/integration/event_decision_contract.cmake', HERE/'validate.py',HERE/'design.md',Path(__file__).resolve())}
    write(OUT/'release-verification.json',manifest)
    print(manifest['standing_equivalence'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('run',type=Path)
    parser.add_argument('previous',type=Path)
    args=parser.parse_args()
    main(args.run,args.previous)
