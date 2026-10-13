"""Post-measurement analysis amendment: separate owned bytes from scientific state.

The frozen strict comparator includes a resource-accounting field in parameter
diagnostics. New persistent scratch must be accounted for, so that one field is
expected to change. Retain raw JSON and compare every other field and all tree/
trace bytes. This amendment changes no measurements, input or inference code.
"""
import argparse, copy, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'benchmarks/generax'))
import solver_layout_study as study

def scientific(v):
    result=copy.deepcopy({k:v[k] for k in ['model','scores','search','outputs','seed_diagnostics','dtlx_initialization','parameter_diagnostics','root_support','local_msc','msc_eta']})
    if result['parameter_diagnostics'] is not None:
        result['parameter_diagnostics'].pop('DTL_rate_cache_peak_accounted_bytes',None)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);o=p.parse_args();base=o.directory.resolve()
    study.dump(base/'analysis-amendment.json',dict(helper_sha256=study.sha(Path(__file__)),excluded_resource_fields=['parameter_diagnostics.DTL_rate_cache_peak_accounted_bytes'],
                reason='Persistent backend scratch is included in working_memory_bytes; source/input/binary/score/trial/order/trace checks remain unchanged.'))
    study.scientific=scientific;study.analyze(base)
