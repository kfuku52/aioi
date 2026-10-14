"""Development-only generators and exact RF for dated expanded studies."""
import math
import random
from pathlib import Path
from trees import parse, summary, nj_start

def species_tree(n,rng,balanced=False):
    nodes=[dict(label=f'S{i+1}',children=[],age=0.) for i in range(n)]
    active=list(range(n));time=0.
    if balanced:
        while len(active)>1:
            age=1+max(nodes[x]['age'] for x in active);new=[]
            for k in range(0,len(active),2):
                a,b=active[k:k+2];new.append(len(nodes));nodes.append(dict(label=f'N{len(nodes)}',children=[a,b],age=age))
            active=new
    else:
        while len(active)>1:
            time+=rng.expovariate(len(active))
            a,b=rng.sample(active,2);active.remove(a);active.remove(b);active.append(len(nodes));nodes.append(dict(label=f'N{len(nodes)}',children=[a,b],age=time))
    root=active[0];height=nodes[root]['age']
    for x in nodes:x['age']/=height;x['parent']=None
    for i,x in enumerate(nodes):
        for c in x['children']:nodes[c]['parent']=i
    return nodes,root

def species_nw(s,root,ages=None,lengths=None):
    def visit(i):
        node=s[i];txt=node['label'] if not node['children'] else '('+','.join(visit(c) for c in node['children'])+')'+node['label']
        if i!=root:
            b=lengths[i] if lengths is not None else (ages or [x['age'] for x in s])[node['parent']]-(ages or [x['age'] for x in s])[i]
            txt+=':'+format(b,'.17g')
        return txt
    return visit(root)+';'

def nw(t,lengths=None,root=True):
    txt=t if isinstance(t,str) else '('+','.join(nw(x,lengths,False) for x in t)+')'
    return txt+(';' if root else ':'+format(lengths[shape_key(t)] if lengths else .1,'.17g'))

def shape_key(t):return t if isinstance(t,str) else '('+','.join(sorted(shape_key(x) for x in t))+')'
def leaves(t):return [t] if isinstance(t,str) else leaves(t[0])+leaves(t[1])

def dtl(s,root,rates,rng,stem=.5):
    nodes=[dict(children=[],sp=root)];active={0:root};events=[];lam,tau,mu=rates
    ages=sorted(set([x['age'] for x in s]+[s[root]['age']+stem]),reverse=True)
    for high,low in zip(ages,ages[1:]):
        # Fork in postorder at a common boundary; zero duration branches skipped.
        for e,node in enumerate(s):
            if node['children'] and node['age']==high:
                for g,sp in list(active.items()):
                    if sp!=e:continue
                    del active[g]
                    for child in node['children']:
                        k=len(nodes);nodes.append(dict(children=[],sp=child));nodes[g]['children'].append(k);active[k]=child
                    events.append(dict(type='S',age=high,species=e))
        branches=[i for i,x in enumerate(s) if x['age']<=low and (s[x['parent']]['age'] if x['parent'] is not None else s[root]['age']+stem)>=high]
        local_tau=tau if len(branches)>1 else 0.;age=high
        while active:
            rate=(lam+mu+local_tau)*len(active);wait=rng.expovariate(rate) if rate else math.inf
            if age-wait<=low:break
            age-=wait;g=rng.choice(list(active));e=active.pop(g);u=rng.random()*(lam+mu+local_tau)
            if u<mu:events.append(dict(type='L',age=age,species=e));continue
            recipient=e if u<mu+lam else rng.choice([b for b in branches if b!=e])
            for sp in (e,recipient):
                k=len(nodes);nodes.append(dict(children=[],sp=sp));nodes[g]['children'].append(k);active[k]=sp
            events.append(dict(type='D' if recipient==e else 'T',age=age,donor=e,recipient=recipient))
            if len(nodes)>10000:raise RuntimeError('simulation guard; do not replace a nonempty family')
    mapping={};counter=0
    def prune(g):
        nonlocal counter
        if g in active:
            counter+=1;label=f'g{counter}';mapping[label]=s[active[g]]['label'];return label
        parts=[v for c in nodes[g]['children'] if (v:=prune(c)) is not None]
        return None if not parts else parts[0] if len(parts)==1 else tuple(parts)
    return prune(0),mapping,events

def msc(s,root,rng,population=.35):
    active={i:[x['label']] for i,x in enumerate(s) if not x['children']}
    ages=sorted(set(x['age'] for x in s))+[math.inf]
    for low,high in zip(ages,ages[1:]):
        for e,x in enumerate(s):
            if x['children'] and x['age']==low:active[e]=sum((active.pop(c) for c in x['children']),[])
        for e in list(active):
            t=low
            while len(active[e])>1:
                k=len(active[e]);t+=rng.expovariate(k*(k-1)/(2*population))
                if t>=high:break
                a,b=rng.sample(active[e],2);active[e].remove(a);active[e].remove(b);active[e].append((a,b))
    return active[root][0]

def x1(h,eta,rng):
    if isinstance(h,str):return h
    internal=[i for i in (0,1) if not isinstance(h[i],str)]
    if not internal or rng.random()>=eta:return tuple(x1(t,eta,rng) for t in h)
    i=rng.choice(internal);a,b=h[i];c=h[1-i];a,b,c=[x1(x,eta,rng) for x in (a,b,c)]
    return ((a,c),b) if rng.random()<.5 else ((b,c),a)

def gene_lengths(t,rng):
    result={}
    def visit(t,root=True):
        if not root:result[shape_key(t)]=rng.uniform(.08,.16) if isinstance(t,str) else rng.uniform(.015,.05)
        if not isinstance(t,str):
            for child in t:visit(child,False)
    visit(t);return result

def sequences(t,lengths,rng,sites=300):
    result={}
    def visit(t,seq):
        if isinstance(t,str):result[t]=seq;return
        for child in t:
            b=lengths[shape_key(child)];diag=.25+.75*math.exp(-4*b/3)
            changed=''.join(x if rng.random()<diag else rng.choice([v for v in 'ACGT' if v!=x]) for x in seq)
            visit(child,changed)
    visit(t,''.join(rng.choice('ACGT') for _ in range(sites)));return result

def write_gene_inputs(folder,t,mapping,rng,sites=300):
    folder.mkdir(parents=True);lengths=gene_lengths(t,rng);seq=sequences(t,lengths,rng,sites)
    (folder/'truth.nwk').write_text(nw(t,lengths)+'\n')
    (folder/'alignment.fa').write_text(''.join(f'>{x}\n{seq[x]}\n' for x in sorted(seq)))
    (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{x}\t{mapping[x]}\n' for x in sorted(mapping)))
    start=next(iter(seq))+':0;' if len(seq)==1 else '('+','.join(f'{x}:0.1' for x in seq)+');' if len(seq)==2 else nj_start(seq,rng.randrange(2**31))
    (folder/'initial.nwk').write_text(start+'\n');return lengths

def rf(truth,estimate):
    a,b=summary(truth),summary(estimate);assert a[0]==b[0];n=len(a[0])
    return dict(rooted_rf=len(a[1]^b[1]),unrooted_rf=len(a[2]^b[2]),rooted_rf_normalized=len(a[1]^b[1])/(2*(n-2)),unrooted_rf_normalized=len(a[2]^b[2])/(2*(n-3)),root_correct=a[3]==b[3],topology_exact=a[2]==b[2]) if n>=4 else None
