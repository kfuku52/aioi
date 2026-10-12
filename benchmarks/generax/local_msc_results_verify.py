"""Fresh dense archived-DTLX replay, independent sequence/RF and guide audits."""
import argparse,hashlib,json,math,subprocess
from collections import Counter
from pathlib import Path
import dendropy,jsonschema
from dendropy.calculate import treecompare
from conditions_verify import independent_sequence
from local_msc_verify import check_regions
from local_msc_study import frozen,dump,BASELINE,ROOT
from trees import parse
from conditions_metrics import metrics

def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);o=p.parse_args();base=o.directory.resolve();protocol=frozen(base);rows=json.loads((base/'results.json').read_text());data={d['id']:d for d in json.loads((base/'datasets.json').read_text())};work=base/'verification';work.mkdir(exist_ok=True)
    maximum=seqmax=guidemax=0.;rf_count=score_count=guide_count=0;schema=json.loads((ROOT/'schemas/run.schema.json').read_text())
    for row in rows:
        if 'metrics' not in row:continue
        folder=Path(row['output_directory']);record=json.loads((folder/'aioi.run.json').read_text());d=data[row['dataset']];tree=Path(row['tree_path']);text=tree.read_text();truth=Path(d['truth']).read_text()
        jsonschema.validate(record,schema);assert record['model']['reconciliation']=='DTLX' and record['model']['discordance_model']=='X1'
        assert not record['model']['coalescent_lengths_used'] and record['scores']['log_parameter_prior']==0
        assert record['search']['evaluations']<=protocol['design']['evaluation_cap']
        assert metrics(parse(truth),parse(text))==row['metrics']
        for rooted,key in [(True,'rooted_rf'),(False,'unrooted_rf')]:
            ns=dendropy.TaxonNamespace();kw=dict(schema='newick',taxon_namespace=ns,rooting='force-rooted' if rooted else 'force-unrooted');a=dendropy.Tree.get(data=truth,**kw);b=dendropy.Tree.get(data=text,**kw);a.encode_bipartitions();b.encode_bipartitions();assert treecompare.symmetric_difference(a,b)==row['metrics'][key];rf_count+=1
        delta=abs(independent_sequence(record,tree)-record['scores']['log_sequence']);seqmax=max(seqmax,delta);assert delta<2e-7
        replay=work/d['id']/row['method'];replay.mkdir(parents=True,exist_ok=True);rates=replay/'rates.json';dump(rates,{k:record['model']['dtl_parameters'][k] for k in ['duplication','transfer','loss']})
        command=[str(BASELINE),'evaluate','--species-tree',str(Path(d['directory'])/'species.nwk'),'--gene-tree',str(tree),'--mapping',str(Path(d['directory'])/'mapping.tsv'),'--alignment',d['alignment'],'--datatype','dna','--model','JC','--reconciliation','DTLX','--parameter-mode','fixed','--dtl-parameters',str(rates),'--x-rate','fixed:'+format(record['model']['eta'],'.17g'),'--root-support','off']
        r=subprocess.run(command,capture_output=True,text=True,timeout=60);assert r.returncode==0,r.stderr;fresh=json.loads(r.stdout);dump(replay/'dense.json',fresh)
        for field in ['log_sequence','log_reconciliation','objective_value']:
            delta=abs(fresh['scores'][field]-record['scores'][field]);maximum=max(maximum,delta);assert delta<1e-7
        score_count+=1
        trace=[json.loads(line) for line in (folder/'aioi.search.jsonl').read_text().splitlines()]
        assert all(b['objective']>=a['objective']-1e-7 and b['evaluation']>=a['evaluation'] for a,b in zip(trace,trace[1:]))
        assert abs(trace[-1]['objective']-record['scores']['objective_value'])<1e-7
        if row['method']=='DTLX_localMSC':
            g=record['local_msc'];assert g['mode']=='select';assert g['profile_evaluations']==record['search']['local_msc_profile_evaluations_charged']
            assert g['profile_evaluations']<=min(8192,protocol['design']['evaluation_cap']//10)
            sequences={};label=None
            for line in Path(d['alignment']).read_text().splitlines():
                if line.startswith('>'):label=line[1:];sequences[label]=''
                else:sequences[label]+=line.strip()
            error,n=check_regions(record,sequences,text);guidemax=max(guidemax,error);guide_count+=n
        init=record.get('dtlx_initialization')
        if init:assert record['scores']['objective_value']>=init['boundary_objective']-1e-7
    frozen(base)
    out=dict(status='passed',statuses=dict(Counter(r['status'] for r in rows)),dense_archived_DTLX_replays=score_count,maximum_replay_error=maximum,independent_SciPy_sequence_checks=score_count,maximum_sequence_log_error=seqmax,independent_DendroPy_RF_checks=rf_count,independent_quartet_profile_checks=guide_count,maximum_quartet_sequence_error=guidemax,guide_prior_normalization_and_induced_topologies=True,MSC_absent_from_objective=True,shared_caps_and_monotone_traces=True,source_binary_library_input_hashes_verified=True)
    dump(base/'verification.json',out);print(json.dumps(out,indent=2))
    manifest={str(p.relative_to(base)):hashlib.sha256(p.read_bytes()).hexdigest() for p in base.rglob('*') if p.is_file() and p.name!='result-sha256.json'};dump(base/'result-sha256.json',manifest)

if __name__=='__main__':main()
