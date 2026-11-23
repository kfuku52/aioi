"""Independent checks of the labelled genealogy inputs, independent of inference."""
from collections import Counter
import gzip
import json
import math
from scipy.stats import binomtest
from prepare import OUT, coalescent, fair
def records(path):
    with gzip.open(path, "rt") as f:
        yield from map(json.loads, f)
from trees import parse, summary

def main():
    tests=Counter()
    total=Counter()
    seen=set()
    for fam in records(OUT/'inputs.jsonl.gz'):
        assert fam['family'] not in seen
        seen.add(fam['family'])
        genes,clades,_,_=summary(parse(fam['true_tree']))
        assert genes==set(fam['mapping'])
        if fam['panel']!='msc': continue
        idx=int(fam['family'].rsplit('-',1)[1]);pulse=int(fam['regime']=='transfer')
        assert coalescent(fam['population_size'],pulse,idx)==fam
        if pulse:continue
        nodes,_=parse(fam['species'])
        # First cherry and one taxon from the adjoining sister cherry define a
        # three-species MSC with an internal branch of length 0.2 generations.
        a,b,c=['g'+n['label'] for n in nodes if not n['children']][:3]
        trio={a,b,c}
        concordant=any(clade&trio=={a,b} for clade in clades)
        ne=fam['population_size'];tests[ne]+=int(not concordant);total[ne]+=1
    assert len(seen)==1600
    checks={}
    for ne,n in total.items():
        expected=(2/3)*math.exp(-.2/ne); k=tests[ne]
        checks[str(ne)]=dict(families=n,discordant=k,expected_fraction=expected,binomial_p=binomtest(k,n,expected).pvalue)
    fair.dump(OUT/'generator-check.json',dict(independent_families=len(seen),msc_inputs_exactly_regenerated=400,
        vertical_triples=checks,scope='One three-species marginal per vertical family; descriptive check of the Kingman scale. No case selected or excluded by this check.'))
    print(checks)
if __name__=='__main__':main()
