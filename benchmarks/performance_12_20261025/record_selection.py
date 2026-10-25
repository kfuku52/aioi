#!/usr/bin/env python3
"""Record the reviewed three-proposal addition and upstream root-snapshot adoption and its unchanged timing gates."""
import json
from setup import OUT

initial = json.loads((OUT / "initial/summary.json").read_text())
confirmation = json.loads((OUT / "confirmation/summary.json").read_text())
key = lambda r: (r["cell"]["proposal"], r["cell"]["kernel"], tuple(r["cell"]["args"]))
before = {key(r): r for r in initial}
selected = ["p02", "p11", "p12"]

def benefit(row):
    probes = row["probes"]
    saved = probes[row["cell"]["proposal"]]["result"]["allocation_count"] < probes["baseline"]["result"]["allocation_count"]
    return row["improving_pairs"] >= 6 and (row["median_wall_ratio"] <= .95 or (saved and row["median_wall_ratio"] < 1))

assert len(initial) == 37 and len(confirmation) == 31
for proposal in selected:
    rows = [r for r in confirmation if r["cell"]["proposal"] == proposal]
    assert all(r["exact"] and r["median_wall_ratio"] <= 1.03 for r in rows)
    assert any(benefit(r) and benefit(before[key(r)]) for r in rows)

decisions = {
    "p01": ("rejected", "The root arrays are spans; auto copies lightweight views, not heap payloads."),
    "p02": ("adopted", "All three1000-taxon shared-root confirmation models improve7/7; the GTR condition qualifies in both series. One category-sized allocation is added per call; scope is shared-root evaluation only."),
    "p03": ("rejected", "Caching public mutable inside/outside data changes existing update behavior; prepare_mixture also supports callers without those arrays."),
    "p04": ("rejected", "Exact output but representative DNA profile regressions exceed3%, with no repeatable qualifying benefit or allocation saving."),
    "p05": ("rejected", "The AA32-transition probe saves30 new requests, but the DNA control regresses above3% and only5/7 AA wall pairs improve."),
    "p06": ("held", "Public extreme/nonfinite/signed-zero Inside behavior requires another full scan; transfer derivatives can remain nonzero at T=0. Not timed or adopted."),
    "p07": ("held", "Safe token memoization duplicates existing join reuse and adds about62.5MiB at1999 states/4096 entries; a separate budget/ownership design is required."),
    "p08": ("rejected", "Rounded reciprocal multiplication changes returned bits and can change residual acceptance; rejected on the analytical binary64 counterexample before timing."),
    "p09": ("rejected", "Allocation savings are exact, but no condition meets the6/7 benefit gate in both series. The initial128-balanced6/7 improvement becomes5/7 in longer confirmation."),
    "p10": ("upstream", "Fixed two-child snapshots passed the six-cell screening; the same change was independently published in 0ac8c26 before final integration. Preserve upstream implementation; this commit adds only P02/P11/P12."),
    "p11": ("adopted", "Overflow-guarded reserve is limited to no-length binary output. All seven no-length confirmation cells improve7/7; the length control remains within3%. The4053-case verifier passes."),
    "p12": ("adopted", "Private projected/direction/y/hy capacity is reused; callback lifetimes and arithmetic order stay unchanged. Six confirmation cells improve7/7;720 traces and156 interruption/retry cases pass in both builds. Retained scratch can add2n doubles during a gradient."),
}
record = dict(selected=selected, decisions={p: dict(status=s, reason=r) for p,(s,r) in decisions.items()},
              screening_base="2814e623f442e142275b6ba9ccd88cc2b7c87614",
              publication_base=json.loads((OUT / "publication-base.json").read_text())["sha"],
              combined_validation_required=True)
path = OUT / "selection.json"
assert not path.exists()
path.write_text(json.dumps(record, indent=2)+"\n")
print(json.dumps(dict(selected=selected, initial_cells=len(initial), confirmation_cells=len(confirmation))))
