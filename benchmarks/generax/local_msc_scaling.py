"""Diagnostic-only native scaling; no global DTLX scoring/search is timed."""
import argparse,copy,hashlib,json,os,subprocess,time
from pathlib import Path
import numpy as np
from dtlx_generate import jc_sequences,newick
from local_msc_verify import check_regions

ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);o=p.parse_args();base=o.directory.resolve();assert not base.exists();base.mkdir(parents=True)
    binary=ROOT/'build-local-msc/aioi_local_msc_diagnostic'
    frozen=json.loads((ROOT/'benchmarks/results/local-msc-heldout/evaluation-protocol.json').read_text())
    sources={**frozen['source_sha256'],str(Path(__file__).relative_to(ROOT)):sha(Path(__file__)), 'benchmarks/local_msc_diagnostic.cpp':sha(ROOT/'benchmarks/local_msc_diagnostic.cpp')}
    binaries={str(binary.relative_to(ROOT)):sha(binary),**{str(p.relative_to(ROOT)):sha(p) for p in (binary.parent/'lib').glob('*') if p.is_file()}}
    protocol=dict(seed=2026101719,sizes=[32,128,1000],sites=[100,500],repeats=3,shape='balanced',substitution='JC',sequence_branch_length=.1,prior_mean=1,windows=16,budget=8192,threads=1,scope='Only local diagnostic creation/output; no global likelihood or gene-tree search.',source_sha256=sources,binary_sha256=binaries)
    dump(base/'protocol.json',protocol)
    def verify():
        for name,h in sources.items():assert sha(ROOT/name)==h,name
        for name,h in binaries.items():assert sha(ROOT/name)==h,name
    rows=[];error=0.;checks=0
    for n in protocol['sizes']:
        def build(labels):
            if len(labels)==1:return dict(label=labels[0],length=.1,children=[])
            k=len(labels)//2;return dict(label='',length=.1,children=[build(labels[:k]),build(labels[k:])])
        species=build([f'S{i:04d}' for i in range(n)]);gene=copy.deepcopy(species)
        def relabel(node):
            if not node['children']:node['label']='g'+node['label'][1:]
            for c in node['children']:relabel(c)
        relabel(gene);sequences=jc_sequences(gene,500,np.random.default_rng(protocol['seed']+n))
        for sites in protocol['sites']:
            folder=base/f's{n}-n{sites}';folder.mkdir();sp=folder/'species.nwk';fa=folder/'alignment.fasta';mp=folder/'mapping.tsv'
            sp.write_text(newick(species)+'\n');fa.write_text(''.join(f'>{g}\n{s[:sites]}\n' for g,s in sequences.items()));mp.write_text('gene\tspecies\n'+''.join(f'g{i:04d}\tS{i:04d}\n' for i in range(n)))
            previous=None
            for repeat in range(protocol['repeats']):
                verify();command=[str(binary),str(sp),str(fa),str(mp),'1','16','8192'];dump(folder/f'command-{repeat}.json',command)
                start=time.perf_counter();r=subprocess.run(['/usr/bin/time','-l',*command],capture_output=True,text=True,check=True,timeout=60,env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1'));wall=time.perf_counter()-start
                (folder/f'time-{repeat}.log').write_text(r.stderr);guide=json.loads(r.stdout);dump(folder/f'diagnostic-{repeat}.json',guide)
                assert guide['potential_windows']==n-3 and guide['windows']==16 and guide['profile_evaluations']<=8192
                if previous is not None:assert previous==guide
                previous=guide
                rss=next(int(line.split()[0]) for line in r.stderr.splitlines() if 'maximum resident set size' in line)
                rows.append(dict(species=n,sites=sites,repeat=repeat,wall_seconds=wall,peak_rss_bytes=rss,profile_evaluations=guide['profile_evaluations'],potential_windows=guide['potential_windows'],windows=guide['windows']))
                if repeat==0:
                    # Independently induce only four labels, avoiding an all-pairs
                    # distance table on the 1000-tip input during verification.
                    for window in guide['regions']:
                        selected=set(window['genes'])
                        def prune(node):
                            if not node['children']:return node if node['label'] in selected else None
                            cs=[v for c in node['children'] if (v:=prune(c)) is not None]
                            if not cs:return None
                            return cs[0] if len(cs)==1 else dict(label='',length=.1,children=cs)
                        small=dict(guide,regions=[window]);delta,count=check_regions({'local_msc':small},{g:s[:sites] for g,s in sequences.items()},newick(prune(gene)))
                        error=max(error,delta);checks+=count
    verify();summary=[]
    for n in protocol['sizes']:
        for sites in protocol['sites']:
            cell=[r for r in rows if r['species']==n and r['sites']==sites]
            summary.append(dict(species=n,sites=sites,median_wall_seconds=float(np.median([r['wall_seconds'] for r in cell])),maximum_rss_bytes=max(r['peak_rss_bytes'] for r in cell),profile_evaluations=cell[0]['profile_evaluations'],windows=16,potential_windows=n-3))
    result=dict(scope=protocol['scope'],runs=len(rows),rows=rows,summary=summary,independent_quartet_profile_checks=checks,maximum_sequence_log_error=error,source_binary_library_hashes_verified=True)
    dump(base/'summary.json',result);dump(base/'sha256.json',{str(p.relative_to(base)):sha(p) for p in base.rglob('*') if p.is_file() and p.name!='sha256.json'});print(json.dumps(result,indent=2))

if __name__=='__main__':main()
