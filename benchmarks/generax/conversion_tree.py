"""Development-only exhaustive comparison of the terminal C overlay and DTLX.

The native CLI profiles reconciliation and decodes X1 on all rooted
candidates. Exhaustive JC pruning, C marginalization and forward X1 history
averages are independently calculated and checked against that executable.
"""

import argparse
import csv
import functools
import hashlib
import itertools
import json
import math
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import trees

SUITE = Path(__file__).with_name("conversion_tree_20261223.json")
CFG = json.loads(SUITE.read_bytes())
TIPS = "abcdef"
BASES = np.array(list("ACGT"))


@functools.cache
def shapes(labels):
    if len(labels) == 1:
        return [labels]
    rest = labels[1:]
    result = []
    for n in range(len(rest)):
        for subset in itertools.combinations(rest, n):
            left = labels[0] + "".join(subset)
            right = "".join(x for x in rest if x not in subset)
            result.extend(itertools.product(shapes(left), shapes(right)))
    return result


def newick(t):
    # Suppress the artificial degree-two root in the reversible sequence
    # model. All rootings of the same unrooted tree have identical lengths.
    edge = CFG["terminal"] if any(isinstance(x, str) for x in t) else CFG["internal"]

    def emit(u, half=False):
        leaf = isinstance(u, str)
        label = u if leaf else "(" + ",".join(map(emit, u)) + ")"
        length = edge / 2 if half else CFG["terminal" if leaf else "internal"]
        return f"{label}:{length}"

    return f"({emit(t[0], True)},{emit(t[1], True)});"


ROOTS = shapes(TIPS)
assert len(ROOTS) == 945
NEWICKS = [newick(t) for t in ROOTS]
TREES = [trees.parse(s) for s in NEWICKS]
SPLITS = [frozenset(trees.summary(t)[2]) for t in TREES]
UNROOTED = list(dict.fromkeys(SPLITS))
assert len(UNROOTED) == 105
GROUPS = [[i for i, s in enumerate(SPLITS) if s == k] for k in UNROOTED]
assert all(len(x) == 9 for x in GROUPS)


def pairs(mapping):
    return [(i, j) for i in range(6) for j in range(6) if i != j and mapping[i] == mapping[j]]


def native(exe, mapping, index, eta, seq=None, extra=(), command="evaluate"):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "s").write_text(CFG["species_tree"] + "\n")
        (p / "g").write_text(NEWICKS[index] + "\n")
        (p / "m").write_text("gene\tspecies\n" + "".join(f"{x}\t{y}\n" for x, y in zip(TIPS, mapping)))
        (p / "r").write_text(json.dumps(CFG["rates"]))
        data = ["ACGT"] * 6 if seq is None else ["".join(BASES[r]) for r in seq]
        (p / "a").write_text("".join(f">{x}\n{v}\n" for x, v in zip(TIPS, data)))
        cmd = [exe] + [
            command,
            "--species-tree",
            "s",
            "--gene-tree",
            "g",
            "--mapping",
            "m",
            "--dtl-parameters",
            "r",
            "--datatype",
            "dna",
            "--alignment",
            "a",
            "--model",
            "JC",
            "--reconciliation",
            "DTLX",
            "--parameter-mode",
            "fixed",
            "--root-support",
            "off",
            "--x-rate",
        ]
        if seq is not None:
            cmd += [
                f"fixed:{eta}",
                "--conversion-profile",
                "on",
                "--support-draws",
                "0",
                "--conversion-distance",
                str(CFG["copy_distance"]),
                "--conversion-mean-length",
                str(CFG["copy_mean_length"]),
            ]
        elif eta is None:
            cmd += ["fixed:0", "--support-draws", "0", "--x-scope-profile", "on"]
        else:
            cmd += [
                f"fixed:{eta}",
                "--support-draws",
                str(CFG["support_draws"]),
                "--support-seed",
                str(CFG["seed"] + index),
                "--support-roots",
                "fixed",
                "--traceback-mode",
                "viterbi_derivation",
            ]
        return json.loads(subprocess.check_output([*cmd, *extra], cwd=p, timeout=60))


