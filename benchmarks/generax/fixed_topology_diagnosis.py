"""Development diagnosis, not an accuracy-selected inference benchmark."""
import argparse, json, shutil, subprocess, time
from pathlib import Path
from fair_compare import ROOT, ENV, read, dump, sha, engine, execute
from trees import parse, summary

def run(base):
    assert not base.exists(), 'Preserve diagnostic evidence'
    base.mkdir(parents=True)
    source=ROOT/'benchmarks/results/full-ml-heldout'
    data=read(source/'five-datasets.json')
    # All MSC controls, and first metadata-ordered DL/pure-X1/DTLX families.
    selected=[d for d in data if d['suite']=='MSC' or
              (d['family'] in ['pure-00','dtlx-00','dl-00'] and d.get('eta_true') in [None,.3,0])]
    rows={r['dataset']:r for r in read(source/'paired-results.json') if r['method']=='fast'}
    binary=ROOT/'build-ml-gradient/aioi_fixed_topology_ml'
    (base/'engine').mkdir();shutil.copy2(binary,base/'engine'/binary.name)
    shutil.copytree(binary.parent/'lib',base/'engine/lib',symlinks=False)
    binary=base/'engine'/binary.name
    inputs={}
    for d in selected:
        for name in ['alignment','truth','initial']:
            inputs[d[name]]=sha(Path(d[name]))
        for name in ['species.nwk','mapping.tsv']:
            p=Path(d['directory'])/name;inputs[str(p)]=sha(p)
        p=Path(rows[d['id']]['folder'])/'aioi.gene_tree.nwk';inputs[str(p)]=sha(p)
    dump(base/'protocol.json',dict(kind='development_only_truth_vs_estimated_fixed_topology',
        prior_inference='055c7a7 tree-transfer; former heldout cohort now development, no fresh accuracy claim',
        selection='All MSC controls; first metadata-ordered pure-X1/DTLX family eta0 and.3, DL first family; both sequence prefixes. No accuracy admission.',
        optimization='JC branches independently: starts .01/.1/1,128 coordinate sweeps,1e-7 objective stationarity. Every root: eta0/.2/.5/1, each existing coupled rate multistarts,64 fit passes,1e-7 stationarity.5million trials per fixed topology;240s watchdog; no topology changes. Same settings for truth and inferred tree.',
        limits='Configured stationarity is not certified global ML; generating tree is a possible likelihood realization, not guaranteed ML winner. Model-vs-search gaps are evidence, not proof of unique cause.',
        engine=engine(binary),inputs=inputs,datasets=selected,
        harness_sha256=sha(ROOT/'benchmarks/fixed_topology_ml.cpp'),driver_sha256=sha(Path(__file__))))
    results=[]
    for d in selected:
        for which in ['truth','estimate']:
            folder=base/d['id']/which
            tree=d['truth'] if which=='truth' else str(Path(rows[d['id']]['folder'])/'aioi.gene_tree.nwk')
            command=[str(binary),str(Path(d['directory'])/'species.nwk'),str(Path(d['directory'])/'mapping.tsv'),d['alignment'],tree,'DTLX',str(folder/'fit'),'5000000']
            r=execute(command,folder,time.perf_counter()+240);r.update(dataset=d['id'],family=d['family'],suite=d['suite'],which=which,command=command)
            if (folder/'fit.json').exists() and r['status'] in ['success','partial']:
                r['fit']=read(folder/'fit.json')
                # Check preservation of every unrooted split, including truth.
                assert summary(parse(Path(tree).read_text()))[2]==summary(parse((folder/'fit.nwk').read_text()))[2]
            results.append(r);dump(base/'results.json',results)
            print(json.dumps({k:r[k] for k in ['dataset','which','status','wall_seconds']}),flush=True)
    for p,h in inputs.items():assert sha(Path(p))==h,p
    pairs=[]
    for d in selected:
        pair={r['which']:r for r in results if r['dataset']==d['id']}
        p=dict(dataset=d['id'],family=d['family'],suite=d['suite'],statuses={k:r['status'] for k,r in pair.items()})
        if all('fit' in r for r in pair.values()):
            t,e=[pair[k]['fit'] for k in ['truth','estimate']]
            p.update(truth_minus_estimate={k:t[k]-e[k] for k in ['objective','sequence','reconciliation']},
                estimate_refit_gain=e['objective']-rows[d['id']]['objective'],
                both_stationary=all(r['status']=='success' for r in pair.values()))
        pairs.append(p)
    dump(base/'analysis.json',pairs)
    dump(base/'inventory.json',{str(p.relative_to(base)):sha(p) for p in base.rglob('*') if p.is_file() and p.name!='inventory.json'})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);o=p.parse_args();run(o.directory.resolve())
