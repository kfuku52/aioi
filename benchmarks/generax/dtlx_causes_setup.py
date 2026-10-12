"""Freeze posthoc diagnostic settings, with no native inference changes."""
import hashlib,importlib.util,json
from pathlib import Path
from dtlx_generate import dump
base=Path('benchmarks/results/dtlx-heldout').resolve();out=Path('benchmarks/results/dtlx-cause-diagnostics').resolve();out.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('x1',Path('reference/verify_x1_channel.py'));oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(oracle)
folder=base/'data/x1-06-s8';alignments=[]
for eta in [0,.05,.2,.5]:
 for sites in [100,500,2000]:alignments.append((f'eta{eta}-n{sites}',folder/f'eta-{eta}.n{sites}.fasta'))
(out/'six-alignments.tsv').write_text(''.join(f'{id}\t{path}\n' for id,path in alignments))
topologies=[f'(g000,{oracle.key(t)});' for t in oracle.trees(tuple(f'g{i:03d}' for i in range(1,6)))];assert len(topologies)==105
(out/'six-trees.tsv').write_text(''.join(f'U{i:03d}\t{t}\n' for i,t in enumerate(topologies)))
rows=json.loads((base/'results.json').read_text());datasets={d['id']:d for d in json.loads((base/'datasets.json').read_text())}
for tag,key in [('large','x1-01-s16-eta0.5-n100-NJ'),('gain','msc-N0.5-01-etaNone-n100-NJ')]:
 d=datasets[key];directory=Path(d['directory']);(out/f'{tag}-alignments.tsv').write_text(f'{key}\t{d["alignment"]}\n')
 tt=[('truth',Path(d['truth']).read_text().strip())]+[(method,Path(next(r for r in rows if r['dataset']==key and r['method']==method)['tree_path']).read_text().strip()) for method in ['DTL','DTLX']]
 (out/f'{tag}-trees.tsv').write_text(''.join(f'{label}\t{t}\n' for label,t in tt))
 inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [directory/'species.nwk',directory/'mapping.tsv',Path(d['alignment']),Path(d['truth'])]}
 dump(out/f'{tag}-inputs.json',dict(dataset=key,directory=str(directory),hashes=inputs))
provenance=dict(posthoc=True,not_new_heldout_comparison=True,no_inference_source_changes=True,diagnostic_source={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path('benchmarks/dtlx_causes.cpp'),Path(__file__),Path('benchmarks/generax/dtlx_causes_inventory.py')]},diagnostic_binary_sha256=hashlib.sha256((out/'aioi_dtlx_causes').read_bytes()).hexdigest(),frozen_binary_sha256=hashlib.sha256(Path('install-dtlx/bin/aioi').read_bytes()).hexdigest(),native_core_archive_sha256=hashlib.sha256(Path('build/libaioi_core.a').read_bytes()).hexdigest(),six_tip_scope=dict(unrooted_topologies=105,rooted_topologies=945,alignments=12,branch_starts=[.1,.3],branch_pass_cap=50,branch_tolerance=1e-8,reconciliation='native bounded local fits repeated to stability; all topologies enumerated, continuous optima not certified'),ablations=['DTL ML','DTLX ML eta free','DTLX ML eta fixed .05/.2/.5','known generating rates .12/.06/.2 eta 0/.05/.2/.5','simulator-size-range conditional diagnostic, not production objective'],count_selector=[6,22],root_mode='all',explanatory_goals=['objective preference vs topology search trap','T substitution by X and hard zeros','eta estimation vs known parameter control','sequence information and ceiling','family-count selection normalization'],size_selected_kind='P(G|6<=N<=22), replaces nonempty-only correction only in this diagnostic')
dump(out/'protocol.json',provenance)
print(json.dumps(dict(unrooted_topologies=len(topologies),alignments=len(alignments))))
