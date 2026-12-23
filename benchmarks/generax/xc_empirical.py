"""Paired Triphyophyllum fixed-parameter searches and checks for the frozen XC plan."""

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import trees

PLAN = Path(__file__).with_name("xc_empirical_20261223.json")
DIGEST = "dfee2bae453e232c0993d4705d82c17efbdbd0f26b7869ba807a1c91e9b4b6ce"
CFG = json.loads(PLAN.read_text())
ARMS = CFG["arms"]
ORDER = CFG["order"]
JOBS = [(og, a) for mode in ("control", "recurrent") for og in ORDER
        for a, (_, m) in ARMS.items() if m == mode]
NORMAL = "no-improving-conversion-spr"


def check(ok, what):
    if not ok:
        raise ValueError(what)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs(folder, og):
    spec = CFG["files"][og]
    src = folder / (og + ".cmd")
    check(sha(src) == spec["cmd_sha256"], og + " command digest")
    items = json.loads(src.read_text())
    check(type(items) is list and all(type(i) is str for i in items), "expected argv")
    fields = dict(zip(items[2::2], items[3::2], strict=True))
    check(len(fields)*2+2 == len(items), "duplicate flags")
    values = {}
    for k, digest in spec["sha256"].items():
        p = Path(fields["--" + k])
        check(p.is_absolute() and sha(p) == digest, og + " " + k)
        values[k] = str(p)
    for k, v in spec["substitution"].items():
        check(fields["--" + k] == v, "substitution")
        values[k] = v
    for k in ("datatype", "model"):
        check(fields["--" + k] == CFG["shared"][k], k)
    return values


def utc():
    return datetime.now(timezone.utc).isoformat()


def save(path, data):
    with path.open("x") as f:
        json.dump(data, f, indent=2)


def launch(work, argv, deadline):
    """Preserve stdout, stderr, progress and one process-specific wait4 record."""
    stamp = utc()
    with (work / "raw").open("xb") as out, (work / "stderr").open("xb") as err:
        start = time.monotonic()
        proc = subprocess.Popen(argv, cwd=work, stdout=out, stderr=err)
        expired = False
        while True:
            pid, status, usage = os.wait4(proc.pid, os.WNOHANG)
            if pid:
                break
            if time.monotonic() >= deadline:
                proc.kill()
                expired = True
            time.sleep(.05)
        seconds = time.monotonic() - start
        proc.returncode = os.waitstatus_to_exitcode(status)
    rss = usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024)
    code = proc.returncode
    info = dict(start=stamp, seconds=seconds, rss=rss, code=code, timeout=expired,
                sha256=sha(work / "raw"))
    save(work / "timing", info)
    print(work.name, code, round(seconds, 2), rss, flush=True)
    if code in (0, 6):
        return json.loads((work / "raw").read_text())


