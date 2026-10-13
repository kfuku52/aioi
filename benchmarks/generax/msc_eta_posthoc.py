"""Descriptive transfer/root/likelihood effects; no change to primary selection."""
import argparse,json
from collections import defaultdict
from pathlib import Path
import numpy as np
from msc_eta_study import dump,sha,frozen

def main():
    p=argparse.ArgumentParser();p.add_argument('--study',type=Path,required=True);o=p.parse_args();base=o.study.resolve();protocol=frozen(base);rows=json.loads((base/'results.json').read_text());results={}
    for suite in ['pure-X1','DTLX','MSC','MLMSC-II']:
        result={}
        for method in protocol['methods']:
            rs=[r for r in rows if r['suite']==suite and r['method']==method and 'metrics' in r];family=defaultdict(list)
            for r in rs:family[r['family']].append(r)
            def mean(get):return float(np.mean([np.mean([get(r) for r in group]) for group in family.values()]))
            result[method]=dict(emitted=len(rs),family_mean_transfer_propensity=mean(lambda r:r['estimated_model']['dtl_parameters']['transfer']),positive_transfer_propensity_fraction=mean(lambda r:float(r['estimated_model']['dtl_parameters']['transfer']>.001)),family_root_accuracy=mean(lambda r:float(r['metrics']['root_correct'])),family_mean_raw_joint_log_likelihood=mean(lambda r:r['scores']['log_sequence']+r['scores']['log_reconciliation']),family_mean_penalty=mean(lambda r:r['scores']['log_parameter_prior']))
        results[suite]=result
    record=dict(kind='Post-hoc descriptive parameter-compensation/root audit, not event detection or a new primary criterion.',source_sha256=sha(Path(__file__)),results=results);dump(base.parent/'msc-eta-posthoc.json',record);print(json.dumps(record,indent=2))

if __name__=='__main__':main()
