#!/usr/bin/env python3
"""Use the repository-wide performance lock for builds, checks, or measurements."""
import fcntl
import os
from pathlib import Path
import subprocess
import sys

SHARED = Path('/opt/benchmark/user/repos/aioi/benchmarks/results/performance-adoption-20261022/execution.lock')
if __name__ == '__main__':
    command = sys.argv[1:]
    if command[:1] == ['--']:
        command = command[1:]
    if not command:
        raise SystemExit('usage: serial.py COMMAND [ARG ...]')
    with SHARED.open('a+') as lock:
        print('Waiting for shared performance lock', flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
        print('Shared performance lock acquired', flush=True)
        raise SystemExit(subprocess.run(command, env=dict(os.environ, AIOI_RAM_LOCK_HELD='1')).returncode)
