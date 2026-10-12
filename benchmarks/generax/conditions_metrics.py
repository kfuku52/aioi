"""Exact RF and reproducible quartet subsampling for larger stress families."""
import math,random
from trees import metrics as exact_metrics,summary,distances

def metrics(truth,estimate):
    a,b=summary(truth),summary(estimate);assert a[0]==b[0]
    if len(a[0])<=40:
        result=exact_metrics(truth,estimate);result['quartet_mode']='exact';return result
    da,db=distances(truth),distances(estimate);labels=sorted(a[0]);rng=random.Random(20261023);wrong=0;n=20000
    for _ in range(n):
        x,y,z,w=rng.sample(labels,4)
        sa=[da[x,y]+da[z,w],da[x,z]+da[y,w],da[x,w]+da[y,z]]
        sb=[db[x,y]+db[z,w],db[x,z]+db[y,w],db[x,w]+db[y,z]]
        assert sa.count(min(sa))==sb.count(min(sb))==1
        wrong+=sa.index(min(sa))!=sb.index(min(sb))
    rooted=len(a[1]^b[1]);unrooted=len(a[2]^b[2]);p=wrong/n
    return dict(rooted_rf=rooted,rooted_rf_normalized=rooted/(2*(len(labels)-2)),unrooted_rf=unrooted,
                unrooted_rf_normalized=unrooted/(2*(len(labels)-3)),quartet_error=p,quartets=n,
                quartet_total=math.comb(len(labels),4),quartet_mode='uniform_with_replacement_20000_seed_20261023',
                quartet_MC_standard_error=math.sqrt(p*(1-p)/n),root_correct=a[3]==b[3],topology_exact=unrooted==0,
                rooted_tree_exact=rooted==0)