def catalog_one(args):
    exe, mapping, i = args
    j = native(exe, mapping, i, None)
    fit = j["x1_scope_profile"]
    eta = fit["eta_shared"] or 0.0
    assert abs(j["scores"]["log_reconciliation"] - fit["log_no_x"]) < 1e-8
    k = native(exe, mapping, i, eta)
    assert abs(k["scores"]["log_reconciliation"] - fit["log_shared"]) < 1e-8
    out = k["outputs"]
    v = out["observable_event_support"]
    assert v["draws_completed"] == CFG["support_draws"] and v["threshold"] == 0.35
    calls = [["".join(x) for x in c["feature"][1:]] for c in v["calls"] if c["feature"][0] == "X"]
    return {
        "eta": eta,
        "base": fit["log_no_x"],
        "rec": fit["log_shared"],
        "latent": out["latent_tree"],
        "rep": len(out["reconciliation_document"]["transformations"][0]["blocks"]),
        "calls": calls,
        "sampled": v["sample_mean_counts"]["X"],
    }


def provenance(exe):
    return {
        "exe": hashlib.sha256(exe.read_bytes()).hexdigest(),
        "suite": hashlib.sha256(SUITE.read_bytes()).hexdigest(),
    }


def catalog(exe, path, workers):
    path.mkdir()
    with ThreadPoolExecutor(workers) as pool:
        for mapping in CFG["mappings"]:
            values = list(pool.map(catalog_one, [(exe, mapping, i) for i in range(len(ROOTS))]))
            (path / (mapping + ".json")).write_text(json.dumps(values))
            print(mapping, len(values), flush=True)
    (path / "manifest.json").write_text(json.dumps(provenance(exe)))


def leaves(t):
    return t if isinstance(t, str) else "".join(sorted(leaves(t[0]) + leaves(t[1])))


def join(a, b):
    return (a, b) if min(leaves(a)) < min(leaves(b)) else (b, a)


# Enumerate all forward X1 histories for each latent tree. Grouping by the
# resulting G gives an exact independent conditional mean number of blocks.
@functools.cache
def histories(t):
    if isinstance(t, str):
        return [(t, (), 0, 1.0)]
    children = [i for i in (0, 1) if isinstance(t[i], tuple)]
    result = []
    for (a, x, m, p), (b, y, n, q) in itertools.product(*map(histories, t)):
        result.append((join(a, b), x + y, m + n + bool(children), p * q))
    for i in children:
        for first, second in (t[i], t[i][::-1]):
            for (a, x, m, p), (b, y, n, q), (c, z, o, r) in itertools.product(
                histories(first), histories(second), histories(t[1 - i])
            ):
                feature = (leaves(t), leaves(t[i]), leaves((a, c)), leaves(b))
                result.append(
                    (
                        join(join(a, c), b),
                        (feature,) + x + y + z,
                        m + n + o,
                        p * q * r / (2 * len(children)),
                    )
                )
    return result


def distribution(catalog):
    ids = {t: i for i, t in enumerate(ROOTS)}
    forward = []
    summed = np.zeros((945, 2))
    for i, t in enumerate(ROOTS):
        base = math.exp(catalog[i]["base"])
        total = 0.0
        for tree, events, m, coefficient in histories(t):
            j = ids[tree]
            k = len(events)
            eta = catalog[j]["eta"]
            p = base * coefficient * eta**k * (1 - eta) ** m
            summed[j, 0] += p
            summed[j, 1] += p * k
            forward.append((i, j, events, m, base * coefficient))
            total += coefficient * 0.4**k * 0.6**m
        assert abs(total - 1) < 1e-12
    for j, row in enumerate(catalog):
        total, x = summed[j]
        assert abs(math.log(total) - row["rec"]) < 1e-8
        row["mean"] = x / total
        row["h_splits"] = frozenset(trees.summary(trees.parse(row["latent"]))[2])
    return forward


