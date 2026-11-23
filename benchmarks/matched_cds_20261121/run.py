"""Use one observed coding alignment for all three DTLX representations."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re
import sys

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / 'rate_mixture_roots_20261121'
sys.path.insert(0, str(PREV))
from panel import CODE, ROOT, TYPES, OUT as SOURCE, fit, nj_start, records, save, sha
from compare import ARMS, compare
from fair_compare import engine, host

OUT = ROOT / 'docs/validation/matched-cds-20261121'
INPUT_SHA = '2a36f3b08aff609891dd6265181cd5ef79b3e92f49f7a34e5d177a07be0d81d0'
STARTS = ('common', 'own')

def digest(obj):
    encoded=json.dumps(obj,sort_keys=True,separators=(',',':')).encode()
    return hashlib.sha256(encoded).hexdigest()

def rows_by_family(path):
    rows=[r for r in records(path) if r['type']=='codon']
    by_family={r['family']:r for r in rows}
    assert len(by_family)==len(rows)==120
    return by_family

def derive(c):
    lines=c['fasta'].splitlines()
    assert len(lines)%2==0 and all(x.startswith('>') for x in lines[::2])
    dna={h[1:]:s for h,s in zip(lines[::2],lines[1::2])}
    assert len(dna)==len(lines)//2 and set(dna)==set(c['mapping'])
    assert all(len(s)==900 and set(s)<=set('ACGT') for s in dna.values())
    codons={k:[s[i:i+3] for i in range(0,900,3)] for k,s in dna.items()}
    aas={k:''.join(CODE[t] for t in tokens) for k,tokens in codons.items()}
    assert all(len(s)==300 and '*' not in s for s in aas.values())
    protein=''.join(f'>{k}\n{s}\n' for k,s in aas.items())
    assert all(''.join(codons[k])==s for k,s in dna.items())
    seed=c['seed']+8201
    own={'aa':nj_start(aas,seed),'codon':nj_start(codons,seed),'dna':nj_start(dna,seed)}
    assert own['codon']==c['initial']
    for start in STARTS:
        for dt in TYPES:
            row=dict(c,type=dt,fasta=protein if dt=='aa' else c['fasta'],
                     initial=own['aa'] if start=='common' else own[dt])
            yield start,row

def main():
    p=argparse.ArgumentParser()
    for arg in ('setup_binary','profile_binary','setup_protocol','profile_protocol','directory'):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    inp=SOURCE/'inputs.jsonl.gz'; fp=SOURCE/'fits.jsonl.gz'; rp=SOURCE/'root-comparison.jsonl.gz'
    fm=json.loads((SOURCE/'fits.json').read_text()); rm=json.loads((SOURCE/'root-comparison.json').read_text())
    assert sha(inp)==INPUT_SHA==fm['input']==rm['inputs']
    assert sha(fp)==fm['fits']==rm['fits'] and sha(rp)==rm['rows']
    assert sha(a.setup_binary)==fm['binary'] and sha(a.profile_binary)==rm['binary']
    assert sha(PREV/'panel.py')==fm['script'] and sha(PREV/'compare.py')==rm['script']
    assert rm['host']==host()
    engines={}
    for k,binary,prior in [('setup',a.setup_binary,a.setup_protocol),('profile',a.profile_binary,a.profile_protocol)]:
        engines[k]=engine(binary.resolve())
        assert engines[k]==json.loads(prior.read_text())['engines']['aioi']
    native_code=re.search(r'translation="([A-Z*]{64})"',(ROOT/'src/sequence/codon.cpp').read_text())[1]
    assert CODE==dict(zip(map(''.join,product('ACGT',repeat=3)),native_code))
    originals=rows_by_family(inp); old_fits=rows_by_family(fp); old_results=rows_by_family(rp)
    assert originals.keys()==old_fits.keys()==old_results.keys()
    records_for_key={}; plan=[]; checks=[]
    for family,c in sorted(originals.items()):
        for start,row in derive(c):
            k=digest(row)
            records_for_key[k]=row
            plan.append(dict(family=family,type=row['type'],start=start,input=k))
        checks.append(dict(family=family,tips=len(c['mapping']),codons=300,seed=c['seed'],cds_sha256=hashlib.sha256(c['fasta'].encode()).hexdigest()))
    assert len({c['seed'] for c in checks})==120
    assert len(plan)==720
    common_keys={p['input'] for p in plan if p['start']=='common'}
    a.directory.mkdir(parents=True,exist_ok=True)
    manifest=dict(panel=INPUT_SHA,archive_fits=sha(fp),archive_results=sha(rp),engines=engines,
                  host=host(),driver=sha(__file__),panel_driver=sha(PREV/'panel.py'),decoder=sha(PREV/'compare.py'),
                  design=sha(HERE/'design.md'),inputs=checks,plan=plan)
    result_path=a.directory/'executions.jsonl.gz'
    manifest_path=a.directory/'manifest.json'
    if manifest_path.exists() or result_path.exists():raise FileExistsError('Use a fresh study directory')
    manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
    archive={digest(r):family for family,r in originals.items()}
    tasks=list(records_for_key);rng=random.Random(871503);rng.shuffle(tasks)
    orders={}
    for k in tasks:
        order=list(ARMS);rng.shuffle(order);orders[k]=order
    def execute(k):
        r=records_for_key[k]
        if k in archive and k not in common_keys:
            f=archive[k]
            assert r==originals[f] and old_fits[f]['status']==old_results[f]['setup']=='success'
            assert old_fits[f]['costs']==old_results[f]['setup_cost']
            assert all(old_results[f]['arms'][arm]['status']=='success' for arm in ARMS)
            return {'input':k,'source':'prior_codon_own','fit':old_fits[f],'result':old_results[f]}
        fitted=fit((a.setup_binary,r))
        result=compare((a.profile_binary,r,fitted,orders[k]))
        return {'input':k,'source':'fresh','fit':fitted,'result':result}
    inventory=Counter()
    def completed(iterator):
        for i,row in enumerate(iterator,1):
            inventory[row['source'],row['fit']['status']]+=1
            if i%30==0:print(i,'/',len(tasks),dict(inventory),flush=True)
            yield row
    with ThreadPoolExecutor(4) as pool:save(result_path,completed(pool.map(execute,tasks)))
    (a.directory/'receipt.json').write_text(json.dumps(dict(manifest=sha(manifest_path),results=sha(result_path),
          planned=len(plan),unique=len(tasks),fresh=sum(n for (s,_),n in inventory.items() if s=='fresh')),indent=2)+'\n')

if __name__=='__main__':main()
