"""Count exact changes in unrooted quartets between two fits against a reference."""
import argparse
import itertools
import json
import math
from pathlib import Path

import dendropy


def load_tree(path):
    tree = dendropy.Tree.get(path=str(path), schema="newick", rooting="force-unrooted",
                             preserve_underscores=True)
    neighbors = {node: [] for node in tree.preorder_node_iter()}
    leaves = {}
    for node in neighbors:
        if node.is_leaf():
            if node.taxon is None or not node.taxon.label:
                raise ValueError(f"Unlabelled tip in {path}")
            label = node.taxon.label
            if label in leaves:
                raise ValueError(f"Duplicate tip {label!r} in {path}")
            leaves[label] = node
        if node.parent_node is not None:
            neighbors[node].append(node.parent_node)
            neighbors[node.parent_node].append(node)
    # A Newick root on an edge has degree two in the unrooted graph.
    root = tree.seed_node
    if len(neighbors[root]) == 2:
        left, right = neighbors.pop(root)
        neighbors[left].remove(root)
        neighbors[right].remove(root)
        neighbors[left].append(right)
        neighbors[right].append(left)
    tip_nodes = set(leaves.values())
    if len(leaves) < 4 or any(len(edges) != (1 if node in tip_nodes else 3)
                              for node, edges in neighbors.items()):
        raise ValueError(f"Expected a binary tree with at least four tips in {path}")
    return neighbors, leaves


def count_changes(reference, control, candidate):
    trees = [load_tree(path) for path in (reference, control, candidate)]
    labels = sorted(trees[0][1])
    if any(set(leaves) != set(labels) for _, leaves in trees[1:]):
        raise ValueError("The three trees must have the same tip labels")
    tip_count = len(labels)
    weights = [1] * tip_count
    children = {}
    signatures = {}

    def join(left, right):
        edge = tuple(sorted((left, right)))
        if edge not in signatures:
            key = len(weights)
            signatures[edge] = key
            children[key] = edge
            weights.append(weights[left] + weights[right])
        return signatures[edge]

    roots = []
    node_sets = []
    for neighbors, leaves in trees:
        # Orient all trees at the same tip so identical pendant subtrees get
        # identical signatures regardless of Newick root and child order.
        anchor = leaves[labels[0]]
        neighbor = neighbors[anchor][0]
        pending = [(neighbor, anchor)]
        order = []
        while pending:
            node, parent = pending.pop()
            order.append((node, parent))
            pending.extend((child, node) for child in neighbors[node] if child != parent)
        nodes = {leaves[label]: index for index, label in enumerate(labels)}
        for node, parent in reversed(order):
            if node not in nodes:
                nodes[node] = join(*(nodes[c] for c in neighbors[node] if c != parent))
        root = join(nodes[anchor], nodes[neighbor])
        roots.append(root)
        node_sets.append(set(nodes.values()) | {root})

    common = set.intersection(*node_sets)
    representatives = []
    pending = [roots[0]]
    while pending:
        node = pending.pop()
        if node in common:
            representatives.append(node)
        else:
            pending.extend(children[node])

    def distances(root):
        neighbors = {root: []}
        pending = [root]
        while pending:
            node = pending.pop()
            if node not in common:
                for child in children[node]:
                    neighbors[node].append(child)
                    neighbors[child] = [node]
                    pending.append(child)
        result = []
        for start in representatives:
            depth = {start: 0}
            pending = [start]
            while pending:
                node = pending.pop()
                for neighbor in neighbors[node]:
                    if neighbor not in depth:
                        depth[neighbor] = depth[node] + 1
                        pending.append(neighbor)
            result.append([depth[node] for node in representatives])
        return result

    matrices = [distances(root) for root in roots]
    sizes = [weights[node] for node in representatives]
    assert sum(sizes) == tip_count
    corrected = lost = switched = previous_errors = current_errors = 0
    for a, b, c, d in itertools.combinations(range(len(sizes)), 4):
        # A quartet with two or more tips inside a common pendant subtree
        # agrees across all three trees. Every remaining choice of one actual
        # tip per representative has the same four-point split.
        splits = []
        for matrix in matrices:
            ab = matrix[a][b] + matrix[c][d]
            ac = matrix[a][c] + matrix[b][d]
            ad = matrix[a][d] + matrix[b][c]
            if ab < ac and ab < ad:
                splits.append(0)
            elif ac < ad:
                splits.append(1)
            else:
                splits.append(2)
        gold, before, after = splits
        weight = sizes[a] * sizes[b] * sizes[c] * sizes[d]
        if before != gold:
            previous_errors += weight
            if after == gold:
                corrected += weight
        if after != gold:
            current_errors += weight
            if before == gold:
                lost += weight
            elif before != after:
                switched += weight
    return dict(tips=tip_count, total=math.comb(tip_count, 4),
                groups=len(sizes), enumerated_representatives=math.comb(len(sizes), 4),
                control_errors=previous_errors, candidate_errors=current_errors,
                corrected=corrected, lost=lost, both_wrong_switched=switched,
                candidate_control_distance=corrected + lost + switched)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "control", "candidate"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(count_changes(args.reference, args.control, args.candidate), indent=2))


if __name__ == "__main__":
    main()
