#!/usr/bin/env python3
"""Reuse the established independent audit on the two fresh regression panels."""
import argparse,hashlib,importlib.util,json,os,sys,tarfile
from pathlib import Path

def main():
    p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);o=p.parse_args()
    assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
    root=Path(__file__).resolve().parents[2];base=o.directory.resolve();out=base/'audit-v4';out.mkdir(exist_ok=False)
    for alias,source in [('five-standing','five-v4'),('five-aa','five-aa-v4'),('baseline-source','baseline-source')]:
        (out/alias).symlink_to(base/source,target_is_directory=True)
    frozen={}
    with tarfile.open(base/'baseline-source.tar') as archive:
        for member in archive.getmembers():
            if member.isfile():frozen[member.name]=hashlib.sha256(archive.extractfile(member).read()).hexdigest()
    (out/'source-manifest.json').write_text(json.dumps(frozen,indent=2)+'\n')
    support=o.data_root/'benchmarks/performance_round2_20261023/audit.py'
    spec=importlib.util.spec_from_file_location('aioi_existing_five_audit',support);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.OUT=out;module.ROOT=root
    for panel in ('five-v4','five-aa-v4'):
        protocol=json.loads((base/panel/'protocol.json').read_text())
        assert protocol['source_sha256']==module.fair.sha(o.data_root/'benchmarks/generax/fair_compare.py')
    (out/'audit-provenance.json').write_text(json.dumps({'driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'support_path':str(support),'support_sha256':hashlib.sha256(support.read_bytes()).hexdigest(),'python':sys.version,'root':str(root),'data_root':str(o.data_root),'panels':['five-v4','five-aa-v4']},indent=2)+'\n')
    module.main()

if __name__=='__main__':main()
