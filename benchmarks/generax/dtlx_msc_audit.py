"""Independent triplet MSC probability check in haploid coalescent units."""
import json,math
from pathlib import Path
import msprime
from dtlx_generate import dump
results=[]
for interval in [.2,2.]:
    species=f'((A:0.1,B:0.1):{interval},C:{.1+interval});'
    demography=msprime.Demography.from_species_tree(species,initial_size=1,generation_time=1,time_units='yr')
    counts=[0,0,0];draws=10000
    for ts in msprime.sim_ancestry(samples={'A':1,'B':1,'C':1},demography=demography,ploidy=1,recombination_rate=0,sequence_length=1,random_seed=20261056+int(interval*10),num_replicates=draws):
        tree=ts.first();samples={ts.population(ts.node(u).population).metadata['name']:u for u in ts.samples()}
        pairs=[('A','B'),('A','C'),('B','C')];roots=[tree.mrca(samples[a],samples[b])!=tree.root for a,b in pairs];assert sum(roots)==1
        counts[roots.index(True)]+=1
    expected=[1-2/3*math.exp(-interval),math.exp(-interval)/3,math.exp(-interval)/3]
    observed=[c/draws for c in counts]
    assert all(abs(o-p)<=7*math.sqrt(p*(1-p)/draws)+2/draws for o,p in zip(observed,expected))
    results.append(dict(internal_interval=interval,population_size=1,ploidy=1,draws=draws,counts=counts,observed=observed,analytic_expected=expected))
result=dict(status='passed',msprime_version=msprime.__version__,conditions=results);dump(Path('docs/validation/dtlx-msc-audit.json'),result);print(json.dumps(result,indent=2))
