"""Exact RF and reproducible quartet subsampling without all-pairs storage."""
import math
import random

from trees import metrics as exact_metrics


class _IndexedTree:
    """Bitset clades and binary-lifting topological distances, owned per tree."""
    def __init__(self, tree, labels):
        nodes, root = tree
        count = len(nodes)
        positions = {label: i for i, label in enumerate(labels)}
        self.tips = {}
        self.depth = [0] * count
        parent = [root] * count
        order = []
        pending = [root]
        while pending:
            node_id = pending.pop()
            order.append(node_id)
            children = nodes[node_id]['children']
            assert len(children) in (0, 2)
            for child in children:
                parent[child] = node_id
                self.depth[child] = self.depth[node_id] + 1
                pending.append(child)
        assert len(order) == count
        masks = [0] * count
        for node_id in reversed(order):
            node = nodes[node_id]
            if not node['children']:
                label = node['label']
                assert label not in self.tips
                self.tips[label] = node_id
                masks[node_id] = 1 << positions[label]
            else:
                masks[node_id] = masks[node['children'][0]] | masks[node['children'][1]]
        assert len(self.tips) == len(labels)
        all_labels = (1 << len(labels)) - 1
        assert masks[root] == all_labels and len(nodes[root]['children']) == 2
        self.rooted = {mask for mask in masks if 1 < mask.bit_count() < len(labels)}
        # trees.canonical_split compares sorted label tuples lexicographically.
        # Of two nonempty complementary sides, exactly the side containing the
        # first sorted label is lexicographically smaller. No tuple complements.
        def split(mask):
            return mask if mask & 1 else all_labels ^ mask
        self.splits = {split(mask) for mask in self.rooted if len(labels) - mask.bit_count() > 1}
        self.root_split = split(masks[nodes[root]['children'][0]])
        self.up = [parent]
        for _ in range(1, max(1, max(self.depth).bit_length())):
            previous = self.up[-1]
            self.up.append([previous[previous[i]] for i in range(count)])

    def distance(self, first, second):
        a, b = self.tips[first], self.tips[second]
        total_depth = self.depth[a] + self.depth[b]
        if self.depth[a] < self.depth[b]:
            a, b = b, a
        difference = self.depth[a] - self.depth[b]
        bit = 0
        while difference:
            if difference & 1:
                a = self.up[bit][a]
            difference >>= 1
            bit += 1
        if a != b:
            for ancestors in reversed(self.up):
                if ancestors[a] != ancestors[b]:
                    a, b = ancestors[a], ancestors[b]
            a = self.up[0][a]
        return total_depth - 2 * self.depth[a]


def metrics(truth, estimate):
    labels = sorted(node['label'] for node in truth[0] if not node['children'])
    assert len(set(labels)) == len(labels)
    assert set(labels) == {node['label'] for node in estimate[0] if not node['children']}
    if len(labels) <= 40:
        result = exact_metrics(truth, estimate)
        result['quartet_mode'] = 'exact'
        return result
    a, b = _IndexedTree(truth, labels), _IndexedTree(estimate, labels)
    rng = random.Random(20261023)
    wrong = 0
    n = 20000
    for _ in range(n):
        x, y, z, w = rng.sample(labels, 4)
        sa = [a.distance(x, y) + a.distance(z, w), a.distance(x, z) + a.distance(y, w), a.distance(x, w) + a.distance(y, z)]
        sb = [b.distance(x, y) + b.distance(z, w), b.distance(x, z) + b.distance(y, w), b.distance(x, w) + b.distance(y, z)]
        assert sa.count(min(sa)) == sb.count(min(sb)) == 1
        wrong += sa.index(min(sa)) != sb.index(min(sb))
    rooted = len(a.rooted ^ b.rooted)
    unrooted = len(a.splits ^ b.splits)
    p = wrong / n
    return dict(rooted_rf=rooted, rooted_rf_normalized=rooted/(2*(len(labels)-2)), unrooted_rf=unrooted,
                unrooted_rf_normalized=unrooted/(2*(len(labels)-3)), quartet_error=p, quartets=n,
                quartet_total=math.comb(len(labels), 4), quartet_mode='uniform_with_replacement_20000_seed_20261023',
                quartet_MC_standard_error=math.sqrt(p*(1-p)/n), root_correct=a.root_split == b.root_split,
                topology_exact=unrooted == 0, rooted_tree_exact=rooted == 0)
