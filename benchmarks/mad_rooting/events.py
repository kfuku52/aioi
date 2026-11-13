# Canonical signatures copied unchanged from ../generax/event_accuracy.py;
# only its tree-shape dependency is inlined to keep the remote worker stdlib-only.
"""Canonical D/T/X events and nonobserved-side loss boundaries, never full L.

Signatures use observed gene labels and descendant species sets, independent of
native stable IDs or GeneRax's generated internal species names. Multiplicity
is retained; binary candidate-universe FPR/accuracy is a separate site metric.
"""
from collections import Counter
import json
import xml.etree.ElementTree as ET
def tips(g):
    return (g,) if isinstance(g,str) else tuple(sorted(tips(g[0])+tips(g[1])))


def signature(g):
    return tuple(sorted((tips(g[0]),tips(g[1]))))

from trees import parse

KINDS=('D','T','T2','Lobs','X')


def key(value):return json.dumps(value,separators=(',',':'))


def tree_clades(tree):
    nodes={n['id']:n for n in tree['nodes']};out={}
    def visit(i):
        n=nodes[i];out[i]=tuple(sorted(x for c in n['children'] for x in visit(c))) if n['children'] else (n['label'],)
        return out[i]
    visit(tree['root']);return out


def species_clades(text):
    nodes,root=parse(text);out={}
    def visit(i):
        n=nodes[i];out[i]=tuple(sorted(x for c in n['children'] for x in visit(c))) if n['children'] else (n['label'],)
        return out[i]
    visit(root);return out


def empty():return {k:[] for k in KINDS}


def finish(out):
    out['T2']=[v for v in out['T'] if all(json.loads(v)[:2])]
    return out


def truth_events(species,history,blocks):
    sp=species_clades(species);events=history['events'];out=empty()
    for ev in events:
        genes=tuple(ev['observed_genes'])
        if not genes or not ev['children']:continue
        a,b=[tuple(events[i]['observed_genes']) for i in ev['children']]
        if ev['event']=='D' and a and b:out['D'].append(key((tuple(sorted((a,b))),sp[ev['species_node']])))
        # Donor-only T and D with one observed child are analytically
        # marginalized in both reconcilers, not reported S1/T1 markers.
        if ev['event']=='T' and b:out['T'].append(key((a,b,sp[ev['species_node']],sp[ev['recipient']])))
        if not (ev['event']=='S' or (ev['event']=='T' and b and not a)):continue
        for child in ev['children']:
            if not events[child]['observed_genes']:
                out['Lobs'].append(key((genes,sp[events[child]['species_node']])))
    for block in blocks:
        u,v=events[block['u']],events[block['v']]
        a,b=[tuple(events[i]['observed_genes']) for i in v['children']]
        c=tuple(sorted(set(u['observed_genes'])-set(v['observed_genes'])))
        first,remaining=(b,a) if block['alternative'] else (a,b)
        out['X'].append(key((tuple(u['observed_genes']),tuple(v['observed_genes']),tuple(sorted(first+c)),remaining)))
    return finish(out)


def native_events(document):
    trees={t['id']:t for t in document['trees']};h=tree_clades(trees['H']);s=tree_clades(trees['S']);g=tree_clades(trees['G']);out=empty()
    for ev in document['reconciliations'][0]['events']:
        a=ev.get('annotations',{});arity=a.get('observed_arity',0)
        if ev['type']=='duplication':
            out['D'].append(key((tuple(sorted(h[i] for i in a['ordered_gene_children'])),s[ev['upper_node']])))
        if ev['type']=='transfer':
            recipient=h[ev['recipient_lower_node']]
            donor=() if arity==1 else h[a['ordered_gene_children'][0]]
            out['T'].append(key((donor,recipient,s[ev['donor_node']],s[ev['recipient_node']])))
        if arity==1:
            out['Lobs'].append(key((h[ev['lower_node']],s[a['marginalized_species']])))
    for transform in document['transformations']:
        for block in transform['blocks']:
            u,v=[h[i] for i in block['source_nodes']]
            # Boundaries identify preserved subtrees, not their target join.
            # Read the actual joined target clade, independently of ordering.
            joined=g[block['target_nodes'][1]];remaining=tuple(sorted(set(u)-set(joined)))
            out['X'].append(key((u,v,joined,remaining)))
    return finish(out)


