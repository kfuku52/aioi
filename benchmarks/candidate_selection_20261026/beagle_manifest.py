#!/usr/bin/env python3
"""Reduce completed Make build evidence into a fresh two-platform BEAGLE closure.

No compiler, build, inference, audit subprocess, or Git command is run. Invoke
after the macOS Release and Linux arm64 Clang18 sanitizer builds have finished.
The original closure manifest and pinned dependency tree are never modified.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shlex

SCHEMA = 'aioi-beagle-multiplatform-closure-1'
PHASE_SCHEMA = 'aioi-beagle-sequence-kernels-built-files-1'
OLD_MANIFEST = 'docs/validation/beagle-sequence-kernels-built-files-20261023.json'
CPU_HEADER = 'libhmsbeagle/CPU/BeagleCPUPlugin.h'
CPU_HEADER_SHA = '90400024a15200142b892c5af13c460076b5207bd579e64bb308e9b07af0b0de'
GENERATED_HEADER = 'beagle-overlay/' + CPU_HEADER
KERNEL = 'cmake/beagle_avx20.cpp'
TARGETS = ('aioi_beagle', 'aioi_beagle_cpu')
OVERLAYS = {
    'beagle-overlay/beagle.cpp', 'beagle-overlay/Plugin.cpp',
    'beagle-overlay/BeagleCPUPlugin.cpp', GENERATED_HEADER,
    'beagle-overlay/libhmsbeagle/CPU/BeagleCPUImpl.hpp',
    'beagle-overlay/libhmsbeagle/plugin/UnixSharedLibrary.h',
}


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def make_words(text):
    """Split Make depfile words, including escaped whitespace/#/: and $$ dollars."""
    words, word, i = [], [], 0
    while i < len(text):
        c = text[i]
        if c == '\\' and i + 1 < len(text):
            i += 1
            word.append(text[i])
        elif c == '$' and i + 1 < len(text) and text[i + 1] == '$':
            word.append('$')
            i += 1
        elif c.isspace():
            if word:
                words.append(''.join(word))
                word = []
        elif c == '#':
            break
        else:
            word.append(c)
        i += 1
    if word:
        words.append(''.join(word))
    return words


def make_rules(text):
    """Return object prerequisite rules; ignore phony input/header rules."""
    text = re.sub(r'\\\r?\n', ' ', text)
    rules = {}
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        escaped, split = False, None
        for i, c in enumerate(line):
            if c == ':' and not escaped:
                split = i
                break
            escaped = c == '\\' and not escaped
        if split is None:
            continue
        for target in make_words(line[:split]):
            if target.endswith('.o'):
                rules.setdefault(target, set()).update(make_words(line[split + 1:]))
    return rules


def cmake_sets(path):
    return {m.group(1): m.group(2) if m.group(2) is not None else m.group(3)
            for m in re.finditer(r'set\(([A-Za-z0-9_]+)\s+(?:"([^"\n]*)"|([^\s)]*))\)',
                                 path.read_text())}


def cache_values(path):
    return {m.group(1): m.group(2) for m in
            re.finditer(r'^([^#/:\n][^:\n]*):[^=\n]*=(.*)$', path.read_text(), re.M)}


def cmake_metadata(build):
    cache = cache_values(build / 'CMakeCache.txt')
    version = '.'.join(cache['CMAKE_CACHE_' + x + '_VERSION'] for x in ('MAJOR', 'MINOR', 'PATCH'))
    directory = build / 'CMakeFiles' / version
    system_file, compiler_file = directory / 'CMakeSystem.cmake', directory / 'CMakeCXXCompiler.cmake'
    check(system_file.is_file() and compiler_file.is_file(), f'{build}: active CMake metadata missing')
    system, compiler = cmake_sets(system_file), cmake_sets(compiler_file)
    return cache, system, compiler, {
        'CMakeCache.txt': sha(build / 'CMakeCache.txt'),
        str(system_file.relative_to(build)): sha(system_file),
        str(compiler_file.relative_to(build)): sha(compiler_file),
    }


