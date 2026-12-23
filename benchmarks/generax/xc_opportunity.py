"""Development-only exact undated DL opportunity integral on tiny fixed trees."""
import argparse
from collections import Counter, defaultdict
import csv
from functools import cache
import hashlib
from itertools import permutations, product
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from typing import NamedTuple

import numpy as np

import conversion_survivors as survivors
from conversion_tree import jc
import trees

PLAN = Path(__file__).with_name("xc_opportunity_20261223.json")
P = json.loads(PLAN.read_bytes())
TIPS = P["tips"]
LOG_Q = math.log1p(-1 / P["mean_length"])
CUTOFF = math.log(P["ratio_cutoff"])
PATTERNS = np.indices((4,) * len(TIPS)).reshape(len(TIPS), -1)
METHODS = ("lca", "expanded", "weighted")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def pin(path):
    path = path.resolve()
    for file, key in [(path, "binary"), (survivors.SUITE, "survivor_suite")]:
        with file.open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == P[key + "_sha256"], key)
    return path


def cases():
    for name, case in P["cases"].items():
        source = survivors.PLAN["cases"][case["source"]] if "source" in case else {}
        yield name, {**source, **case}


def clades(newick):
    tree = trees.parse(newick)
    return tree[0], {i: "".join(sorted(c)) for i, c in trees.leaf_sets(tree)[1].items()}


class Law(NamedTuple):
    log_dl: float
    sets: dict
    inclusion: dict
    share: dict
    lca: set
    expanded: set


def integrate(gene, mapping, duplication, loss, species=P["species"]):
    """Sum DL derivations. Each row carries sum weight, best ordered weight and visits."""
    g, labels = clades(gene)
    s, states = clades(species)
    require(set(labels[0]) == set(TIPS) and len(mapping) == len(TIPS)
            and set(mapping) <= set(states[0]), "bad mapping")
    mapped = dict(zip(TIPS, mapping))
    ps = 1 / (1 + duplication + loss)
    pd, pl = duplication * ps, loss * ps
    require(min(pd, pl) >= 0 and 2 * pd < 1, "require subcritical DL")
    empty = {}
    for i in reversed(range(len(s))):
        children = s[i]["children"]
        b = pl + (ps * math.prod(empty[j] for j in children) if children else 0)
        empty[i] = 2 * b / (1 + math.sqrt(1 - 4 * pd * b))

    @cache
    def paths(u, i):
        # Hidden duplications stay in i and cannot change the set of visits.
        closure = 1 / (1 - 2 * pd * empty[i])
        a, b = g[u]["children"], s[i]["children"]
        edge = labels[u]
        visit = {edge: {i}} if b and u else {}
        rows = []
        if not a and not b and mapped[edge] == states[i]:
            rows.append((closure * ps, ps, {}))
        if a:
            # Both D orders give the same occupancy, but are separate for max.
            choices = [(i, i, pd, 2)] if pd else []
            choices.extend((x, y, ps, 1) for x, y in permutations(b, 2))
            for x, y, p, mult in choices:
                for (w, m, left), (v, n, right) in product(paths(a[0], x), paths(a[1], y)):
                    rows.append((closure * mult * p * w * v, p * m * n, visit | left | right))
        for live, dead in permutations(b, 2):
            p = ps * empty[dead]
            if p:
                for w, m, occ in paths(u, live):
                    full = occ | {edge: occ.get(edge, set()) | {i}} if u else occ
                    rows.append((closure * p * w, p * m, full))
        return rows

    mass = Counter()
    best = 0
    for i in states:
        for w, m, occ in paths(0, i):
            pairs = frozenset((a, b) for a, b in permutations(occ, 2)
                              if set(a).isdisjoint(b) and occ[a] & occ[b])
            mass[pairs] += w
            if m > best:
                best, representative = m, pairs
    paths.cache_clear()
    z = math.fsum(mass.values())
    require(z > 0, "impossible mapped tree")
    law = {k: w / z for k, w in mass.items()}
    inc, share = Counter(), Counter()
    for pairs, prob in law.items():
        for pair in pairs:
            inc[pair] += prob
            share[pair] += prob / len(pairs)
    require(abs(sum(share.values()) + law.get(frozenset(), 0) - 1) < 1e-12, "pair mass")
    lc = {c: min((t for t in states.values() if {mapped[x] for x in c} <= set(t)), key=len)
          for u, c in labels.items() if u and len(c) > 1}
    lca = {(a, b) for a, b in permutations(lc, 2)
           if set(a).isdisjoint(b) and lc[a] == lc[b] and len(lc[a]) > 1}
    # Uniform origin factors cancel against at-least-one ascertainment.
    label = math.prod(math.factorial(n) for n in Counter(mapping).values())
    return Law(math.log(z / label / sum(1-e for e in empty.values())),
               law, inc, share, lca, lca | representative)


