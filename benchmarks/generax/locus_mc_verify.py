"""Analytic continuous-time count laws and Monte Carlo uncertainty checks."""
import argparse,json,math,subprocess
from pathlib import Path
from locus_msc_verify import ROOT,oracle

def main():
    p=argparse.ArgumentParser();p.add_argument('--executable',type=Path,required=True);p.add_argument('--mode',choices=['DLMSC_MC','DTLMSC_MC'],required=True);p.add_argument('--output',type=Path,required=True);o=p.parse_args();o.output.mkdir(parents=True,exist_ok=True)
    queries=0;checks=[]
    def call(mapping,trees,d,t,l,samples=8192,seed=91,mode=None,tag='case'):
        nonlocal queries
        folder=o.output/f'{queries:03d}-{tag}';queries+=1;folder.mkdir(exist_ok=True)
        sp=folder/'species.nwk';mp=folder/'mapping.tsv';gp=folder/'genes.tsv'
        sp.write_text('(A:1,B:1);\n');mp.write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in mapping.items()));gp.write_text(''.join(f'{k}\t{v}\n' for k,v in trees.items()))
        cmd=[str(o.executable.resolve()),'probabilities',str(sp),mode or o.mode,str(d),str(t),str(l),'1',str(samples),str(seed),str(mp),str(gp),'none']
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=180);assert r.returncode==0,(cmd,r.stderr)
        (folder/'output.jsonl').write_text(r.stdout);(folder/'command.json').write_text(json.dumps(cmd,indent=2)+'\n');lines=[json.loads(s) for s in r.stdout.splitlines()]
        assert lines[0]['continuous_time'] and not lines[0]['model_event_limit'];return lines[0],{v['id']:v for v in lines[1:]}
    # Root split with zero D/T/L: all loci/genetic probability is unchanged.
    info,got=call(dict(a='A',b='B'),{'ab':'(a,b);'},0,0,0,samples=128,tag='zero-rates')
    assert got['ab']['probability']==1 and got['ab']['Monte_Carlo_standard_error']==0
    checks.append(dict(test='zero_rates_MSC_two_species_limit',passed=True))
    # Full pure-birth count law, no event cap: independent shifted geometrics.
    info,got=call(dict(a='A',b='B'),{'ab':'(a,b);'},.35,0,0,samples=32768,tag='pure-birth')
    q=math.exp(-.35);maximum_z=0
    for a in range(1,4):
        for b in range(1,4):
            want=q*q*(1-q)**(a+b-2);observed=info['copy_count_distribution'].get(f'A:{a},B:{b}',0)
            z=abs(observed-want)/math.sqrt(want*(1-want)/32768);maximum_z=max(maximum_z,z);assert z<6
    assert any(int(part.split(':')[1])>3 for key in info['copy_count_distribution'] for part in key.split(','))
    checks.append(dict(test='unbounded_continuous_pure_birth_counts',samples=32768,maximum_z=maximum_z))
    # Pure death extinction probability is analytic, even above event cap=2.
    info,got=call(dict(a='A',b='B'),{'ab':'(a,b);'},0,0,.4,samples=32768,tag='pure-loss')
    want=math.exp(-.8);value=got['ab']['probability'];se=got['ab']['Monte_Carlo_standard_error']
    assert abs(value-want)<6*se;assert abs(info['copy_count_distribution']['A:0,B:0']-(1-math.exp(-.4))**2)<.015
    checks.append(dict(test='continuous_pure_loss',probability=value,analytic=want,reported_standard_error=se))
    # Fixed empirical history mixture normalizes over all genealogies for counts.
    mapping=dict(a0='A',a1='A',b0='B');trees={str(i):oracle.key(tree)+';' for i,tree in enumerate(oracle.trees(tuple(mapping)))}
    t=.2 if o.mode=='DTLMSC_MC' else 0
    info,got=call(mapping,trees,.25,t,.2,samples=8192,tag='three-copy')
    total=sum(v['probability'] for v in got.values());assert abs(total-info['copy_count_distribution']['A:2,B:1'])<1e-11
    assert all(v['Monte_Carlo_standard_error']>0 for v in got.values())
    checks.append(dict(test='joint_topology_sum_equals_sampled_count_mass',probability=total,samples=8192))
    if o.mode=='DTLMSC_MC':
        _,dl=call(mapping,trees,.25,0,.2,samples=2048,mode='DLMSC_MC',tag='DL-limit')
        _,dtl=call(mapping,trees,.25,0,.2,samples=2048,mode='DTLMSC_MC',tag='DTL-limit')
        assert all(dl[k]['probability']==dtl[k]['probability'] for k in dl)
        checks.append(dict(test='continuous_T_zero_equals_DL_same_seed',passed=True))
    record=dict(status='passed',mode=o.mode,checks=checks,queries=queries,semantics='Monte Carlo likelihood approximation with exact conditional coalescent per history; fixed population size and locus rates.')
    (o.output/'verification.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record,indent=2))

if __name__=='__main__':main()
