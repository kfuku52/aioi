import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT/'docs/validation/loss-roots-20261120'
PRIOR = ROOT/'docs/validation/loss-validation-20261119'
BASE = ROOT/'docs/validation/manuscript-confirmation-20261119'
for folder in ('generax','manuscript_confirmation_20261119','loss_validation_20261119'):
    sys.path.insert(0,str(HERE.parent/folder))
from histories import lines, sha, triple
from event_accuracy import key, species_clades
from native_default import calls
from resources import measure
from fair_compare import read

def save_rows(path, rows):
    staging=path.with_suffix('.pending')
    with gzip.open(staging,'wt',compresslevel=4) as out:
        for row in rows: out.write(json.dumps(row,separators=(',',':'))+'\n')
    staging.replace(path)

def write(path, data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')

def boundaries(report):
    return [sig for sig,occ in calls(report)]

def labeled(case, retained):
    """Return occurrence lists by hidden-side mechanism and physical extinction."""
    sp=species_clades(case['species'])
    events=case['history']['events']
    out=[]
    for e in events:
        if len(e['children'])!=2: continue
        u,v=[events[x] for x in e['children']]
        a,b=[retained.intersection(child['observed_genes']) for child in (u,v)]
        if bool(a)==bool(b): continue
        if e['event']!='S' and not (e['event']=='T' and b): continue
        unseen=v if a else u
        out.append((key((sorted(a|b),sp[unseen['species_node']])),e['event'],not unseen['observed_genes']))
    return out

def probe(exe,folder,state,mode,**params):
    req=folder/'request';out=folder/'out';err=folder/'err'
    req.write_text(json.dumps(dict(state=state,mode=mode,**params)))
    cost=measure([str(exe),str(req)],out,err)
    return read(out),cost
