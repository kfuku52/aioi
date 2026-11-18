"""Build isolated, single-object A/B binaries against the registered release archive."""

import argparse
from pathlib import Path
import subprocess

p = argparse.ArgumentParser()
p.add_argument("base", type=Path)
p.add_argument("work", type=Path)
args = p.parse_args()
base, work = args.base.resolve(), args.work.resolve()
root = Path(__file__).resolve().parents[2]
src = root / "src/cli/analysis.cpp"
nni = root / "src/search/nni.cpp"
seed = 'const auto seed=[&] {ProgressStage stage("sequence_seed");return search_nni(rooted_initial,sequence,nullptr,0,seed_options);}();seed_evaluations=seed.evaluations;'
needle = "    auto run_sequence_seed="
decl = """    struct SeedOutput { Tree tree; std::size_t evaluations; };
    std::optional<SeedOutput> boundary_seed;
    std::size_t boundary_seed_budget=0;
"""
cached = """std::size_t physical_evaluations=0;
            const bool share=report.reconciliation=="DTLX" && report.model.base=="JC" &&
                report.model.asrv=="constant" && !report.model.invariant && !progress && !options.memory_limit;
            const auto seed=[&]() -> SeedOutput {
                if(share && fit_eta && boundary_seed && boundary_seed_budget==seed_options.max_evaluations)
                    return std::move(*boundary_seed);
                ProgressStage stage("sequence_seed");
                auto search=search_nni(rooted_initial,sequence,nullptr,0,seed_options);
                physical_evaluations=search.evaluations;
                SeedOutput value{std::move(search.tree),search.evaluations};
                if(share && !fit_eta) {boundary_seed=value;boundary_seed_budget=seed_options.max_evaluations;}
                return value;
            }();
            seed_evaluations=seed.evaluations;"""


def replaced(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


def build(name, units):
    out = work / name
    out.mkdir(exist_ok=True)
    if not (out / "lib").exists():
        (out / "lib").symlink_to(base / "lib", target_is_directory=True)
    objects = []
    for path, content in units:
        local = out / path.name
        local.write_text(content)
        obj = local.with_suffix(".o")
        subprocess.run(
            [
                "c++",
                "-std=c++20",
                "-O3",
                "-DNDEBUG",
                "-I" + str(root / "include"),
                "-I" + str(path.parent),
                "-c",
                local,
                "-o",
                obj,
            ],
            check=True,
        )
        objects.append(obj)
    subprocess.run(
        [
            "c++",
            base / "CMakeFiles/aioi.dir/src/cli/main.cpp.o",
            *objects,
            base / "libaioi_core.a",
            base / "lib/libhmsbeagle.1.dylib",
            "-Wl,-rpath," + str(base / "lib"),
            "-o",
            out / "aioi",
        ],
        check=True,
    )


a = src.read_text()
v = replaced(replaced(a, needle, decl + needle), seed, cached)
v = replaced(
    v,
    "probe_evaluations=0,alternate_evaluations=0",
    "physical_evaluations=0,probe_evaluations=0,alternate_evaluations=0",
).replace("std::size_t physical_evaluations=0;\n            const bool", "const bool")
token = '<<seed_evaluations<<",\\"joint_probe_evaluations'
v = replaced(
    v,
    token,
    '<<seed_evaluations<<",\\"sequence_seed_physical_evaluations\\":"<<physical_evaluations<<",\\"joint_probe_evaluations',
)
build("seed", [(src, v)])
probe = r"""std::cerr<<"SEED "<<seed_options.max_evaluations<<" "<<seed.evaluations<<" "<<seed.stop_reason<<" "<<std::setprecision(17)<<seed.score.sequence<<" "<<canonical_newick(seed.tree)<<'\n';"""
a = replaced(a, seed, seed + probe)
s = nni.read_text()
s = replaced(
    s,
    "namespace aioi {",
    r"""#include <iostream>
#include <ctime>
namespace aioi {
namespace {
struct StudyCpu {
    double seq=0,rec=0,prepare=0,verify=0;
    unsigned calls=0;
    ~StudyCpu() {std::cerr<<"STALL "<<seq<<" "<<rec<<" "<<prepare<<" "<<verify<<" "<<calls<<'\n';}
};
thread_local StudyCpu cpu;
thread_local bool stall=false;
double now_cpu() {timespec t;clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t);return t.tv_sec+t.tv_nsec*1e-9;}
}""",
)
s = replaced(
    s,
    "JointScore score;score.sequence=sequence.evaluate(tree);",
    "const auto t0=stall?now_cpu():0.;JointScore score;score.sequence=sequence.evaluate(tree);const auto t1=stall?now_cpu():0.;",
)
s = replaced(
    s,
    "score.parameter_prior=eta_regularization(eta,penalty,precision,center);",
    "if(stall) {cpu.seq+=t1-t0;cpu.rec+=now_cpu()-t1;++cpu.calls;}score.parameter_prior=eta_regularization(eta,penalty,precision,center);",
)
s = replaced(
    s,
    "seq.prepare_edge_likelihood(current,id,profile);",
    "{const auto t=now_cpu();seq.prepare_edge_likelihood(current,id,profile);cpu.prepare+=now_cpu()-t;}",
)
s = replaced(
    s,
    "if(!evaluate(current,verified,&current_score))",
    "const auto vt=now_cpu();const bool ok=evaluate(current,verified,&current_score);cpu.verify+=now_cpu()-vt;if(!ok)",
)
s = replaced(
    s,
    "if(!evaluate(view(c),c.score))",
    "stall=true;const bool scored=evaluate(view(c),c.score);stall=false;if(!scored)",
)
build("probe", [(src, "#include <iostream>\n" + a), (nni, s)])