def execute(exe, data, root, verify=False):
    start = time.monotonic()
    deadline = start + (120 if verify else CFG["total_seconds"])
    if not verify:
        root.mkdir(mode=0o700)
        save(root / "identity", dict(plan=DIGEST, binary=sha(exe), utc=utc(),
             host=platform.system(), release=platform.release(), machine=platform.machine(),
             cpus=os.cpu_count(), python=platform.python_version(), numpy=np.__version__))

    def call(og, name, eta, search=None, tree=None, profile=False, mixture=False):
        if deadline - time.monotonic() < (35 if verify else CFG["margin_seconds"]):
            return
        work = root / (og + "-" + name)
        work.mkdir()
        flags = {**data[og], **CFG["shared"], "x-rate": eta}
        if tree is not None:
            gene = work / "start.nwk"
            gene.write_text(tree + "\n")
            flags["gene-tree"] = str(gene)
        if search:
            flags.update(search)
            flags["progress-log"] = "progress"
        if profile:
            flags["conversion-profile"] = "recurrent"
        if mixture:
            flags["x-root-mixture"] = "on"
        argv = [str(exe), "infer" if search else "evaluate"]
        for k, v in flags.items():
            argv.extend(("--" + k, str(v)))
        save(work / "argv", argv)
        return launch(work, argv, deadline)

    def infer(job, previous=None):
        og, arm = job
        eta, mode = ARMS[arm]
        opts = {**CFG["infer"], "conversion-search": mode}
        recurrent = mode == "recurrent"
        if recurrent:
            opts["conversion-guide"] = "on"
        tree = None
        if previous:
            remaining = int(deadline - time.monotonic()) - CFG["margin_seconds"]
            rounds = 100 - previous["search"]["rounds"]
            if remaining < 600 or not rounds:
                return
            opts.update({"max-wall-seconds": min(900, remaining), "max-rounds": rounds})
            tree = previous["outputs"]["gene_tree_newick"]
            arm += "-restart"
        elif deadline - time.monotonic() < 600 + CFG["margin_seconds"]:
            return
        return call(og, arm, eta, opts, tree, profile=recurrent)

    def fixed(job):
        og, arm = job
        full = arm == "DTL"
        call(og, arm + "-input", ARMS[arm][0], profile=full, mixture=full)

    def cross(job):
        og, arm = job
        if final[job]:
            eta = "fixed:0" if "X" in arm else "fixed:0.05"
            call(og, arm + "-cross", eta, tree=final[job]["outputs"]["gene_tree_newick"],
                 profile="C" not in arm)

    if verify:
        # Optional post-run endpoint checks only. Never relaunch an attempted job.
        ident = json.loads((root / "identity").read_text())
        check(ident["plan"] == DIGEST and ident["binary"] == sha(exe)
              and (root / "end").exists(), "requires completed batch")
        final = {}
        for og, arm in JOBS:
            base = root / (og + "-" + arm)
            if base.with_name(base.name + "-cross").exists():
                continue
            src = topology(Path(data[og]["gene-tree"]).read_text())
            for suffix in ("-restart", ""):
                _, r = read(base.with_name(base.name + suffix), og,
                            .05 if "X" in arm else 0, src)
                if r:
                    stats(r, arm)
                    final[og, arm] = r
                    break
        if final:
            check(not (root / "cross_end").exists(), "verification already attempted")
            with ThreadPoolExecutor(2) as pool:
                list(pool.map(cross, final))
            save(root / "cross_end", dict(utc=utc(), seconds=time.monotonic()-start))
        return

    with ThreadPoolExecutor(2) as pool:
        controls = JOBS[:6]
        final = dict(zip(controls, pool.map(infer, controls)))
        list(pool.map(fixed, controls))
        final.update(zip(JOBS[6:], pool.map(infer, JOBS[6:])))
        partial = [j for j in JOBS if final[j] and final[j]["exit_code"] == 6]
        partial.sort(key=lambda j: (final[j]["search"]["accepted_moves"] > 0,
                                    ORDER.index(j[0]), list(ARMS).index(j[1])))
        for j, result in zip(partial, pool.map(lambda j: infer(j, final[j]), partial)):
            if result:
                final[j] = result
        list(pool.map(cross, JOBS))
    save(root / "end", dict(utc=utc(), seconds=time.monotonic()-start))


def equal(x, y):
    check(abs(x-y) <= 1e-7, f"{x} vs {y}")


def newick(r):
    return r["outputs"]["gene_tree_newick"]


def topology(text):
    tree = trees.parse(text)
    labels, _, splits, _ = trees.summary(tree)
    check(len(splits) == len(labels)-3, "binary tree")
    return labels, splits, math.fsum(n["length"] for n in tree[0])


def viterbi(r):
    doc = r["outputs"]["reconciliation_document"]
    counts = doc["reconciliations"][0]["summary"]["representative_counts"]
    n = len(doc["transformations"][0]["blocks"])
    check(n == counts["X"] and (r["model"]["eta"] or not n), "X traceback")
    return n


def profile(r):
    p = r["recurrent_conversion_profile"]
    check(p["status"] == "ok" and p["ancestry"] == "lca" and not p["added_pairs"]
          and p["distance"] == .01 and p["mean_length"] == 100, "C profile")
    last = -1
    for h in p["map_tracts"]:
        check(last+1 < h["start"] <= h["end"] <= r["runtime"]["sites"], "tract")
        last = h["end"]
    return dict(profile_ratio=p["log_likelihood_ratio"], profile_mean=p["mean_tracts"],
                profile_map=len(p["map_tracts"]),
                ancestral=sum(h["scope"] == "ancestral" for h in p["map_tracts"]))


