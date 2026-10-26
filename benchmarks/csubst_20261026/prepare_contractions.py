#!/usr/bin/env python3
"""Prepare independent full-TU contraction experiments without product edits."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise RuntimeError(f'expected one anchor, got {text.count(before)}: {before[:100]}')
    return text.replace(before, after, 1)


def variants(source):
    # Each destination retains the original increasing-i summation order.
    old = 'for(unsigned j=0;j<substitution.states;++j) for(unsigned i=0;i<substitution.states;++i) m.values[offset+j]+=source.values[offset+i]*native_matrices[child][cat*(substitution.states*substitution.states)+i*substitution.states+j];'
    new = 'for(unsigned i=0;i<substitution.states;++i) for(unsigned j=0;j<substitution.states;++j) m.values[offset+j]+=source.values[offset+i]*native_matrices[child][cat*(substitution.states*substitution.states)+i*substitution.states+j];'
    propagation = replace_once(source, old, new)
    # Independent pattern/category rows are reordered; row arithmetic is unchanged.
    old_schedule = 'for(std::size_t cat=0;cat<cats;++cat) for(std::size_t site=0;site<sites;++site) {'
    if source.count(old_schedule) != 2:
        raise RuntimeError('outside schedule anchors changed')
    schedule = source.replace(old_schedule, 'for(std::size_t site=0;site<sites;++site) for(std::size_t cat=0;cat<cats;++cat) {')
    schedule = replace_once(schedule, 'for(std::size_t cat=0;cat<categories;++cat) {\n        for(std::size_t site=0;site<count;++site) {', 'for(std::size_t site=0;site<count;++site) {\n        for(std::size_t cat=0;cat<categories;++cat) {')
    old_projection = '''            for(unsigned k=0;k<n;++k) {
                double left=0,right=0;for(unsigned i=0;i<n;++i) {left+=outside[i]*left_basis[i*n+k];right+=partial[edge][offset+i]*right_basis[i*n+k];}
                profile.coefficients[offset+k]=left*right;
            }'''
    new_projection = '''            std::array<double,20> projected_left{},projected_right{};
            for(unsigned i=0;i<n;++i) for(unsigned k=0;k<n;++k) {
                projected_left[k]+=outside[i]*left_basis[i*n+k];
                projected_right[k]+=partial[edge][offset+i]*right_basis[i*n+k];
            }
            for(unsigned k=0;k<n;++k) profile.coefficients[offset+k]=projected_left[k]*projected_right[k];'''
    projection = replace_once(source, old_projection, new_projection)
    combined = replace_once(schedule, old, new)
    combined = replace_once(combined, old_projection, new_projection)
    return {'01_propagation': propagation, '02_row_schedule': schedule, '03_projection': projection, '99_combined': combined}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    source = (args.source/'src/sequence/likelihood.cpp').read_text()
    manifest = {'baseline_source': str(args.source.resolve()), 'baseline_sha256': hashlib.sha256(source.encode()).hexdigest(), 'variants': {}}
    for name, content in variants(source).items():
        directory = args.output/name
        directory.mkdir()
        (directory/'likelihood.cpp').write_text(content)
        patch = ''.join(difflib.unified_diff(source.splitlines(True), content.splitlines(True), fromfile='a/src/sequence/likelihood.cpp', tofile='b/src/sequence/likelihood.cpp'))
        (directory/'candidate.patch').write_text(patch)
        manifest['variants'][name] = {'sha256': hashlib.sha256(content.encode()).hexdigest(), 'source':str((directory/'likelihood.cpp').resolve()), 'patch': str((directory/'candidate.patch').resolve())}
    (args.output/'source-manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')


if __name__ == '__main__':
    main()