class Paths:
    def __init__(self, source, beagle, release, safety, build):
        self.source, self.beagle, self.build = source, beagle, build
        self.prefixes = sorted([
            ('/work/output/safety/build', safety), ('/work/output/release/build', release),
            ('/work/beagle', beagle), ('/work/source', source),
        ], key=lambda item: -len(item[0]))

    def locate(self, name):
        for prefix, root in self.prefixes:
            if name == prefix or name.startswith(prefix + '/'):
                return (root / name[len(prefix):].lstrip('/')).resolve()
        path = Path(name)
        return (path if path.is_absolute() else self.build / path).resolve()

    def classify(self, path):
        if path.is_relative_to(self.beagle):
            return 'upstream', str(path.relative_to(self.beagle))
        if path.is_relative_to(self.build / 'beagle-overlay'):
            return 'overlay', str(path.relative_to(self.build))
        if path.is_relative_to(self.source):
            return 'own', str(path.relative_to(self.source))
        return 'system', str(path)


def linked_objects(build, target, paths):
    link = build / 'CMakeFiles' / (target + '.dir') / 'link.txt'
    check(link.is_file(), f'{target}: link.txt required (Unix Makefiles build)')
    def expand(tokens):
        result = []
        for token in tokens:
            if token.startswith('@') and not token.startswith(('@rpath/', '@loader_path/')):
                response = paths.locate(token[1:])
                check(response.is_file(), f'Missing linker response file: {response}')
                result.extend(expand(shlex.split(response.read_text())))
            else:
                result.append(token)
        return result
    tokens = expand(shlex.split(link.read_text()))
    objects = {paths.locate(token) for token in tokens if token.endswith('.o')}
    check(objects and all(o.is_file() and o.is_relative_to(build) for o in objects),
          f'{target}: missing/out-of-tree linked objects')
    check(tokens.count('-o') == 1 and tokens.index('-o') + 1 < len(tokens),
          f'{target}: expected one explicit linked product')
    product = paths.locate(tokens[tokens.index('-o') + 1])
    check(product.is_file() and product.is_relative_to(build / 'lib'),
          f'{target}: linked library product missing/outside build/lib')
    return objects, link, product


def object_dependencies(build, target, objects, paths):
    directory = build / 'CMakeFiles' / (target + '.dir')
    fallback = directory / 'compiler_depend.make'
    fallback_rules = {paths.locate(k): v for k, v in make_rules(fallback.read_text()).items()} if fallback.is_file() else {}
    result, evidence = {}, {}
    for obj in sorted(objects):
        depfile = Path(str(obj) + '.d')
        if depfile.is_file():
            rules = {paths.locate(k): v for k, v in make_rules(depfile.read_text()).items()}
            check(obj in rules, f'{depfile}: does not describe its active object')
            deps, proof = rules[obj], depfile
        else:
            check(obj in fallback_rules, f'{obj}: no .o.d or compiler_depend.make rule')
            deps, proof = fallback_rules[obj], fallback
        check(deps, f'{obj}: empty prerequisite set')
        result[obj] = {paths.locate(name) for name in deps}
        evidence[str(proof.relative_to(build))] = sha(proof)
    return result, evidence


def architecture(path):
    with path.open('rb') as stream:
        header = stream.read(32)
    if header[:4] == b'\x7fELF':
        check(header[5] in (1, 2), f'{path}: unknown ELF endianness')
        machine = int.from_bytes(header[18:20], 'little' if header[5] == 1 else 'big')
        return 'ELF-aarch64' if machine == 183 else 'ELF-machine-' + str(machine)
    endian = {b'\xcf\xfa\xed\xfe': 'little', b'\xfe\xed\xfa\xcf': 'big'}.get(header[:4])
    if endian:
        machine = int.from_bytes(header[4:8], endian)
        return 'Mach-O-arm64' if machine == 0x0100000c else 'Mach-O-cputype-' + str(machine)
    raise RuntimeError(f'{path}: expected thin Mach-O or ELF binary')


def compact_code(path):
    text = re.sub(r'/\*.*?\*/|//[^\n]*', '', path.read_text(), flags=re.S)
    return re.sub(r'\s+', '', text)