def validate(r, og, eta, source):
    spec = CFG["files"][og]
    m, q, t = r["model"], r["scores"], r["runtime"]
    check(r["software_version"] == CFG["version"] and q["feasible"]
          and m["parameter_mode"] == "fixed" and m["substitution"] == "GTR+R4"
          and m["reconciliation"] == "DTLX" and m["dtl_mode"] == "undated"
          and m["origin"]["mode"] == "uniform" and m["ascertainment"] == "at-least-one"
          and r["undated_branch_model"] == "constant" and not m["x_penalty"]
          and m["eta"] == eta and not r["x1_diagnostics"]["eta_estimated"]
          and all(m["dtl_parameters"][k] == v for k, v in spec["rates"].items())
          and (t["sequences"], t["sites"]) == (spec["tips"], spec["columns"]), "model")
    for key, values in spec["substitution"].items():
        field = key.replace("free-rate-", "category_")
        np.testing.assert_allclose(m[field], list(map(float, values.split(","))),
                                   atol=0, rtol=1e-12)
    equal(q["log_sequence"] + q["log_reconciliation"], q["objective_value"])
    tr = r["traceback"]
    check(tr["max_absolute_replay_difference"] <= tr["verification_tolerance"], "trace")
    viterbi(r)
    labels, _, length = topology(newick(r))
    check(source[0] == labels and len(labels) == spec["tips"], "tips")
    equal(source[2], length)
    if "x1_root_mixture" in r:
        mix = r["x1_root_mixture"]
        check(mix["status"] == "ok" and not mix["affects_primary_fit"]
              and mix["roots"] == 2*len(labels)-3, "X mixture")


def stats(r, arm):
    s, c = r["search"], r["conversion_search"]
    stage, = r["search_budget"]["stages"]
    wall = r["wall_budget"]
    guided = "C" in arm
    check(c["mode"] == ARMS[arm][1] and c["ancestry"] == "lca"
          and c["status"] == "ok" and not (c["branch_trials"] or c["rate_trials"]
          or c["local_nni_trials"] or s["branch_updates"] or s["root_moves"]
          or s["initialized_branches"] or s["root_eta_evaluations"])
          and s["parameter_schedule"] == "fixed_conversion_spr"
          and s["root_search_mode"] == "fixed" and s["spr_radius"] == 4
          and s["candidate_refinements"] == 8 and r["runtime"]["threads_requested"] == 4
          and ("masked" in s["candidate_shortlist"]) == guided, "search settings")
    equal(c["log_mixture_ratio"], profile(r)["profile_ratio"] if guided else 0.)
    equal(r["scores"]["objective_value"] + c["log_mixture_ratio"], c["selection_joint"])
    check(c["selection_joint"] >= c["initial_joint"] - 1e-7, "selection loss")
    normal = s["stop_reason"] == NORMAL
    check(normal == (r["exit_code"] == 0) and stage["stop_reason"] == s["stop_reason"]
          and s["accepted_moves"] + normal == stage["completed_rounds"], "stop")
    charged = 1 + s["topology_candidates"] + c["rescored_neighbors"] + c["guide_trials"]
    # An expired clock may prevent the final round from even constructing a guide.
    guides = s["evaluations"] - charged
    check(stage["completed_rounds"]*guided <= guides <= s["rounds"]*guided
          and stage["completed_rounds"] <= stage["completed_neighborhoods"] <= s["rounds"]
          and s["rounds"] <= stage["round_ceiling"]
          and stage["evaluation_ceiling"] == 100000000, "accounting")
    return dict(rounds=s["rounds"], scans=stage["completed_neighborhoods"],
                completed=stage["completed_rounds"], moves=s["accepted_moves"],
                candidates=s["topology_candidates"], rescored=c["rescored_neighbors"],
                extra=c["guide_extra"], guided_moves=c["guide_moves"], masked=c["guide_trials"],
                evaluations=s["evaluations"], search_s=wall["search_seconds"],
                budget=wall["limit_seconds"])


def objective(r):
    return r["scores"]["objective_value"]


