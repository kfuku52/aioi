"""Post-hoc budget/cross-parameter audit; never replaces the frozen primary study."""
import argparse,json,subprocess,time
from collections import defaultdict
from pathlib import Path
import numpy as np
from local_msc_study import ROOT,BASELINE,CURRENT,ENV,dump,sha,frozen
from conditions_metrics import metrics
from trees import parse

def main():
    p=argparse.ArgumentParser();p.add_argument('--study',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);o=p.parse_args();base=o.directory.resolve();assert not base.exists();base.mkdir(parents=True)
    study=o.study.resolve();protocol=frozen(study);datasets={d['id']:d for d in json.loads((study/'datasets.json').read_text())};rows=json.loads((study/'results.json').read_text());pairs=defaultdict(dict)
    for r in rows:pairs[r['dataset']][r['method']]=r
    summary={};regressions=[]
    for suite in ['X1','MSC','MLMSC-II','all']:
        rs=[r for r in rows if r['method']=='DTLX_localMSC' and (suite=='all' or r['suite']==suite)]
        summary[suite]=dict(extra_candidates=sum(r['search']['local_msc_selected_extra'] for r in rs),selection_rounds=sum(r['search']['local_msc_selection_rounds'] for r in rs),profile_evaluations=sum(r['search']['local_msc_profile_evaluations_charged'] for r in rs),median_profile_fraction_of_native_runtime=float(np.median([r['local_msc_profile_seconds']/r['native_seconds'] for r in rs])),total_profile_seconds=sum(r['local_msc_profile_seconds'] for r in rs))
    for key,pair in pairs.items():
        a,b=pair['DTLX'],pair['DTLX_localMSC'];delta=b['metrics']['unrooted_rf_normalized']-a['metrics']['unrooted_rf_normalized']
        if delta<=1e-12:continue
        folder=base/key;folder.mkdir();d=datasets[key];cross={}
        for fitted in ['DTLX','DTLX_localMSC']:
            rates=folder/f'rates-{fitted}.json';model=pair[fitted]['estimated_model'];dump(rates,{k:model['dtl_parameters'][k] for k in ['duplication','transfer','loss']});cross[fitted]={}
            for returned in ['DTLX','DTLX_localMSC']:
                command=[str(BASELINE),'evaluate','--species-tree',str(Path(d['directory'])/'species.nwk'),'--gene-tree',pair[returned]['tree_path'],'--mapping',str(Path(d['directory'])/'mapping.tsv'),'--alignment',d['alignment'],'--datatype','dna','--model','JC','--reconciliation','DTLX','--parameter-mode','fixed','--dtl-parameters',str(rates),'--x-rate','fixed:'+format(model['eta'],'.17g'),'--root-support','off']
                dump(folder/f'cross-{fitted}-{returned}-command.json',command);r=subprocess.run(command,capture_output=True,text=True,check=True,timeout=60,env=ENV);record=json.loads(r.stdout);dump(folder/f'cross-{fitted}-{returned}.json',record);cross[fitted][returned]=record['scores']['objective_value']
        ablations={};cost=b['search']['local_msc_profile_evaluations_charged'];cap=protocol['design']['evaluation_cap']
        for method,adjustment in [('DTLX',-cost),('DTLX_localMSC',cost)]:
            work=folder/f'budget-{method}';work.mkdir();command=json.loads((Path(pair[method]['output_directory'])/'command.json').read_text());command[command.index('--max-evaluations')+1]=str(cap+adjustment);command[command.index('--prefix')+1]=str(work/'aioi');dump(work/'command.json',command)
            start=time.perf_counter();r=subprocess.run(command,capture_output=True,text=True,timeout=60,env=ENV);elapsed=time.perf_counter()-start;(work/'stdout.log').write_text(r.stdout);(work/'stderr.log').write_text(r.stderr);assert r.returncode in [0,6],r.stderr
            record=json.loads((work/'aioi.run.json').read_text());m=metrics(parse(Path(d['truth']).read_text()),parse((work/'aioi.gene_tree.nwk').read_text()));ablations[method]=dict(cap=cap+adjustment,status='success' if r.returncode==0 else 'partial',RF=m['unrooted_rf_normalized'],objective=record['scores']['objective_value'],evaluations=record['search']['evaluations'],wall_seconds=elapsed)
            assert record['search']['evaluations']<=cap+adjustment
        regressions.append(dict(dataset=key,primary_RF=[a['metrics']['unrooted_rf_normalized'],b['metrics']['unrooted_rf_normalized']],primary_statuses=[a['status'],b['status']],delta_objective=b['scores']['objective_value']-a['scores']['objective_value'],profile_cost=cost,cross_parameter_objectives=cross,budget_ablations=ablations))
    frozen(study);result=dict(kind='Post-hoc explanatory audit; no tuning, no replacement of primary estimates.',source_sha256=sha(Path(__file__)),study_protocol_sha256=sha(study/'evaluation-protocol.json'),selection=summary,RF_regressions=regressions)
    dump(base/'summary.json',result);dump(base/'sha256.json',{str(p.relative_to(base)):sha(p) for p in base.rglob('*') if p.is_file() and p.name!='sha256.json'});print(json.dumps(result,indent=2))

if __name__=='__main__':main()
