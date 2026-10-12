"""Exact X-only template coverage, and joint root/eta likelihood barriers."""
import importlib.util,json
from fractions import Fraction as Q
from pathlib import Path
from trees import parse,summary
from dtlx_generate import dump
out=Path('benchmarks/results/dtlx-cause-diagnostics');base=Path('benchmarks/results/dtlx-heldout');spec=importlib.util.spec_from_file_location('x1',Path('reference/verify_x1_channel.py'));oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
def form(text):
 n,r=parse(text)
 def v(i):return n[i]['label'] if not n[i]['children'] else oracle.node(*(v(c) for c in n[i]['children']))
 return v(r)
def induced(folder):
 m={s:g for g,s in [l.split('\t') for l in (folder/'mapping.tsv').read_text().splitlines()[1:]]};n,r=parse((folder/'species.nwk').read_text())
 def v(i):
  if not n[i]['children']:return m.get(n[i]['label'])
  cs=[t for t in (v(c) for c in n[i]['children']) if t is not None];return cs[0] if len(cs)==1 else oracle.node(*cs) if cs else None
 return v(r)
def U(t):return summary(parse(oracle.key(t)+';'))[2]
coverage=[]
for folder in sorted((base/'data').glob('msc*')):
 h=induced(folder);g=form((folder/'eta-None.G.nwk').read_text());dist=dict(oracle.channel(h,Q(1,2)));p=dist.get(g,Q(0));pu=sum(v for t,v in dist.items() if U(t)==U(g))
 coverage.append(dict(family=folder.name,rooted_truth_reachable=p>0,unrooted_truth_reachable=pu>0,rooted_probability_at_eta_half=str(p),unrooted_probability_at_eta_half=str(pu),support=len(dist),sum=str(sum(dist.values())),scope='X1 from the species-induced zero-DTL template only, not full DTLX with positive D/T/L. Interior eta support covers boundary supports.'))
folder=base/'data/x1-06-s8';h=induced(folder);rank=json.loads((out/'six-rankings.json').read_text());item=next(r for r in rank if r['alignment']=='eta0.05-n100' and r['model']=='X_ml');g=form(item['winner']['tree'])
# Interpolate exact coefficients up to n-2; no polynomial fit to floating data.
degree=len(oracle.tips(h))-2;xs=[Q(i,degree) for i in range(degree+1)];ys=[dict(oracle.channel(h,x)).get(g,Q(0)) for x in xs];A=[[x**j for j in range(degree+1)]+[y] for x,y in zip(xs,ys)]
for j in range(degree+1):
 k=next(k for k in range(j,degree+1) if A[k][j]);A[j],A[k]=A[k],A[j];p=A[j][j];A[j]=[v/p for v in A[j]]
 for k in range(degree+1):
  if k!=j:
   p=A[k][j];A[k]=[a-p*b for a,b in zip(A[k],A[j])]
coefficients=[str(row[-1]) for row in A];new_at_third=dict(oracle.channel(h,Q(1,3))).get(g,Q(0));new_at_one=dict(oracle.channel(h,Q(1))).get(g,Q(0));barrier=dict(template=oracle.key(h),new_root_tree=oracle.key(g),same_unrooted_as_original_X=U(g)==U(form(json.loads((out/'inventory.json').read_text())['six_case_channel'][0]['returned_tree']+';')),new_root_polynomial=coefficients,old_root_probability_eta_third='2/27',new_root_probability_eta_third=str(new_at_third),new_root_probability_eta_one=str(new_at_one),old_root_probability_eta_one='0',scope='Changing only root or only eta decreases likelihood from the eta=1/3 basin; changing both can increase it. This improves objective, not RF.')
dump(out/'coverage.json',dict(MSC_template_coverage=coverage,root_eta_barrier=barrier));print(json.dumps(dict(rooted_reachable=sum(c['rooted_truth_reachable'] for c in coverage),unrooted_reachable=sum(c['unrooted_truth_reachable'] for c in coverage),families=len(coverage),barrier=barrier),indent=2))
