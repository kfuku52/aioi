"""External-label scoring of emitted histories, never a DL reconstruction of G."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations,product
import json
import xml.etree.ElementTree as ET


@dataclass(frozen=True)
class Transfer:
    donor: frozenset[str]
    recipient: frozenset[str]
    genes: frozenset[str]


@dataclass
class History:
    root: str
    children: dict[str,tuple[str,...]]
    leaf_gene: dict[str,str]
    speciations: set[str]
    transfer_entries: set[str]
    transfers: list[Transfer]

    def validated(self,mapping,species=None):
        if not mapping or any(not isinstance(g,str) or not isinstance(s,str) or not g or not s for g,s in mapping.items()):
            raise ValueError('Invalid gene/species mapping')
        if len(self.children)>100000 or self.root not in self.children:
            raise ValueError('Invalid history root/size')
        seen=set();genes=[]
        def visit(n):
            if n in seen or n not in self.children:raise ValueError('History is cyclic/shared/missing a node')
            seen.add(n);children=self.children[n]
            if len(set(children))!=len(children) or len(children)>2:raise ValueError('Nonbinary/shared history children')
            if n in self.leaf_gene:
                if children:raise ValueError('Gene assigned to internal history node')
                genes.append(self.leaf_gene[n])
            for c in children:visit(c)
        visit(self.root)
        if seen!=set(self.children) or len(genes)!=len(set(genes)) or set(genes)!=set(mapping):
            raise ValueError('History leaf inventory does not match mapping exactly')
        if not self.speciations<=seen or not self.transfer_entries<=seen:
            raise ValueError('History event references absent node')
        if any(len(self.children[n])!=2 for n in self.speciations):raise ValueError('Speciation must have two children')
        spp=set(mapping.values()) if species is None else set(species)
        if not set(mapping.values())<=spp:
            raise ValueError('Observed mapping species outside supplied S')
        for t in self.transfers:
            if not t.donor or not t.recipient or not t.donor<=spp or not t.recipient<=spp or not t.genes or not t.genes<=set(mapping):
                raise ValueError('Invalid canonical transfer inventory')
        return self

    def descendants(self):
        out={}
        def visit(n):
            value={self.leaf_gene[n]} if n in self.leaf_gene else set().union(*(visit(c) for c in self.children[n]))
            out[n]=frozenset(value);return value
        visit(self.root);return out


def _native_tree(tree):
    nodes=tree['nodes'];ids=[str(n['id']) for n in nodes]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate native node id')
    children={str(n['id']):tuple(str(c) for c in n['children']) for n in nodes}
    leaves={str(n['id']):n['label'] for n in nodes if not n['children']}
    return History(str(tree['root']),children,leaves,set(),set(),[])


def native_history(doc,mapping):
    trees={t['id']:t for t in doc['trees']}
    if len(trees)!=len(doc['trees']) or not {'H','S'}<=set(trees) or len(doc['reconciliations'])!=1:
        raise ValueError('Expected unique H/S and one reported reconciliation')
    h=_native_tree(trees['H'])
    s=_native_tree(trees['S'])
    species_mapping={label:label for label in s.leaf_gene.values()}
    s.validated(species_mapping);h.validated(mapping,species_mapping)
    sp=s.descendants();desc=h.descendants()
    for ev in doc['reconciliations'][0]['events']:
        a=ev.get('annotations',{})
        if ev['type']=='speciation' and a.get('observed_arity')==2:
            n=str(ev['lower_node']);ordered=tuple(str(x) for x in a['ordered_gene_children'])
            if n not in h.children or len(ordered)!=2 or set(ordered)!=set(h.children[n]):
                raise ValueError('Native S event children do not match H')
            h.speciations.add(n)
        elif ev['type']=='transfer':
            recipient=str(ev['recipient_lower_node'])
            if recipient not in desc:raise ValueError('Transfer recipient absent from H')
            donor=str(ev['donor_node']);target=str(ev['recipient_node'])
            if donor not in sp or target not in sp:raise ValueError('Transfer branch absent from S')
            h.transfers.append(Transfer(sp[donor],sp[target],desc[recipient]))
            h.transfer_entries.add(recipient)
    # S may include an unsampled donor species; keep species universe separate
    # from observed gene mappings when validating canonical transfer branches.
    return h.validated(mapping,species_mapping)


def generax_history(xml,mapping):
    if len(xml)>8*1024*1024:raise ValueError('Oversized reconciliation XML')
    root=ET.fromstring(xml)
    for e in root.iter():e.tag=e.tag.split('}')[-1]
    st=root.find('./spTree/phylogeny/clade');gt=root.find('./recGeneTree/phylogeny/clade')
    if st is None or gt is None:raise ValueError('Missing GeneRax species/gene history')
    sp={}
    def species(n):
        kids=n.findall('clade');name=n.findtext('name')
        value=frozenset().union(*(species(c) for c in kids)) if kids else frozenset([name])
        if not name or name in sp:raise ValueError('Missing/duplicate GeneRax species name')
        sp[name]=value;return value
    species_universe=species(st)
    if not set(mapping.values())<=species_universe:
        raise ValueError('Observed mapping species outside supplied S')
    h=History('n0',{}, {},set(),set(),[]);desc={};evs={};counter=0
    def visit(n):
        nonlocal counter
        key='n'+str(counter);counter+=1
        es=n.find('eventsRec');types=[] if es is None else list(es);evs[key]=types
        kids=n.findall('clade');children=tuple(visit(c) for c in kids);h.children[key]=children
        if any(e.tag=='loss' for e in types):
            if children:raise ValueError('GeneRax loss node has children')
            value=frozenset()
        elif not children:
            name=n.findtext('name')
            if not name:raise ValueError('GeneRax observed leaf lacks name')
            leaves=[e for e in types if e.tag=='leaf']
            if len(leaves)!=1 or name not in mapping or sp.get(leaves[0].attrib.get('speciesLocation'))!=frozenset([mapping[name]]):
                raise ValueError('GeneRax emitted leaf species disagrees with observed mapping')
            h.leaf_gene[key]=name;value=frozenset([name])
        else:value=frozenset().union(*(desc[c] for c in children))
        desc[key]=value
        if any(e.tag=='speciation' for e in types):h.speciations.add(key)
        outgoing=[e for e in types if e.tag=='branchingOut']
        if outgoing:
            entries=[(c,e) for c in children for e in evs[c] if e.tag=='transferBack']
            if len(outgoing)!=1 or len(children)!=2 or len(entries)!=1:
                raise ValueError('Ambiguous GeneRax donor/recipient')
            c,incoming=entries[0]
            h.transfers.append(Transfer(sp[outgoing[0].attrib['speciesLocation']],sp[incoming.attrib['destinationSpecies']],desc[c]))
            h.transfer_entries.add(c)
        return key
    assert visit(gt)=='n0'
    return h.validated(mapping,species_universe)


def ortholog_pairs(h,mapping,vertical_only=False):
    desc=h.descendants();result=set()
    parent={c:n for n,kids in h.children.items() for c in kids}
    leaf={g:n for n,g in h.leaf_gene.items()}
    def clean(g,ancestor):
        n=leaf[g]
        while n!=ancestor:
            if n in h.transfer_entries:return False
            n=parent[n]
        return True
    for n in h.speciations:
        a,b=h.children[n]
        for x,y in product(desc[a],desc[b]):
            if mapping[x]!=mapping[y] and (not vertical_only or clean(x,n) and clean(y,n)):
                result.add(tuple(sorted((x,y))))
    return result


def ortholog_pairs_mrca(h,mapping,vertical_only=False):
    """Independent per-pair ancestor walk, not the S-child cross-product."""
    parent={c:n for n,kids in h.children.items() for c in kids};leaf={g:n for n,g in h.leaf_gene.items()}
    def lineage(g):
        route=[leaf[g]]
        while route[-1] in parent:route.append(parent[route[-1]])
        return route
    routes={g:lineage(g) for g in mapping};out=set()
    for x,y in combinations(sorted(mapping),2):
        if mapping[x]==mapping[y]:continue
        yy=set(routes[y]);common=next(n for n in routes[x] if n in yy)
        if common not in h.speciations:continue
        if vertical_only and any(n in h.transfer_entries for g in [x,y] for n in routes[g][:routes[g].index(common)]):continue
        out.add((x,y))
    return out


def counts(tp,fp,fn,tn,unknown):
    return dict(TP=tp,FP=fp,FN=fn,TN=tn,unknown=unknown,
        precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None,
        F1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,FPR=fp/(fp+tn) if fp+tn else None)


def score_pairs(predicted,labels):
    if any(len(p)!=2 or p[0]>=p[1] for p in predicted|set(labels)):raise ValueError('Noncanonical gene pair')
    if any(v is not None and type(v) is not bool for v in labels.values()):raise ValueError('Pair label must be true/false/unknown')
    positive={p for p,v in labels.items() if v is True};negative={p for p,v in labels.items() if v is False}
    out=counts(len(predicted&positive),len(predicted&negative),len(positive-predicted),len(negative-predicted),sum(v is None for v in labels.values()))
    out['unannotated_predicted_pairs']=len(predicted-positive-negative)
    return out


def score_episodes(transfers,labels):
    tp=fp=fn=tn=unknown=donor_tp=donor_defined=0
    seen=set();known=set()
    for row in labels:
        recipient=_taxon_set(row['recipient']);gene=row['gene']
        key=(gene,tuple(sorted(recipient)))
        if not isinstance(gene,str) or not gene or key in seen:raise ValueError('Invalid/duplicate episode cell in one history')
        seen.add(key)
        value=row['transferred']
        donors=row.get('permitted_donors')
        if donors is not None:
            if not isinstance(donors,(list,tuple)) or not donors:raise ValueError('Empty/invalid permitted donor list; use null for unknown')
            donors=[_taxon_set(x) for x in donors]
        if value is None:unknown+=1;continue
        if type(value) is not bool:raise ValueError('Episode label must be true/false/unknown')
        known.add((gene,recipient))
        predicted=[t for t in transfers if t.recipient==recipient and gene in t.genes]
        tp+=bool(value and predicted);fp+=bool(not value and predicted)
        fn+=bool(value and not predicted);tn+=bool(not value and not predicted)
        if value and donors is not None:
            donor_defined+=1
            donor_tp+=any(t.donor in donors for t in predicted)
    cells={(g,t.recipient) for t in transfers for g in t.genes}
    return dict(**counts(tp,fp,fn,tn,unknown),donor_recipient_TP=donor_tp,
                donor_recipient_denominator=donor_defined,
                donor_recipient_recall=donor_tp/donor_defined if donor_defined else None,
                unannotated_predicted_episode_cells=len(cells-known))


def _taxon_set(values):
    if not isinstance(values,(list,tuple,set,frozenset)) or not values or any(not isinstance(x,str) or not x for x in values):
        raise ValueError('Taxon branch must be a nonempty collection of species names')
    if len(set(values))!=len(values):raise ValueError('Duplicate species in taxon branch')
    return frozenset(values)
