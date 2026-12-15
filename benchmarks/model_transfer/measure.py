"""One registered eight-core DTLX model-transfer comparison per SGE task."""
import re
import hashlib
import fcntl
import json
import os
import socket
import subprocess
import sys
import tarfile
import time
from pathlib import Path

import dendropy
from dendropy.calculate import treecompare


study, build = Path(sys.argv[1]), sys.argv[2]
task = int(os.environ["SGE_TASK_ID"])
plan = json.loads((study / "suite.json").read_text())
case = plan["cases"][task-1]
slots = int(os.environ["NSLOTS"])
assert task == case["task"] and slots == plan["threads"]
assert Path("runtime/source.commit").read_text().strip() == plan["commit"]
job_key = "{}.{}".format(os.environ["JOB_ID"], task)
out = Path("result")
out.mkdir()
result = dict(case, job=job_key, build=build, version=plan["commit"],
              host=socket.gethostname(), records=[], status="starting")
results = study / "results"
directory = Path("data") / case["dataset"]
dt = case["datatype"]
alignment = case["alignment"]
model = plan["model"][dt]
cap = case["search_wall_seconds"]
large = case["tips"] == 10000
binary = Path.cwd() / "runtime/base"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1048576), b""):
            h.update(block)
    return h.hexdigest()

def save():
    path = results / (job_key + ".json")
    temp = path.with_name(path.name + ".incoming")
    temp.write_text(json.dumps(result, indent=2) + "\n")
    temp.replace(path)

def busy_ticks():
    with open("/proc/stat") as stat:
        return {int(fields[0][3:]):sum(int(fields[i]) for i in (1,2,3,6,7,8))
                for fields in (line.split() for line in stat)
                if fields and fields[0].startswith("cpu") and fields[0][3:].isdigit()}

def cpu_activity():
    ticks=busy_ticks()
    return sum(ticks[cpu] for cpu in os.sched_getaffinity(0))/os.sysconf("SC_CLK_TCK")

def pin_job():
    actual_mask=sorted(os.sched_getaffinity(0))
    required=os.getenv("AIOI_REQUIRE_PLACEMENT")=="1"
    available=actual_mask
    binding=os.environ.get("SGE_BINDING","")
    if required:
        if not binding:
            raise RuntimeError("Scheduler did not publish CPU binding")
        available=sorted(set(actual_mask)&{int(cpu) for cpu in binding.split()})
    packages={}
    for cpu in available:
        topo=Path("/sys/devices/system/cpu/cpu{}".format(cpu))/"topology"
        socket=int((topo/"physical_package_id").read_text())
        core=int((topo/"core_id").read_text())
        packages.setdefault(socket,{}).setdefault(core,cpu)
    if not required:
        chosen=[cpu for cpus in packages.values() for cpu in cpus.values()][:slots]
        assert len(chosen)==slots
        os.sched_setaffinity(0,chosen)
        return chosen,[]
    preferred={socket:[cpu for cpu in group.values() if cpu>=32] for socket,group in packages.items()}
    unrestricted={socket:list(group.values()) for socket,group in packages.items()}
    eligible={socket:group for socket,group in preferred.items() if len(group)>=slots}
    if not eligible:
        eligible={socket:group for socket,group in unrestricted.items() if len(group)>=slots}
    if not eligible:
        raise RuntimeError("Binding has no socket with {} physical cores".format(slots))
    locks=Path("/tmp")/("aioi-shiro-bench-cpu-"+str(os.getuid()))
    locks.mkdir(mode=0o700,exist_ok=True)
    for _ in range(24):
        before=busy_ticks()
        time.sleep(.3)
        after=busy_ticks()
        def priority(cpu):
            return (after[cpu]-before[cpu],-cpu)
        options=sorted((sorted(group,key=priority) for group in eligible.values()),
                       key=lambda group:sum(priority(cpu)[0] for cpu in group[:slots]))
        for group in options:
            chosen=[]
            reservations=[]
            for cpu in group:
                handle=(locks/str(cpu)).open("a")
                try:
                    fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:
                    handle.close()
                    continue
                reservations.append(handle)
                chosen.append(cpu)
                if len(chosen)==slots:
                    os.sched_setaffinity(0,chosen)
                    result.update(scheduler_bound=True,scheduler_mask=available,
                                  preflight_pinned_busy_ticks=sum(priority(c)[0] for c in chosen))
                    return chosen,reservations
            for handle in reservations:
                handle.close()
        time.sleep(5)
    raise RuntimeError("Bound physical cores are reserved by another study job")


def fit_donor():
    iq = Path("audit-extra/iqtree/bin/iqtree3_intel")
    args = [str(iq), "-te", str(directory / "start.nwk"), "-s", str(directory / alignment),
            "-st", dt.upper(), "-m", model, "-keep-ident", "-T", str(slots),
            "-seed", str(plan["donor_seed"]), "--prefix", str(out / "donor")]
    result["donor"] = dict(options=args, binary_sha256=digest(iq), status="running")
    save()
    cmd = ["/usr/bin/time", "-f", "%e %M", "-o", str(out / "donor.time"),
           "/usr/bin/timeout", "-k", "10", "10800" if large else "3600"] + args
    with (out / "donor.stdout").open("w") as log:
        code = subprocess.call(cmd, stdout=log, stderr=subprocess.STDOUT,
                               env=dict(os.environ, OMP_NUM_THREADS=str(slots)))
    wall, rss = (out / "donor.time").read_text().splitlines()[-1].split()
    result["donor"].update(exit_code=code, wall=float(wall), rss_kib=int(rss), status="failed")
    if code:
        return False
    report = (out / "donor.iqtree").read_text()
    result["donor"]["version"] = report.splitlines()[0]
    # GeneGalleon's IQ-TREE translation. Independently check the file with
    # its original helper on the analysis host. Never execute the example.
    match = re.search(r'--alisim\s+.*?\s-m\s+"([^"]+)"', report)
    if not match:
        return False
    line = re.sub(r"\+F\{[^}]+\}", "+F", match[1])
    (out / "start.model").write_text(line + "\n")
    result["donor"].update(status="complete", line=line, sha256=digest(out / "start.model"))
    return True


