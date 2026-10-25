#!/usr/bin/env python3
"""Build the immutable published source before candidate implementation."""
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'benchmarks/results/ram-20261025-main-0.1.8'
SHARED = Path('/opt/benchmark/user/repos/aioi')
CMAKE = SHARED / '.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake'
if __name__ == '__main__':
    assert os.environ.get('AIOI_RAM_LOCK_HELD') == '1'
    source = ROOT / 'benchmarks/results/ram-20261025-main-0.1.8-source-before'
    commands = [
        [CMAKE, '-S', source, '-B', OUT / 'before', '-DCMAKE_BUILD_TYPE=Release',
         '-DBUILD_TESTING=OFF', '-DAIOI_ENABLE_REFERENCE_TESTS=OFF',
         '-DAIOI_BEAGLE_SOURCE_DIR=' + str(SHARED / '.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412')],
        [CMAKE, '--build', OUT / 'before', '--target', 'aioi', '--parallel', '2'],
    ]
    receipt = []
    for i, command in enumerate(commands):
        print('baseline', i, flush=True)
        start = time.monotonic()
        with (OUT / f'before-{i}.log').open('w') as log:
            result = subprocess.run(list(map(str, command)), stdout=log, stderr=subprocess.STDOUT)
        receipt.append(dict(command=list(map(str, command)), exit_code=result.returncode,
                            wall_seconds=time.monotonic()-start))
        (OUT / 'before-build.json').write_text(json.dumps(receipt, indent=2)+'\n')
        if result.returncode:
            raise SystemExit(result.returncode)
    print('Baseline built', flush=True)
