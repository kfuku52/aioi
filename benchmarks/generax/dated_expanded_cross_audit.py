"""Cross-panel invariance, registered selection, probe inventories and bad-case evidence."""
import argparse
import collections
import json
from pathlib import Path
import re
from fair_compare import sha,engine

def read(p):return json.loads(p.read_text())
def main():
 p=argparse.ArgumentParser();p.add_argument('--primary',type=Path,required=True);p.add_argument('--chronology',type=Path,required=True);p.add_argument('--probes',type=Path,required=True);p.add_argument('--registration',type=Path,required=True);p.add_argument('--aioi',type=Path,required=True);a=p.parse_args();r=read(a.primary/'results.json');extra=read(a.chronology/'results.json');reg=read(a.registration);assert sha(Path('benchmarks/generax/dated_chronology_suite.json'))==reg['registration_sha256'];assert reg['registered_before_primary_completion'];checks=collections.Counter()
 expected={f['family'] for f in read(a.primary/'families.json') if f['species'] in (8,16) and f['replicate']<2};actual={f['family'] for f in read(a.chronology/'families.json')};assert expected==actual and len(actual)==16;checks['metadata_selected_families']=16
 correct={(x['family'],x['method']):x for x in r if x['condition']=='correct'};base={(x['family'],x['condition'],x['method']):x for x in r}
 for family in actual:
  for name in ['initial.nwk','truth.nwk','alignment.fa','mapping.tsv','latent.nwk','histories.json','species-context.json']:
   assert sha(a.primary/'data'/family/name)==sha(a.chronology/'data'/family/name);checks['same_family_input_files']+=1
  assert sha(a.primary/'data'/family/'correct'/'substitutions.nwk')==sha(a.chronology/'data'/family/'chronology_error'/'substitutions.nwk');checks['unchanged_species_phylograms']+=1
 for x in extra:
  if x['method'].startswith('dated_'):continue
  old=correct[x['family'],x['method']];assert old['status']==x['status'];left=read(Path(old['folder'])/'result.run.json');right=read(Path(x['folder'])/'result.run.json');assert left['outputs']['gene_tree_newick']==right['outputs']['gene_tree_newick'];assert left['model']['dtl_parameters']==right['model']['dtl_parameters'] and left['model']['eta']==right['model']['eta'];assert left['search']['evaluations']==right['search']['evaluations'];assert abs(left['scores']['objective_value']-right['scores']['objective_value'])<1e-10;checks['cross_panel_unused_age_invariance']+=1
 bad=[]
 for x in r+extra:
  if x['condition']=='correct' or x.get('metrics') is None:continue
  old=correct[x['family'],x['method']]
  if old.get('metrics') is None:continue
  delta=x['metrics']['unrooted_rf_normalized']-old['metrics']['unrooted_rf_normalized'];lost=old['metrics']['root_correct'] and not x['metrics']['root_correct']
  if delta>0 or lost:bad.append(dict(family=x['family'],species=x['species'],regime=x['regime'],condition=x['condition'],method=x['method'],RF_correct=old['metrics']['unrooted_rf_normalized'],RF_error=x['metrics']['unrooted_rf_normalized'],RF_delta=delta,root_correct_before=old['metrics']['root_correct'],root_correct_after=x['metrics']['root_correct'],baseline_folder=old['folder'],error_folder=x['folder']))
 proto=read(a.probes/'protocol.json');assert engine(a.aioi)==proto['engine'];assert sha('benchmarks/generax/dated_numerical_probe.py')==proto['script_sha256']
 for name,h in proto['inputs'].items():assert sha(name)==h
 summaries=[]
 for x in read(a.probes/'results.json'):
  folder=Path(x['folder']);assert all(sha(folder/name)==h for name,h in x['inventory'].items());assert read(folder/'command.json')==x['command'];assert read(Path(x['command'][x['command'].index('--dtl-parameters')+1]))==x['rates'];err=(folder/'stderr.log').read_text();rss=re.search(r'([0-9]+)\s+maximum resident set size',err);assert rss and int(rss[1])==x['process_peak_rss_bytes'];checks['probe_inventories_commands_RSS']+=1
  z={k:x[k] for k in ['case','rates','max_step','status','exit_code','wall_seconds','process_peak_rss_bytes']}
  if x['status']=='success':
   rec=read(folder/'stdout.log');z.update(objective=rec['scores']['objective_value'],final_grid_difference=rec['final_reconciliation_log_difference'],time_samples=rec['numerical_reconciliation']['time_samples']);assert abs(z['final_grid_difference'])<1e-7
  else:z['error']=next(t for t in err.splitlines() if t.startswith('aioi:'))
  summaries.append(z)
 result=dict(status='passed',checks=dict(checks),bad_cases=bad,probes=summaries,probe_scope='fixed balanced8-species tree/rates only; refinement does not replace primary failures; no all-rate positivity guarantee',source_sha256=sha(__file__))
 (a.primary/'cross-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status='passed',checks=dict(checks),bad_cases=len(bad))))
if __name__=='__main__':main()
