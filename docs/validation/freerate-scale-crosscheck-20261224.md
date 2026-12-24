# Independent check of the fifth FreeRate step on X1 B

24 December 2026 JST · aioi 0.1.61-dev · M4/M6 · AIOI_SPEC v0.3.0
RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**The saved gain is real.** Unmodified production recovered the trial's
+22988.83888902329 joint log likelihood gain. Sequence gained
22989.36098519247 and summed reconciliation lost 0.5220961699778854.
The trial tree was one split farther from truth.

The reference topology recovered nearly all that gain with the trial
parameters, matched total length and two branch sweeps. The trial led
by **0.389878 joint units** after the same sweeps. These two fits on
one synthetic family give little evidence for a topology advantage.

## Final fits

A is the interval reference `feaf16bb` and B the [scale trial](freerate-scale-20261224.md)
`4d5dec01`. These are ordinary Linux stops, distinct from the earlier
SPR prefixes and positive-loss controls. S is DNA log likelihood and R
is log summed DTLX. Both fits were feasible with zero prior and J = S + R.
R includes the conditioning term once.

| Job | Score source | S | R | J | Raw RF to truth |
|---|---|---:|---:|---:|---:|
| A 137091581.1 | Linux | -6623093.918284004 | -24065.002009252643 | -6647158.920293257 | 4 |
| A | Production | -6623093.918284012 | -24065.002009252643 | -6647158.920293265 | 4 |
| B 137096425.2 | Linux | -6600104.557298814 | -24065.52410542262 | -6624170.081404236 | 6 |
| B | Production | -6600104.55729882 | -24065.52410542262 | -6624170.081404242 | 6 |

The Linux difference was +22988.838889020495. Each term and the
difference passed the CLI's absolute 1e-7 verification tolerance.
The largest discrepancy was 8.381903171539307e-9. Each fresh process
used one fixed evaluation and one final verification with fresh CPU
BEAGLE and uncached reconciliation. The two saved Newicks matched output
bytes. There were no proposals, refits or branch updates. All 16 Q
entries, rates and weights agreed within 2.23e-16 after normalization.
This includes A's rate 5197.982427622959 at weight 8.823629458583949e-5.
T = L = 0 in both fits, with each saved D and η, complete detection,
uniform origin, constant undated X1 and at-least-one conditioning.

I parsed the supplied trees with DendroPy 5.0.8, preserving case and
underscores. All 10000 distinct labels matched the alignment, mapping
and truth exactly. All 1000 mapped species matched the species tree.
For each rooted binary tree, assign one bit per sorted gene, OR child
masks in postorder and retain the smaller integer of each nontrivial
mask and its complement in a set. Each set had 9997 splits after root
deduplication. Raw symmetric differences A–truth, B–truth and A–B were
4, 6 and 2. Using rooted clades instead gave 6, 8 and 2. A and B
shared a root partition that differed from truth. DendroPy’s
`treecompare.symmetric_difference` confirmed all six counts.

## Separating length scale from topology

The first letter below selects a tree and its lengths, the second the
entire fitted GTR+R4 and DTLX model. M is A with all 19998 nonroot
lengths multiplied by 1098.4357072122752 / 2028.4667102675323 =
0.5415103445633592. This matches B's total expected substitutions
under unit mean rate while preserving every relative branch length.

| Pair | S | R | J |
|---|---:|---:|---:|
| AB | -6652005.34413478 | -24065.00210531267 | -6676070.346240092 |
| MB | -6600106.327816183 | -24065.00210531267 | -6624171.329921495 |
| BA | -6723433.640182356 | -24065.52419954182 | -6747499.164381898 |

At the saved lengths, scoring both trees under A favors A by
100340.24408863299. Under B it favors B by 51900.264835850336.
Matching scale alone reduces B's lead under B to 1.2485172534361482.
These crossovers show why comparing trees at their original lengths
cannot establish which topology fits better.

### Two fixed-topology sweeps with B's parameters

| Start | Final length | Updates | Evaluations | Branch seconds | S | R | J |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 2457.3344909321468 | 39985 | 637057 | 58.042520458 | -6629300.705837647 | -24065.00210531267 | -6653365.70794296 |
| M | 1098.4386843511727 | 34614 | 602119 | 51.747961125 | -6600105.469175373 | -24065.00210531267 | -6624170.471280686 |
| B | 1098.4357605279224 | 100 | 341239 | 18.130329416 | -6600104.557297338 | -24065.52410542262 | -6624170.08140276 |

