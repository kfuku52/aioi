"""Read an aioi conditional run and report event presence and direction."""
import argparse
from collections import Counter
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="aioi .run.json with --event-inference conditional")
    parser.add_argument("--existence", type=float, required=True)
    parser.add_argument("--direction", type=float, required=True)
    args = parser.parse_args()
    if not (0 <= args.existence <= 1 and 0 <= args.direction <= 1):
        parser.error("Both thresholds must be between 0 and 1")
    run = json.loads(args.run.read_text())
    post = run.get("event_inference")
    if run["status"] != "success" or not post or post["mode"] != "conditional":
        parser.error("A successful conditional event inference run is required")
    split_counts = post.get("transfer_split_supports")
    if split_counts is None:
        parser.error("This run predates transfer split support output")
    by_split = {}
    for item in post["supports"]:
        feature = item["feature"]
        if feature[0] == "T2" and item["count"] > 0:
            left, right, donor, recipient = map(tuple, feature[1:])
            split = tuple(sorted((left, right)))
            by_split.setdefault(split, Counter())[(right, donor, recipient)] += item["count"]

    records = []
    for row in split_counts:
        daughters = tuple(map(tuple, row["daughters"]))
        votes = by_split.pop(daughters)
        count = row["transfer_draws"]
        if sum(votes.values()) != count or sum(row[k] for k in (
                "transfer_draws", "duplication_draws", "speciation_draws", "absent_draws")) != post["draws"]:
            raise ValueError("Split and directed T2 counts disagree")
        choices = sorted(votes.items(), key=lambda item: (-item[1], item[0]))
        existence = count / post["draws"]
        direction = choices[0][1] / count
        unique = len(choices) == 1 or choices[0][1] > choices[1][1]
        state = "review" if existence < args.existence else "direction_unresolved"
        if existence >= args.existence and direction >= args.direction and unique:
            state = "directed_transfer"
        records.append(row | {"existence_support": existence, "status": state, "directions": [
            {"recipient_genes": genes, "donor": donor, "recipient": recipient, "count": hits,
             "conditional_support": hits / count}
            for (genes, donor, recipient), hits in choices]})
    if by_split:
        raise ValueError("Directed T2 without a corresponding split")
    print(json.dumps({"draws": post["draws"], "thresholds": {"existence": args.existence, "direction": args.direction},
                      "transfers": records}, indent=2))


if __name__ == "__main__":
    main()
