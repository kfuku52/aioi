#!/usr/bin/env python3
from pathlib import Path
import collections,hashlib,json,os
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
r=Path(__file__).resolve().parents[3];here=Path(__file__).resolve().parent;out=r/'benchmarks/results/performance-round2-20261023/01_edge_scratch';checks=[];failures=[]
def expect(x,message):
 checks.append(message)
 if not x:failures.append(message)
def read(p):return json.loads(p.read_text())
snap=out.parent/'baseline-source';manifest=read(out.parent/'source-manifest.json');source='src/sequence/likelihood.cpp';expect(hashlib.sha256((snap/source).read_bytes()).hexdigest()==manifest[source],'frozen affected source matches root manifest')
for path,sha in read(out/'hashes.json').items():expect(hashlib.sha256((r/path).read_bytes()).hexdigest()==sha,'recorded hash: '+path)
records=read(out/'build-record.json');expect(all(x['exit_code']==0 for x in records),'all recorded build/native/bit verification commands succeeded')
expect('"status":"success"' in (out/'verification.log').read_text(),'custom bit/contracts verification reports success')
for series in ['initial','confirmation']:
 p=out/(series+'-raw.json')
 if not p.exists():expect(False,series+' series present');continue
 raw=read(p);results=read(out/(series+'-results.json'));expect(len(raw)==252,series+' 252/252 registered measurements retained');expect(len(results)==18,series+' 18/18 cells retained')
 for row in raw:
  expect(row['status']=='success' and row['exit_code']==0,series+' successful '+row['cell']+'/'+row['operation']+'/'+str(row['rep'])+'/'+row['mode'])
  if row['status']=='success':expect(row['seconds']>0 and row['cpu_seconds']>0 and row['peak_rss_bytes']>0,series+' measured wall/CPU/RSS '+row['cell']+'/'+row['operation']+'/'+str(row['rep'])+'/'+row['mode'])
 for cell in results:
  expect(cell['bit_identical'] and cell['success']==14,series+' equivalent pairs '+cell['cell']+'/'+cell['operation'])
  expect(len(cell['paired_ratios'])==7,series+' seven pairs '+cell['cell']+'/'+cell['operation'])
 p=out/(series+'-summary.json');expect(p.exists(),series+' execution summary present')
for label in ['sanitizer-object','sanitizer-driver','sanitizer-verify']:expect(any(x['label']==label and x['exit_code']==0 for x in read(out/'sanitizer-record.json')),'sanitizer completed '+label)
cli=out/'cli-initial-results.json'
if cli.exists():
 for cell in read(cli):expect(cell['science_tree_trace_identical'],'CLI science/tree/trace identity '+cell['datatype']);expect(len(cell['paired_ratios'])==7,'CLI seven completed pairs '+cell['datatype'])
else:
 ledger=read(out/'cli-not-run.json');expect(len(ledger['rows'])==32 and ledger['executed_processes']==0 and all(x['status']=='not-run-gate-failed' for x in ledger['rows']),'registered CLI32 planned rows retained as not-run after gate failure')
summary=dict(status='success' if not failures else 'failed',checks=len(checks),failures=failures,all_checks=checks)
(out/'audit.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps({k:v for k,v in summary.items() if k!='all_checks'}));raise SystemExit(bool(failures))
