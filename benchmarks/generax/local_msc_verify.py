"""Independent quartet topology, exponential marginal and JC profile checks."""
import argparse,json,math,subprocess
from pathlib import Path
import numpy as np
from scipy.integrate import quad
from locus_joint_study import sequence_log
from trees import parse,distances

def check_regions(record,sequences,tree):
    guide=record['local_msc'];maximum=0.;checks=0
    assert not guide['in_objective'] and not guide['is_event_posterior'] and not guide['is_topology_posterior']
    assert not guide['input_species_lengths_used'] and not guide['quartets_independent']
    d=distances(parse(tree));mean=guide['prior_mean']
    for w in guide['regions']:
        a,b,c,e=w['genes'];sums=[d[a,b]+d[c,e],d[a,c]+d[b,e],d[a,e]+d[b,c]]
        assert sums.count(min(sums))==1 and sums.index(min(sums))==w['gene_split']
        marginal=quad(lambda t:math.exp(-t)*math.exp(-t/mean)/mean,0,np.inf,epsabs=1e-12)[0]
        raw=[]
        for j,p in enumerate(w['alternatives']):
            prior=1-2*marginal/3 if j==w['species_split'] else marginal/3
            assert abs(prior-p['MSC_prior'])<1e-11
            ll=sequence_log(p['profile_tree'],{g:sequences[g] for g in w['genes']})
            maximum=max(maximum,abs(ll-p['log_sequence']));assert abs(ll-p['log_sequence'])<2e-8
            raw.append(ll+math.log(prior));checks+=1
        peak=max(raw);normalizer=peak+math.log(sum(math.exp(v-peak) for v in raw))
        assert abs(sum(p['guide_weight'] for p in w['alternatives'])-1)<1e-12
        for p,v in zip(w['alternatives'],raw):assert abs(v-normalizer-p['log_guide_weight'])<2e-8
    return maximum,checks

def main():
    p=argparse.ArgumentParser();p.add_argument('--executable',type=Path,required=True);p.add_argument('--output',type=Path,required=True);o=p.parse_args();o.output.mkdir(parents=True,exist_ok=True)
    sp=o.output/'species.nwk';mp=o.output/'mapping.tsv';fa=o.output/'alignment.fasta';gt=o.output/'gene.nwk';rates=o.output/'rates.json'
    sp.write_text('(((A:1,B:1):2,(C:1,D:1):2):3,(E:2,F:2):4);\n');mp.write_text('gene\tspecies\n'+''.join(f'{s.lower()}\t{s}\n' for s in 'ABCDEF'))
    rng=np.random.default_rng(2026101309);sequences={s.lower():''.join(rng.choice(list('ACGT'),80)) for s in 'ABCDEF'}
    fa.write_text(''.join(f'>{g}\n{s}\n' for g,s in sequences.items()));tree='(((a:.1,c:.1):.1,(b:.1,d:.1):.1):.1,(e:.1,f:.1):.1);';gt.write_text(tree+'\n');rates.write_text('{"duplication":0.1,"transfer":0.05,"loss":0.2}\n')
    command=[str(o.executable.resolve()),'evaluate','--species-tree',str(sp),'--gene-tree',str(gt),'--mapping',str(mp),'--alignment',str(fa),'--datatype','dna','--model','JC','--reconciliation','DTLX','--parameter-mode','fixed','--dtl-parameters',str(rates),'--x-rate','fixed:0.2','--root-support','off']
    baseline=subprocess.run(command,capture_output=True,text=True,check=True);original=json.loads(baseline.stdout)
    maximum=0;total=0;records=[]
    for mean in [.1,1,10]:
        r=subprocess.run(command+['--local-msc','diagnostic','--local-msc-mean',str(mean)],capture_output=True,text=True,check=True)
        record=json.loads(r.stdout);assert record['scores']==original['scores']
        error,checks=check_regions(record,sequences,tree);maximum=max(maximum,error);total+=checks;records.append(record)
    # Unknown-length diagnostic remains invariant to radically changed input lengths.
    sp.write_text('(((A:8,B:2):9,(C:3,D:7):4):5,(E:8,F:2):6);\n')
    r=subprocess.run(command+['--local-msc','diagnostic'],capture_output=True,text=True,check=True)
    record=json.loads(r.stdout);assert record['local_msc']==records[1]['local_msc'];assert record['scores']==original['scores']
    out=dict(status='passed',independent_profile_checks=total,maximum_JC_log_error=maximum,exponential_prior_quadrature_verified=True,unknown_input_lengths_invariant=True,DTLX_objective_unchanged=True)
    (o.output/'verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))

if __name__=='__main__':main()
