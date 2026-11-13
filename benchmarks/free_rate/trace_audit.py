"""Extract completion reasons and search work from a finished FreeRate run."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import median


def audit(work, rows):
    output = {}
    for generator in sorted({r["generator"] for r in rows}):
        group = [r for r in rows if r["generator"] == generator]
        output[generator] = {}
        for phase in ("fixed", "search"):
            output[generator][phase] = {}
            for method in ("G4", "R4", "G4+I", "R4+I"):
                reasons, values = Counter(), defaultdict(list)
                for r in group:
                    observed = r[phase][method]
                    folder = work/"runs"/r["family"]/phase/method
                    path = folder/"aioi.run.json"
                    if not path.exists():
                        reasons[observed["status"]] += 1
                        assert observed["status"] != "success"
                        continue
                    d = json.loads(path.read_text())
                    s = d["search"]
                    total = s["evaluations"]+s["final_verification_evaluations"]
                    total += (d["parameter_diagnostics"] or {}).get("diagnostic_evaluations",0)
                    assert total <= 500_000
                    reason = observed["status"]+":"+s["stop_reason"]
                    reasons[reason] += 1
                    values["total_evaluations"].append(total)
                    values["rounds"].append(s["rounds"])
                    values["parameter_trials_last_estimator"].append((d["parameter_diagnostics"] or {}).get("trials",0))
                    if observed["status"] == "success":
                        assert d["status"] == "success" and observed["evaluations"] == total
                        assert abs(d["final_reconciliation_log_difference"]) < 1e-7
                    if phase == "search":
                        trace = [json.loads(x) for x in (folder/"aioi.search.jsonl").read_text().splitlines()]
                        values["accepted_parameter_steps"].append(sum(t["action"]=="parameters" for t in trace))
                output[generator][phase][method] = {
                    "status_reason":dict(reasons),
                    "outputs":len(values["total_evaluations"]),
                    "medians":{k:median(v) for k,v in values.items()},
                }
        history = {}
        for g,r in (("G4","R4"),("G4+I","R4+I")):
            checks = Counter()
            for row in group:
                if any(row["search"][m]["status"] != "success" for m in (g,r)):
                    continue
                checks["completed_pairs"] += 1
                docs = [json.loads((work/"runs"/row["family"]/"search"/m/"aioi.run.json").read_text())
                        ["outputs"]["reconciliation_document"] for m in (g,r)]
                for kind in ("G","H"):
                    def clades(doc):
                        tree=next(t for t in doc["trees"] if t["id"]==kind)
                        nodes={n["id"]:n for n in tree["nodes"]}
                        result=set()
                        def visit(node):
                            n=nodes[node]
                            labels=tuple(sorted(x for c in n["children"] for x in visit(c))) if n["children"] else (n["label"],)
                            result.add(labels)
                            return labels
                        visit(tree["root"])
                        return result
                    checks[kind+"_same_rooted_topology"] += clades(docs[0])==clades(docs[1])
                def events(doc):
                    return Counter(event["type"] for event in doc["reconciliations"][0]["events"])
                checks["same_representative_event_counts"] += events(docs[0])==events(docs[1])
                def reconciliation(doc):
                    return [({k:v for k,v in e.items() if k not in ("id","support")})
                            for e in doc["reconciliations"][0]["events"]]
                checks["same_representative_reconciliation"] += reconciliation(docs[0])==reconciliation(docs[1])
            history[r]=dict(checks)
        output[generator]["representative_history"] = history
    return output


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    rows=[json.loads(x) for x in (args.work/"rows.jsonl").read_text().splitlines()]
    result=audit(args.work,rows)
    args.output.write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    main()
