"""Build the independent 10,000-tip, heterogeneous and missing-data control."""
import argparse
import json
from pathlib import Path
import random
import sys

import dendropy

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "benchmarks/cpu_budget_r4"))
from run import digest, generate, MODELS


def prepare(directory, datatype, scenario="tip"):
    sequence_seed, topology_seed, cut_sizes = {
        "tip": (43721, 57233, (1, 2, 4)),
        "clade": (19373, 21467, (2, 5, 9)),
    }[scenario]
    inputs = generate(directory, 1000, 10000, datatype)
    _, alphabet, length = MODELS[datatype]
    rng = random.Random(sequence_seed)
    probabilities = [.012, .04, .08, .17] * (length // 4)
    rng.shuffle(probabilities)
    sequences = {}

    def grow(start, end, sequence):
        if end - start == 1:
            sequences[start] = "".join("?" if rng.random() < .01 else c for c in sequence)
            return f"g{start:05d}:.08"
        middle = (start + end) // 2
        children = []
        for lo, hi in [(start, middle), (middle, end)]:
            child = "".join(rng.choice(alphabet.replace(c, "")) if rng.random() < prob else c
                            for c, prob in zip(sequence, probabilities))
            children.append(grow(lo, hi, child))
        return "(" + ",".join(children) + "):.08"

    truth = grow(0, 10000, "".join(rng.choices(alphabet, k=length))).removesuffix(":.08") + ";\n"
    (directory / "truth.nwk").write_text(truth)
    inputs["alignment"].write_text("".join(f">g{i:05d}\n{sequences[i]}\n" for i in range(10000)))
    tree = dendropy.Tree.get(data=truth, schema="newick", rooting="force-rooted")
    nodes = list(tree.postorder_node_iter())
    sizes = {}
    for node in nodes:
        sizes[node] = 1 if node.is_leaf() else sum(sizes[c] for c in node.child_node_iter())
    edits = []
    rng = random.Random(topology_seed)
    for size in cut_sizes:
        eligible = [n for n in nodes if sizes[n] == size and n.parent_node and n.parent_node.parent_node]
        cut = rng.choice(eligible)
        subtree = set(cut.preorder_iter())
        target = rng.choice([n for n in nodes if n.is_leaf() and n not in subtree and n.parent_node is not cut.parent_node])
        parent, grandparent, sibling = cut.parent_node, cut.parent_node.parent_node, cut.sister_nodes()[0]
        edits.append(([n.taxon.label for n in cut.leaf_iter()], target.taxon.label))
        grandparent.remove_child(parent)
        parent.remove_child(sibling)
        sibling.edge_length += parent.edge_length
        grandparent.add_child(sibling)
        destination = target.parent_node
        destination.remove_child(target)
        target.edge_length *= .5
        parent.edge_length = target.edge_length
        destination.add_child(parent)
        parent.add_child(target)
    tree.write(path=str(inputs["gene-tree"]), schema="newick", suppress_rooting=True)
    manifest = dict(inputs={k: digest(v) for k, v in inputs.items()}, truth=digest(directory/"truth.nwk"), edits=edits)
    (directory / "inputs.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--scenario", choices=("tip", "clade"), default="tip")
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=False)
    for datatype in MODELS:
        prepare(args.directory / datatype, datatype, args.scenario)
