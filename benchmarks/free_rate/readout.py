"""Audit and visualize the preregistered Gamma/FreeRate comparison."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats
from matplotlib.ticker import MaxNLocator
import numpy as np


GENERATORS = {
    "gamma": "Gamma",
    "free": "FreeRate",
    "free_invariant": "FreeRate + invariant sites",
}
PAIRS = (("G4", "R4"), ("G4+I", "R4+I"))
ORDER = [m for pair in PAIRS for m in pair]
COLORS = {"G4": "#64748b", "G4+I": "#64748b", "R4": "#127e75", "R4+I": "#127e75"}
PARTNER = {m:p for pair in PAIRS for m,p in (pair, pair[::-1])}


def status(row, phase, method):
    return row.get(phase, {}).get(method, {}).get("status", "missing")


def percentile_mean(values, seed=915031303):
    rng = np.random.default_rng(seed)
    if len(values) == 0:
        return None
    indices = rng.integers(len(values), size=(5000, len(values)))
    return {"mean": float(values.mean()), "median": float(np.median(values)),
            "ci95": np.quantile(values[indices].mean(axis=1), [.025, .975]).tolist()}


def f1(counts):
    tp, fp, fn = np.moveaxis(counts, -1, 0)
    denominator = 2*tp + fp + fn
    return np.divide(2*tp, denominator, out=np.full(np.shape(tp), np.nan), where=denominator > 0)


def recall(counts):
    tp, _, fn = np.moveaxis(counts, -1, 0)
    denominator = tp + fn
    return np.divide(tp, denominator, out=np.full(np.shape(tp), np.nan), where=denominator > 0)


def comparison(rows, gamma, free):
    rng = np.random.default_rng(915031303)
    fixed = [r for r in rows if all(status(r,"fixed",m)=="success" for m in (gamma,free))]
    search = [r for r in rows if all(status(r,"search",m)=="success" for m in (gamma,free))]
    delta = np.array([r["fixed"][free]["log_sequence"] - r["fixed"][gamma]["log_sequence"] for r in fixed])
    result = {"scheduled":len(rows), "fixed_pairs": len(fixed), "search_pairs":len(search),
              "fixed_ll":percentile_mean(delta), "fixed_ll_positive":int((delta > 0).sum())}
    for phase in ("fixed","search"):
        result[phase+"_resource_ratios"]={}
        for resource in ("cpu_seconds","wall_seconds","peak_rss_bytes"):
            ratios=[]
            for row in rows:
                a,b=(row.get(phase,{}).get(m,{}).get(resource) for m in (gamma,free))
                if a and b is not None:
                    ratios.append(b/a)
            result[phase+"_resource_ratios"][resource] = median(ratios) if ratios else None
    for key in ("RF", "RF_unrooted", "root_correct"):
        values = np.array([float(r["search"][free][key])-float(r["search"][gamma][key]) for r in search])
        result[key] = percentile_mean(values)
    if search:
        draws = rng.integers(len(search), size=(5000, len(search)))
        no_t = np.array([r.get("transfer")==0 for r in search])
        for event in ("T","D","X"):
            a,b=(np.asarray([r["search"][m][event] for r in search]) for m in (gamma,free))
            boot_a,boot_b=a[draws].sum(axis=1),b[draws].sum(axis=1)
            result[event]={
                "gamma":a.sum(axis=0).tolist(), "free":b.sum(axis=0).tolist(),
            }
            for name, measure in (("f1",f1),("recall",recall)):
                effect=measure(boot_b)-measure(boot_a)
                effect=effect[np.isfinite(effect)]
                result[event][f"delta_{name}_ci95"]=np.quantile(effect,[.025,.975]).tolist() if effect.size else None
            if event=="T":
                delta=(b[no_t,1]>0).astype(float)-(a[no_t,1]>0).astype(float)
                result["negative_family_fpr"] = percentile_mean(delta)
                result["negative_families"] = int(no_t.sum())
    return result


def metrics(rows, method):
    scheduled = len(rows)
    def resources(phase):
        attempts = [r.get(phase,{}).get(method, {}) for r in rows]
        summary = {}
        for key in ("wall_seconds", "cpu_seconds", "peak_rss_bytes"):
            values = [a[key] for a in attempts if key in a]
            summary[key] = median(values) if values else None
        return summary
    complete = [r for r in rows if status(r,"search",method)=="success"]
    negatives = [r for r in rows if r.get("transfer")==0]
    observed = [r for r in negatives if status(r,"search",method)=="success"]
    result = {
        "scheduled":scheduled,
        "search_status":dict(Counter(status(r,"search",method) for r in rows)),
        "fixed_status":dict(Counter(status(r,"fixed",method) for r in rows)),
        "negative_families":[sum(r["search"][method]["T"][1]>0 for r in observed),len(observed),len(negatives)],
        "resources_all_attempts":resources("search"),
        "fixed_resources_all_attempts":resources("fixed"),
    }
    if complete:
        for k in ("RF","RF_unrooted","root_correct"):
            result[k]=float(np.mean([r["search"][method][k] for r in complete]))
        for e in ("T","D","X"):
            tp,fp,fn = np.sum([r["search"][method][e] for r in complete],axis=0).tolist()
            result[e]={"tp":tp,"fp":fp,"fn":fn,
                       "f1":2*tp/(2*tp+fp+fn) if tp+fp+fn else None,
                       "recall":tp/(tp+fn) if tp+fn else None}
        diagnostics=[r["search"][method].get("free_rate_diagnostics") for r in complete]
        if any(diagnostics):
            result["free_rate_diagnostics"]={k:sum(bool(d[k]) for d in diagnostics if d)
                for k in ("near_zero_rate","near_tied_rates","zero_rate_overlaps_invariant_component","boundary_axes")}
    # Report a usable-output endpoint on the entire scheduled cohort as well.
    # A failed or partial run does not deliver a correct root under this policy.
    result["completed_and_correct_root"]=[sum(r["search"][method]["root_correct"] for r in complete),scheduled]
    return result


def readout(rows):
    return {
        f"{generator}_{datatype}": {
            "paired":{r:comparison(group,g,r) for g,r in PAIRS},
            "methods":{m:metrics(group,m) for m in ORDER},
        }
        for generator in GENERATORS
        for datatype in ("all","dna","aa")
        for group in [[r for r in rows if r["generator"]==generator and
                       (datatype=="all" or r["datatype"]==datatype)]]
    }


def save(fig, output):
    for suffix in (".png", ".pdf"):
        fig.savefig(output.with_suffix(suffix), dpi=180, facecolor="white")
    plt.close(fig)


def render(rows, output):
    fig, axes = plt.subplots(2, 3, figsize=(11.8, 6.1), layout="constrained")
    fig.suptitle("FreeRate versus discrete Gamma · ordinary DTLX search", fontsize=15, weight="bold")
    for col,(generator,label) in enumerate(GENERATORS.items()):
        cohort = [r for r in rows if r["generator"] == generator]
        for i,(name,measure) in enumerate((
            ("Normalized rooted RF",lambda a:a.get("RF") if a["status"]=="success" else None),
            ("Wall time (s)",lambda a:a.get("wall_seconds")),
        )):
            ax=axes[i,col]
            whiskers=[]
            labels=[]
            for j,method in enumerate(ORDER):
                data=[measure(r["search"][method]) for r in cohort if method in r.get("search",{})
                      and (i != 0 or status(r,"search",PARTNER[method])=="success")]
                vals=[x for x in data if x is not None]
                labels.append(f"+{method}  ({len(vals)})")
                if vals:
                    b=boxplot_stats(vals,whis=1.5)[0]
                    whiskers.extend([b["whislo"],b["whishi"]])
                    p=ax.bxp([b],positions=[j],orientation="horizontal",widths=.55,
                             showfliers=False,patch_artist=True,manage_ticks=False)
                    p["boxes"][0].set(facecolor=COLORS[method],edgecolor=COLORS[method],alpha=.35)
                    p["medians"][0].set(color=COLORS[method],linewidth=1.6)
            if whiskers:
                lo,hi=min(whiskers),max(whiskers)
                pad=max(.025,.05*(hi-lo))
                ax.set_xlim(max(0,lo-pad),hi+pad)
            ax.set_yticks(range(len(ORDER)),labels)
            ax.set_ylim(len(ORDER)-.5,-.5)
            ax.grid(axis="x",alpha=.19)
            ax.spines[["top","right"]].set_visible(False)
            ax.set_xlabel(name+"  ← lower is better")
            if i==0:
                ax.set_title(label, fontsize=11, weight="bold")
    fig.supxlabel("RF: both models in a pair completed. Wall time: all attempts, including partial and timed-out runs.", fontsize=9)
    save(fig,output)


def render_deltas(result, output):
    fig, axes = plt.subplots(1,3, figsize=(11.5,3.65), layout="constrained")
    fig.suptitle("FreeRate − Gamma · paired ordinary searches", fontsize=15, weight="bold")
    names = ("Rooted RF\n← lower is better", "Root accuracy (pp)\nhigher is better →",
             "Directional transfer F1 (pp)\nhigher is better →")
    for i, (ax, name) in enumerate(zip(axes,names,strict=True)):
        labels = []
        for j,(generator,label) in enumerate(GENERATORS.items()):
            for k,(_,method) in enumerate(PAIRS):
                p=result[f"{generator}_all"]["paired"][method]
                y=2.5*j+k
                labels.append((y,f"{label} · +{method} ({p['search_pairs']})"))
                if not p["search_pairs"]:
                    continue
                if i==0:
                    center,interval=p["RF"]["mean"],p["RF"]["ci95"]
                elif i==1:
                    center,interval=p["root_correct"]["mean"],p["root_correct"]["ci95"]
                else:
                    t=p["T"]
                    center=float(f1(np.array(t["free"]))-f1(np.array(t["gamma"])))
                    interval=t["delta_f1_ci95"]
                if interval is None:
                    continue
                scale=1 if i==0 else 100
                a,b=(v*scale for v in interval)
                color="#127e75" if k==0 else "#7551a4"
                ax.hlines(y,a,b,color=color,linewidth=1.6)
                ax.vlines([a,b],y-.12,y+.12,color=color,linewidth=1.2)
                ax.scatter([center*scale],[y],s=18,color=color,zorder=3)
        ax.axvline(0,color="#606770",linewidth=.85,linestyle=":")
        ax.set_ylim(max(y for y,_ in labels)+.65,-.7)
        ax.set_yticks([y for y,_ in labels], [s if i==0 else "" for _,s in labels])
        ax.set_xlabel(name)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
        ax.grid(axis="x",alpha=.19)
        ax.spines[["top","right","left"]].set_visible(False)
        ax.tick_params(axis="y",length=0)
    fig.supxlabel("Points are paired cohort estimates; lines are family bootstrap 95% intervals.", fontsize=9)
    save(fig,output)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rows",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--allow-incomplete",action="store_true")
    a=p.parse_args()
    rows=[json.loads(line) for line in a.rows.read_text().splitlines()]
    families=[r["family"] for r in rows]
    assert len(families)==len(set(families))
    if not a.allow_incomplete:
        assert Counter(r["generator"] for r in rows)=={k:120 for k in GENERATORS}
        assert all(set(r[phase])==set(ORDER) for r in rows for phase in ("fixed","search"))
    a.output.mkdir(exist_ok=True,parents=True)
    result=readout(rows)
    (a.output/"readout.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    render(rows,a.output/"search-boxplots")
    render_deltas(result,a.output/"paired-accuracy")


if __name__=="__main__":
    main()