The native initial branch phase visited 39996 coordinates per start
in postorder. All three used Newton with Brent fallback on [0, 10].
The driver returned false at the first sequence-fit callback, after
branches and before any refit or neighborhood. The library labels
that return `max-evaluations`. All three reached the callback below
the 5000000 evaluation ceiling, with zero rounds, root or topology
proposals and moves. Counts
include the initial score, branch trials and checks. Equal sweeps
did not equalize evaluations or time. Branch seconds are inclusive
native timings. The table uses separate fresh CLI scores within 1e-7
of each driver score. All rooted clades and labels were preserved.

B minus M was 0.9118780354037881 for S, -0.5220001099514775 for R
and 0.3898779256269336 for J.
Starting A at its original length left it 29195.626540199853 below B.
Its total length grew even as its score improved. The difference
between A and M on the same rooted topology shows sensitivity to
initial scale. The residual B–M gap can still include length optimization
error. The reversible sequence model sees the combined length across
the root. R depends on the rooted tree and stayed constant during
length changes. Neither a new root nor converged branch optima were
tested. The evidence supports a better fitted state, with no claim
of greater tree accuracy, global optimality or speed.

## Reproduction and scope

The [compact receipt](freerate-scale-crosscheck-20261224.json) gives SHA-256
hashes, raw parameters, scores, differences, stop reasons, evaluations
and timings. The supplied copy was 440f8bb6. Its 130-file source digest
matched [production 6d795836](interval-checks-20261224.md#release-identity-and-checks).
The CLI reported an unversioned build. The supplied fits.json and
inputs.tar.gz matched their expected hashes. Use Python 3.12.16,
CMake 3.31.8, AppleClang 21.0.0.21000334, C++20 Release on macOS
27.0.1 arm64 and CPU BEAGLE 615c85312953c7febffc0d79b213d060e5302412.

Use empty private scratch, P for the copy, BG for pinned BEAGLE,
C and PY for the tools, F for fits.json and ARCHIVE for inputs.tar.gz.
Check both input hashes against the receipt first. Save the driver
below as tune.cpp. The driver reuses the one production build.

<details>
<summary>Build, evaluate and check patch applicability</summary>

```sh
set -eu
mkdir tmp
export TMPDIR="$PWD/tmp" CLANG_MODULE_CACHE_PATH="$PWD/clang" PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
"$C" -S "$P" -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG"
"$C" --build build --target aioi --parallel 2
c++ -std=c++20 -O3 -DNDEBUG -I"$P/include" tune.cpp build/libaioi_core.a \
  -Lbuild/lib -Wl,-rpath,"$PWD/build/lib" -lhmsbeagle -pthread -o tune
"$PY" -IB - "$F" "$ARCHIVE" <<'PY'
import hashlib, json, math, pathlib, re, subprocess, sys, tarfile
P = pathlib.Path
d = P("large-x1-b-dna")
files = {str(d/x) for x in "alignment.fa mapping.tsv species.nwk truth.nwk start.nwk".split()}
with tarfile.open(sys.argv[2]) as t:
    items = [e for e in t if e.name in files]
    assert sorted(e.name for e in items) == sorted(files) and all(e.isfile() for e in items)
    t.extractall(members=items, filter="data")
fits = json.loads(P(sys.argv[1]).read_bytes())
f = dict(A=fits["fullrange"], B=fits["fullscale"])
for tag, r in f.items():
    tree = P(tag+".nwk")
    tree.write_bytes(r["branch_tree"].encode())
    assert hashlib.sha256(tree.read_bytes()).hexdigest() == r["tree_sha"]
    p = dict(r["reconciliation"])
    del p["eta"]
    P(tag+".dtl").write_text(json.dumps(p))

def evaluate(tree, tag):
    r = f[tag]
    eta = r["reconciliation"]["eta"]
    args = ["build/aioi", "evaluate", "--gene-tree", tree+".nwk", "--species-tree", d/"species.nwk",
            "--alignment", d/"alignment.fa", "--mapping", d/"mapping.tsv", "--datatype", "dna",
            "--model", "GTR+R4", "--reconciliation", "DTLX", "--parameter-mode", "fixed",
            "--x-rate", "fixed:"+repr(eta), "--dtl-parameters", tag+".dtl", "--root-search", "fixed",
            "--branch-optimization", "off", "--root-support", "off", "--traceback-mode", "off",
            "--threads", "1", "--seed", "0", "--memory-limit", "4GiB", "--prefix", tree+tag]
    for option, field in zip(["frequencies","exchangeabilities","free-rate-rates","free-rate-weights"],
                             ["frequencies","exchangeabilities","category_rates","category_weights"]):
        args.extend(["--"+option, ",".join(map(repr,r["model"][field]))])
    with open(tree+tag+".log","wb") as log:
        subprocess.run(args, check=True, stdout=log)

evaluate("A","A")
evaluate("B","B")
pat = r":([0-9.eE+-]+)"
def length(tag):
    edges = re.findall(pat, f[tag]["branch_tree"])
    assert len(edges) == 19998
    return math.fsum(map(float,edges))
scale = length("B") / length("A")
P("M.nwk").write_text(re.sub(pat, lambda m: ":"+repr(float(m[1])*scale), f["A"]["branch_tree"]))
for tree, tag in ["AB","MB","BA"]:
    evaluate(tree, tag)
for tree in "MBA":
    subprocess.run(["./tune",sys.argv[1],tree+".nwk",tree+"t.nwk"], check=True)
for tree in "MBA":
    evaluate(tree+"t", "B")
PY
for f in include/aioi/detail/free_rate_line.hpp src/search/parameters.cpp src/search/nni.cpp tests/unit/parameter_bounds_tests.cpp
do
  mkdir -p "patch/$(dirname "$f")"
  cp "$P/$f" "patch/$f"
done
patch --dry-run -p1 -F0 -d patch < "$P/benchmarks/streamed_spr/freerate_scale.patch"
```

</details>

All eight CLI evaluations exited zero with 128-pattern blocks over
1536 distinct sites. For AA and BB, wall seconds were 61.782115166
and 62.345703959. Process peak RSS was
1148305408 and 1148813312 bytes. Timings use Python perf_counter_ns
and child rusage around one launch per case on a shared host, including
the CLI Python argument wrapper and output. The system time utility
could not read the kernel clock rate. Configure was repeated successfully
with the Python timer before the only build. The 4 GiB plan applies
to the CLI and is advisory. The driver used the shared native CPU
backend with one worker and no memory plan. Its largest peak RSS
was 2861137920 bytes. Scratch measured 95 MiB including the replay
check. Each CLI emitted 1005 standard notices covering
scope, full detection including 1000 species, and unused species lengths.
The build succeeded with 102 warnings about conversions, shadowing,
qualifiers, initializers and a potentially evaluated expression.
The [patch](../../benchmarks/streamed_spr/freerate_scale.patch) passed
the zero-fuzz dry run on all four files including the unit test. The
resumed scope excluded integration, a second build, installation,
CTest and the five-method comparison.

<details>
<summary>Exact fixed-topology driver</summary>

```cpp
#include <aioi/search.hpp>
#include <aioi/timing.hpp>
#include <aioi/json.hpp>
#include <fstream>
#include <iostream>
#include <iomanip>
using namespace aioi;
int main(int argc, char** v) {
    if (argc != 4) return 1;
    auto b = parse_json(read_text(v[1])).at("fullscale");
    auto vec = [&](const char* key) {
        std::vector<double> a;
        for (auto& x : b.at("model").at(key).array()) a.push_back(x.number());
        return a;
    };
    auto p = b.at("reconciliation");
    double eta = p.at("eta").number();
    std::filesystem::path d = "large-x1-b-dna";
    ValidationOptions o{d/"species.nwk",v[2],d/"alignment.fa",d/"mapping.tsv"};
    o.datatype = "dna";
    o.model = "GTR+R4";
    o.x_rate = "fixed:" + p.at("eta").dump();
    auto a = validate_inputs(o);
    SubstitutionParameters s{vec("frequencies"),vec("exchangeabilities")};
    s.free_rate_rates = vec("category_rates");
    s.free_rate_weights = vec("category_weights");
    SequenceLikelihood seq(a.alignment,make_substitution(a.model,Datatype::dna,s),true,true,0,nullptr,1);
    detail::enable_gtr_branch_root_fold(seq);
    UndatedDtl r(a.species_tree,a.quality,a.mapping,{p.at("duplication").number(),0,0});
    SearchModel m{seq,&r,eta};
    int stops = 0;
    m.fit_sequence_parameters = [&](auto&&...) { ++stops; return false; };
    SearchOptions opt;
    opt.max_evaluations = 5000000;
    TimingSession meter(true);
    auto t = search_joint(a.gene_tree,m,opt);
    auto phase = [&](TimingPhase id) { return meter.phases().at(size_t(id)); };
    if (stops!=1 || t.rounds || t.root_candidates || t.topology_candidates || t.accepted_moves ||
        t.evaluations>=opt.max_evaluations || canonical_newick(a.gene_tree,false)!=canonical_newick(t.tree,false)) return 2;
    std::ofstream tree(v[3]);
    tree << canonical_newick(t.tree) << std::endl;
    std::cout << std::setprecision(17) << t.starting_objective << ' ' << t.score.sequence << ' '
        << t.score.reconciliation << ' ' << t.score.objective << ' ' << t.evaluations << ' '
        << t.branch_updates << ' ' << phase(TimingPhase::branch_newton).calls << ' '
        << phase(TimingPhase::branch_optimization).inclusive_ns << ' ' << t.stop_reason << '\n';
    return tree.good() ? 0 : 3;
}
```

</details>
