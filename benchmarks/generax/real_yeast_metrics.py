"""Common final-G rooting/decoder and external-reference agreement metrics.

POInT labels are external evidence, not complete gene/event ground truth.
No reference labels participate in root selection or reconciliation.
"""
from collections import Counter
import itertools
import json
import math
from pathlib import Path
import re
import statistics

import dendropy
from dendropy.calculate import treecompare
from event_accuracy import native_events, generax_events
from real_yeast_data import fasta, read, dump, sha
from trees import parse, summary
from generax_newick import safe_unquote


class Species:
    def __init__(self,text):
        self.nodes,self.root=parse(text);self.parent={};self.depth={self.root:0};self.tips={}
        def visit(i):
            node=self.nodes[i]
            if not node['children']:self.tips[node['label']]=i
            for c in node['children']:self.parent[c]=i;self.depth[c]=self.depth[i]+1;visit(c)
        visit(self.root)

    def lca(self,a,b):
        while self.depth[a]>self.depth[b]:a=self.parent[a]
        while self.depth[b]>self.depth[a]:b=self.parent[b]
        while a!=b:a=self.parent[a];b=self.parent[b]
        return a


def common_G(text,mapping,species):
    """Choose min(D+L), then minD, then canonical root split, independent of reference."""
    t=dendropy.Tree.get(data=text,schema='newick',preserve_underscores=True,rooting='force-unrooted')
    nodes=list(t.preorder_node_iter());idx={n:i for i,n in enumerate(nodes)};adj={i:[] for i in range(len(nodes))}
    labels={idx[n]:n.taxon.label for n in nodes if n.is_leaf()}
    assert set(labels.values())==set(mapping)
    for n in nodes:
        for c in n.child_nodes():a,b=idx[n],idx[c];adj[a].append(b);adj[b].append(a)
    root=idx[t.seed_node]
    if len(adj[root])==2:
        a,b=adj.pop(root)
        adj[a].remove(root);adj[b].remove(root);adj[a].append(b);adj[b].append(a)
    assert all(len(v)==(1 if u in labels else 3) for u,v in adj.items())
    sp=Species(species);all_genes=frozenset(mapping)
    def oriented(u,parent,collect=False):
        if u in labels:
            g=labels[u];return dict(sp=sp.tips[mapping[g]],D=0,L=0,genes=frozenset([g]),text=g,orth=set(),dcs=[])
        a,b=[oriented(v,u,collect) for v in adj[u] if v!=parent]
        s=sp.lca(a['sp'],b['sp']);D=int(s in (a['sp'],b['sp']));loss=sp.depth[a['sp']]+sp.depth[b['sp']]-2*sp.depth[s]-(0 if D else 2)
        assert loss>=0
        out=dict(sp=s,D=a['D']+b['D']+D,L=a['L']+b['L']+loss,genes=a['genes']|b['genes'],text='('+a['text']+','+b['text']+')',orth=set(),dcs=[])
        if collect:
            out['orth']=a['orth']|b['orth']
            if not D:out['orth'].update(tuple(sorted((x,y))) for x in a['genes'] for y in b['genes'] if mapping[x]!=mapping[y])
            x={mapping[g] for g in a['genes']};y={mapping[g] for g in b['genes']}
            out['dcs']=a['dcs']+b['dcs']+[len(x&y)/len(x|y)]
        return out
    def combine(a,b,collect=False):
        s=sp.lca(a['sp'],b['sp']);D=int(s in (a['sp'],b['sp']));L=sp.depth[a['sp']]+sp.depth[b['sp']]-2*sp.depth[s]-(0 if D else 2)
        orth=a['orth']|b['orth']
        if collect and not D:orth.update(tuple(sorted((x,y))) for x in a['genes'] for y in b['genes'] if mapping[x]!=mapping[y])
        x={mapping[g] for g in a['genes']};y={mapping[g] for g in b['genes']}
        return dict(D=a['D']+b['D']+D,L=a['L']+b['L']+L,text='('+a['text']+','+b['text']+');',orth=orth,dcs=a['dcs']+b['dcs']+[len(x&y)/len(x|y)])
    candidates=[]
    for u in sorted(adj):
        for v in adj[u]:
            if u>=v:continue
            a,b=oriented(u,v),oriented(v,u);r=combine(a,b)
            split=min(tuple(sorted(a['genes'])),tuple(sorted(b['genes'])))
            candidates.append(((r['D']+r['L'],r['D'],split),u,v))
    _,u,v=min(candidates);result=combine(oriented(u,v,True),oriented(v,u,True),True)
    assert len(result['dcs'])==len(mapping)-1
    return result


