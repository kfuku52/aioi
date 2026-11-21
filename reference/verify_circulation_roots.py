"""Independent full rooted pruning with SciPy expm for every edge and amplitude."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import jsonschema
import numpy as np
from scipy.linalg import expm
from scipy.special import logsumexp

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'benchmarks/generax'))
from trees import parse, summary
from edge_speed_aa_verify import fasta

CYCLES=((0,1,2,3),(0,1,3,2),(0,2,1,3))

def direct(tree, data, pi, q, cycles=CYCLES[:1]):
    nodes,r=parse(tree)
    adj=[{} for n in nodes]
    for i,n in enumerate(nodes):
        for child in n['children']:
            if i!=r:
                adj[i][child]=adj[child][i]=nodes[child]['length']
    a,b=nodes[r]['children']
    adj[a][b]=adj[b][a]=nodes[a]['length']+nodes[b]['length']
    masks=dict(A=1,C=2,G=4,T=8,N=15,R=5)
    tips={i:np.array([[(masks[c]>>s)&1 for c in data[n['label']]] for s in range(4)])
          for i,n in enumerate(nodes) if not n['children']}
    all_tips=set(data)
    result={}
    for u,edges in enumerate(adj):
        for v,t in edges.items():
            if u>=v: continue
            scores=[]
            for cycle in cycles:
                for amp in (0,-.4,.4,-.8,.8):
                    joint=np.diag(pi)@q
                    pairs=list(zip(cycle,cycle[1:]+cycle[:1]))
                    delta=amp*min(joint[i,j] for i,j in pairs)
                    for i,j in pairs:
                        joint[i,j]+=delta
                        joint[j,i]-=delta
                    mat=joint/pi[:,None]
                    assert np.allclose(pi@mat,0) and np.allclose(mat.sum(axis=1),0)
                    def visit(at,prev):
                        if at in tips: return tips[at],{nodes[at]['label']}
                        partial=1
                        labels=set()
                        for child,length in adj[at].items():
                            if child==prev: continue
                            vector,labs=visit(child,at)
                            partial=partial*(expm(mat*length)@vector)
                            labels.update(labs)
                        return partial,labels
                    x,labels=visit(u,v)
                    y,_=visit(v,u)
                    half=expm(mat*t/2)
                    scores.append(np.log(pi@((half@x)*(half@y))).sum())
            split=min(tuple(sorted(labels)),tuple(sorted(all_tips-labels)))
            result[split]=logsumexp(scores)-np.log(5*len(cycles))
    return result

def check(binary,work):
    ex=ROOT/'examples'
    genes=fasta(ex/'family.dna.fasta')
    genes['A1']='RN'+genes['A1'][2:]
    fa=work/'seq';fa.write_text(''.join(f'>{a}\n{s}\n' for a,s in genes.items()))
    template=(ex/'initial_gene.nwk').read_text()
    tree=work/'tree';tree.write_text(template.replace('B1:0.10','B1:0').replace('D1:0.15','D1:3.55'))
    args=[str(binary),'evaluate','--alignment',str(fa),'--gene-tree',str(tree),'--mapping',str(ex/'gene_to_species.tsv'),
          '--species-tree',str(ex/'species.nwk'),'--datatype','dna','--model','GTR','--reconciliation','DTLX',
          '--parameter-mode','fixed','--dtl-parameters',str(ex/'reconciliation/native-x1/rates.json'),
          '--x-rate','fixed:0.2','--frequencies','.1,.2,.3,.4','--exchangeabilities','1,2,3,4,5,6','--event-support','dtx']
    oracle=None
    for mad in (False,True):
        for arm in ('sequence','joint','reconciliation'):
            row=json.loads(subprocess.check_output(args+['--root-evidence',arm]+(['--mad-rooting'] if mad else [])))
            jsonschema.validate(row,json.loads((ROOT/'schemas/run.schema.json').read_text()))
            if oracle is None:
                oracle=direct(row['outputs']['gene_tree_newick'],genes,np.array([.1,.2,.3,.4]),np.array(row['substitution_Q']).reshape(4,4),CYCLES)
                assert max(oracle.values())-min(oracle.values())>1e-3
            roots=row['root_support']['roots']
            assert len(roots)==len(oracle)
            logits=[]
            for edge in roots:
                seq=oracle[summary(parse(edge['gene_tree_newick']))[3]]
                if arm!='reconciliation':
                    assert abs(edge['log_sequence_circulation']-seq)<1e-9
                rec=edge['log_reconciliation']
                score=0 if arm=='sequence' else (rec if rec is not None else -np.inf)
                if arm!='reconciliation': score+=seq
                logits.append(score+(edge['log_mad_root_weight'] if mad else 0))
            prob=np.exp(logits-logsumexp(logits))
            assert np.allclose(prob,[e['weight'] for e in roots],rtol=1e-10,atol=1e-12)
    standard=json.loads(subprocess.check_output(args+['--root-evidence','joint']))
    assert standard['root_support']['circulation_cycles']==3
    legacy=json.loads(subprocess.check_output(args+['--root-evidence','joint','--root-cycles','1']))
    single=direct(legacy['outputs']['gene_tree_newick'],genes,np.array([.1,.2,.3,.4]),
                  np.array(legacy['substitution_Q']).reshape(4,4))
    assert legacy['root_support']['circulation_cycles']==1
    for edge in legacy['root_support']['roots']:
        assert abs(edge['log_sequence_circulation']-single[summary(parse(edge['gene_tree_newick']))[3]])<1e-9
    assert subprocess.run(args+['--root-cycles','2'],capture_output=True).returncode!=0
    for options in ([],['--mad-rooting']):
        auto=json.loads(subprocess.check_output(args+options))
        joint=json.loads(subprocess.check_output(args+options+['--root-evidence','joint']))
        rec=json.loads(subprocess.check_output(args+options+['--root-evidence','reconciliation']))
        assert auto['outputs']==rec['outputs'] and auto['scores']==rec['scores']
        for a,j,r in zip(*[v['root_support']['roots'] for v in (auto,joint,rec)],strict=True):
            assert a['gene_tree_newick']==j['gene_tree_newick']==r['gene_tree_newick']
            assert a['weight']==j['weight'] and a['event_sampling_weight']==r['weight']
    explicit_fixed=json.loads(subprocess.check_output(args+['--support-roots','fixed']))
    assert 'stationary_circulation' not in explicit_fixed['root_support']['kind']
    quiet=json.loads(subprocess.check_output(args+['--root-evidence','joint','--root-support','off']))
    assert quiet['root_support'] is None
    assert quiet['outputs']==standard['outputs']
    only_dtl=args.copy()
    only_dtl[only_dtl.index('--reconciliation')+1]='DTL'
    del only_dtl[only_dtl.index('--x-rate'):only_dtl.index('--x-rate')+2]
    del only_dtl[only_dtl.index('--event-support'):only_dtl.index('--event-support')+2]
    assert json.loads(subprocess.check_output(only_dtl+['--root-evidence','joint']))['root_support']['roots']
    # Tiny positive lengths trigger the scaled path on this small tree. Direct
    # pruning still represents every possible site likelihood for these tips.
    import re
    tree.write_text(re.sub(r':[0-9.]+', ':1e-36', template))
    tiny=json.loads(subprocess.check_output(args+['--root-evidence','joint']))
    tiny_scores=direct(tiny['outputs']['gene_tree_newick'],genes,np.array([.1,.2,.3,.4]),
                       np.array(tiny['substitution_Q']).reshape(4,4),CYCLES)
    for edge in tiny['root_support']['roots']:
        key=summary(parse(edge['gene_tree_newick']))[3]
        assert abs(edge['log_sequence_circulation']-tiny_scores[key])<1e-8
    # A strict DL boundary makes some splits infeasible. All sequence roots still
    # appear in the diagnostics; the sampler can draw only from feasible roots.
    zero=work/'zero';zero.write_text('{"duplication":0,"transfer":0,"loss":0}')
    args2=args.copy()
    args2[args2.index('--dtl-parameters')+1]=str(zero)
    args2[args2.index('--x-rate')+1]='fixed:0'
    (work/'tree').write_text('((A1:.1,B1:.1):.2,(C1:.2,D1:.3):.1);')
    fa.write_text(''.join(f'>{a}\n{s}\n' for a,s in genes.items() if a!='A2'))
    mapping=work/'mapping';mapping.write_text('gene\tspecies\nA1\tA\nB1\tB\nC1\tC\nD1\tD\n')
    args2[args2.index('--mapping')+1]=str(mapping)
    row=json.loads(subprocess.check_output(args2+['--root-evidence','sequence']))
    roots=row['root_support']['roots']
    assert any(e['log_reconciliation'] is None and e['event_sampling_weight']==0 and e['weight']>0 for e in roots)
    assert abs(sum(e['event_sampling_weight'] for e in roots)-1)<1e-12
    args2[args2.index('--model')+1]='GTR+G4'
    assert json.loads(subprocess.check_output(args2+['--root-evidence','joint']))['root_support']['circulation_cycles']==3

if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        check(Path(sys.argv[1]).resolve(),Path(tmp))
    print('All-edge direct SciPy likelihoods, root priors, feasibility and native CLI contracts passed')
