"""Use the frozen six-cell CLI protocol, separately retaining cache accounting."""
import copy
import importlib.util
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
source=ROOT/'benchmarks/sequence_performance_20261026/cli/run.py'
spec=importlib.util.spec_from_file_location('recipient_cli_original',source)
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
original_digest=runner.digest
original_signature=runner.scientific_signature
RESOURCE_KEYS={'DTL_rate_cache_peak_accounted_bytes','accounted_bytes','peak_accounted_bytes'}

def strip_accounting(value):
    if isinstance(value,dict):
        return {k:strip_accounting(v) for k,v in value.items() if k not in RESOURCE_KEYS}
    if isinstance(value,list):return [strip_accounting(v) for v in value]
    return value

def digest(value):
    value=copy.deepcopy(value)
    return original_digest(strip_accounting(value))

def signature(folder,cell,controls):
    # These resource fields change by construction. Preserve raw documents,
    # explicit before/after accounting and all remaining strict signatures.
    docs={}
    for name in ['aioi.run.json','aioi.diagnostics.json']:
        doc=runner.json.loads((folder/name).read_text())
        docs[name]=doc.get('parameter_diagnostics',{}).get('DTL_rate_cache_peak_accounted_bytes')
    runner.dump(folder/'recipient-cache-accounting.json',docs)
    return original_signature(folder,cell,controls)

runner.digest=digest
runner.scientific_signature=signature
if __name__=='__main__':runner.main()