def emissions(gene, pair=None):
    """JC pattern log probabilities. Remove old recipient message at its parent."""
    g, labels = clades(gene)
    donor, recipient = pair or (None, None)
    lengths = {labels[u]: node["length"] for u, node in enumerate(g)}

    @cache
    def inside(u):
        children = g[u]["children"]
        if not children:
            return np.eye(4)[PATTERNS[TIPS.index(labels[u])]]
        value = np.ones((PATTERNS.shape[1], 4))
        for v in children:
            c = labels[v]
            if c == recipient:
                continue
            if c == donor:
                r = next(j for j in labels if labels[j] == recipient)
                half = jc(lengths[c] / 2)
                copy = jc(lengths[recipient] / 2 + P["distance"])
                value *= ((inside(v) @ half) * (inside(r) @ copy)) @ half
            else:
                value *= inside(v) @ jc(lengths[c])
        return value

    probs = inside(0).mean(axis=1)
    inside.cache_clear()
    require(abs(probs.sum() - 1) < 1e-12 and probs.min() > 0, "JC normalization")
    return np.log(probs)


@cache
def interval_norm(n):
    return math.log(math.fsum((n-k) * math.exp(LOG_Q*k) for k in range(n)))


def tract(gain):
    # Log interval weight [i,j) is prefix[j] - prefix[i] - log q.
    prefix = np.r_[0., np.cumsum(gain + LOG_Q)]
    ends = prefix[1:] - LOG_Q
    total = np.logaddexp.reduce(ends + np.logaddexp.accumulate(-prefix[:-1]))
    # JC-equivalent columns can differ at roundoff. Break interval ties
    # by earliest end, then earliest start, within 1e-12 of the maximum.
    best = ends - np.minimum.accumulate(prefix[:-1])
    cutoff = best.max() - 1e-12
    j = int(np.argmax(best >= cutoff)) + 1
    i = int(np.argmax(ends[j-1] - prefix[:j] >= cutoff))
    return float(total - interval_norm(len(gain))), (i+1, j), float(gain.sum())


class Result(NamedTuple):
    score: float
    winners: dict
    whole: float


def mix(scans, weights, empty):
    def marginal(k):
        terms = [math.log(w) + scans[p][k] for p, w in weights.items()]
        if empty:
            terms.append(math.log(empty))
        return float(np.logaddexp.reduce(terms))

    contrib = {p: math.log(w) + scans[p][0] for p, w in weights.items()}
    top = max(contrib.values(), default=-math.inf)
    return Result(marginal(0), {p: scans[p][1] for p, v in contrib.items() if top-v <= 1e-9},
                  marginal(2))


def models(gene, mapping):
    laws = {k: integrate(gene, mapping, *dl) for k, dl in P["priors_DL"].items()}
    base = emissions(gene)
    pairs = sorted(set().union(*(m.share.keys() for m in laws.values())))
    return laws, base, {p: emissions(gene, p) - base for p in pairs}


def samples(case, rep):
    rng = np.random.default_rng([P["seed"], case["stream"], rep])
    a = survivors.simulate(rng, case["background"], TIPS, P["columns"])
    graft = survivors.simulate(rng, case["graft"], TIPS, P["columns"])
    lo, hi = P["tract"]
    cut = slice(lo-1, hi)
    d, r = map(TIPS.index, case["terminal"])
    require(case["mapping"][d] == case["mapping"][r], "terminal mapping")
    term = a.copy()
    cdf = jc(P["distance"])[a[d, cut]].cumsum(axis=1)
    term[r, cut] = (rng.random((hi-lo+1, 1)) > cdf[:, :3]).sum(axis=1)
    anc = a.copy()
    anc[:, cut] = graft[:, cut]
    return {"null": a, "terminal": term, "ancestral": anc}


def native(exe, folder, gene, mapping, data, dl, mode):
    d, l = dl
    for name, value in [
        ("s", P["species"]), ("g", gene),
        ("m", "gene\tspecies\n" + "".join(f"{t}\t{x}\n" for t, x in zip(TIPS, mapping))),
        ("r", json.dumps(dict(duplication=d, transfer=0, loss=l))),
        ("a", "".join(f">{t}\n{''.join(survivors.BASES[v])}\n" for t, v in zip(TIPS, data)))
    ]:
        (folder / name).write_text(value)
    args = """evaluate --species-tree s --gene-tree g --mapping m --dtl-parameters r
        --alignment a --datatype dna --model JC --parameter-mode fixed --reconciliation DTLX
        --x-rate fixed:0 --support-draws 0 --root-support off --threads 1 --default-detection 1
        --origin uniform --ascertainment at-least-one --conversion-profile both""".split()
    args += ["--conversion-mean-length", str(P["mean_length"]), "--conversion-distance",
             str(P["distance"]), "--conversion-ancestry", mode]
    x = json.loads(subprocess.check_output([exe, *args], cwd=folder, timeout=P["timeout_seconds"]))
    require(x["scores"]["feasible"] and x["runtime"]["threads"] == 1, "infeasible or threads")
    return x


