"""Diagnose strict held-out branch-equality failures without changing sealed checks."""
import argparse
from collections import Counter
from decimal import Decimal
from pathlib import Path
import math
import re
import statistics

import dendropy

import fair_compare as f
from generax_newick import safe_unquote
from real_yeast_data import read,dump,sha,stamp
from real_yeast_metrics import fasta


def branches(path):
    t=dendropy.Tree.get(path=str(path),schema='newick',preserve_underscores=True,rooting='force-unrooted')
    labels={n.taxon.label for n in t.leaf_node_iter()};result={}
    for edge in t.postorder_edge_iter():
        if edge.tail_node is None:continue
        part={n.taxon.label for n in edge.head_node.leaf_iter()}
        key=min(tuple(sorted(part)),tuple(sorted(labels-part)))
        result[key]=result.get(key,Decimal(0))+Decimal(str(edge.length or 0))
    return result


def audit(base):
    p=read(base/'protocol.json');a=base/'analysis';held=read(a/'heldout.json')
    data={r['family']:r for r in p['datasets']};evidence=[];replacement={}
    for h in held:
        if h['status']=='success':continue
        assert h['status']=='evaluation-error' and h['error']=='AssertionError: '
        target=base/'execution/confirmation'/p['heldout_directory']/(h['family']+'-cv'+str(h['fold'])+'-'+h['method'])
        r=read(target/'receipt.json');assert len(r['steps'])==2
        adapter=read(target/'adapter.json');original=Path(adapter['source']);converted=target/'input.tree.nwk'
        assert sha(original)==adapter['source_sha256'] and sha(converted)==adapter['converted_sha256']
        assert converted.read_text()==safe_unquote(original.read_text())
        for step in r['steps']:
            folder=Path(step['measurement']['folder']);key=step['key'];args=key['command']
            assert f.digest(key)==step['key_sha256'] and key['engine']==p['engines']['IQTree']
            assert step['measurement']['status']=='success' and step['measurement']['finished_before_deadline']
            assert step['inventory']==f.inventory(folder)
            assert sha(Path(args[args.index('-s')+1]))==key['alignment_sha256']
            assert sha(Path(args[args.index('-te')+1]))==key['tree_sha256']
            assert args[args.index('-m')+1]=='WAG'
        train,test=[branches(target/s/'eval.treefile') for s in ('train','test')]
        assert train.keys()==test.keys()
        differences=[dict(split=k,train=str(train[k]),test=str(test[k]),absolute_difference=str(abs(train[k]-test[k]))) for k in train if train[k]!=test[k]]
        assert differences and all(Decimal(d['absolute_difference'])<=Decimal('0.0000000005') for d in differences)
        args=r['steps'][1]['key']['command']
        assert '-blfix' in args and Path(args[args.index('-te')+1])==target/'train/eval.treefile'
        assert r['steps'][1]['key']['fixed_on_test'] and not r['steps'][1]['key']['training_only_fitting']
        log=(target/'test/eval.log').read_text()
        assert re.search(r'Total number of iterations:\s*0',log)
        initial=float(re.search(r'Initial log-likelihood:\s*([-\d.]+)',log)[1])
        optimal=float(re.search(r'Optimal log-likelihood:\s*([-\d.]+)',log)[1]);assert initial==optimal
        report=(target/'test/eval.iqtree').read_text()
        score=float(re.search(r'Log-likelihood of the tree:\s*([-\d.]+)',report)[1])
        seq=fasta((base/data[h['family']]['directory']/('test'+str(h['fold'])+'.fasta')).read_text());n=len(next(iter(seq.values())))
        values=list(map(float,(target/'test/eval.sitelh').read_text().splitlines()[1].split()[1:]))
        assert len(values)==n and math.isfinite(score) and abs(sum(values)-score)<max(.002,n*1e-5)
        replacement[h['family'],h['method'],h['fold']]=dict(log_likelihood=score,sites=n)
        evidence.append(dict(family=h['family'],method=h['method'],fold=h['fold'],differences=differences,
            original_strict_status=h['status'],strict_status_changed=False,test_search_iterations=0,
            test_initial_and_optimal_log_likelihood_equal=True,log_likelihood=score,sites=n,
            train_tree_sha256=sha(target/'train/eval.treefile'),test_tree_sha256=sha(target/'test/eval.treefile'),
            receipt_sha256=sha(target/'receipt.json')))
    by={}
    for h in held:
        value=h if h['status']=='success' else replacement[h['family'],h['method'],h['fold']]
        by.setdefault((h['family'],h['method']),[]).append(value)
    scores={}
    for key,folds in by.items():
        assert len(folds)==5
        scores[key]=sum(v['log_likelihood'] for v in folds)/sum(v['sites'] for v in folds)
    families=sorted({k[0] for k in scores});methods=sorted({k[1] for k in scores});assert len(families)==200
    delta={m:statistics.fmean(scores[f,m]-scores[f,'IQTree_ML'] for f in families) for m in methods}
    contrasts=[dict(first=x,second=y,n=200,mean_difference=statistics.fmean(scores[f,x]-scores[f,y] for f in families))
        for x,y in [('aioi_DTLX','aioi_DTL'),('aioi_DLX','aioi_DL'),('aioi_DTL','GeneRax_DTL')]]
    result=dict(status='diagnosed',finished_at=stamp(),scope='Supplemental IO-precision sensitivity only; original frozen exact-branch checks, strict198-family primary report and execution protocol unchanged',
        original_statuses=dict(Counter(h['status'] for h in held)),strict_failures=len(evidence),
        maximum_observed_branch_difference=max(float(d['absolute_difference']) for e in evidence for d in e['differences']),
        evidence=evidence,supplemental_200_family_heldout_delta_means=delta,supplemental_200_family_contrasts=contrasts,
        inference_commands_changed=False,original_raw_outputs_changed=False,script_sha256=sha(Path(__file__)))
    dump(a/'heldout-rounding-audit.json',result);print({k:v for k,v in result.items() if k!='evidence'},flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--directory',type=Path,required=True)
    audit(parser.parse_args().directory.resolve())
