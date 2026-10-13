"""Independent eta-anchor/penalty replay; rooted X1 projection counterexample."""
import argparse,json,math,subprocess,sys
from fractions import Fraction
from pathlib import Path
import numpy as np
from local_msc_verify import check_regions
from conditions_verify import independent_sequence
from trees import parse,distances

ROOT=Path(__file__).resolve().parents[2]
def check_eta(record,sequences,tree):
    error,count=check_regions(record,sequences,tree);g=record['local_msc'];h=record['msc_eta'];d=information=0.
    for w in g['regions']:
        values=[v['log_sequence'] for v in w['alternatives']];peak=max(values);q=np.exp(np.array(values)-peak);q/=q.sum()
        d+=1-q[w['species_split']];information+=1+sum(float(x)*math.log(float(x)) for x in q if x>0)/math.log(3)
    d/=len(g['regions']);information/=len(g['regions']);prior=2/(3*(1+g['prior_mean']));slope=1-1.5*prior;anchor=float(np.clip((d-prior)/slope,0,1));precision=h['strength']*max(0,information)*slope*slope if h['mode']=='regularized' else 0.
    for key,x in [('sequence_discordance',d),('sequence_information',information),('MSC_prior_discordance',prior),('surrogate_slope',slope),('anchor',anchor),('effective_precision',precision)]:assert abs(h[key]-x)<2e-10,(key,h[key],x)
    assert not h['exact_X1_projection'] and not h['is_ILS_estimate'] and not h['window_count_multiplies_precision']
    penalty=-precision*(record['model']['eta']-anchor)**2
    assert abs(penalty-record['scores']['log_parameter_prior'])<2e-9
    score=record['scores'];assert abs(score['objective_value']-score['log_sequence']-score['log_reconciliation']-penalty)<2e-8
    return error,count

def projection_counterexample():
    sys.path.insert(0,str(ROOT/'reference'));from verify_x1_channel import channel,node,key
    h=node(node('a','b'),node('c','d'));weights=[]
    for eta in [Fraction(0),Fraction(1,3),Fraction(1)]:
        p=Fraction(0)
        for g,w in channel(h,eta):
            ds=distances(parse(key(g)+';'));sums=[ds['a','b']+ds['c','d'],ds['a','c']+ds['b','d'],ds['a','d']+ds['b','c']]
            if sums.index(min(sums))!=0:p+=w
        assert p==0;weights.append(str(p))
    return dict(rooted_H='((a,b),(c,d))',eta=['0','1/3','1'],exact_X1_unrooted_discordance=weights,single_edge_NNI_discordance=['0','1/3','1'],note='Local unrooted NNI probability cannot be identified with family-rooted X1 eta.')

def main():
    p=argparse.ArgumentParser();p.add_argument('--executable',type=Path,required=True);p.add_argument('--output',type=Path,required=True);o=p.parse_args();o.output.mkdir(parents=True,exist_ok=True)
    sp=o.output/'species.nwk';gt=o.output/'gene.nwk';mp=o.output/'mapping.tsv';fa=o.output/'alignment.fasta'
    sp.write_text('(((A,B),(C,D)),(E,F));\n');tree='(((a:.1,c:.1):.1,(b:.1,d:.1):.1):.1,(e:.1,f:.1):.1);';gt.write_text(tree+'\n');mp.write_text('gene\tspecies\n'+''.join(f'{s.lower()}\t{s}\n' for s in 'ABCDEF'))
    rng=np.random.default_rng(2026101909);sequences={s.lower():''.join(rng.choice(list('ACGT'),100)) for s in 'ABCDEF'};fa.write_text(''.join(f'>{g}\n{s}\n' for g,s in sequences.items()))
    inputs=[str(o.executable.resolve()),'infer','--species-tree',str(sp),'--gene-tree',str(gt),'--mapping',str(mp),'--alignment',str(fa),'--datatype','dna','--model','JC','--reconciliation','DTLX','--parameter-mode','ml','--x-rate','auto','--root-support','off','--max-evaluations','4000','--max-rounds','5']
    maximum=0.;checks=0;replays=0
    for mean in [.1,1,10]:
        for mode in ['proposal','regularized']:
            r=subprocess.run(inputs+['--msc-eta',mode,'--local-msc-mean',str(mean)],capture_output=True,text=True,timeout=60);assert r.returncode in [0,6],r.stderr;record=json.loads(r.stdout);(o.output/f'{mean}-{mode}.json').write_text(json.dumps(record,indent=2)+'\n');delta,n=check_eta(record,sequences,record['outputs']['gene_tree_newick']);maximum=max(maximum,delta);checks+=n
            assert record['search']['evaluations']<=4000 and record['search']['local_msc_profile_evaluations_charged']<=400
            winner=o.output/'winner.nwk';winner.write_text(record['outputs']['gene_tree_newick']+'\n')
            assert abs(independent_sequence(record,winner)-record['scores']['log_sequence'])<2e-8
            rates=o.output/'rates.json';rates.write_text(json.dumps({k:record['model']['dtl_parameters'][k] for k in ['duplication','transfer','loss']}));winner=o.output/'winner.nwk';winner.write_text(record['outputs']['gene_tree_newick']+'\n')
            replay=[str(ROOT/'build-local-msc/aioi'),'evaluate','--species-tree',str(sp),'--gene-tree',str(winner),'--mapping',str(mp),'--alignment',str(fa),'--datatype','dna','--model','JC','--reconciliation','DTLX','--parameter-mode','fixed','--dtl-parameters',str(rates),'--x-rate','fixed:'+format(record['model']['eta'],'.17g'),'--root-support','off']
            fresh=json.loads(subprocess.run(replay,capture_output=True,text=True,check=True,timeout=60).stdout)
            assert abs(fresh['scores']['objective_value']+record['scores']['log_parameter_prior']-record['scores']['objective_value'])<2e-8;replays+=1
    result=dict(status='passed',profile_checks=checks,maximum_sequence_error=maximum,eta_anchor_information_precision_and_penalties=True,dense_archived_score_replays=replays,projection_counterexample=projection_counterexample());(o.output/'verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':main()
