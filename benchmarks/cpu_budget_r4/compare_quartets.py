"""Count exact changes in unrooted quartets between two fits against a reference."""
import argparse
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
    corrected = lost = switched = both_wrong = 0
    group_count = len(sizes)
    # The sum of weights in a set is the popcount of each binary digit of
    # the weights, scaled by that digit. All arithmetic stays integral.
    weight_masks = []
    for bit in range(max(sizes).bit_length()):
        mask = sum(1 << group for group, size in enumerate(sizes) if size & (1 << bit))
        if mask:
            weight_masks.append((1 << bit, mask))

    # The benchmark supports Python 3.9 as well as versions with int.bit_count.
    count_bits = getattr(int, "bit_count", lambda value: bin(value).count("1"))

    def weight(groups):
        if not groups:
            return 0
        return sum(value * count_bits(mask & groups) for value, mask in weight_masks)

    def partitions(matrix, a, b):
        # For fixed a,b, compare dist(a,c)-dist(b,c) against the same
        # difference for d. Equality resolves ab|cd, either strict order
        # gives one of the other resolutions (the four-point condition).
        differences = [matrix[a][c] - matrix[b][c] for c in range(b + 1, group_count)]
        equal = {}
        for c, diff in enumerate(differences, start=b + 1):
            equal[diff] = equal.get(diff, 0) | (1 << c)
        lower = 0
        by_difference = {}
        for diff, tied in sorted(equal.items()):
            by_difference[diff] = (lower, tied, ~(lower | tied))
            lower |= tied
        return [by_difference[diff] for diff in differences]

    def matching(first, second):
        return (first[0] & second[0]) | (first[1] & second[1]) | (first[2] & second[2])

    all_groups = (1 << group_count) - 1
    for a in range(group_count - 3):
        for b in range(a + 1, group_count - 2):
            gold, old, new = (partitions(matrix, a, b) for matrix in matrices)
            for idx, c in enumerate(range(b + 1, group_count - 1)):
                later = all_groups ^ ((1 << (c + 1)) - 1)
                old_errors = later & ~matching(gold[idx], old[idx])
                new_errors = later & ~matching(gold[idx], new[idx])
                wrong_in_both = old_errors & new_errors
                prefix_weight = sizes[a] * sizes[b] * sizes[c]
                corrected += prefix_weight * weight(old_errors & ~new_errors)
                lost += prefix_weight * weight(new_errors & ~old_errors)
                both_wrong += prefix_weight * weight(wrong_in_both)
                switched += prefix_weight * weight(wrong_in_both & ~matching(old[idx], new[idx]))
    previous_errors = corrected + both_wrong
    current_errors = lost + both_wrong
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