def evaluate(exe, folder, gene, mapping, data, model, errors):
    laws, base, gains = model
    idx = np.ravel_multi_index(data, (4,) * len(TIPS))
    scans = {p: tract(g[idx]) for p, g in gains.items()}

    def check(name, a, b):
        err = abs(a-b)
        require(err < 1e-8, (name, a, b))
        errors[name] = max(errors[name], err)

    for prior, law in laws.items():
        results = {}
        for mode in METHODS[:2]:
            x = native(exe, folder, gene, mapping, data, P["priors_DL"][prior], mode)
            a = x["ancestral_conversion_profile"]
            t = x["conversion_profile"]["log_likelihood_ratio"]
            if mode == "lca":
                scores, terminal = x["scores"], t
                check("sequence", scores["log_sequence"], float(base[idx].sum()))
                check("DL", scores["log_reconciliation"], law.log_dl)
            else:
                require(scores == x["scores"] and t == terminal, "primary or terminal changed")
            pairs = getattr(law, mode)
            if not pairs:
                require(a["status"] == "no_ancestral_pair", a)
                results[mode] = Result(0., {}, 0.)
                continue
            require(a["status"] == "ok" and a["ordered_pairs"] == len(pairs)
                    and a["added_pairs"] == len(pairs-law.lca), a)
            fit = mix(scans, {p: 1/len(pairs) for p in sorted(pairs)}, 0.)
            score = a["log_likelihood_ratio"]
            check("tract", score, fit.score)
            check("whole", a["log_whole_over_no_c"], fit.whole)
            if score > CUTOFF:
                c = a["candidate"]
                pair = tuple("".join(c[k]) for k in ("donor", "recipient"))
                require(fit.winners.get(pair) == (c["start"], c["end"]), (a, fit))
            results[mode] = fit._replace(score=score)
        results["weighted"] = mix(scans, dict(sorted(law.share.items())), law.sets.get(frozenset(), 0))
        yield prior, results, terminal


def iou(bounds):
    lo, hi = P["tract"]
    a, b = bounds
    overlap = max(0, min(hi, b)-max(lo, a)+1)
    return overlap / (hi-lo+1 + b-a+1 - overlap)


def metric(result, terminal, expanded, target):
    called = result.score > CUTOFF
    wins = result.winners
    direct = called and len(wins) == 1 and target in wins
    local = called and all(iou(x) >= P["iou_cutoff"] for x in wins.values())
    return dict(calls=called, beat_tip=called and result.score > terminal,
                gain=called and expanded.score <= CUTOFF, lost=not called and expanded.score > CUTOFF,
                ties=called and len(wins) > 1, direction=direct, local=local, joint=direct and local)


def rank(positive, control):
    diff = np.subtract.outer(positive, control)
    points = (diff > 0) + .5 * (diff == 0)
    return points.mean(), points.diagonal().mean()


def summarize(name, case, laws, samples_by_arm):
    target = tuple(case["direction"])
    for prior, law in laws.items():
        for method in METHODS:
            weights = law.share if method == "weighted" else getattr(law, method)
            empty = law.sets.get(frozenset(), 0) if method == "weighted" else int(not weights)
            inclusion = law.inclusion[target] if method == "weighted" else int(target in weights)
            share = law.share[target] if method == "weighted" else inclusion / max(1, len(weights))
            cells = samples_by_arm[prior, method]
            if "alias" in case:
                cells["recent_mid"] = cells["ancestral"]
            for kind, rows in cells.items():
                n = len(rows)
                require(n == P["replicates"], "missing background")
                c = int(kind == "ancestral")
                stats = [metric(*row, target) for row in rows]
                counts = {k: sum(r[k] for r in stats) for k in stats[0]}
                if not c:
                    counts.update(direction="", local="", joint="")
                values = [r[0].score for r in rows]
                auc, paired = ("", "") if c else rank([r[0].score for r in cells["ancestral"]], values)
                yield dict(case=name, prior=prior, method=method, condition=kind, c=c, n=n, **counts,
                           pairs=len(weights), empty=empty, inclusion=inclusion, share=share,
                           mean_log_lr=math.fsum(values)/n, auc=auc, paired=paired)


def study(exe):
    errors = Counter()
    start = time.monotonic()
    rows = []
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
        for name, case in cases():
            gene, mapping = case["background"], case["mapping"]
            model = models(gene, mapping)
            cells = defaultdict(lambda: defaultdict(list))
            for rep in range(P["replicates"]):
                for kind, data in samples(case, rep).items():
                    for prior, fits, t in evaluate(exe, Path(temp), gene, mapping, data, model, errors):
                        for method, result in fits.items():
                            cells[prior, method][kind].append((result, t, fits["expanded"]))
            rows.extend(summarize(name, case, model[0], cells))
            print(name, "complete", round(time.monotonic()-start, 2), "s", file=sys.stderr)
    print("Max absolute log errors", dict(errors), file=sys.stderr)
    return rows


def render(rows, out):
    writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: format(x, ".7g") if isinstance(x, float) else x for k, x in row.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aioi", required=True, type=Path)
    render(study(pin(parser.parse_args().aioi)), sys.stdout)