def jc(d):
    stay = math.exp(-4 * d / 3)
    return stay * np.eye(4) + (1 - stay) / 4


def pattern_tables():
    # All 4^6 unambiguous patterns. With reversible JC and a common edge
    # length convention, rooting does not affect the sequence/C likelihood.
    patterns = np.indices((4,) * 6).reshape(6, -1)
    masks = np.eye(4)[patterns]

    @functools.cache
    def message(t, d):
        if isinstance(t, str):
            v = masks[TIPS.index(t)]
        else:
            v = np.prod(
                [message(c, CFG["terminal" if isinstance(c, str) else "internal"]) for c in t],
                axis=0,
            )
        return v @ jc(d).T

    prob = []
    for group in GROUPS:
        t = ROOTS[group[0]]
        d = CFG["terminal"] if any(isinstance(c, str) for c in t) else CFG["internal"]
        prob.append((message(t[0], d / 2) * message(t[1], d / 2)).mean(axis=1))
    p = np.stack(prob)
    assert np.max(np.abs(p.sum(axis=1) - 1)) < 1e-10
    logp = np.log(p)
    leave = []
    for i in range(6):
        part = p.reshape((len(p),) + (4,) * 6)
        without = part.sum(axis=i + 1, keepdims=True)
        leave.append(np.log(without / part).reshape(p.shape))
    return logp, np.stack(leave), patterns


def sequence_scores(mapping, seq, logp, leave):
    codes = (4 ** np.arange(5, -1, -1)) @ seq
    bg = logp[:, codes].sum(axis=1)
    # For each possible end, sum over starts by a cumulative sum of
    # reciprocal prefix products, in log space. This differs from the
    # CLI implementation's forward extension recursion.
    ls = seq.shape[1]
    lq = math.log1p(-1 / CFG["copy_mean_length"])
    normalizer = math.log(sum((ls - i) * math.exp(i * lq) for i in range(ls)))
    eligible = pairs(mapping)
    copy = np.log(jc(CFG["copy_distance"]))
    emissions = np.ascontiguousarray(leave[:, :, codes])
    mass = np.full(len(bg), -np.inf)
    for d, r in eligible:
        gains = emissions[r] + copy[seq[d], seq[r]]
        prefix = np.cumsum(gains + lq, axis=1)
        starts = np.empty_like(prefix)
        starts[:, 0] = 0.0
        starts[:, 1:] = -prefix[:, :-1]
        ends = prefix + np.logaddexp.accumulate(starts, axis=1) - lq
        peak = ends.max(axis=1)
        mass = np.logaddexp(mass, peak + np.log(np.exp(ends - peak[:, None]).sum(axis=1)))
    return bg, mass - normalizer - math.log(len(eligible))


def variable_sequence(tree, seed):
    """Generate from the root, varying lengths on each edge independently."""
    nodes, root = tree
    rng = np.random.default_rng(seed)
    seq = np.empty((6, CFG["columns"]), dtype=int)

    def visit(i, parent):
        node = nodes[i]
        states = parent
        if i != root:
            d = node["length"] * rng.choice(CFG["stress"]["length_multipliers"])
            probs = jc(d)[parent]
            states = (rng.random((seq.shape[1], 1)) > probs.cumsum(axis=1)[:, :3]).sum(axis=1)
        if not node["children"]:
            seq[TIPS.index(node["label"])] = states
        for child in node["children"]:
            visit(child, states)

    visit(root, rng.integers(4, size=seq.shape[1]))
    return seq


