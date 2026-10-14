"""Prospectively specified node-specific date-error supplement, no outcome selection."""
import argparse
import json
import math
from pathlib import Path
import random
import shutil
import sys
from dated_expanded_study import dump,read,run,METHODS
from dated_expanded_common import species_nw
from fair_compare import engine,host,sha

def setup(a):
 root=a.directory.resolve();source=a.source.resolve();assert not root.exists();root.mkdir(parents=True)
 registration=read(a.registration);assert registration['selection']=='replicate < 2; species 8 or16; all four generating regimes'
 families=[f for f in read(source/'families.json') if f['species'] in (8,16) and f['replicate']<2];assert len(families)==16
 protocol=read(source/'protocol.json');protocol.update(suite='dated-exposure-chronology-v1',inputs=16,scheduled_runs=144,independent_families=16,conditions=['chronology_error'],primary_source=str(source),registration=registration,date_error='node-specific positive excess above older child, times lognormal sigma .8 mean1, then crown normalized1; parent-child order preserved but incomparable nodes can swap',comparison='16 selected primary families are paired with their archived correct inputs; additional conditions do not add independent families; same20s/6000 ceilings, all9 methods')
 dump(root/'protocol.json',protocol);scripts=[Path(__file__),*[Path(__file__).with_name(x) for x in ['dated_expanded_study.py','dated_expanded_common.py','fair_compare.py','trees.py']]]
 v=dict(engine=engine(a.aioi),host=host(),python=sys.executable,python_version=sys.version,scripts={str(p.resolve()):sha(p) for p in scripts},native_source=read(source/'provenance.json')['native_source'])
 assert v['engine']==read(source/'provenance.json')['engine'];dump(root/'provenance.json',v);(root/'source').mkdir()
 for p in scripts:shutil.copy(p,root/'source'/p.name)
 datasets=[];errors=[]
 for f in families:
  src=source/'data'/f['family'];base=root/'data'/f['family'];base.mkdir(parents=True)
  for name in ['initial.nwk','alignment.fa','mapping.tsv','truth.nwk','latent.nwk','histories.json','species-context.json']:shutil.copy(src/name,base/name)
  ctx=read(src/'species-context.json');nodes=ctx['nodes'];rng=random.Random(f['seed']+registration['seed_offset']);ages=[];multipliers=[]
  for x in nodes:
   mult=math.exp(rng.gauss(-.8**2/2,.8));multipliers.append(mult)
   ages.append(0. if not x['children'] else max(ages[c] for c in x['children'])+(x['age']-max(nodes[c]['age'] for c in x['children']))*mult)
  height=ages[ctx['root']];ages=[x/height for x in ages];folder=base/'chronology_error';folder.mkdir();(folder/'time.nwk').write_text(species_nw(nodes,ctx['root'],ages=ages)+'\n');shutil.copy(src/'correct'/'substitutions.nwk',folder/'substitutions.nwk')
  internal=[i for i,x in enumerate(nodes) if x['children']];pairs=[(i,j) for k,i in enumerate(internal) for j in internal[k+1:] if (nodes[i]['age']-nodes[j]['age'])*(ages[i]-ages[j])<0]
  dump(folder/'perturbations.json',dict(ages=ages,multipliers=multipliers,reversed_internal_age_pairs=pairs));errors.append(dict(family=f['family'],reversed_internal_age_pairs=len(pairs),internal_node_age_MAE=sum(abs(ages[i]-nodes[i]['age']) for i in internal)/len(internal)))
  datasets.append(dict(family=f['family'],species=f['species'],regime=f['regime'],scope='chronology_supplement',condition='chronology_error',path=str(folder.relative_to(root)),copies=f['copies']))
 dump(root/'families.json',families);dump(root/'datasets.json',datasets);dump(root/'chronology-input-audit.json',errors);dump(root/'input-sha256.json',{str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file()});print(json.dumps(dict(families=16,scheduled_runs=144,reversed_pairs=sum(x['reversed_internal_age_pairs'] for x in errors))))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['setup','run']);p.add_argument('--source',type=Path,required=True);p.add_argument('--registration',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);a=p.parse_args();globals()[a.mode](a)
