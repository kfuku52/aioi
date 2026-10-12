"""Independent count-state transitions, topology sums and zero-rate limits."""
import argparse,importlib.util,json,math,subprocess
from pathlib import Path
from collections import defaultdict

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('trees_exact',ROOT/'reference/verify_x1_channel.py')
oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)

def count_markov(d,t,l,steps,cap):
    states={(1,1,0):1.}
    for _ in range(steps):
        out=defaultdict(float)
        for (a,b,e),p in states.items():
            rate=(a+b)*(d+t+l)
            if e==cap or rate==0:out[a,b,e]+=p;continue
            no=math.exp(-rate/steps);out[a,b,e]+=p*no;scale=p*(1-no)/rate
            if a:
                out[a+1,b,e+1]+=scale*a*d
                out[a,b+1,e+1]+=scale*a*t
                out[a-1,b,e+1]+=scale*a*l
            if b:
                out[a,b+1,e+1]+=scale*b*d
                out[a+1,b,e+1]+=scale*b*t
                out[a,b-1,e+1]+=scale*b*l
        states=dict(out)
    result=defaultdict(float)
    for (a,b,e),p in states.items():result[f'A:{a},B:{b}']+=p
    return dict(result)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--executable',type=Path,required=True);parser.add_argument('--mode',choices=['DLMSC','DTLMSC'],required=True);parser.add_argument('--output',type=Path,required=True)
    o=parser.parse_args();o.output.mkdir(parents=True,exist_ok=True);records=[];queries=0;maximum=0
    def call(species,mapping,trees,d=.25,t=0,l=.2,steps=4,cap=2,mode=None,asc='at-least-one',tag='test'):
        nonlocal queries
        folder=o.output/f'{queries:03d}-{tag}';queries+=1;folder.mkdir(exist_ok=True)
        sp=folder/'species.nwk';mp=folder/'mapping.tsv';gp=folder/'genes.tsv'
        sp.write_text(species+'\n');mp.write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in mapping.items()));gp.write_text(''.join(f'{k}\t{tree.strip()}\n' for k,tree in trees.items()))
        cmd=[str(o.executable.resolve()),'probabilities',str(sp),mode or o.mode,str(d),str(t),str(l),'1',str(steps),str(cap),str(mp),str(gp),asc]
        result=subprocess.run(cmd,capture_output=True,text=True,timeout=120);assert result.returncode==0,(cmd,result.stderr)
        (folder/'command.json').write_text(json.dumps(cmd,indent=2)+'\n');(folder/'stdout.jsonl').write_text(result.stdout)
        lines=[json.loads(s) for s in result.stdout.splitlines()];return lines[0],{r['id']:r for r in lines[1:]}
    # No-D/T/L returns the analytic three-taxon MSC, without fake scores.
    trees={'AB':'((a,b),c);','AC':'((a,c),b);','BC':'((b,c),a);'}
    info,got=call('((A:.4,B:.4):.6,C:1);',dict(a='A',b='B',c='C'),trees,d=0,l=0,tag='MSC-limit')
    expected=[1-2*math.exp(-.6)/3,math.exp(-.6)/3,math.exp(-.6)/3]
    assert max(abs(got[k]['probability']-p) for k,p in zip(trees,expected))<1e-11
    records.append(dict(test='ordinary_MSC_limit',passed=True))
    t=.2 if o.mode=='DTLMSC' else 0
    expected_counts=count_markov(.25,t,.2,4,2)
    normalized_mass=0;topology_checks=0
    for key,probability in sorted(expected_counts.items()):
        a,b=[int(x.split(':')[1]) for x in key.split(',')]
        if not probability or a+b==0 or a+b>4:continue
        labels=['a'+str(i) for i in range(a)]+['b'+str(i) for i in range(b)]
        mapping={g:'A' if g.startswith('a') else 'B' for g in labels}
        trees={str(i):oracle.key(tree)+';' for i,tree in enumerate(oracle.trees(tuple(labels)))}
        info,got=call('(A:1,B:1);',mapping,trees,t=t,tag=key.replace(':','-'))
        error=max(abs(info['copy_count_distribution'].get(k,0)-v) for k,v in expected_counts.items())
        assert error<1e-11 and abs(info['history_mass']-1)<1e-11
        total=sum(r['probability'] for r in got.values());want=probability/info['nonempty_probability']
        maximum=max(maximum,abs(total-want),error);assert abs(total-want)<2e-10,(key,total,want)
        normalized_mass+=total;topology_checks+=len(got)
    assert abs(normalized_mass-1)<2e-10
    records.append(dict(test='independent_count_Markov_and_topology_normalization',gene_topologies=topology_checks,maximum_error=maximum))
    # Pure loss with two samples has a known continuous limit. The lattice
    # approximation approaches it as the step decreases; cap=2 is inactive.
    target=(1-math.exp(-.4))**2;errors=[]
    for steps in [4,8,16]:
        info,_=call('(A:1,B:1);',dict(a='A',b='B'),{'ab':'(a,b);'},d=0,t=0,l=.4,steps=steps,tag='loss-limit')
        errors.append(abs(info['copy_count_distribution']['A:0,B:0']-target))
    assert errors[2]<errors[1]<errors[0]
    records.append(dict(test='pure_loss_time_lattice_convergence',errors=errors))
    # Joint T=0 model is exactly the DL restriction, including sample labels.
    if o.mode=='DTLMSC':
        mapping=dict(a0='A',a1='A',b0='B');trees={str(i):oracle.key(tree)+';' for i,tree in enumerate(oracle.trees(tuple(mapping)))}
        dl,x=call('(A:1,B:1);',mapping,trees,mode='DLMSC',tag='DL-boundary')
        dtl,y=call('(A:1,B:1);',mapping,trees,mode='DTLMSC',tag='DTL-boundary')
        assert dl['copy_count_distribution']==dtl['copy_count_distribution']
        assert all(x[k]['probability']==y[k]['probability'] for k in x)
        info,positive=call('(A:1,B:1);',mapping,trees,d=0,t=.3,l=0,tag='transfer-only')
        assert all(abs(r['conditional_event_expectations_D_T_L'][1]-1)<1e-11 for r in positive.values())
        records.append(dict(test='T_zero_equals_DL_and_transfer_only_posterior',passed=True))
    record=dict(status='passed',mode=o.mode,queries=queries,checks=records,limits='Finite event-stopped time lattice; fixed demography, 2..3 species, <=4 genes.')
    (o.output/'verification.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))

if __name__=='__main__':main()