def make_trial(exe, group, flag, tables, cat, distribution_table, stress):
    mapping = CFG["mappings"][group]
    eta = CFG["eta"][flag]
    logp, leave, patterns = tables
    rooted = [max(ids, key=lambda i: cat[i]["rec"]) for ids in GROUPS]
    rec = np.array([cat[i]["rec"] for i in rooted])
    # Sample a JC pattern from its enumerated probability table.
    cdf = np.exp(logp).cumsum(axis=1)
    cdf[:, -1] = 1
    unrooted = {s: i for i, s in enumerate(UNROOTED)}
    eligible = pairs(mapping)
    weights = np.array([p * eta ** len(x) * (1 - eta) ** m for h, g, x, m, p in distribution_table])
    cumulative = np.cumsum(weights / weights.sum())
    cumulative[-1] = 1

    def trial(rep):
        rng = np.random.default_rng([CFG["seed"], group, flag, rep])
        h, g, events, _, _ = distribution_table[np.searchsorted(cumulative, rng.random(), side="right")]
        n = CFG["columns"]
        seq = patterns[
            :,
            np.searchsorted(cdf[unrooted[SPLITS[g]]], rng.random(n), side="right"),
        ]
        donor, recipient = eligible[rng.integers(len(eligible))]
        start = rng.integers(n - max(CFG["tract_lengths"]) + 1)
        distance = CFG["copy_distance"]
        if stress:
            seq = variable_sequence(TREES[g], [CFG["seed"], group, flag, rep, 1])
            distance = CFG["stress"]["true_copy_distance"]
        probs = jc(distance)[seq[donor]]
        copied = (rng.random((n, 1)) > np.cumsum(probs, axis=1)[:, :3]).sum(axis=1)
        rows = []
        for length in CFG["tract_lengths"]:
            data = seq.copy()
            data[recipient, start : start + length] = copied[start : start + length]
            bg, delta = sequence_scores(mapping, data, logp, leave)
            checked = set()
            for pi in CFG["copy_mixture"]:
                mixture = np.logaddexp(math.log(1 - pi), math.log(pi) + delta) if pi else 0.0
                score = rec + bg + mixture
                # Resolve exact or numerical ties by fixed enumeration order.
                idx = int(np.flatnonzero(score >= score.max() - 1e-9)[0])
                win = rooted[idx]
                fit = cat[win]
                if rep < 2:
                    for test in (win, g, 0, 944):
                        if test in checked:
                            continue
                        checked.add(test)
                        z = native(exe, mapping, test, cat[test]["eta"], data)
                        u = unrooted[SPLITS[test]]
                        assert abs(z["scores"]["log_sequence"] - bg[u]) < 1e-7
                        assert abs(z["conversion_profile"]["log_likelihood_ratio"] - delta[u]) < 1e-7
                calls = {tuple(event) for event in fit["calls"]}
                rows.append(
                    {
                        "mapping": mapping,
                        "eta": eta,
                        "rep": rep,
                        "length": length,
                        "prior": pi,
                        "true_H": h,
                        "true_G": g,
                        "true_X": len(events),
                        "winner": win,
                        "RF": len(SPLITS[g] ^ SPLITS[win]),
                        "latent_RF": len(SPLITS[h] ^ fit["h_splits"]),
                        "mean_X": fit["mean"],
                        "representative_X": fit["rep"],
                        "calls": len(calls),
                        "false_calls": len(calls - set(events)),
                        "correct_calls": len(calls & set(events)),
                        "estimate": fit["eta"],
                        "joint": score[idx],
                        "copy_log_ratio": delta[idx],
                    }
                )
        return rows

    return trial


def simulate(exe, path, workers, stress):
    tables = pattern_tables()
    out = path / ("stress.csv" if stress else "draws.csv")
    with out.open("x", newline="") as f, ThreadPoolExecutor(workers) as pool:
        writer = None
        for group, mapping in enumerate(CFG["mappings"]):
            cat = json.loads((path / (mapping + ".json")).read_bytes())
            distribution_table = distribution(cat)
            rms = math.sqrt(np.mean([(v["mean"] - v["sampled"]) ** 2 for v in cat]))
            print(mapping, "X draw RMS vs exact", rms, flush=True)
            for flag, eta in enumerate(CFG["eta"]):
                trial = make_trial(exe, group, flag, tables, cat, distribution_table, stress)
                for rows in pool.map(trial, range(CFG["replicates"])):
                    if writer is None:
                        writer = csv.DictWriter(f, fieldnames=rows[0])
                        writer.writeheader()
                    writer.writerows(rows)
                f.flush()
                print(mapping, eta, flush=True)


