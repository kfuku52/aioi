"""Test entry-aware metadata maintenance, isolated from the three prototypes."""
import difflib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=Path('/opt/benchmark/user/repos/aioi/benchmarks/results/efficiency-three-20261028')
assert os.environ.get('AIOI_ROUND2_LOCK_HELD')=='1'
source=BASE/'gc-source';shutil.copytree(BASE/'baseline-source',source)
path=source/'src/reconciliation/undated.cpp';old=path.read_text()
text=old.replace('    bool update_inside_plan(const Tree& tree,std::span<const NodeId> order_now,bool certified=false) const {','''    static bool expanded_inside_budget() {
        const auto limits=InsideCacheBudget::current();
        const auto defaults=InsideCacheLimits{};
        return limits.bytes>defaults.bytes||limits.entries>defaults.entries;
    }
    bool update_inside_plan(const Tree& tree,std::span<const NodeId> order_now,bool certified=false) const {''')
text=text.replace('(!certified&&InsideCacheBudget::current().bytes<=64*1024*1024)','(!certified&&!expanded_inside_budget())')
text=text.replace('InsideCacheBudget::current().bytes<=64*1024*1024||cache_stats.topology_builds%64==0','!expanded_inside_budget()||cache_stats.topology_builds%64==0')
assert old!=text and text.count('expanded_inside_budget()')==3
path.write_text(text);(BASE/'gc.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),text.splitlines(True),fromfile='a/src/reconciliation/undated.cpp',tofile='b/src/reconciliation/undated.cpp')))
test=source/'tests/unit/memory_budget_tests.cpp';test.write_text(test.read_text().replace('#include <cmath>','#include <array>\n#include <cmath>').replace('std::initializer_list<const char*>','std::array<const char*,3>'))
protocol=dict(reason='Auto RAM planning increases entry limits independently of bytes. Existing in-place plan reuse and weak-shape collection amortization recognize only bytes>64MiB. Test the same expanded-budget policy when entries exceed the original4096 default.',baseline='57670f94',changes='One common predicate reused by the existing plan-update/GC paths; no numeric cache retention, scores, models, trial counts or sampling changes.',cells=['existing DNA50/100/100sites JC128MiB','existing hierarchical AA8/256 LG+G4+I48MiB'],design='Baseline versus gc,1warmup+3 fresh measured pairs, same registered complete-inference conditions, independent confirmation before adoption; all original three-proposal rows retained.',gate='Exact scientific/trace equivalence, >=3% whole-inference reduction, per-cell wall<=1.05 and peak<=1.15, all memory limits respected.')
(BASE/'gc-protocol.json').write_text(json.dumps(protocol,indent=2)+'\n');(HERE/'gc-protocol.json').write_text(json.dumps(protocol,indent=2)+'\n')
def run(name,args):
    with (BASE/(name+'.log')).open('w') as log:r=subprocess.run([sys.executable,*map(str,args)],stdout=log,stderr=subprocess.STDOUT)
    print(name,r.returncode,flush=True);r.check_returncode()
run('gc-build',[HERE/'build.py','gc','--epoch','gc','--source','gc-source'])
paths=json.loads((BASE/'engine-paths.json').read_text());paths['gc']=str(BASE/'build-gc/gc/aioi');(BASE/'engine-paths.json').write_text(json.dumps(paths,indent=2)+'\n')
run('gc-dna',[HERE/'measure.py','--panel','dna50','--epoch','gc-v1','--variants','baseline','gc'])
run('gc-aa-control',[HERE/'measure.py','--panel','complete','--epoch','gc-v1','--variants','baseline','gc'])
