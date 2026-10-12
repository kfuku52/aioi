"""Prespecified whole-process X-support calibration; no product model switching."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np
from asymmetree import treeevolve as te
from asymmetree.utils.phylogenetic_trees import remove_planted_root
from generate import export
from dtlx_generate import undated_history, rename, forward_x1, newick, jc_sequences
from trees import parse, summary, nj_start
from dtlx_improved_run import run as inference

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'benchmarks/results/dtlx-process-calibration'
EXE = ROOT / 'install-dtlx-improved/bin/aioi'


def dump(path, value): path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def setup():
    assert not (BASE / 'protocol.json').exists(), 'Preserve completed calibration.'
    BASE.mkdir(parents=True, exist_ok=True)
    seed = 20261117
    rates = [[.03, 0, .1], [.12, .06, .2], [.05, .2, .15]]
    dump(BASE / 'protocol.json', dict(seed=seed, calibration_null_families=60, validation_null_families=60,
        positive_X_validation='eta=.5 paired with the 60 validation-null latent H; no selection on realized X',
        phi_strata=rates, families_per_stratum_per_split=20, species=4, gene_count_selection=[4,8],
        sites=[100,500], starts=['NJ'], rho=1, origin='uniform', ascertainment='native N>=1',
        calibration_kind='Complete native undated DTL history + JC sequences; D/T/L, eta, branches and topology reestimated.',
        statistic='max(0, fitted_J_DTLX-fitted_J_DTL); heuristic optimization, not a certified likelihood-ratio statistic.',
        support_rule='Within known generating-phi stratum and site count, p=(1+number of calibration statistics >= observed)/(20+1); supported iff p<=.05.',
        assumptions='Matched known-phi stratum, species-tree generation distribution, copy-count selector and analysis algorithm. Not a per-family fitted-parametric bootstrap or a general real-data p-value.',
        no_RF_based_tuning=True, no_product_fallback=True, no_default_change=True,
        native_caps=dict(evaluations=500000, seconds=60, threads=1),
        planned_runs=720, source_sha256={str(p):sha(p) for p in [Path(__file__), ROOT/'benchmarks/generax/dtlx_improved_run.py', ROOT/'benchmarks/generax/dtlx_generate.py']},
        executable_sha256=sha(EXE)))
    data = []; rejected = []
    for split in ['calibration', 'validation']:
        for stratum, phi in enumerate(rates):
            for replicate in range(20):
                index = (0 if split=='calibration' else 60) + stratum*20 + replicate
                family = f'{split}-phi{stratum}-{replicate:02d}'; folder = BASE / 'data' / family; folder.mkdir(parents=True)
                simulation_seed = seed + index*10000; np.random.seed(simulation_seed)
                species = export(remove_planted_root(te.species_tree_n_age(4,1,model='yule'),inplace=False),species=True).strip()
                rng = np.random.default_rng(simulation_seed+100)
                for attempt in range(10000):
                    try: h, events, origin = undated_history(species,rng,phi)
                    except RuntimeError:
                        rejected.append(dict(family=family,attempt=attempt,reason='event_cap')); continue
                    count = len(summary(parse(newick(h)))[0]) if h and h['children'] else 0
                    if 4<=count<=8: break
                    rejected.append(dict(family=family,attempt=attempt,reason='gene_count',count=count))
                else: raise RuntimeError('Whole-process count selection exhausted.')
                mapping, old = rename(h)
                (folder/'species.nwk').write_text(species+'\n')
                (folder/'mapping.tsv').write_text('gene\tspecies\n'+''.join(f'{g}\t{s}\n' for g,s in sorted(mapping.items())))
                (folder/'H.nwk').write_text(newick(h)+'\n')
                dump(folder/'history.json',dict(seed=simulation_seed,phi=phi,events=events,origin=origin,old_labels=old,accepted_attempt=attempt))
                for eta in [0] if split=='calibration' else [0,.5]:
                    blocks=[]; gene=forward_x1(h,eta,np.random.default_rng(simulation_seed+300),blocks) if eta else copy.deepcopy(h)
                    truth=folder/f'eta{eta}.truth.nwk';truth.write_text(newick(gene)+'\n')
                    dump(folder/f'eta{eta}.channel.json',dict(eta=eta,blocks=blocks))
                    dna=jc_sequences(gene,500,np.random.default_rng(simulation_seed+500))
                    for n in [100,500]:
                        short={g:s[:n] for g,s in dna.items()};alignment=folder/f'eta{eta}.n{n}.fasta'
                        alignment.write_text(''.join(f'>{g}\n{s}\n' for g,s in sorted(short.items())))
                        initial=folder/f'eta{eta}.n{n}.NJ.nwk';initial.write_text(nj_start(short,simulation_seed+n))
                        data.append(dict(id=f'{family}-eta{eta}-n{n}',family=family,suite='full-process-X-calibration',
                            condition=f'{split}:phi{stratum}:eta{eta}:n{n}',stratum=f'phi{stratum}',split=split,eta_true=eta,
                            realized_X_blocks=len(blocks),species=4,genes=count,sites=n,start='NJ',directory=str(folder),
                            initial=str(initial),alignment=str(alignment),truth=str(truth)))
    dump(BASE/'datasets.json',data);dump(BASE/'rejections.json',rejected)
    dump(BASE/'input-sha256.json',{str(p.relative_to(BASE)):sha(p) for p in BASE.rglob('*') if p.is_file() and p.name!='input-sha256.json'})
    print(json.dumps(dict(inputs=len(data),native_runs=len(data)*2,independent_H=120)))


def run():
    protocol=json.loads((BASE/'protocol.json').read_text());assert sha(EXE)==protocol['executable_sha256']
    assert all(sha(BASE/p)==h for p,h in json.loads((BASE/'input-sha256.json').read_text()).items())
    rows=[]
    for i,d in enumerate(json.loads((BASE/'datasets.json').read_text())):
        methods=['DTL','DTLX'] if i%2==0 else ['DTLX','DTL']
        for model in methods:
            rows.append(inference(d,model,dict(executable=str(EXE),model=model,arguments=['--root-support','off']),BASE))
            dump(BASE/'results.json',rows)


def analyze():
    data=json.loads((BASE/'datasets.json').read_text());rows=json.loads((BASE/'results.json').read_text())
    index={(r['dataset'],r['method']):r for r in rows};stats=[]
    for d in data:
        a,b=index[d['id'],'DTL'],index[d['id'],'DTLX']
        if 'scores' not in a or 'scores' not in b:
            stats.append(dict(dataset=d['id'],status='unavailable',split=d['split']));continue
        raw=b['scores']['objective_value']-a['scores']['objective_value']
        stats.append(dict(dataset=d['id'],family=d['family'],split=d['split'],stratum=d['stratum'],sites=d['sites'],
            eta_true=d['eta_true'],statistic=max(0,raw),raw_gain=raw,estimated_eta=b['estimated_model']['eta'],
            estimated_T=b['estimated_model']['dtl_parameters']['transfer'],DTL_RF=a['metrics']['unrooted_rf_normalized'],
            X_RF=b['metrics']['unrooted_rf_normalized'],realized_X_blocks=d['realized_X_blocks']))
    selection=[];summary={}
    for n in [100,500]:
        for stratum in ['phi0','phi1','phi2']:
            calibration=[r['statistic'] for r in stats if r.get('sites')==n and r['stratum']==stratum and r['split']=='calibration']
            assert len(calibration)==20
            for row in stats:
                if row.get('sites')!=n or row['stratum']!=stratum or row['split']!='validation':continue
                p=(1+sum(value>=row['statistic'] for value in calibration))/21
                selection.append(dict(**row,calibrated_rank_p=p,X_supported=p<=.05))
    for n in [100,500]:
        entry={}
        for eta in [0,.5]:
            subset=[r for r in selection if r['sites']==n and r['eta_true']==eta]
            entry[str(eta)]=dict(independent_H=len(subset),supported_X=sum(r['X_supported'] for r in subset),
                positive_eta=sum(r['estimated_eta']>=1e-5 for r in subset),realized_X_families=sum(r['realized_X_blocks']>0 for r in subset),
                mean_DTL_RF=sum(r['DTL_RF'] for r in subset)/len(subset),mean_X_RF=sum(r['X_RF'] for r in subset)/len(subset))
        summary[str(n)]=entry
    dump(BASE/'analysis.json',dict(status_counts={s:sum(r['status']==s for r in rows) for s in sorted({r['status'] for r in rows})},
        oracle_stratified_support=True,not_general_real_data_p_values=True,no_product_selection=True,
        summary=summary,calibration_and_validation_statistics=stats,validation_support=selection))
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['setup','run','analyze']);o=p.parse_args();globals()[o.action]()
