"""Original/archived preservation, including superseded eta source snapshots."""
import argparse,hashlib,json,subprocess,tarfile,zipfile
from pathlib import Path
from msc_eta_study import ROOT,dump,sha,frozen

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);o=p.parse_args();original=ROOT/'aioi_codex_spec_v0.3.0';manifest=json.loads((original/'manifest_sha256.json').read_text())
    for name,h in manifest['files'].items():assert sha(original/name)==h,name
    with zipfile.ZipFile(ROOT/'aioi_codex_spec_v0.3.0.zip') as z:
        for name in z.namelist():assert (ROOT/name).read_bytes()==z.read(name),name
        entries=len(z.namelist())
    checked=[]
    for study,version,filename in [('msc-comparison-expanded','2a0f4e0','protocol.json'),('msc-unknown-branches','2ebec1f','protocol.json'),('locus-joint-verified','9793b0f','protocol.json'),('local-msc-heldout','d758f49','evaluation-protocol.json')]:
        base=ROOT/'benchmarks/results'/study;protocol=json.loads((base/filename).read_text())
        for name,h in protocol['source_sha256'].items():assert hashlib.sha256(subprocess.check_output(['git','show',version+':'+name],cwd=ROOT)).hexdigest()==h,(study,name)
        binaries=protocol['binary_sha256']
        if isinstance(binaries,str):binaries={'build-coalescent/aioi_locus_msc':binaries,**protocol['native_library_sha256']}
        for name,h in binaries.items():
            path=ROOT/name
            if study=='msc-unknown-branches' and name=='build-coalescent/aioi_msc_unknown_search':path=ROOT/'.validation/prior-builds/aioi_msc_unknown_search-2ebec1f'
            assert sha(path)==h,(study,name)
        count=0
        for filename in ['input-sha256.json','result-sha256.json','sha256.json']:
            if not (base/filename).exists():continue
            for name,h in json.loads((base/filename).read_text()).items():assert sha(base/name)==h,(study,name);count+=1
        checked.append(dict(study=study,version=version,sources=len(protocol['source_sha256']),binaries=len(binaries),files=count))
    eta=[]
    for study in ['msc-eta-development','msc-eta-heldout','msc-eta-development-v2','msc-eta-heldout-v2']:
        base=ROOT/'benchmarks/results'/study;protocol=json.loads((base/'protocol.json').read_text())
        with tarfile.open(base/'source-snapshot.tar.gz') as tar:
            for name,h in protocol['source_sha256'].items():assert hashlib.sha256(tar.extractfile(name).read()).hexdigest()==h,(study,name)
        for name,h in protocol['binary_sha256'].items():assert sha(ROOT/name)==h,(study,name)
        count=0
        for filename in ['input-sha256.json','result-sha256.json']:
            if not (base/filename).exists():continue
            for name,h in json.loads((base/filename).read_text()).items():assert sha(base/name)==h,(study,name);count+=1
        eta.append(dict(study=study,source_snapshot_verified=True,binaries_and_libraries=len(protocol['binary_sha256']),files=count,interrupted_prototype=(base/'prototype-interruption.json').exists()))
    frozen(ROOT/'benchmarks/results/msc-eta-development-v2');frozen(ROOT/'benchmarks/results/msc-eta-heldout-v2')
    helpers=['msc_eta_preservation.py','msc_eta_figures.py','msc_eta_posthoc.py','msc_eta_results.py','msc_eta_verify.py','msc_eta_study.py','conditions_verify.py','conditions_metrics.py','local_msc_verify.py','trees.py','locus_joint_study.py']
    result=dict(status='passed',original_bundle_files=len(manifest['files']),original_zip_entries=entries,original_zip_sha256=sha(ROOT/'aioi_codex_spec_v0.3.0.zip'),archived_studies=checked,eta_studies=eta,verification_reporting_source_sha256={'benchmarks/generax/'+n:sha(ROOT/'benchmarks/generax'/n) for n in helpers},git_remotes=subprocess.check_output(['git','remote'],cwd=ROOT,text=True).splitlines(),note='Original/prior artifacts unchanged. Superseded eta prototype validated against its immutable source snapshot and preserved binary, without rewriting its protocol.')
    dump(o.output,result);print(json.dumps(result,indent=2))

if __name__=='__main__':main()
