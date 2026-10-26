#!/usr/bin/env python3
"""Prepare AA-only followups from the original immutable CSUBST-study baseline."""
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
    original = '''        for(std::size_t cat=0;cat<cats;++cat) for(std::size_t site=0;site<sites;++site) {
            const auto k=site*cats+cat,offset=k*substitution.states;
            for(unsigned j=0;j<substitution.states;++j) for(unsigned i=0;i<substitution.states;++i) m.values[offset+j]+=source.values[offset+i]*native_matrices[child][cat*(substitution.states*substitution.states)+i*substitution.states+j];
            m.scales[k]=source.scales[k];m.scales[k]+=normalize(m.values.data()+offset);
        }'''
    specialized = '''        if(substitution.states==20) {
            for(std::size_t cat=0;cat<cats;++cat) for(std::size_t site=0;site<sites;++site) {
                const auto k=site*cats+cat,offset=k*20;
                // Each output retains ascending input-state additions; matrix rows are contiguous.
                for(unsigned i=0;i<20;++i) for(unsigned j=0;j<20;++j) m.values[offset+j]+=source.values[offset+i]*native_matrices[child][cat*400+i*20+j];
                m.scales[k]=source.scales[k];m.scales[k]+=normalize(m.values.data()+offset);
            }
        } else {
''' + ''.join('    '+line+'\n' for line in original.splitlines()) + '''        }'''
    propagation = replace_once(source, original, specialized)
    old_projection = '''            for(unsigned k=0;k<n;++k) {
                double left=0,right=0;for(unsigned i=0;i<n;++i) {left+=outside[i]*left_basis[i*n+k];right+=partial[edge][offset+i]*right_basis[i*n+k];}
                profile.coefficients[offset+k]=left*right;
            }'''
    new_projection = '''            if(n==20) {
                std::array<double,20> projected_left{},projected_right{};
                for(unsigned i=0;i<20;++i) for(unsigned k=0;k<20;++k) {
                    projected_left[k]+=outside[i]*left_basis[i*20+k];
                    projected_right[k]+=partial[edge][offset+i]*right_basis[i*20+k];
                }
                for(unsigned k=0;k<20;++k) profile.coefficients[offset+k]=projected_left[k]*projected_right[k];
            } else {
''' + ''.join('    '+line+'\n' for line in old_projection.splitlines()) + '''            }'''
    combined = replace_once(propagation, old_projection, new_projection)
    return {'01_aa_propagation': propagation, '02_aa_propagation_projection': combined}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--patch-directory',type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    args.patch_directory.mkdir(parents=True,exist_ok=True)
    original=(args.source/'src/sequence/likelihood.cpp').read_text()
    manifest={'baseline_source':str(args.source.resolve()),'baseline_sha256':hashlib.sha256(original.encode()).hexdigest(),'variants':{}}
    for name,content in variants(original).items():
        directory=args.output/name
        directory.mkdir()
        (directory/'likelihood.cpp').write_text(content)
        patch=''.join(difflib.unified_diff(original.splitlines(True),content.splitlines(True),fromfile='a/src/sequence/likelihood.cpp',tofile='b/src/sequence/likelihood.cpp'))
        (directory/'candidate.patch').write_text(patch)
        with (args.patch_directory/(name+'.patch')).open('x') as out:
            out.write(patch)
        manifest['variants'][name]={'sha256':hashlib.sha256(content.encode()).hexdigest(),'source':str((directory/'likelihood.cpp').resolve()),'patch':str((args.patch_directory/(name+'.patch')).resolve())}
    (args.output/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__=='__main__':
    main()
