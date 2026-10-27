"""Register size-selected whole-command comparisons before inference."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import fair_compare as f
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1','Use the shared serial wrapper'
base=ROOT/'benchmarks/results/large-runtime-20261027';base.mkdir(parents=True,exist_ok=False)
here=Path(__file__).resolve().parent
binary=ROOT/'benchmarks/results/dtlx-speed-validation-20261027/installed-final/bin/aioi'
build=ROOT/'build-dtlx-speed-final-release-20261027'
generator=base/'generator'
command=['/Library/Developer/CommandLineTools/usr/bin/c++','-std=c++20','-O3','-DNDEBUG','-arch','arm64',
    '-isysroot','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk','-I',str(ROOT/'include'),
    str(ROOT/'benchmarks/timing_scaling.cpp'),str(build/'libaioi_core.a'),'-L',str(build/'lib'),
    '-lhmsbeagle','-Wl,-rpath,'+str(build/'lib'),'-ldl','-pthread','-o',str(generator)]
with (base/'generator-build.log').open('w') as log:result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
f.dump(base/'generator-build.json',dict(command=command,exit_code=result.returncode));result.check_returncode()
cases=[(50,100),(200,500),(1000,10000)]
protocol=dict(cases=cases,sites=100,substitution='JC',shape='balanced',seed_base=2026102701,
    inference_seed=0,threads=1,wall_seconds=60,aioi_total_cap=500000,max_rounds=100,spr_radius=5,
    candidate_refinements=24,cache_budgets='unchanged default root128/inside64MiB',
    repeats={'s50-g100':3,'s200-g500':1,'s1000-g10000':1},host=f.host(),
    engines=dict(aioi=f.engine(binary),GeneRax=f.engine(ROOT/'.bench-deps/GeneRax-2.1.3/build-optimized/bin/generax')),
    generator_source_sha256=f.sha(ROOT/'benchmarks/timing_scaling.cpp'),generator_sha256=f.sha(generator),
    scope='Synthetic sequence-only size stress; complete commands, not a biological accuracy cohort',
    selection='Fixed specification sizes, one balanced gene/species layout per size; no outcome/accuracy filtering',
    initial_tree='Same generated balanced gene tree and branch lengths for every method; not NJ',
    observation='Complete assumption for every method; generated quality.tsv is not supplied',
    timeouts='Retain all failed/partial/timeout/missing rows. No completion speed ratio unless both methods succeed.')
f.dump(base/'registration.json',protocol)
source=base/'source';source.mkdir();data=[];hashes={};rows=[]
for index,(ns,ng) in enumerate(cases):
    id=f's{ns}-g{ng}';folder=source/'data'/id
    args=[str(generator),'generate',str(ns),str(ng),'100','balanced','JC','1','off',str(2026102701+index),str(folder)]
    result=subprocess.run(args,capture_output=True,text=True)
    rows.append(dict(command=args,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr));f.dump(base/'generation.json',rows)
    result.check_returncode()
    (folder/'initial.nwk').write_bytes((folder/'gene.nwk').read_bytes())
    (folder/'truth.nwk').write_bytes((folder/'gene.nwk').read_bytes())
    # Pattern count is alignment metadata, never a result-based admission rule.
    sequences=[line.strip() for line in (folder/'alignment.fasta').read_text().splitlines() if line and not line.startswith('>')]
    patterns=len(set(zip(*sequences)))
    assert len(sequences)==ng and all(len(s)==100 for s in sequences)
    data.append(dict(id=id,family=id,suite='size-stress',species=ns,genes=ng,sites=100,patterns=patterns,
        directory=str(folder),alignment=str(folder/'alignment.fasta'),initial=str(folder/'initial.nwk'),truth=str(folder/'truth.nwk'),
        datatype='dna',model='JC',eta_true=None,start='generated-balanced'))
    for p in folder.iterdir():
        if p.is_file():hashes[str(p.relative_to(source))]=f.sha(p)
f.dump(source/'datasets.json',data);f.dump(source/'input-sha256.json',hashes)
common=dict(schema='aioi-five-method-suite-1',budget_seconds=60,aioi_total_cap=500000,seed=0,spr_radius=5,
    initial_tree_description='共通の生成balanced初期木（枝長も同一、NJではない）',
    description='Whole-command size stress, DNA JC100; fixed sizes and all five methods; no biological accuracy claim.')
for name,ids,repetitions in [('typical',['s50-g100'],3),('scale',['s200-g500','s1000-g10000'],1)]:
    suite=dict(common,sources=[dict(directory=str(source.relative_to(ROOT)),select='all',namespace='scale',dataset_ids=ids)],
        repetitions=repetitions,timing_epoch='large-runtime-20261027-'+name)
    f.dump(here/(name+'_suite.json'),suite)
assert len(f.datasets(f.read(here/'typical_suite.json')))==1
assert len(f.datasets(f.read(here/'scale_suite.json')))==2
print('Registered three sizes, 25 whole-command slots across all five methods',flush=True)
