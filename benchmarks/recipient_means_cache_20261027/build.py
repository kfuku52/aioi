"""Build frozen sources using the repository-wide serial workload lock."""
import argparse
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'benchmarks/results/recipient-means-cache-20261027'
CMAKE = ROOT / '.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
p = argparse.ArgumentParser()
p.add_argument('variant', choices=['baseline', 'candidate'])
p.add_argument('--all', action='store_true')
o = p.parse_args()
assert os.environ.get('AIOI_ROUND2_LOCK_HELD') == '1'
source = OUT / (o.variant + '-source')
build = ROOT / ('build-recipient-means-' + o.variant + '-20261027')
dest = OUT / 'builds' / (o.variant + ('-all' if o.all else ''))
dest.mkdir(parents=True, exist_ok=True)
commands = [
    [str(CMAKE), '-S', str(source), '-B', str(build), '-DCMAKE_BUILD_TYPE=Release',
     '-DBUILD_TESTING=ON', '-DAIOI_ENABLE_REFERENCE_TESTS=OFF', '-DAIOI_BUILD_BENCHMARKS=ON',
     '-DAIOI_BEAGLE_SOURCE_DIR=' + str(ROOT / '.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')],
    [str(CMAKE), '--build', str(build), '--parallel', '2'] + ([] if o.all else ['--target', 'aioi']),
    ['/Library/Developer/CommandLineTools/usr/bin/c++', '-std=c++20', '-O3', '-DNDEBUG', '-arch', 'arm64',
     '-isysroot', '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk', '-I', str(source / 'include'),
     str(Path(__file__).with_name('driver.cpp')), str(build / 'libaioi_core.a'), '-L', str(build / 'lib'),
     '-lhmsbeagle', '-Wl,-rpath,' + str(build / 'lib'), '-ldl', '-pthread', '-o', str(build / 'recipient_means_driver')]
]
receipts = []
for i, command in enumerate(commands):
    with (dest / f'{i}.log').open('w') as log:
        result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    receipts.append(dict(command=command, exit_code=result.returncode))
    (dest / 'commands.json').write_text(json.dumps(receipts, indent=2) + '\n')
    if result.returncode:
        raise SystemExit(result.returncode)
print(build, flush=True)
