"""MLMSC-II zero-D/T/L limit vs analytic four-species MSC quartet law."""
import json,math,os,subprocess,sys,hashlib
from pathlib import Path
from dtlx_generate import dump
from trees import parse,summary
base=Path('benchmarks/results/dtlx-mlmsc2-heldout').resolve();folder=base/'simulator-audit';folder.mkdir();script=Path('.bench-deps/MLMSC-II/MLMSC.py').resolve();shim=Path('benchmarks/generax/mlmsc_compat.py').resolve();results=[]
for rate in [1,10]:
    work=folder/f'c{rate}';work.mkdir();species='((A:0.1,B:0.1):0.2,(C:0.1,D:0.1):0.2);';(work/'species.nwk').write_text(species+'\n')
    draws=5000;command=[sys.executable,str(shim),str(script),'-i',str(work/'species.nwk'),'-s',str(20261064+rate),'-c',str(rate),'-d','0','-t','0','-l','0','-r','0','-u','1','-n',str(draws)]
    env=dict(os.environ,PYTHONPATH=os.pathsep.join(str(Path(x).resolve()) for x in os.environ.get('PYTHONPATH','').split(os.pathsep) if x));dump(work/'command.json',command)
    p=subprocess.run(command,cwd=work,env=env,capture_output=True,text=True,timeout=120);(work/'stdout.log').write_text(p.stdout);(work/'stderr.log').write_text(p.stderr);assert p.returncode==0,p.stderr
    files=list((work/'output').glob('gene_tree_*.newick'));assert len(files)==1;texts=[x.strip() for x in files[0].read_text().splitlines() if x.strip()];assert len(texts)==draws
    correct=0;reference=summary(parse(species))[2]
    for text in texts:
        t=summary(parse(text));assert t[0]==frozenset('ABCD');correct+=t[2]==reference
    expected=1-2/3*math.exp(-.4*rate);observed=correct/draws;assert abs(observed-expected)<7*math.sqrt(expected*(1-expected)/draws)+2/draws
    results.append(dict(coalescent_rate=rate,draws=draws,correct=correct,observed_concordance=observed,analytic_expected=expected,internal_unrooted_species_length=.4))
external=Path('.bench-deps/MLMSC-II').resolve();pr=json.loads((base/'provenance.json').read_text());sourcechecks={f:hashlib.sha256((external/f).read_bytes()).hexdigest()==h for f,h in pr['MLMSC_II']['source_sha256'].items()};assert all(sourcechecks.values())
dump(base/'simulator-audit.json',dict(status='passed',zero_DTL_MSC_limit=results,external_source_unchanged=True,license_sha256=hashlib.sha256((external/'LICENSE.md').read_bytes()).hexdigest(),joint_DTL_probability_normalization_certified=False))
print(json.dumps(results,indent=2))
