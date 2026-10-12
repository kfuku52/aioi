"""Check original artifacts and old frozen studies without rewriting their records."""
import hashlib,json,subprocess,zipfile
from pathlib import Path
from local_msc_study import frozen,dump,ROOT,sha

def main():
    original=ROOT/'aioi_codex_spec_v0.3.0';manifest=json.loads((original/'manifest_sha256.json').read_text())
    for name,h in manifest['files'].items():assert sha(original/name)==h,name
    with zipfile.ZipFile(ROOT/'aioi_codex_spec_v0.3.0.zip') as z:
        for name in z.namelist():assert (ROOT/name).read_bytes()==z.read(name),name
        entries=len(z.namelist())
    studies=[]
    for study,version in [('msc-comparison-expanded','2a0f4e0'),('msc-unknown-branches','2ebec1f'),('locus-joint-verified','9793b0f')]:
        base=ROOT/'benchmarks/results'/study;protocol=json.loads((base/'protocol.json').read_text())
        for name,h in protocol['source_sha256'].items():
            blob=subprocess.check_output(['git','show',version+':'+name],cwd=ROOT);assert hashlib.sha256(blob).hexdigest()==h,(study,name)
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
        studies.append(dict(study=study,frozen_source_version=version,sources=len(protocol['source_sha256']),binaries=len(binaries),files=count))
    base=ROOT/'benchmarks/results/local-msc-heldout';p=frozen(base);count=0
    for name,h in json.loads((base/'result-sha256.json').read_text()).items():assert sha(base/name)==h,name;count+=1
    side=[]
    for study in ['local-msc-diagnostic-scaling','local-msc-posthoc']:
        folder=ROOT/'benchmarks/results'/study;m=json.loads((folder/'sha256.json').read_text())
        for name,h in m.items():assert sha(folder/name)==h,(study,name)
        side.append(dict(study=study,files=len(m)))
    helpers=['local_msc_results_verify.py','local_msc_posthoc.py','local_msc_scaling.py','local_msc_figures.py','local_msc_preservation.py','conditions_verify.py','locus_joint_study.py']
    record=dict(status='passed',original_bundle_files=len(manifest['files']),original_zip_entries=entries,original_zip_sha256=sha(ROOT/'aioi_codex_spec_v0.3.0.zip'),archived_studies=studies,current_study=dict(sources=len(p['source_sha256']),binaries_and_libraries=len(p['binary_sha256']),input_files=len(json.loads((base/'input-sha256.json').read_text())),result_files=count),additional_studies=side,verification_and_reporting_source_sha256={'benchmarks/generax/'+name:sha(ROOT/'benchmarks/generax'/name) for name in helpers},schema_sha256=sha(ROOT/'schemas/run.schema.json'),git_remotes=subprocess.check_output(['git','remote'],cwd=ROOT,text=True).splitlines(),note='Old protocols verified against their archived Git versions; no old results, original bundle, or baseline binaries overwritten.')
    dump(ROOT/'docs/validation/local-msc-preservation.json',record);print(json.dumps(record,indent=2))

if __name__=='__main__':main()