def rf(a,b):
    ns=dendropy.TaxonNamespace();opts=dict(schema='newick',taxon_namespace=ns,rooting='force-unrooted',preserve_underscores=True)
    x,y=[dendropy.Tree.get(data=t,**opts) for t in (a,b)]
    assert {n.taxon.label for n in x.leaf_node_iter()}=={n.taxon.label for n in y.leaf_node_iter()}
    value=treecompare.symmetric_difference(x,y)
    # Independent split parser after deterministic binary rooting.
    def rooted(t):
        t.reroot_at_edge(next(n.edge for n in t.leaf_node_iter()),length1=.1,length2=.1)
        return t.as_string(schema='newick',suppress_rooting=True,unquoted_underscores=True)
    sx,sy=[summary(parse(rooted(t)))[2] for t in (x,y)]
    assert len(sx^sy)==value
    n=len(list(x.leaf_node_iter()))
    return value/(2*(n-3))


def pruned(text,keep):
    t=dendropy.Tree.get(data=text,schema='newick',preserve_underscores=True,rooting='force-unrooted')
    t.retain_taxa_with_labels(keep);t.suppress_unifurcations()
    return t.as_string(schema='newick',suppress_rooting=True,unquoted_underscores=True)


def reference_tree(species,tracks,mapping):
    parts=[]
    for k in (1,2):
        genes={g for g,t in tracks.items() if t==k}
        if not genes:continue
        # Each track has <=1 retained gene per species.
        t=dendropy.Tree.get(data=species,schema='newick',preserve_underscores=True)
        keep={mapping[g]:g for g in genes};assert len(keep)==len(genes)
        t.retain_taxa_with_labels(keep)
        for leaf in t.leaf_node_iter():leaf.taxon.label=keep[leaf.taxon.label]
        parts.append(t.as_string(schema='newick',suppress_rooting=True,suppress_edge_lengths=True,unquoted_underscores=True).strip().rstrip(';'))
    return parts[0]+';' if len(parts)==1 else '('+','.join(parts)+');'


def scientific(base,p,receipt):
    from real_yeast_run import dataset, final_tree
    family=next(d for d in p['datasets'] if d['family']==receipt['family'])
    d=dataset(base,family,receipt['profile']);mapping=dict(line.split() for line in Path(d['paths']['mapping']).read_text().splitlines()[1:])
    source=base/family['directory'];meta=read(source/'reference.json');tracks={g:meta['tracks'][g] for g in mapping}
    text=final_tree(receipt).read_text();species=Path(d['paths']['species']).read_text();out=common_G(text,mapping,species)
    pairs={tuple(sorted((a,b))) for a,b in itertools.combinations(mapping,2) if mapping[a]!=mapping[b]}
    ref={pair for pair in pairs if tracks[pair[0]]==tracks[pair[1]]};pred=out['orth'];assert pred<=pairs
    TP=len(pred&ref);FP=len(pred-ref);FN=len(ref-pred);TN=len(pairs-ref-pred)
    positive=[c for c in out['dcs'] if c>0]
    ref_tree=reference_tree(species,tracks,mapping)
    value=dict(G_newick=text,common_root_G=out['text'],reference_tree=ref_tree,
        reference_raw_probability=meta['raw_reference_probability'],pair_TP=TP,pair_FP=FP,pair_FN=FN,pair_TN=TN,
        pair_precision=TP/(TP+FP) if TP+FP else None,pair_recall=TP/(TP+FN) if TP+FN else None,
        pair_F1=2*TP/(2*TP+FP+FN) if 2*TP+FP+FN else None,pair_disagreement=(FP+FN)/len(pairs),
        pair_paralog_recall=TN/(TN+FP) if TN+FP else None,reference_RF=rf(text,ref_tree),
        DCS_G=statistics.fmean(positive) if positive else None,DCS_low_fraction=sum(c<.5 for c in positive)/len(positive) if positive else None,
        G_positive_overlap_nodes=len(positive),common_DL_D=out['D'],common_DL_L=out['L'],reported_DCS=None,reported_events=None)
    method=receipt['method'];folder=Path(receipt['measurement']['folder'])
    if method!='IQTree_ML':
        if method.startswith('aioi'):
            doc=read(folder/'aioi.run.json');assert doc['model']['reconciliation']==method.split('_')[1]
            assert doc['model']['substitution']=='WAG' and doc['model']['x_penalty']==0 and doc['model']['parameter_mode']=='ml'
            assert doc['model']['criterion']=='ml' and doc['runtime']['threads']==1 and doc['local_msc'] is None and doc['msc_eta'] is None
            assert doc['search']['evaluations']+doc['search']['final_verification_evaluations']+(doc.get('parameter_diagnostics') or {}).get('diagnostic_evaluations',0)<=p['config']['aioi_total_cap']
            assert 'event_inference' not in doc
            ev=native_events(doc['outputs']['reconciliation_document']);value['eta']=doc['model']['eta']
        else:
            ev=generax_events(folder/'generax/reconciliations/family_reconciliated.xml',folder/'generax/reconciliations/family_eventCounts.txt')
        value['reported_events']={k:len(v) for k,v in ev.items()}
        cs=[]
        for event in ev['D']:
            a,b=[{mapping[g] for g in child} for child in json.loads(event)[0]];cs.append(len(a&b)/len(a|b))
        value['reported_DCS']=statistics.fmean(cs) if cs else None
    return value