def read(work, og, eta, source):
    if not (work / "timing").exists():
        return dict(stop="missing" if not work.exists() else "interrupted"), None
    t = json.loads((work / "timing").read_text())
    check(sha(work / "raw") == t["sha256"], "raw digest")
    rec = dict(seconds=t["seconds"], rss=t["rss"], code=t["code"])
    if t["timeout"] or t["code"] not in (0, 6):
        rec.update(stop="timeout" if t["timeout"] else "failed")
        print(work.name, rec)
        return rec, None
    r = json.loads((work / "raw").read_text())
    check(t["code"] == r["exit_code"], "status")
    check(r["arguments"] == json.loads((work / "argv").read_text()), "native argv")
    hashes = CFG["files"][og]["sha256"].copy()
    if (work / "start.nwk").exists():
        hashes["gene-tree"] = sha(work / "start.nwk")
    for k, digest in hashes.items():
        check(r["inputs"][k.replace("-", "_")]["sha256"] == digest, k)
    validate(r, og, eta, source)
    rec.update(stop=r["search"]["stop_reason"])
    return rec, r


def summarize(root, og, arm, src, fixed, splits, first):
    base = root / (og + "-" + arm)
    eta = float(ARMS[arm][0].split(":")[1])
    row = dict(og=og, arm=arm, eta=eta)
    info, r = read(base, og, eta, src)
    row.update(info)
    if not r:
        return row
    c = r["conversion_search"]
    counts = stats(r, arm)
    check(counts["budget"] == 600 and r["search_budget"]["round_ceiling_per_start"] == 100,
          "primary limits")
    row.update(counts)
    first[arm] = topology(newick(r))[1]
    row.update(initial=c["initial_joint"], first_stop=info["stop"],
               first_score=c["selection_joint"], first_s=info["seconds"],
               first_rss=info["rss"], first_scans=counts["scans"],
               first_moves=counts["moves"], first_search_s=counts["search_s"],
               first_ord=objective(r), first_c=c["log_mixture_ratio"],
               first_rf=len(src[1]^first[arm]), first_rounds=counts["rounds"],
               first_completed=counts["completed"], first_evaluations=counts["evaluations"],
               first_x_mean=r["x1_root_mixture"]["mean_X"], first_x_trace=viterbi(r))
    if "C" in arm:
        p = profile(r)
        row.update(first_c_map=p["profile_map"], first_c_mean=p["profile_mean"])
    initial = fixed[eta]
    if initial:
        row.update(initial_ordinary=objective(initial), initial_x_trace=viterbi(initial),
                   initial_seq=initial["scores"]["log_sequence"],
                   initial_rec=initial["scores"]["log_reconciliation"])
    if fixed[0]:
        p = profile(fixed[0])
        row.update(initial_x_mean=fixed[0]["x1_root_mixture"]["mean_X"],
                   initial_profile=p["profile_ratio"], initial_map=p["profile_map"],
                   initial_mean=p["profile_mean"])
        if initial:
            equal(row["initial"], objective(initial) + (row["initial_profile"] if "C" in arm else 0))
    restart = base.with_name(base.name + "-restart")
    if restart.exists():
        ri, next_run = read(restart, og, eta, src)
        check(info["code"] == 6 and (restart / "start.nwk").read_text() == newick(r)+"\n",
              "restart source")
        row["restart_stop"] = ri["stop"]
        row.update(restart_s=ri.get("seconds"), restart_rss=ri.get("rss"))
        row["seconds"] += ri.get("seconds", 0)
        row["rss"] = max(row["rss"], ri.get("rss", 0))
        if next_run:
            r = next_run
            c = r["conversion_search"]
            equal(row["first_score"], c["initial_joint"])
            extra = stats(r, arm)
            check(extra["budget"] <= 900 and
                  r["search_budget"]["round_ceiling_per_start"] == 100-row["rounds"],
                  "extension limits")
            for key, value in extra.items():
                row[key] += value
            row.update(stop=ri["stop"], code=ri["code"], restart_initial=c["initial_joint"])
    check(row["rounds"] <= 100, "round cap")
    s = r["scores"]
    splits[arm] = topology(newick(r))[1]
    row.update(score=c["selection_joint"], ordinary=objective(r), c_ratio=c["log_mixture_ratio"],
               workers=c["workers"], represented=r["x1_diagnostics"]["represented_species"],
               seq=s["log_sequence"], rec=s["log_reconciliation"], rf=len(src[1]^splits[arm]),
               x_trace=viterbi(r), x_mean=r["x1_root_mixture"]["mean_X"],
               gain=c["selection_joint"] - row["initial"],
               endpoint_sha256=hashlib.sha256((newick(r)+"\n").encode()).hexdigest())
    alt = base.with_name(base.name + "-cross")
    ai, other = read(alt, og, .05 - eta, src)
    row.update(cross_stop=ai["stop"], cross_s=ai.get("seconds"), cross_rss=ai.get("rss"))
    if other:
        check((alt / "start.nwk").read_text() == newick(r)+"\n"
              and newick(r) == newick(other), "cross tree")
        equal(s["log_sequence"], other["scores"]["log_sequence"])
        row.update(other_ordinary=objective(other), other_x_trace=viterbi(other))
    recurrent = r if "C" in arm else other
    if recurrent:
        row.update(profile(recurrent))
        if "C" in arm:
            row.update(c_map=row["profile_map"], c_mean=row["profile_mean"])
        if eta or other:
            row["common"] = objective(r if eta else other) + row["profile_ratio"]
    return row