def generax_events(path,counts_path):
    root=ET.parse(path).getroot()
    for e in root.iter():e.tag=e.tag.split('}')[-1]
    sp={}
    def visit_species(c):
        children=c.findall('clade');value=tuple(sorted(x for child in children for x in visit_species(child))) if children else (c.findtext('name'),)
        sp[c.findtext('name')]=value;return value
    visit_species(root.find('./spTree/phylogeny/clade'))
    out=empty();genes={}
    def events(c):
        es=c.find('eventsRec');return [] if es is None else list(es)
    def visit(c):
        children=c.findall('clade');evs=events(c)
        if any(e.tag=='loss' for e in evs):genes[id(c)]=();return ()
        parts=[visit(child) for child in children]
        value=tuple(sorted(x for part in parts for x in part)) if children else (c.findtext('name'),)
        genes[id(c)]=value
        for ev in evs:
            if ev.tag=='duplication':
                if len(parts)!=2 or not all(parts):raise ValueError('Unexpected GeneRax marginalized duplication')
                out['D'].append(key((tuple(sorted(parts)),sp[ev.attrib['speciesLocation']])))
            elif ev.tag=='branchingOut':
                recipients=[i for i,child in enumerate(children) if any(x.tag=='transferBack' for x in events(child))]
                if len(recipients)!=1 or len(children)!=2:raise ValueError('Ambiguous GeneRax donor/recipient')
                r=recipients[0];incoming=next(x for x in events(children[r]) if x.tag=='transferBack')
                out['T'].append(key((parts[1-r],parts[r],sp[ev.attrib['speciesLocation']],sp[incoming.attrib['destinationSpecies']])))
        for child,part in zip(children,parts):
            if not part:
                loss=next((e for e in events(child) if e.tag=='loss'),None)
                if loss is None:raise ValueError('Empty GeneRax child without loss marker')
                out['Lobs'].append(key((value,sp[loss.attrib['speciesLocation']])))
        return value
    visit(root.find('./recGeneTree/phylogeny/clade'))
    raw={line.split(':')[0]:int(line.split(':')[1]) for line in counts_path.read_text().splitlines()}
    if (len(out['D'])!=raw['D'] or len(out['T'])!=raw['T']+raw['TL'] or len(out['Lobs'])!=raw['SL']+raw['TL']+raw['L']):
        raise ValueError('XML event signatures disagree with native GeneRax counts')
    return finish(out)


class Universe:
    """Truth-H candidate sites fixed independently of every inferred output.

    Outside-universe predictions remain FP in precision/FDR/event Jaccard and
    are exposed separately. Candidate accuracy/FPR is not a whole-tree-space
    accuracy claim and is never the primary headline metric.
    """
    def __init__(self,species,h):
        self.sp=species_clades(species);self.species=set(self.sp.values());self.clades=set();self.joins=set();self.x=set()
        def visit(g):
            self.clades.add(tips(g))
            if isinstance(g,str):return
            self.joins.add(signature(g))
            for side in range(2):
                v,c=g[side],g[1-side]
                if isinstance(v,str):continue
                for first,other in (v,v[::-1]):
                    self.x.add(key((tips(g),tips(v),tuple(sorted(tips(first)+tips(c))),tips(other))))
            for child in g:visit(child)
        visit(h)
        self.rec={(a,b) for a in self.species for b in self.species if not set(a)<=set(b) and not set(b)<=set(a)}
        self.sizes=dict(D=len(self.joins)*len(self.species),T=(2*len(self.joins)+len(self.clades))*len(self.rec),T2=2*len(self.joins)*len(self.rec),
                        Lobs=len(self.clades)*len(self.species),X=len(self.x))

    def contains(self,kind,value):
        v=json.loads(value)
        if kind=='X':return value in self.x
        if kind=='D':return tuple(tuple(x) for x in v[0]) in self.joins and tuple(v[1]) in self.species
        if kind=='Lobs':return tuple(v[0]) in self.clades and tuple(v[1]) in self.species
        a,b,donor,recipient=map(tuple,v)
        if not b:return False
        if kind=='T2' and not (a and b):return False
        gene_site=(tuple(sorted((a,b))) in self.joins) if a and b else ((a or b) in self.clades)
        return gene_site and (donor,recipient) in self.rec


def score(truth,predicted,universe,kind,joins):
    t,p=Counter(truth),Counter(predicted);tp=sum((t&p).values());fp=sum((p-t).values());fn=sum((t-p).values())
    ts,ps=set(t),set(p);n=universe.sizes[kind]
    if any(not universe.contains(kind,x) for x in ts):raise ValueError('Truth falls outside preregistered candidate universe')
    fp_in=sum(universe.contains(kind,x) for x in ps-ts);neg=n-len(ts);tn=neg-fp_in
    return dict(TP=tp,FP=fp,FN=fn,true_events=sum(t.values()),predicted_events=sum(p.values()),
                precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None,
                F1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,
                event_jaccard=tp/(tp+fp+fn) if tp+fp+fn else None,
                FDR=fp/(tp+fp) if tp+fp else None,FP_per100_gene_joins=100*fp/joins,
                count_error=sum(p.values())-sum(t.values()),count_absolute_error=abs(sum(p.values())-sum(t.values())),
                count_exact=int(sum(p.values())==sum(t.values())),candidate_sites=n,candidate_negative_sites=neg,
                candidate_TN=tn,candidate_TP=len(ts&ps),candidate_FP=fp_in,candidate_FPR=fp_in/neg if neg else None,
                candidate_accuracy=(len(ts&ps)+tn)/n if n else None,
                FP_outside_candidates=sum(not universe.contains(kind,x) for x in ps-ts))
