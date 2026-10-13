"""Preserve original, prior studies and both DTLX reuse iterations via archives."""
import argparse,json,hashlib,sys,tarfile
from pathlib import Path
from msc_eta_study import ROOT,sha,dump
import dtlx_reuse_preservation as prior

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);o=p.parse_args()
    earlier=o.output.with_name('dtlx-reuse-prior-preservation.json');sys.argv=[sys.argv[0],'--output',str(earlier)];prior.main()
    records=[]
    for name in ['dtlx-reuse-heldout','dtlx-reuse-heldout-v2','dtlx-reuse-heldout-final']:
        base=ROOT/'benchmarks/results'/name;protocol=json.loads((base/'protocol.json').read_text())
        with tarfile.open(base/'source-snapshot.tar.gz') as archive:
            for filename,h in protocol['source_sha256'].items():assert hashlib.sha256(archive.extractfile(filename).read()).hexdigest()==h,(name,filename)
        for filename,h in protocol['binary_sha256'].items():assert sha(ROOT/filename)==h,(name,filename)
        files=0
        for manifest in ['input-sha256.json','result-sha256.json']:
            if not (base/manifest).exists():continue
            for filename,h in json.loads((base/manifest).read_text()).items():assert sha(base/filename)==h,(name,filename);files+=1
        records.append(dict(study=name,sources=len(protocol['source_sha256']),binaries=len(protocol['binary_sha256']),files=files,generation_incomplete=(base/'generation-interruption.json').exists()))
    result=dict(status='passed',earlier=json.loads(earlier.read_text()),reuse_studies=records,note='Old sources checked against their immutable archives, not the current optimized working tree. Original measured binaries and all manifest-listed artifacts preserved.')
    dump(o.output,result);print(json.dumps(result,indent=2))
if __name__=='__main__':main()