def interaction(rows, key):
    b, x, c, xc = (rows[a][key] for a in ARMS)
    return (xc-x) - (c-b)


def report(root, data, path):
    ident = json.loads((root / "identity").read_text())
    check(ident["plan"] == DIGEST and ident["binary"] == CFG["binary_sha256"], "identity")
    rows = []
    for og in ORDER:
        source = topology(Path(data[og]["gene-tree"]).read_text())
        split, first, fixed = {}, {}, {}
        for eta, a in [(0, "DTL"), (.05, "DTLX")]:
            info, result = read(root / (og + "-" + a + "-input"), og, eta, source)
            fixed[eta] = result
            print(og, a, "input", info)
        if all(fixed.values()):
            check(newick(fixed[0]) == newick(fixed[.05])
                  and topology(newick(fixed[0]))[1] == source[1], "input mismatch")
            equal(fixed[0]["scores"]["log_sequence"], fixed[.05]["scores"]["log_sequence"])
        group = {a: summarize(root, og, a, source, fixed, split, first) for a in ARMS}
        if len(split) == 4:
            initial = interaction(group, "initial")
            equal(initial, 0)
            print(og, "interactions initial, first and last", initial,
                  interaction(group, "first_score"), interaction(group, "score"))
        for a, row in group.items():
            if a in split:
                for b in split:
                    row["rf_"+b] = len(split[a] ^ split[b])
                    row["first_rf_"+b] = len(first[a] ^ first[b])
                    if not row["rf_"+b]:
                        equal(row["x_mean"], group[b]["x_mean"])
            rows.append(row)
            print(og, a, row["stop"], row.get("scans"), row.get("gain"))
    required = "og arm stop initial score ordinary c_ratio seconds rss rf x_trace x_mean c_map c_mean"
    keys = list(dict.fromkeys(required.split() + [k for r in rows for k in r]))
    with path.open("x", newline="") as f:
        out = csv.DictWriter(f, fieldnames=keys, lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "verify", "report"),
                        help="fresh batch, fill unattempted endpoint checks (120 s), or validate and export")
    parser.add_argument("--aioi", required=True, type=Path, help="pinned native executable")
    parser.add_argument("--data", required=True, type=Path, help="directory with the three .cmd files")
    parser.add_argument("--scratch", required=True, type=Path, help="private scratch outside project, new for run")
    parser.add_argument("--csv", type=Path, help="new summary CSV for report")
    args = parser.parse_args()
    check(sha(PLAN) == DIGEST and sha(args.aioi) == CFG["binary_sha256"], "execution identity")
    data = {og: inputs(args.data, og) for og in ORDER}
    if args.action == "run":
        check(not args.scratch.resolve().is_relative_to(Path(__file__).resolve().parents[2]),
              "use scratch outside the project")
        execute(args.aioi.resolve(), data, args.scratch.resolve())
    elif args.action == "verify":
        execute(args.aioi.resolve(), data, args.scratch.resolve(), verify=True)
    else:
        if not args.csv:
            parser.error("report requires --csv")
        report(args.scratch, data, args.csv)


if __name__ == "__main__":
    main()
