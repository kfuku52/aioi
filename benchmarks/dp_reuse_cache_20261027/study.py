"""Prospectively registered DP reuse/cache experiment; native runtime unchanged."""
import argparse
import copy
import difflib
import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OUT=ROOT/'benchmarks/results/dp-reuse-cache-20261027'
CMAKE=ROOT/'.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f

def setup():
    OUT.mkdir(parents=True,exist_ok=False)
    paths=subprocess.check_output(['git','ls-files','-co','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
    manifest={}
    for name in sorted(set(paths)):
        p=Path(name)
        if not name or not (ROOT/p).is_file():continue
        if not (len(p.parts)==1 or p.parts[0] in {'src','include','cmake','tests','schemas','reference','examples','licenses','packaging'} or
                (p.parts[0]=='benchmarks' and len(p.parts)==2 and p.suffix in {'.cpp','.hpp'})):continue
        q=OUT/'baseline-source'/p;q.parent.mkdir(parents=True,exist_ok=True)
        q.write_bytes((ROOT/p).read_bytes());manifest[name]=f.sha(q)
    shutil.copytree(ROOT/'benchmarks/generax',OUT/'baseline-source/benchmarks/generax',ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(ROOT/'aioi_codex_spec_v0.3.0',OUT/'baseline-source/aioi_codex_spec_v0.3.0')
    f.dump(OUT/'initial-source.json',manifest)
    (OUT/'initial-status.txt').write_bytes(subprocess.check_output(['git','status','--short'],cwd=ROOT))
    f.dump(OUT/'original-bundle.json',{str(p.relative_to(ROOT/'aioi_codex_spec_v0.3.0')):f.sha(p) for p in sorted((ROOT/'aioi_codex_spec_v0.3.0').rglob('*')) if p.is_file()})
    configs={
        'baseline':dict(source='baseline',root_mib=128,inside_mib=64),
        'eta':dict(source='eta',root_mib=128,inside_mib=64),
        'rate':dict(source='rate',root_mib=128,inside_mib=64),
        'capacity':dict(source='baseline',root_mib=512,inside_mib=256),
        'combined':dict(source='combined',root_mib=512,inside_mib=256)}
    data=f.datasets(f.read(ROOT/'benchmarks/generax/fair_suite.json'))
    ids=['pure-00-eta0.3-n100','pure-01-eta0.3-n100','dtlx-00-eta0.3-n100','dtlx-01-eta0.3-n100','msc-00-etaNone-n100','msc-01-etaNone-n100']
    cells=[]
    for id in ids:
        chosen=[d for d in data if d.get('original_id')==id and d['id'].startswith('inside:')]
        assert len(chosen)==1,id
        cells.append(chosen[0])
    scale=f.datasets(f.read(ROOT/'benchmarks/large_runtime_20261027/typical_suite.json'))
    assert len(scale)==1
    cells+=scale
    f.dump(OUT/'registration.json',dict(configs=configs,cells=cells,
        inputs={d['id']:{k:f.sha(Path(v)) for k,v in d['paths'].items()} for d in cells},
        methods=['DTL','DTLX'],model='JC',datatype='dna',parameter_mode='ml',root_search='all',
        spr_radius=5,candidate_refinements=24,max_rounds=100,max_evaluations=1000000000,
        seed=0,threads=1,deadline_seconds=120,warmups=1,screen_repeats=3,confirmation_repeats=5,
        order='cyclic forward/reverse configurations, all planned slots retained',
        exclusions=['arguments','git_commit','runtime.seconds','runtime.peak_rss_bytes',
                    'solver.current_parameter_generation_solves','solver.current_parameter_generation_cache',
                    'solver.root_directional_cache','parameter_diagnostics.DTL_*cache*',
                    'parameter_diagnostics.DTL_backend_builds','parameter_diagnostics.DTL_backend_reuses',
                    'parameter_diagnostics.DTL_rate_score_reuses','parameter_diagnostics.DTL_rate_backend_hits',
                    'search.cache'],
        gates=dict(each_model_geomean_max=.97,cell_wall_median_max=1.05,cell_rss_median_max=1.15,
                   exact_science_and_search=True,all_pairs_complete=True),
        scope='Existing known DNA performance fixtures; not independent biological accuracy data',
        host=f.host(),script_sha256=f.sha(Path(__file__))))
    for variant in ['eta','rate','combined']:
        source=OUT/(variant+'-source');shutil.copytree(OUT/'baseline-source',source)
        if variant in ['eta','combined']:
            path=source/'src/search/nni.cpp';s=path.read_text()
            s=s.replace('#include <algorithm>','#include <algorithm>\n#include <array>\n#include <bit>\n#include <cstdint>',1)
            old='    auto trial=[&](double value,double& objective) {'
            new='''    // This tree and backend generation are immutable throughout this profile.
    // Keep exact eta bits and only scalar scores; never borrow a numeric F owner.
    std::array<std::pair<std::uint64_t,ReconciliationScore>,64> scalar_memo;
    std::size_t scalar_count=0;
    auto trial=[&](double value,double& objective) {'''
            assert s.count(old)==1;s=s.replace(old,new)
            old='        const auto r=dtl.evaluate(tree,value);auto s=baseline;'
            new='''        const auto bits=std::bit_cast<std::uint64_t>(value);
        std::size_t slot=0;while(slot<scalar_count&&scalar_memo[slot].first!=bits) ++slot;
        ReconciliationScore r;
        if(slot<scalar_count) r=scalar_memo[slot].second;
        else {
            r=dtl.evaluate(tree,value);
            if(scalar_count<scalar_memo.size()) scalar_memo[scalar_count++]={bits,r};
        }
        auto s=baseline;'''
            assert s.count(old)==1;path.write_text(s.replace(old,new))
        if variant in ['rate','combined']:
            path=source/'src/search/parameters.cpp';s=path.read_text()
            assert s.count('memo_entries=512')==1
            s=s.replace('memo_entries=512','memo_entries=4096')
            assert s.count('DTL_rate_score_entry_limit\\\":512')==1
            s=s.replace('DTL_rate_score_entry_limit\\\":512','DTL_rate_score_entry_limit\\\":4096')
            path.write_text(s)
        patch=''
        for file in ['src/search/nni.cpp','src/search/parameters.cpp']:
            a=(OUT/'baseline-source'/file).read_text();b=(source/file).read_text()
            patch+=''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/'+file,tofile='b/'+file))
        (OUT/(variant+'.patch')).write_text(patch)
    print('Registered',len(cells),'inputs / 2 models / 5 configurations',flush=True)

def build(variant,all_targets=False):
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
    source=OUT/(variant+'-source');dest=OUT/'builds'/variant;dest.mkdir(parents=True,exist_ok=True)
    build=ROOT/('build-dp-reuse-cache-'+variant+'-20261027')
    commands=[[str(CMAKE),'-S',str(source),'-B',str(build),'-DCMAKE_BUILD_TYPE=Release',
               '-DBUILD_TESTING=ON','-DAIOI_ENABLE_REFERENCE_TESTS=OFF','-DAIOI_BUILD_BENCHMARKS=OFF',
               '-DAIOI_BEAGLE_SOURCE_DIR='+str(ROOT/'.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')],
              [str(CMAKE),'--build',str(build),'--parallel','2']+([] if all_targets else ['--target','aioi'])]
    receipt=[]
    for i,cmd in enumerate(commands):
        with (dest/(str(i)+'.log')).open('w') as log:r=subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        receipt.append(dict(command=cmd,exit_code=r.returncode));f.dump(dest/'commands.json',receipt)
        r.check_returncode()
    f.dump(dest/'engine.json',f.engine(build/'aioi'))
    print('Built',variant,flush=True)

def overlay(variant):
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
    build=ROOT/'build-dp-reuse-cache-baseline-20261027'
    out=OUT/'engines'/variant;out.mkdir(parents=True,exist_ok=False)
    source=OUT/(variant+'-source')
    flags={}
    for line in (build/'CMakeFiles/aioi_core.dir/flags.make').read_text().splitlines():
        if line.startswith('CXX_') and ' = ' in line:
            k,v=line.split(' = ',1);flags[k]=shlex.split(v)
    archive=out/'libaioi_core.a';shutil.copy2(build/'libaioi_core.a',archive)
    receipts=[]
    def run(cmd):
        with (out/(str(len(receipts))+'.log')).open('w') as log:r=subprocess.run(cmd,cwd=build,stdout=log,stderr=subprocess.STDOUT)
        receipts.append(dict(command=cmd,exit_code=r.returncode));f.dump(out/'commands.json',receipts);r.check_returncode()
    for name in ['nni','parameters']:
        file='src/search/'+name+'.cpp'
        if (source/file).read_bytes()==(OUT/'baseline-source'/file).read_bytes():continue
        obj=out/(name+'.cpp.o')
        includes=[x.replace(str(OUT/'baseline-source'),str(source)) for x in flags['CXX_INCLUDES']]
        run(['/Library/Developer/CommandLineTools/usr/bin/c++',*flags['CXX_DEFINES'],*includes,*flags['CXX_FLAGS'],'-c',str(source/file),'-o',str(obj)])
        run(['/usr/bin/ar','r',str(archive),str(obj)])
    cmd=shlex.split((build/'CMakeFiles/aioi.dir/link.txt').read_text())
    cmd[cmd.index('-o')+1]=str(out/'aioi')
    cmd=[str(archive) if x=='libaioi_core.a' else x for x in cmd]
    run(cmd);f.dump(out/'engine.json',f.engine(out/'aioi'))
    print('Built overlay',variant,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['setup','build','overlay']);p.add_argument('--variant',default='baseline');p.add_argument('--all',action='store_true');o=p.parse_args()
    if o.action=='setup':setup()
    elif o.action=='overlay':overlay(o.variant)
    else:build(o.variant,o.all)