def run(name):
    path = out / name
    path.mkdir()
    pre = path / "aioi"
    args = [str(binary), "infer", "--species-tree", str(directory / "species.nwk"),
            "--gene-tree", str(directory / "start.nwk"), "--alignment", str(directory / alignment),
            "--mapping", str(directory / "mapping.tsv"), "--datatype", dt, "--model", model,
            "--reconciliation", "DTLX", "--parameter-mode", "ml", "--threads", str(slots),
            "--seed", str(plan["seed"]), "--root-search", case["root_search"], "--root-support", "off",
            "--traceback-mode", "off", "--topology-moves", "spr", "--spr-radius", "0",
            "--spr-staging", "radius4-adaptive", "--spr-batching", "on", "--nni-batching", "positive-start",
            "--sequence-seed", "off" if large else "screened", "--x-rate", "auto", "--spr-stop-gain", "1",
            "--max-evaluations", "1000000000000", "--max-rounds", "100000",
            "--max-wall-seconds", str(cap), "--profile-timing", str(path / "timing.json"),
            "--prefix", str(pre), "--progress-log", str(path / "progress.jsonl"), "--progress-interval", "30"]
    if name != "ordinary":
        args += ["--initial-model-file", str(out / "start.model"), "--initial-model-mode", name]
    row = dict(arm=name, binary_sha256=digest(binary), options=args, status="running",
               cpu_plugin_sha256=digest(Path("runtime/lib/libhmsbeagle-cpu.so.41.0.0")))
    result["records"].append(row)
    save()
    launch = ["/usr/bin/time", "-f", "%e %U %S %M %c %w", "-o", str(path / "time"),
              "/usr/bin/timeout", "-k", "10", str(cap + 1200)]
    activity_before = cpu_activity()
    with (path / "stdout").open("w") as stdout, (path / "stderr").open("w") as stderr:
        code = subprocess.call(launch + args, stdout=stdout, stderr=stderr)
    activity=cpu_activity()-activity_before
    samples = (path / "time").read_text().splitlines()[-1].split()
    elapsed, user, system, rss, involuntary, voluntary = samples
    row.update(status="timeout" if code in (124, 137, 143) else "failed", exit_code=code,
               wall=float(elapsed), cpu=float(user)+float(system), rss_kib=int(rss),
               involuntary=int(involuntary), voluntary=int(voluntary),
               pinned_busy_s=activity, other_pinned_cpu_s=max(0.,activity-float(user)-float(system)))
    payload = pre.with_suffix(".run.json")
    tree_path = pre.with_suffix(".gene_tree.nwk")
    if code in (0, 6) and payload.is_file() and tree_path.is_file():
        j = json.loads(payload.read_text())
        fitted = read_tree(tree_path)
        labels = [n.taxon.label for n in fitted.leaf_node_iter()]
        assert len(labels) == len(expected) and set(labels) == expected
        row.update(status="normal" if code == 0 else "partial",
                   science={k: j[k] for k in ("scores", "model", "search", "dtlx_initialization", "parameter_diagnostics", "substitution_Q", "initial_model") if k in j},
                   runtime=j["runtime"], tree_sha256=digest(tree_path),
                   trace_sha256=digest(pre.with_suffix(".search.jsonl")),
                   rf_to_start=treecompare.symmetric_difference(fitted, start),
                   rf_to_truth=treecompare.symmetric_difference(fitted, truth) if truth is not None else None)
    timing = path / "timing.json"
    if timing.is_file():
        t = json.loads(timing.read_text())
        row.update(phases=t["phases"], counters=t["counters"])
    save()

taxa = dendropy.TaxonNamespace()
def read_tree(path):
    return dendropy.Tree.get(path=str(path), schema="newick", taxon_namespace=taxa,
                            preserve_underscores=True, rooting="force-unrooted")

try:
    chosen,pin_reservations=pin_job()
    host=json.loads(subprocess.check_output(["lscpu","-J"],universal_newlines=True))
    machine={row["field"].rstrip(":"):row["data"] for row in host["lscpu"]}
    assert machine.get("Architecture")=="x86_64"
    result.update(cores=chosen,cpu_model=machine.get("Model name","x86_64"),host_topology=machine)

    assert all(digest(directory / f) == sha for f, sha in case["inputs"].items())
    start = read_tree(directory / "start.nwk")
    truth = read_tree(directory / "truth.nwk") if "truth.nwk" in case["inputs"] else None
    expected = {n.taxon.label for n in start.leaf_node_iter()}
    assert len(expected) == case["tips"]
    result["status"] = "running"
    ready = fit_donor()
    save()
    for arm in case["arms"]:
        if not ready and arm != "ordinary":
            result["records"].append(dict(arm=arm, status="donor_failed"))
        else:
            run(arm)
    result["status"] = "finished"
except Exception as error:
    result.update(status="runner_error", error=repr(error))
    raise
finally:
    result["members"] = {str(f.relative_to(out)): digest(f) for f in out.rglob("*") if f.is_file()}
    archive = results / (job_key + ".tar.gz")
    temp = archive.with_name(archive.name + ".incoming")
    with tarfile.open(str(temp), "w:gz") as package:
        package.add(str(out), arcname="result")
    result["archive_sha256"] = digest(temp)
    temp.replace(archive)
    save()
