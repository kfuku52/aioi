"""Explicit Linux collector; historical macOS collector and keys stay unchanged."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import signal
import subprocess
import time


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def linux_processor(cpuinfo):
    # arm64 Linux can expose the MIDR fields for each core without a model name.
    cores = []
    for record in cpuinfo.strip().split('\n\n'):
        fields = dict((key.strip(), value.strip()) for key, value in
                      (line.split(':', 1) for line in record.splitlines() if ':' in line))
        if fields.get('model name'):
            return fields['model name']
        if fields.get('CPU implementer') and fields.get('CPU part'):
            identity = ','.join(f'{key}={fields[key]}' for key in
                                ('CPU implementer', 'CPU part', 'CPU variant', 'CPU revision') if key in fields)
            if identity not in cores:
                cores.append(identity)
    return ' / '.join([platform.machine(), *sorted(cores)])


def linux_host(env):
    cpu = linux_processor(Path('/proc/cpuinfo').read_text())
    selected = {key: value for key, value in env.items()
                if key.startswith(('OMP_', 'OPENBLAS_', 'VECLIB_', 'BEAGLE_', 'LD_'))}
    return dict(platform=platform.platform(), processor=cpu, threads=1,
                environment=selected, collector=sha(__file__), node=platform.node())


def linux_engine(path, env):
    path = Path(path).resolve()
    if not path.is_file():
        return dict(available=False, path=str(path))
    if env.get('LD_LIBRARY_PATH') or env.get('LD_PRELOAD'):
        raise RuntimeError('Linux collector requires resolved embedded library paths, no loader overrides')
    libraries = set()
    pending = [path]
    visited = set()
    while pending:
        image = pending.pop()
        if image in visited:
            continue
        visited.add(image)
        linked = subprocess.check_output(['ldd', str(image)], text=True, env=env)
        if 'not found' in linked:
            raise RuntimeError(f'Unresolved Linux dependency for {image}: {linked}')
        for line in linked.splitlines():
            match = re.search(r'(?:=>\s+)?(/[^\s]+)\s+\(', line)
            if match:
                library = Path(match[1]).resolve()
                if not library.is_file():
                    raise RuntimeError(f'Missing linked library {library}')
                libraries.add(library)
        if image.name.startswith('libhmsbeagle.so'):
            plugin = image.parent / 'libhmsbeagle-cpu.so.41.0.0'
            if not plugin.is_file():
                raise RuntimeError(f'Missing core-relative CPU plugin: {plugin}')
            libraries.add(plugin.resolve())
            pending.append(plugin.resolve())
        # ldd already resolves transitive ELF dependencies; inspect BEAGLE's
        # dynamically loaded plugin separately, as it is absent from ldd(binary).
        pending.extend(p for p in libraries if p.name.startswith('libhmsbeagle.so') and p not in visited)
    return dict(available=True, path=str(path), executable_sha256=sha(path),
                libraries={str(p): sha(p) for p in sorted(libraries)},
                loader_policy='ELF_ldd_transitive_and_core_relative_CPU_plugin')


def linux_execute(args, folder, deadline, env):
    folder = Path(folder)
    assert not folder.exists(), 'Inspect interrupted run directory'
    folder.mkdir(parents=True)
    (folder / 'command.json').write_text(json.dumps(args, indent=2) + '\n')
    started = time.perf_counter()
    process = subprocess.Popen(['/usr/bin/time', '-v', '-o', str(folder / 'resource.time'), *args],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                               env=env, start_new_session=True)
    expired = False
    try:
        out, err = process.communicate(timeout=max(0, deadline - time.perf_counter()))
    except subprocess.TimeoutExpired:
        expired = True
        os.killpg(process.pid, signal.SIGKILL)
        out, err = process.communicate()
    finished = time.perf_counter()
    (folder / 'stdout.log').write_text(out)
    (folder / 'stderr.log').write_text(err)
    stats = (folder / 'resource.time').read_text()
    memory = re.search(r'Maximum resident set size \(kbytes\):\s*(\d+)', stats)
    user = re.search(r'User time \(seconds\):\s*([\d.]+)', stats)
    system = re.search(r'System time \(seconds\):\s*([\d.]+)', stats)
    result = dict(folder=str(folder), exit_code=process.returncode,
                  status='timeout' if expired else 'success' if process.returncode == 0
                  else 'partial' if process.returncode == 6 else 'failed',
                  wall_seconds=finished-started, finished_before_deadline=finished <= deadline,
                  resource_fallback=memory is None,
                  process_peak_rss_bytes=int(memory[1])*1024 if memory else None)
    if user and system:
        result['cpu_seconds'] = float(user[1]) + float(system[1])
    return result


def install(namespace):
    env = namespace['ENV']
    namespace['host'] = lambda: linux_host(env)
    namespace['engine'] = lambda path: linux_engine(path, env)
    namespace['execute'] = lambda args, folder, deadline: linux_execute(args, folder, deadline, env)
