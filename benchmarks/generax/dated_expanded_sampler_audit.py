"""Post-timing generator audit: boundaries, label sets, and analytic limits."""
import argparse
import collections
import json
import math
from pathlib import Path
import random
from dated_expanded_common import species_tree,dtl,msc,nw,leaves
from trees import parse,summary

def main():
 p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);a=p.parse_args();root=a.directory;checks=collections.Counter()
 for family in json.loads((root/'families.json').read_text()):
  folder=root/'data'/family['family'];ctx=json.loads((folder/'species-context.json').read_text());s=ctx['nodes'];history=json.loads((folder/'histories.json').read_text())
  genes=leaves_from=parse((folder/'truth.nwk').read_text());truth_labels=summary(genes)[0] if family['copies']>=4 else frozenset(x['label'] for x in genes[0] if not x['children'])
  mapping=(folder/'mapping.tsv').read_text().splitlines()[1:];assert truth_labels==frozenset(x.split('\t')[0] for x in mapping);checks['family_label_sets']+=1
  for attempt in history['attempts']:
   for event in attempt['events']:
    if event['type']!='T':continue
    donor,recipient=event['donor'],event['recipient'];t=event['age'];assert donor!=recipient
    for e in [donor,recipient]:
     top=s[s[e]['parent']]['age'] if s[e]['parent'] is not None else 1.5
     assert s[e]['age']<t<top,(family,event,e)
    checks['contemporaneous_simulated_transfers']+=1
 for d in json.loads((root/'datasets.json').read_text()):
  folder=root/d['path'];nodes,r=parse((folder/'time.nwk').read_text());heights=[]
  def visit(i,height):
   if not nodes[i]['children']:heights.append(height)
   for c in nodes[i]['children']:
    assert nodes[c]['length']>=0;visit(c,height+nodes[c]['length'])
  visit(r,0);assert max(abs(x-1) for x in heights)<2e-12;checks['ultrametric_perturbed_inputs']+=1
 # One species finite-time Yule from one copy at stem top, analytic geometric law.
 rng=random.Random(2026101431);one=[dict(label='S',age=0,children=[],parent=None)];draws=20000;counts=[]
 for _ in range(draws):
  h,m,events=dtl(one,0,(.6,0,0),rng,1.3);counts.append(len(m))
 mean=math.exp(.6*1.3);se=math.sqrt(mean*(mean-1)/draws);mean_error=(sum(counts)/draws-mean)/se;assert abs(mean_error)<5
 p1=math.exp(-.6*1.3);p1_error=(sum(x==1 for x in counts)/draws-p1)/math.sqrt(p1*(1-p1)/draws);assert abs(p1_error)<5
 # Independent analytic Kingman quartet limit on a balanced4-species tree.
 rng=random.Random(2026101432);s,sroot=species_tree(4,rng,True);population=1.;concordant=0
 for _ in range(draws):
  h=msc(s,sroot,rng,population);split=summary(parse(nw(h)))[2];concordant+=('S1','S2') in split
 probability=1-2*math.exp(-1)/3;msc_error=(concordant/draws-probability)/math.sqrt(probability*(1-probability)/draws);assert abs(msc_error)<5
 result=dict(status='passed',checks=dict(checks),Yule=dict(draws=draws,expected_mean=mean,observed_mean=sum(counts)/draws,mean_standard_errors=mean_error,p1_standard_errors=p1_error),MSC=dict(draws=draws,expected_concordance=probability,observed_concordance=concordant/draws,standard_errors=msc_error),limits='analytic single-species pure-birth and zero-DTL MSC limits, transfer chronology and input/label checks; not full multi-species DTL normalization or joint DTL+MSC verification')
 (root/'sampler-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
