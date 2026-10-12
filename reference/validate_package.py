#!/usr/bin/env python3
"""Validate the specification package and artificial fixtures, not aioi itself.

Development dependency: jsonschema (used only to check the proposed JSON Schema).
Run from any directory: python3 reference/validate_package.py
"""
from __future__ import annotations
import argparse
import ast
import csv
import json
from pathlib import Path
import re
import jsonschema

ROOT = Path(__file__).resolve().parents[1] / 'aioi_codex_spec_v0.3.0'

def fasta(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    current = None
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('>'):
            current = line[1:]
            assert current not in data, f'duplicate ID: {current}'
            data[current] = ''
        elif line:
            assert current is not None
            data[current] += line.strip()
    return data

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Write report outside the preserved source bundle')
    args = parser.parse_args()
    if args.output and args.output.resolve().is_relative_to(ROOT.resolve()):
        parser.error('Report output must not overwrite the preserved specification bundle')
    results = []
    def ok(name, detail=None):
        results.append({'check': name, 'status': 'passed', 'detail': detail})

    for filename in ('verify_x1_channel.py', 'validate_package.py'):
        ast.parse((ROOT/'reference'/filename).read_text(encoding='utf-8'))
    ok('reference_python_syntax')
    r = json.loads((ROOT/'reference/verification_result.json').read_text())
    assert r['status'] == 'passed' and r['max_leaves'] == 6
    assert r['topology_parameter_checks'] == 4280
    ok('executed_x1_reference_tests', '24 cases; 4,280 topology-eta checks; exact rational arithmetic')
    with (ROOT/'examples/gene_to_species.tsv').open() as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    ids = {x['gene'] for x in rows}
    assert len(rows) == len(ids) == 5
    species = {x['species'] for x in rows}
    assert species == set('ABCD')
    for datatype in ('aa', 'dna', 'codon'):
        f = fasta(ROOT/f'examples/family.{datatype}.fasta')
        assert set(f) == ids
        expected = 12 if datatype == 'aa' else 36
        assert {len(seq) for seq in f.values()} == {expected}
        if datatype != 'aa':
            assert all(set(seq) <= set('ACGT') for seq in f.values())
            assert all(seq[i:i+3] not in {'TAA', 'TGA', 'TAG'}
                       for seq in f.values() for i in range(0, len(seq), 3))
        ok(f'fixture_{datatype}_alignment', {'sequences': len(f), 'length': expected})
    assert (ROOT/'examples/family.dna.fasta').read_text() == (ROOT/'examples/family.codon.fasta').read_text()
    ok('dna_codon_same_underlying_sequences')
    code = {'ATG':'M','GCT':'A','GCA':'A','GAA':'E','GAG':'E','TTT':'F','TTC':'F','TAT':'Y',
            'GGT':'G','GGC':'G','AAA':'K','AAG':'K','CTG':'L','TTG':'L','TCT':'S','TCC':'S','AGT':'S',
            'ACC':'T','ACT':'T','GTT':'V','GTC':'V','GAC':'D','GAT':'D','CAA':'Q','CAG':'Q'}
    dna, aa = fasta(ROOT/'examples/family.dna.fasta'), fasta(ROOT/'examples/family.aa.fasta')
    for gene, seq in dna.items():
        assert ''.join(code[seq[i:i+3]] for i in range(0,len(seq),3)) == aa[gene]
    ok('codon_aa_translation_consistency')
    leaf_pat = r'(?<=[(,])([^():,;]+)(?=:)'
    assert set(re.findall(leaf_pat, (ROOT/'examples/initial_gene.nwk').read_text())) == ids
    assert set(re.findall(leaf_pat, (ROOT/'examples/species.nwk').read_text())) == species
    ok('fixture_tree_leaf_mapping_consistency')
    with (ROOT/'examples/species_quality.tsv').open() as f:
        quality = list(csv.DictReader(f, delimiter='\t'))
    assert {x['species'] for x in quality} == species
    for row in quality:
        q = float(row['detection_prob'] if row['detection_prob'] != 'NA' else row['completeness'])
        assert 0 <= q <= 1
    ok('fixture_quality_values')
    schema = json.loads((ROOT/'schemas/run.schema.json').read_text())
    jsonschema.Draft202012Validator.check_schema(schema)
    ok('run_json_schema_draft_2020_12')
    for file in ROOT.rglob('*.md'):
        text = file.read_text(encoding='utf-8')
        assert text.count('```') % 2 == 0, file
        assert '\ufffd' not in text
    ok('markdown_code_fences_and_utf8')
    assert '**正式名称：aioi**' in (ROOT/'AIOI_SPEC.md').read_text()
    ok('exact_chosen_name')
    spec = (ROOT/'AIOI_SPEC.md').read_text(encoding='utf-8')
    prompt = (ROOT/'CODEX_PROMPT.md').read_text(encoding='utf-8')
    agents = (ROOT/'AGENTS.md').read_text(encoding='utf-8')
    readme = (ROOT/'README.md').read_text(encoding='utf-8')
    for name, text in [('AIOI_SPEC.md',spec), ('CODEX_PROMPT.md',prompt),
                       ('AGENTS.md',agents), ('README.md',readme)]:
        assert '0.3.0' in text, name
        assert 'C++20' in text and 'CMake' in text and '独立' in text, name
        assert 'nwkit' in text and 'Python' in text, name
    for req in ['RQ-19', 'RQ-20', 'RQ-21']:
        assert f'| {req} |' in spec
    for test in ['T-B01','T-B02','T-B03','T-B04','T-B05','T-B06','T-B07','T-B08']:
        assert f'| {test} |' in spec
    assert 'AIOI_ENABLE_REFERENCE_TESTS' in spec and 'BUILD_TESTING' in spec
    assert 'nwkitとの接続は実装しない' in spec
    assert 'GeneGalleon用CLI契約' not in spec
    assert '開発・検証専用' in prompt
    assert (ROOT/'CHANGELOG.md').is_file()
    ok('standalone_cpp_policy_documents',
       'Document consistency only; no native build/runtime isolation is tested here.')
    req_ids = re.findall(r'^\| (RQ-\d+) \|', spec, re.M)
    assert len(req_ids) == len(set(req_ids)) == 21
    milestones = re.findall(r'^\| (M\d+) \|', spec, re.M)
    assert milestones == [f'M{i}' for i in range(8)]
    ok('requirement_and_milestone_ids', {'requirements':len(req_ids), 'milestones':len(milestones)})
    assert schema['$id'] == 'urn:aioi:schema:run:0.1.0'
    assert schema['properties']['software_name']['const'] == 'aioi'
    assert schema['properties']['schema_version']['const'] == '0.1.0'
    ok('aioi_schema_name_and_unchanged_structure_version')
    for text in (spec, prompt, agents):
        assert 'aioi_core' in text and 'AIOI_' in text
    for token in ('include/aioi/', 'namespace', 'AIOI_ENABLE_REFERENCE_TESTS', 'bin/aioi'):
        assert token in spec, token
    assert '接尾辞' in spec and '旧名' in spec
    ok('aioi_internal_identifiers_and_unprefixed_cli')
    active = ['AIOI_SPEC.md','CODEX_PROMPT.md','AGENTS.md','README.md',
              'NAME_POLICY.md','examples/README.md','schemas/run.schema.json',
              'reference/verify_x1_channel.py','reference/verification_result.json']
    for filename in active:
        text = (ROOT/filename).read_text(encoding='utf-8')
        assert not re.search(r'truss|trusal|trusil|trusce', text, re.I), filename
        assert 'Tree Reconstruction Unifying Sequence and Species-tree information' not in text, filename
    assert not (ROOT/'TRUSS_SPEC.md').exists()
    assert not (ROOT/'NAME_CHECK.md').exists()
    ok('no_obsolete_name_or_naming_search_in_active_files')
    for filename in ['AIOI_SPEC.md', 'CODEX_PROMPT.md', 'AGENTS.md', 'README.md', 'NAME_POLICY.md']:
        assert 'AIOI_SPEC.md' in (ROOT/filename).read_text(encoding='utf-8') or filename == 'AIOI_SPEC.md'
    assert (ROOT/'NAME_POLICY.md').is_file()
    ok('renamed_document_references_exist')
    report = {'artifact':'aioi specification package','spec_version':'0.3.0',
              'date':'2026-10-09','status':'passed','validation_scope':'specification_and_fixtures_only',
              'checks':results,'not_validated':[
                  'No aioi C++ executable is present or tested.',
                  'T-B01 through T-B08 native build, installation, runtime isolation and sanitizer tests are acceptance criteria, not executed results.',
                  'No DTL engine, real biological data, optimization or production-scale benchmarks were tested.'
              ]}
    if args.output:
        args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__ == '__main__':
    main()