def factory_check(build, beagle, dependencies, reviewed):
    generated = build / GENERATED_HEADER
    plugin_cpp = build / 'beagle-overlay/BeagleCPUPlugin.cpp'
    raw = beagle / CPU_HEADER
    check(reviewed.get(CPU_HEADER) == CPU_HEADER_SHA and sha(raw) == CPU_HEADER_SHA,
          'The reviewed pinned CPU header SHA must be added to dependencies.lock.json')
    old, new = b'void* plugin_init(void);', b'beagle::plugin::Plugin* plugin_init(void);'
    check(raw.read_bytes().count(old) == 1, 'Pinned CPU header declaration changed')
    check(generated.is_file() and generated.read_bytes() == raw.read_bytes().replace(old, new),
          'Generated CPU header is not the exact reviewed signature overlay')
    header_code, cpp_code = compact_code(generated), compact_code(plugin_cpp)
    check('beagle::plugin::Plugin*plugin_init(void);' in header_code
          and 'beagle::plugin::Plugin*plugin_init(void){' in cpp_code
          and 'void*plugin_init(' not in header_code + cpp_code,
          'Generated factory declaration/definition must both return Plugin*')
    check('typedefPlugin*(*plugin_init_func)(void);' in compact_code(beagle / 'libhmsbeagle/plugin/Plugin.h'),
          'Pinned loader factory typedef changed')
    check('static_assert(std::is_same<decltype(&plugin_init),beagle::plugin::plugin_init_func>::value,' in cpp_code,
          'Generated factory type static_assert missing')
    factory_objects = [obj for obj, deps in dependencies.items() if plugin_cpp in deps]
    check(len(factory_objects) == 1, 'Expected one active CPU factory translation unit')
    check(generated in dependencies[factory_objects[0]], 'Active CPU object did not include generated header')
    check(all(raw not in deps for deps in dependencies.values()),
          'An active object still includes the old raw CPU factory declaration')
    return dict(loader_typedef='Plugin* (*plugin_init_func)(void)',
                declaration_definition='beagle::plugin::Plugin* plugin_init(void)',
                reviewed_header_sha256=sha(raw), generated_header_sha256=sha(generated),
                compiled_object=str(factory_objects[0].relative_to(build)),
                static_assert_present=True, original_header_absent_from_active_dependencies=True)


