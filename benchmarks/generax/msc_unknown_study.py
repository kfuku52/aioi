"""Prespecified unknown-edge MSC evaluation; no evaluation truth in the prior."""
import json
import sys
import subprocess
from collections import Counter
from pathlib import Path
import numpy as np
import msprime
from msc_search_study import species_tree,sequences,random_start,dump,sha
from trees import parse,nj_start,metrics
from msc_comparison_expanded import paired

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'benchmarks/results/msc-unknown-branches'
UNKNOWN=ROOT/'build-coalescent/aioi_msc_unknown_search'
KNOWN=ROOT/'.validation/prior-builds/aioi_msc_search-2a0f4e0'
METHODS=['sequence','known','unknown0.1','unknown1','unknown10']

def frozen():
    p=json.loads((BASE/'protocol.json').read_text())
    for group in ['source_sha256','binary_sha256']:
        for name,h in p[group].items():assert sha(ROOT/name)==h,name
    for name,h in json.loads((BASE/'input-sha256.json').read_text()).items():assert sha(BASE/name)==h,name
    return p

def setup():
    assert not BASE.exists();BASE.mkdir(parents=True)
    files=[Path(__file__),ROOT/'CMakeLists.txt',ROOT/'benchmarks/msc_unknown_search.cpp',ROOT/'src/research/coalescent.cpp',ROOT/'include/aioi/research/coalescent.hpp',ROOT/'benchmarks/generax/msc_search_study.py',ROOT/'benchmarks/generax/msc_comparison_expanded.py',ROOT/'benchmarks/generax/trees.py']
    dump(BASE/'protocol.json',dict(seed=2026101501,families=48,families_per_size=24,cells=6,replicates_per_cell=4,
        methods=METHODS,inputs=192,runs=960,sites=[100,500],starts=['NJ','random'],
        prior='16 equal-weight Halton exponential internal-edge vectors; independent edge dimensions; means 0.1/1/10 fixed before drawing data',
        true_lengths_used_by_unknown=False,unknown_demography_estimated=False,sequence_integrates_gene_times=False,
        limits=dict(evaluations=200000,seconds=30,threads=1),
        statistics='paired independent genealogy bootstrap, average starts; stratified and pooled; no best prior selection',
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},
        binary_sha256={str(p.relative_to(ROOT)):sha(p) for p in [UNKNOWN,KNOWN,ROOT/'build-coalescent/lib/libhmsbeagle.1.dylib',ROOT/'build/lib/libhmsbeagle.1.dylib']}))
    rows=[]
    for n in [4,8]:
        for shape in ['balanced','ladder']:
            for interval in [.05,.5,2.]:
                s=species_tree(list('ABCDEFGH'[:n]),interval,shape)
                dem=msprime.Demography.from_species_tree(s,initial_size=1,generation_time=1,time_units='yr')
                for rep in range(4):
                    seed=2026101501+len(rows)//4*1000;family=f'msc{n}-{shape}-t{interval}-{rep}'
                    folder=BASE/'data'/family;folder.mkdir(parents=True)
                    ts=msprime.sim_ancestry(samples={x:1 for x in 'ABCDEFGH'[:n]},demography=dem,ploidy=1,recombination_rate=0,sequence_length=1,random_seed=seed)
                    labels={u:ts.population(ts.node(u).population).metadata['name'].lower() for u in ts.samples()}
                    nodes,root=parse(ts.first().as_newick(node_labels=labels))
                    def emit(i):
                        token=nodes[i]['label'] if not nodes[i]['children'] else '('+','.join(emit(c) for c in nodes[i]['children'])+')'
                        return token+(';' if i==root else ':'+format(nodes[i]['length']*.1,'.17g'))
                    truth=emit(root);(folder/'truth.nwk').write_text(truth+'\n');(folder/'species.nwk').write_text(s+'\n')
                    sn,sr=parse(s)
                    def topology(i):return sn[i]['label'] if not sn[i]['children'] else '('+','.join(topology(c) for c in sn[i]['children'])+')'
                    (folder/'species.topology.nwk').write_text(topology(sr)+';\n')
                    (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{x.lower()}\t{x}\n' for x in 'ABCDEFGH'[:n]))
                    dna=sequences(truth,500,np.random.default_rng(seed+500));ts.dump(str(folder/'ancestry.trees'))
                    for sites in [100,500]:
                        short={g:s[:sites] for g,s in dna.items()};(folder/f'n{sites}.fasta').write_text(''.join(f'>{g}\n{s}\n' for g,s in sorted(short.items())))
                        for start in ['NJ','random']:
                            (folder/f'n{sites}.{start}.nwk').write_text(nj_start(short,seed+sites) if start=='NJ' else random_start(short,seed+555))
                            rows.append(dict(id=f'{family}-n{sites}-{start}',family=family,species=n,sites=sites,start=start,shape=shape,interval=interval,stratum=f'{shape}-t{interval}',directory=str(folder.relative_to(ROOT))))
    dump(BASE/'datasets.json',rows);dump(BASE/'input-sha256.json',{str(p.relative_to(BASE)):sha(p) for p in BASE.rglob('*') if p.is_file()})
    print('Frozen 48 genealogies, 192 inputs, 960 runs')

def run():
    frozen();rows=[]
    for index,d in enumerate(json.loads((BASE/'datasets.json').read_text())):
        offset=index%len(METHODS)
        for method in METHODS[offset:]+METHODS[:offset]:
            out=BASE/'runs'/d['id']/method
            if (out/'result.json').exists():rows.append(json.loads((out/'result.json').read_text()));continue
            assert not out.exists(),out;out.mkdir(parents=True);data=ROOT/d['directory']
            unknown=method.startswith('unknown');species=data/('species.topology.nwk' if unknown else 'species.nwk')
            cmd=[str(UNKNOWN if unknown else KNOWN),'infer',str(species),str(data/'mapping.tsv'),str(data/f'n{d["sites"]}.fasta'),str(data/f'n{d["sites"]}.{d["start"]}.nwk'),
                 'topology-prior' if unknown else 'coalescent',method.removeprefix('unknown') if unknown else 'sequence' if method=='sequence' else 'sum',str(out/'result'),'200000','30']
            dump(out/'command.json',dict(argv=cmd))
            with (out/'stdout.log').open('w') as stdout,(out/'stderr.log').open('w') as stderr:
                result=subprocess.run(cmd,stdout=stdout,stderr=stderr,timeout=60)
            row=dict(**d,method=method,status='success' if result.returncode==0 else 'partial' if result.returncode==6 else 'failed',exit_code=result.returncode)
            if result.returncode in [0,6]:
                record=json.loads((out/'result.run.json').read_text());tree=(out/'result.gene_tree.nwk').read_text()
                row.update(record=record,tree=tree,metrics=metrics(parse((data/'truth.nwk').read_text()),parse(tree)))
                if unknown:assert not record['input_species_lengths_used'] and not record['known_coalescent_parameters']
            dump(out/'result.json',row);rows.append(row)
        print(f'completed {index+1}/192 {dict(Counter(r["status"] for r in rows))}',flush=True)
    dump(BASE/'results.json',rows)

def analyze():
    frozen();rows=json.loads((BASE/'results.json').read_text());assert len(rows)==960
    report={}
    for n in [4,8]:
        for sites in [100,500]:
            group=[r for r in rows if r['species']==n and r['sites']==sites];methods={}
            for method in METHODS:
                sub=[r for r in group if r['method']==method];good=[r for r in sub if 'metrics' in r]
                methods[method]=dict(RF=float(np.mean([r['metrics']['unrooted_rf_normalized'] for r in good])),statuses=dict(Counter(r['status'] for r in sub)),mean_seconds=float(np.mean([r['record']['elapsed_seconds'] for r in good])))
            report[f'{n}-species:n{sites}']=dict(methods=methods,pairs={m+'-sequence':paired(group,m,'sequence') for m in METHODS[1:]})
    result=dict(independent_genealogies=48,statuses=dict(Counter(r['status'] for r in rows)),results=report,
        limits='Discrete branch prior, not fitted demography or gene-time integrated sequence likelihood.')
    dump(BASE/'analysis.json',result);dump(ROOT/'docs/validation/msc-unknown-summary.json',result)
    print(json.dumps(result,indent=2))

if __name__=='__main__':globals()[sys.argv[1]]()
