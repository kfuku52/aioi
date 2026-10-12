"""Freeze source, binaries and protocol BEFORE fresh heldout generation."""
import hashlib,json,platform,subprocess,tarfile,zipfile
from pathlib import Path
from dtlx_generate import design,dump
root=Path.cwd();base=root/'benchmarks/results/dtlx-heldout';base.mkdir(parents=True,exist_ok=True)
assert not (base/'provenance.json').exists() and not (base/'datasets.json').exists()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
files=[f for directory in ['src','include','cmake','tests','examples','benchmarks/generax','schemas','reference','aioi_codex_spec_v0.3.0'] for f in (root/directory).rglob('*') if f.is_file() and '__pycache__' not in f.parts]
files.extend([root/'benchmarks/dtlx_profile.cpp'])
files.extend(root/f for f in ['CMakeLists.txt','CMakePresets.json','LICENSE','AGENTS.md','AIOI_SPEC.md','CODEX_PROMPT.md','dependencies.lock.json','THIRD_PARTY_NOTICES','README.md'] if (root/f).exists())
source={str(f.relative_to(root)):sha(f) for f in sorted(files)}
with tarfile.open(base/'source-snapshot.tar.gz','w:gz') as archive:
    for f in sorted(files):archive.add(f,arcname=str(f.relative_to(root)))
paths=[root/'install-dtlx/bin/aioi',root/'install-optimized-final/bin/aioi',root/'build/aioi_dtlx_profile']
for directory in ['install-dtlx/lib','install-optimized-final/lib']:paths.extend(f for f in (root/directory).rglob('*') if f.is_file())
assert sha(paths[1])=='62a9812e180cdbce5370123a987f7a848c0b2ee33888829198aa3296c9e3674c'
mlmsc=root/'.bench-deps/MLMSC';external={str(f.relative_to(mlmsc)):sha(f) for f in mlmsc.rglob('*.py')}
external['LICENSE.md']=sha(mlmsc/'LICENSE.md')
dump(base/'provenance.json',dict(source_sha256=source,source_snapshot_sha256=sha(base/'source-snapshot.tar.gz'),executables_and_libraries_sha256={str(f):sha(f) for f in paths},hardware=dict(system=platform.platform(),machine=platform.machine(),CPU=subprocess.check_output(['sysctl','-n','machdep.cpu.brand_string'],text=True).strip()),MLMSC=dict(repository='https://github.com/QiuyiLi/MLMSC',commit=subprocess.check_output(['git','-C',str(mlmsc),'rev-parse','HEAD'],text=True).strip(),license='GPL-3.0 external development simulator only',source_sha256=external,upstream_unchanged=True,compatibility='benchmark wrapper only TreeNode.deepcopy -> copy(deep=True)',known_failure='transfer path misses required unlinked_d_number arguments; exclude entire DTL+ILS cohort on simulator error')))
dump(base/'evaluation-protocol.json',dict(seed=20261057,frozen_before_generation=True,heldout=True,native_source_changes_after_freeze=False,development_cohorts=['dtlx-development','dtlx-development-v2'],design=design(False),primary='DTL vs DTLX auto, both free D/T/L and identical bounds [0,20], uniform origin, rho=1, at-least-one ascertainment',limits=dict(wall_seconds=60,aioi_evaluations=500000,rounds_per_start=100,threads=1,spr_radius=5,candidate_refinements=24),method_order='serial rotated by input index; no builds, verification or profiling during timing',diagnostic_methods='old auto-X and fixed true eta only at 500 sites NJ; known eta has extra information and excluded from superiority claims',statistics='10000 paired family bootstrap; eta/site/start/size cells reported; family H is independent unit, prefixes/start trees are not',accuracy='unrooted/rooted RF and root correctness against G, H only separate latent reference',DTLX_initialization='eta=0 boundary phase <=min(100000,cap/2), then coupled X from incumbent, then eta=.2 from supplied tree if remaining >=completed initial phase cost; all trials charged to shared cap',null_control='report eta=0 harm, root harm, positive-X effect and true-T zero estimates; no forced win, no eta-zero chi-square LRT, no extra priors or implicit model selection',profiles='after timing: fixed returned X trees, first two X1 families eta.5 sites500 NJ plus first high-ILS MSC family sites500 NJ; grid T/eta reoptimizes D/L only, local heuristic, no CI',biological='independent msprime ILS-only; pinned MLMSC joint DTL+ILS attempted. Entire joint cohort excluded on upstream simulator error, do not combine unrelated DTL and MSC trees.'))
manifest=json.loads((root/'aioi_codex_spec_v0.3.0/manifest_sha256.json').read_text());checks={f:sha(root/'aioi_codex_spec_v0.3.0'/f)==h for f,h in manifest['files'].items()}
with zipfile.ZipFile(root/'aioi_codex_spec_v0.3.0.zip') as archive:archive_checks={n:(root/n).read_bytes()==archive.read(n) for n in archive.namelist() if not n.endswith('/')}
assert all(checks.values()) and all(archive_checks.values());dump(root/'docs/validation/dtlx-preserved-spec.json',dict(manifest=checks,archive=archive_checks,archive_sha256=sha(root/'aioi_codex_spec_v0.3.0.zip')))
print(json.dumps(dict(source_files=len(files),aioi_sha256=sha(paths[0]),seed=20261057,original_manifest_files=len(checks))))