def phase_closure(name, source, beagle, release, safety, dependency, known, reviewed, historical_count):
    build = release if name == 'mac' else safety
    paths = Paths(source, beagle, release, safety, build)
    cache, system, compiler, metadata_evidence = cmake_metadata(build)
    check(paths.locate(cache['CMAKE_HOME_DIRECTORY']) == source, f'{name}: wrong source directory')
    check(paths.locate(cache['AIOI_BEAGLE_SOURCE_DIR']) == beagle, f'{name}: wrong pinned dependency root')
    system_name, processor = system['CMAKE_SYSTEM_NAME'], system['CMAKE_SYSTEM_PROCESSOR']
    check(processor in ('arm64', 'aarch64'), f'{name}: this manifest accepts actual arm64 phases only')
    if name == 'mac':
        check(system_name == 'Darwin' and cache['CMAKE_BUILD_TYPE'] == 'Release',
              'mac phase must be an actual Darwin arm64 Release build')
        expected_architecture = 'Mach-O-arm64'
    else:
        check(system_name == 'Linux' and cache['CMAKE_BUILD_TYPE'] == 'Debug'
              and compiler['CMAKE_CXX_COMPILER_ID'] == 'Clang'
              and compiler['CMAKE_CXX_COMPILER_VERSION'].split('.')[0] == '18',
              'linux phase must be the actual Linux arm64 Clang18 safety build')
        expected_architecture = 'ELF-aarch64'
    dependencies, proof, flags, object_hashes, products = {}, {}, {}, {}, {}
    for target in TARGETS:
        directory = build / 'CMakeFiles' / (target + '.dir')
        flag_file = directory / 'flags.make'
        check(flag_file.is_file(), f'{name}/{target}: missing compiler flags')
        flags[target] = flag_file.read_text()
        sanitizers = {s for group in re.findall(r'-fsanitize=([^\s]+)', flags[target]) for s in group.split(',')}
        if name == 'linux':
            check({'address', 'undefined'} <= sanitizers, f'{target}: safety instrumentation missing')
        else:
            check(not sanitizers, f'{target}: Release phase unexpectedly uses sanitizers')
        objects, link, products[target] = linked_objects(build, target, paths)
        deps, dep_evidence = object_dependencies(build, target, objects, paths)
        check(not dependencies.keys() & deps.keys(), f'{name}: object appears in both targets')
        dependencies.update(deps)
        proof.update(dep_evidence)
        proof[str(link.relative_to(build))] = sha(link)
        proof[str(flag_file.relative_to(build))] = sha(flag_file)
        for obj in objects:
            check(architecture(obj) == expected_architecture, f'{name}: wrong object architecture: {obj}')
            object_hashes[str(obj.relative_to(build))] = sha(obj)
    factory = factory_check(build, beagle, dependencies, reviewed)
    upstream, overlays, own, object_inputs = {}, {}, {}, {}
    for obj, deps in dependencies.items():
        inputs = {}
        for path in sorted(deps):
            kind, relative = paths.classify(path)
            if kind == 'system':
                continue
            check(path.is_file(), f'{name}: missing active input: {path}')
            digest = sha(path)
            if kind == 'upstream':
                check(relative in known and digest == known[relative],
                      f'{name}: unreviewed/changed compiled upstream input: {relative}')
                upstream[relative] = digest
            elif kind == 'overlay':
                overlays[relative] = digest
                check(obj.stat().st_mtime_ns >= path.stat().st_mtime_ns,
                      f'{name}: active object predates generated input: {relative}')
            else:
                check(relative == KERNEL, f'{name}: unexpected own source in BEAGLE targets: {relative}')
                own[relative] = digest
            inputs[kind + ':' + relative] = digest
        object_inputs[str(obj.relative_to(build))] = inputs
    check(OVERLAYS <= set(overlays), f'{name}: a required generated overlay was not actually compiled')
    check(set(overlays) == OVERLAYS, f'{name}: new overlay needs explicit closure review')
    compiled_sources = {kind + ':' + relative for kind, mapping in
                        (('upstream', upstream), ('overlay', overlays), ('own', own))
                        for relative in mapping if Path(relative).suffix in ('.c', '.cc', '.cpp', '.cxx')}
    expected_sources = {'upstream:libhmsbeagle/plugin/UnixSharedLibrary.cpp',
                        'overlay:beagle-overlay/Plugin.cpp', 'overlay:beagle-overlay/beagle.cpp',
                        'overlay:beagle-overlay/BeagleCPUPlugin.cpp'}
    if KERNEL in own:
        expected_sources.add('own:' + KERNEL)
    check(compiled_sources == expected_sources, f'{name}: unexpected active translation units')
    # Only actual link products and aliases to them belong in this closure;
    # unrelated/stale libraries left in build/lib are not active products.
    libraries = {p.name: p for p in sorted((build / 'lib').glob('libhmsbeagle*'))
                 if p.is_file() and p.resolve() in set(products.values())}
    check(libraries and any('cpu' in n for n in libraries) and any('cpu' not in n for n in libraries),
          f'{name}: core/CPU libraries missing')
    for library in libraries.values():
        check(architecture(library) == expected_architecture, f'{name}: wrong library architecture: {library}')
        # Both target products must be linked after their own active objects. The
        # core may precede CPU compilation, so check the appropriate target only.
        matching_targets = [target for target, product in products.items() if product == library.resolve()]
        check(len(matching_targets) == 1, f'{name}: ambiguous library product: {library}')
        target = matching_targets[0]
        target_objects = [p for p in dependencies if (target + '.dir') in p.parts]
        check(target_objects and library.stat().st_mtime_ns >= max(p.stat().st_mtime_ns for p in target_objects),
              f'{name}: library predates its active objects: {library}')
    receipt_file = build.parent / 'receipt.json'
    receipt = read(receipt_file) if receipt_file.is_file() else {}
    if receipt:
        check(receipt.get('status') == 'pass', f'{name}: surrounding delivery receipt has not passed')
    return {
        'schema': PHASE_SCHEMA,
        'platform': f"{system_name}-{system['CMAKE_SYSTEM_VERSION']}-{processor}",
        'host': receipt.get('node', system.get('CMAKE_HOST_SYSTEM', 'not-recorded')),
        'phase': 'Release' if name == 'mac' else 'Clang18 ASan/UBSan Debug',
        'beagle_commit': dependency['commit'], 'archive_sha256': dependency['archive_sha256'],
        'historical_upstream_closure_verified': historical_count,
        'reviewed_upstream_files_verified': len(reviewed),
        'upstream_compiled_closure': dict(sorted(upstream.items())),
        'generated_overlays': dict(sorted(overlays.items())),
        'own_mit_kernel': {'source': KERNEL, 'sha256': sha(source / KERNEL), 'compiled': KERNEL in own},
        'active_object_sha256': dict(sorted(object_hashes.items())),
        'compiler_flags': flags,
        'libraries': {n: sha(p) for n, p in libraries.items()},
        'upstream_originals_unchanged': True,
        'factory_signature': factory,
        'object_input_sha256': dict(sorted(object_inputs.items())),
        'build_metadata': {
            'build_type': cache['CMAKE_BUILD_TYPE'], 'system': system,
            'compiler': {k: compiler.get(k, '') for k in
                         ('CMAKE_CXX_COMPILER', 'CMAKE_CXX_COMPILER_ID', 'CMAKE_CXX_COMPILER_VERSION',
                          'CMAKE_CXX_PLATFORM_ID', 'CMAKE_CXX_COMPILER_ABI', 'CMAKE_CXX_LIBRARY_ARCHITECTURE')},
            'binary_architecture': expected_architecture,
            'generated_input_and_link_freshness_checked': True,
            'evidence_file_sha256': dict(sorted({**metadata_evidence, **proof}.items())),
            'delivery_receipt_sha256': sha(receipt_file) if receipt else None,
        },
        'excluded': ['upstream AVX/SSE/GPU/JNI/OpenMP targets', 'benchmark/linalg.cpp',
                     'benchmark/BeagleBenchmark.cpp', 'beagleGetBenchmarkedResourceList API definition'],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'beagle', 'release', 'safety', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    source, beagle, release, safety, output = [getattr(args, k).resolve()
                                              for k in ('source', 'beagle', 'release', 'safety', 'output')]
    original_file, lock_file = source / OLD_MANIFEST, source / 'dependencies.lock.json'
    check(output != original_file and output != lock_file and output.suffix == '.json',
          'Output must be a new JSON manifest, not the original manifest or lock file')
    original_digest, lock_digest = sha(original_file), sha(lock_file)
    original, lock = read(original_file), read(lock_file)
    check(original.get('schema') == SCHEMA, 'Original closure manifest schema changed')
    entries = [d for d in lock['product_runtime_dependencies'] if d['name'] == 'BEAGLE']
    check(len(entries) == 1, 'Expected one locked BEAGLE dependency')
    dependency = entries[0]
    reviewed = dependency['reviewed_file_sha256']
    check(reviewed.get(CPU_HEADER) == CPU_HEADER_SHA, 'Add the reviewed raw CPU plugin header SHA to the lock first')
    known, historical = dict(reviewed), {}
    for platform in original['platforms'].values():
        for name, digest in platform['upstream_compiled_closure'].items():
            check(name not in known or known[name] == digest, f'Conflicting original/lock digest: {name}')
            known[name] = historical[name] = digest
    # Verify every reviewed file, including inputs transformed into overlays;
    # verify historical closure bytes without inheriting its old platform claims.
    for name, digest in known.items():
        check(re.fullmatch(r'[0-9a-f]{64}', digest) and (beagle / name).is_file()
              and sha(beagle / name) == digest, f'Pinned upstream input changed/missing: {name}')
    platforms = {name: phase_closure(name, source, beagle, release, safety, dependency,
                                     known, reviewed, len(historical)) for name in ('mac', 'linux')}
    manifest = {
        'schema': SCHEMA, 'platforms': platforms,
        'generation': {
            'generated_utc': datetime.now(timezone.utc).isoformat(), 'generator_sha256': sha(Path(__file__)),
            'lock_sha256': lock_digest, 'original_manifest_sha256': original_digest,
            'scope': 'Actual Darwin arm64 Release and Linux aarch64 Clang18 ASan/UBSan build closures only',
            'reviewed_file_sha256': dict(sorted(reviewed.items())),
        },
    }
    check(sha(original_file) == original_digest and sha(lock_file) == lock_digest,
          'Original manifest or dependency lock changed during reduction')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'status': 'pass', 'output': str(output), 'platforms': {
        name: {'platform': item['platform'], 'upstream_files': len(item['upstream_compiled_closure']),
               'overlays': len(item['generated_overlays']), 'objects': len(item['active_object_sha256']),
               'own_kernel_compiled': item['own_mit_kernel']['compiled']}
        for name, item in platforms.items()}}, indent=2))


if __name__ == '__main__':
    main()