def report(path, stress):
    """Stratified paired bootstrap. Resample families, never the two arms separately."""
    with (path / ("stress.csv" if stress else "draws.csv")).open() as f:
        rows = list(csv.DictReader(f))
    n = CFG["replicates"]
    assert len(rows) == n * len(CFG["mappings"]) * len(CFG["eta"]) * len(CFG["tract_lengths"]) * len(
        CFG["copy_mixture"]
    )
    index = {
        (
            r["mapping"],
            float(r["eta"]),
            int(r["length"]),
            int(r["rep"]),
            float(r["prior"]),
        ): r
        for r in rows
    }
    assert len(index) == len(rows)
    catalogs = {m: json.loads((path / (m + ".json")).read_bytes()) for m in CFG["mappings"]}
    for cat in catalogs.values():
        distribution(cat)
    truth = {k: tuple(r[t] for t in ("true_H", "true_G", "true_X")) for k, r in index.items()}
    for key, v in truth.items():
        m, e, _l, r, _p = key
        assert truth[m, e, 0, r, 0] == v
        if not e:
            assert v[0] == v[1] and int(v[2]) == 0
    fields = [
        "RF",
        "latent_RF",
        "mean_X",
        "representative_X",
        "false_calls",
        "correct_calls",
        "any_false",
        "exact",
        "abs_X_error",
    ]
    summaries = []
    for name, maps in [(m, [m]) for m in CFG["mappings"]] + [
        ("multi", CFG["mappings"][1:]),
        ("all", CFG["mappings"]),
    ]:
        rng = np.random.default_rng(CFG["seed"])
        weights = rng.multinomial(n, [1 / n] * n, size=(CFG["bootstrap_draws"], len(maps)))
        weights = weights.reshape(len(weights), -1).astype(float) / (n * len(maps))
        for eta, length, pi in itertools.product(CFG["eta"], CFG["tract_lengths"], CFG["copy_mixture"][1:]):
            a, b = ([index[m, eta, length, i, prob] for m in maps for i in range(n)] for prob in (0, pi))

            def metrics(r):
                z = [float(r[k]) for k in fields[:6]]
                return z + [z[4] > 0, z[0] == 0, abs(z[2] - float(r["true_X"]))]

            u = np.array(list(map(metrics, a)))
            v = np.array(list(map(metrics, b)))
            delta = v - u
            lo, hi = np.quantile(weights @ delta, [0.025, 0.975], axis=0)
            fixed = [catalogs[r["mapping"]][int(r["true_G"])]["mean"] for r in a]
            result = {
                "stratum": name,
                "eta": eta,
                "length": length,
                "prior": pi,
                "n": len(a),
                "true_X": np.mean([int(r["true_X"]) for r in a]),
                "true_G_mean_X": np.mean(fixed),
                "better": sum(delta[:, 0] < 0),
                "worse": sum(delta[:, 0] > 0),
            }
            for i, k in enumerate(fields):
                for tag, z in [
                    ("base", u[:, i].mean()),
                    ("C", v[:, i].mean()),
                    ("delta", delta[:, i].mean()),
                    ("lo", lo[i]),
                    ("hi", hi[i]),
                ]:
                    result[k + "_" + tag] = z
            summaries.append(result)
    with (path / ("stress_summary.csv" if stress else "summary.csv")).open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=summaries[0])
        writer.writeheader()
        writer.writerows(summaries)
    print("paired comparisons", len(summaries), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aioi", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("phase", choices=["catalog", "simulate", "report", "stress", "stress-report"])
    args = parser.parse_args()
    exe = args.aioi.resolve()
    path = args.directory
    if args.phase == "catalog":
        catalog(exe, path, args.workers)
        return
    assert json.loads((path / "manifest.json").read_text()) == provenance(exe)
    if args.phase in ("simulate", "stress"):
        simulate(exe, path, args.workers, args.phase == "stress")
    else:
        report(path, args.phase == "stress-report")


if __name__ == "__main__":
    main()
