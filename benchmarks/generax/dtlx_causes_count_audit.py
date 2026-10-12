"""Audit diagnostic copy-count conditioning before interpreting it."""
import json,math,subprocess
from collections import Counter
from pathlib import Path
import numpy as np
from dtlx_generate import dump,undated_history
out=Path('benchmarks/results/dtlx-cause-diagnostics').resolve();exe=out/'aioi_dtlx_causes';work=out/'count-audit';work.mkdir(exist_ok=True)
(work/'one.nwk').write_text('S;\n');(work/'one.tsv').write_text('gene\tspecies\ng\tS\n');(work/'one-rates.tsv').write_text('birth 0.2 0 0\nbirth_loss 0.2 0 0.15\n')
p=subprocess.run([str(exe),'counts',str(work/'one.nwk'),str(work/'one.tsv'),str(work/'one-rates.tsv'),'30'],capture_output=True,text=True);assert p.returncode==0,p.stderr
rows=[json.loads(x) for x in p.stdout.splitlines()];maximum=0
for r in rows:
 d,l=(.2,0) if r['id']=='birth' else (.2,.15);ps=1/(1+d+l);pd=d/(1+d+l);pl=l/(1+d+l);E=(1-math.sqrt(1-4*pd*pl))/(2*pd)
 assert abs(r['mass'][0]-E)<1e-12
 for n in range(1,31):
  catalan=math.comb(2*(n-1),n-1)/n;expected=catalan*pd**(n-1)*ps**n/(1-2*pd*E)**(2*n-1);delta=abs(r['mass'][n]-expected);maximum=max(maximum,delta);assert delta<1e-12
folder=Path('benchmarks/results/dtlx-heldout/data/x1-06-s8').resolve();(work/'multi-rates.tsv').write_text('zero 0 0 0\ngenerating 0.12 0.06 0.2\n')
p=subprocess.run([str(exe),'counts',str(folder/'species.nwk'),str(folder/'mapping.tsv'),str(work/'multi-rates.tsv'),'22'],capture_output=True,text=True);assert p.returncode==0,p.stderr
rows=[json.loads(x) for x in p.stdout.splitlines()];from trees import parse
nodes,root=parse((folder/'species.nwk').read_text());sizes={}
def visit(i):sizes[i]=1 if not nodes[i]['children'] else sum(visit(c) for c in nodes[i]['children']);return sizes[i]
visit(root);expected=Counter(sizes.values());zero=next(r for r in rows if r['id']=='zero')['mass'];assert all(abs(v-expected[k]/len(nodes))<1e-13 for k,v in enumerate(zero))
mass=next(r for r in rows if r['id']=='generating')['mass'];assert all(x>=0 for x in mass) and sum(mass)<=1+1e-12
rng=np.random.default_rng(20261071);draws=50000;observed=Counter();caps=0
for _ in range(draws):
 try:h,events,origin=undated_history((folder/'species.nwk').read_text(),rng,(.12,.06,.2))
 except RuntimeError:caps+=1;continue
 def leaves(n):return 0 if n is None else 1 if not n['children'] else sum(leaves(c) for c in n['children'])
 observed[leaves(h)]+=1
assert caps==0
for k,v in enumerate(mass):
 delta=abs(observed[k]/draws-v);assert delta<=7*math.sqrt(v*(1-v)/draws)+2/draws,(k,v,observed[k]/draws)
z=sum(mass[6:23]);frequency=sum(v for k,v in observed.items() if 6<=k<=22)/draws
result=dict(status='passed',single_species_analytic_maximum_delta=maximum,deterministic_species_count_distribution=True,independent_forward_draws=draws,event_cap_rejections=caps,generating_count_range_probability=z,observed_range_frequency=frequency,mean_count=sum(k*v for k,v in enumerate(mass)),count_mass=mass,observed=dict(observed),scope='rho1 uniform origin finite branching, counts up to22. Range conditional score is diagnostic only; not native product objective.')
dump(out/'count-audit.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ['count_mass','observed']},indent=2))