def heldout_value(target,base,row,k):
    record=read(target/'receipt.json');assert len(record['steps'])==2
    adapter=read(target/'adapter.json');original=Path(adapter['source']);converted=target/'input.tree.nwk'
    assert sha(original)==adapter['source_sha256'] and sha(converted)==adapter['converted_sha256']
    assert converted.read_text()==safe_unquote(original.read_text())
    for step in record['steps']:
        folder=Path(step['measurement']['folder'])
        assert step['measurement']['status']=='success' and step['measurement']['finished_before_deadline']
        assert step['inventory']=={str(p.relative_to(folder)):sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}
        assert sha(Path(step['key']['command'][step['key']['command'].index('-s')+1]))==step['key']['alignment_sha256']
        assert sha(Path(step['key']['command'][step['key']['command'].index('-te')+1]))==step['key']['tree_sha256']
    # No free sequence parameters in fixed WAG. Branch lengths on test must be unchanged.
    opts=dict(schema='newick',preserve_underscores=True,rooting='force-unrooted')
    def branches(path):
        t=dendropy.Tree.get(path=str(path),**opts)
        all_labels={n.taxon.label for n in t.leaf_node_iter()};result={}
        for edge in t.postorder_edge_iter():
            if edge.tail_node is None:continue
            part={n.taxon.label for n in edge.head_node.leaf_iter()}
            key=min(tuple(sorted(part)),tuple(sorted(all_labels-part)))
            result[key]=result.get(key,0.)+(edge.length or 0.)
        return result
    assert branches(target/'train/eval.treefile')==branches(target/'test/eval.treefile')
    args=record['steps'][1]['key']['command'];assert '-blfix' in args and args[args.index('-m')+1]=='WAG'
    report=(target/'test/eval.iqtree').read_text();match=re.search(r'Log-likelihood of the tree:\s*([-\d.]+)',report);assert match
    score=float(match[1]);seq=fasta((base/row['directory']/('test'+str(k)+'.fasta')).read_text());n=len(next(iter(seq.values())))
    site=(target/'test/eval.sitelh').read_text().splitlines();values=list(map(float,site[1].split()[1:]));assert len(values)==n
    assert abs(sum(values)-score)<max(.002,n*1e-5)
    assert math.isfinite(score)
    return dict(log_likelihood=score,sites=n,per_site=score/n,site_sum_error=abs(sum(values)-score))


def self_test():
    mapping={'a':'A','b':'B','c':'A','d':'B'};s='(A:1,B:1);'
    r=common_G('((a:1,b:1):1,(c:1,d:1):1);',mapping,s)
    assert r['D']==1 and r['L']==0 and r['orth']=={('a','b'),('c','d')}
    assert rf('((a,b),(c,d));','(a,b,(c,d));')==0
    assert rf('((a,b),(c,d));','((a,c),(b,d));')==1
    assert common_G('(a,b,(c,d));',mapping,s)['orth']==r['orth']
    print('real-yeast metric checks passed')


if __name__=='__main__':self_test()
