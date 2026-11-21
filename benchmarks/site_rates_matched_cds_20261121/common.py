"""Matched inputs, site model descriptions and calibration for the comparison."""
from pathlib import Path
import hashlib
import json
import random
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIOR = HERE.parent / 'generax_matched_cds_20261121'
sys.path.insert(0, str(PRIOR))
from panel_input import OUT as PRIOR_OUT, encode_views, fasta, nj_start, records, sha
from verify_shared_cds import source_check, as_dict
from search import METHODS, TYPES, fair, native_events, generax_events, reconciled_G, summary, parse
from models import SYMBOLS, matrix_file, WORK_RATES, WORK_WEIGHTS, COMPOSITION, KAPPA, OMEGA
from measure import command

OUT = ROOT / 'docs/validation/site-rates-matched-cds-20261121'
BASE = {'dna':'JC', 'aa':'LG', 'codon':'GY94+F3X4'}
SUFFIX = {'equal':'', 'I':'+I', 'G4':'+G4', 'G4I':'+G4+I', 'R4':'+R4', 'R4I':'+R4+I'}
SETTINGS = tuple(SUFFIX)

def positive(case):
    tips = as_dict(case['cds'])
    mask = sorted(random.Random(case['seed']+387005).sample(range(300),75))
    anchor = tips[min(tips)]
    aligned = {g: ''.join((anchor if i in mask else s)[3*i:3*i+3] for i in range(300)) for g,s in tips.items()}
    case = dict(case, cds=fasta(aligned), invariant_columns=mask)
    views, aa = encode_views(case)
    case.update(initial=nj_start(aa,case['seed']+8201),view_sha={k:hashlib.sha256(v.encode()).hexdigest() for k,v in views.items()})
    return case

def inputs():
    cases = records(PRIOR_OUT/'inputs.jsonl.gz')
    return {(panel,c['family']):c for panel,data in [('original',cases),('invariant25',[positive(c) for c in cases])] for c in data}

def key(r):
    return tuple(r[k] for k in ('panel','family','type','method','setting'))

def variable_rates(model, setting):
    p = model['invariant_fraction'] if 'I' in setting else 0.
    i = int('I' in setting)
    rates = [x*(1-p) for x in model['category_rates'][i:]]
    weights = [x/(1-p) for x in model['category_weights'][i:]]
    assert abs(sum(weights)-1)<1e-8 and abs(sum(x*y for x,y in zip(rates,weights))-1)<1e-8
    return rates,weights

def fixed_suffix(model, setting):
    def vector(vals):
        return '{'+'/'.join(format(x,'.17g') for x in vals)+'}'
    suf = ''
    if setting.startswith('G4'):
        suf = '+G4m'+vector([model['gamma_shape']])
    if setting.startswith('R4'):
        r,w=variable_rates(model,setting)
        suf='+R4'+vector(r)+vector(w)
    if 'I' in setting:
        suf+='+I'+vector([model['invariant_fraction']])
    return suf

def multi(path):
    return 'MULTI61_GTR{'+str(path)+'}+M{'+SYMBOLS+'}{-?}'

def native_fixed(model,setting):
    args=[]
    if setting.startswith('G4'):
        args+=['--gamma-shape',str(model['gamma_shape'])]
    if setting.startswith('R4'):
        rates,weights=variable_rates(model,setting)
        args+=['--free-rate-rates',','.join(map(str,rates)),'--free-rate-weights',','.join(map(str,weights))]
    if 'I' in setting:args+=['--invariant-fraction',str(model['invariant_fraction'])]
    return args
