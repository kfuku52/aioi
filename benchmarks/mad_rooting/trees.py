"""Development-only tree IO, NJ initialization and exact topology metrics.

No simulator or reconciliation inference is implemented here.
"""
import itertools
import math
import random
import re
from collections import deque


def parse(text):
    tokens = re.findall(r"'(?:[^']|'')*'|[^\s(),:;]+|[(),:;]", text)
    position = 0
    nodes = []
    def visit():
        nonlocal position
        node = {'children': [], 'label': '', 'length': 0.0, 'parent': None}
        index = len(nodes); nodes.append(node)
        if tokens[position] == '(':
            position += 1
            while True:
                child = visit(); node['children'].append(child); nodes[child]['parent'] = index
                if tokens[position] != ',': break
                position += 1
            assert tokens[position] == ')'; position += 1
            if tokens[position] not in (':', ',', ')', ';'):
                node['label'] = tokens[position]; position += 1
        else:
            node['label'] = tokens[position]; position += 1
        node['label'] = node['label'].strip("'").replace("''", "'")
        if tokens[position] == ':':
            node['length'] = float(tokens[position+1]); position += 2
            assert math.isfinite(node['length']) and node['length'] >= 0
        return index
    root = visit()
    assert tokens[position] == ';' and position+1 == len(tokens)
    return nodes, root


def leaf_sets(tree):
    nodes, root = tree; clades = {}
    def visit(i):
        clades[i] = (frozenset([nodes[i]['label']]) if not nodes[i]['children']
                     else frozenset().union(*(visit(c) for c in nodes[i]['children'])))
        return clades[i]
    labels = visit(root)
    assert len(labels) == sum(not n['children'] for n in nodes)
    return labels, clades


def canonical_split(part, all_labels):
    return min(tuple(sorted(part)), tuple(sorted(all_labels-part)))


def summary(tree):
    nodes, root = tree; labels, clades = leaf_sets(tree)
    assert len(nodes[root]['children']) == 2
    assert all(len(n['children']) in (0, 2) for n in nodes)
    rooted = {c for c in clades.values() if 1 < len(c) < len(labels)}
    splits = {canonical_split(c, labels) for c in rooted if len(labels-c) > 1}
    root_split = canonical_split(clades[nodes[root]['children'][0]], labels)
    return labels, rooted, splits, root_split


def distances(tree):
    nodes, root = tree; adjacent = [[] for _ in nodes]
    for i, n in enumerate(nodes):
        for c in n['children']: adjacent[i].append(c); adjacent[c].append(i)
    result = {}; tips = {n['label']: i for i, n in enumerate(nodes) if not n['children']}
    for label, index in tips.items():
        d = {index: 0}; pending = deque([index])
        while pending:
            u = pending.popleft()
            for v in adjacent[u]:
                if v not in d: d[v] = d[u]+1; pending.append(v)
        for other, j in tips.items(): result[label, other] = d[j]
    return result


def metrics(truth, estimate):
    a, b = summary(truth), summary(estimate); assert a[0] == b[0]
    assert len(a[1]) == len(b[1]) == len(a[0])-2
    assert len(a[2]) == len(b[2]) == len(a[0])-3
    da, db = distances(truth), distances(estimate); wrong = total = 0
    for x, y, z, w in itertools.combinations(sorted(a[0]), 4):
        sa = [da[x,y]+da[z,w], da[x,z]+da[y,w], da[x,w]+da[y,z]]
        sb = [db[x,y]+db[z,w], db[x,z]+db[y,w], db[x,w]+db[y,z]]
        assert sa.count(min(sa)) == sb.count(min(sb)) == 1
        wrong += sa.index(min(sa)) != sb.index(min(sb)); total += 1
    rooted = len(a[1]^b[1]); unrooted = len(a[2]^b[2])
    # Root error is the wrong leaf bipartition at the root; it can include
    # a topology error. Also retain correctness conditional on exact topology.
    return {'rooted_rf': rooted, 'rooted_rf_normalized': rooted/(2*(len(a[0])-2)),
            'unrooted_rf': unrooted, 'unrooted_rf_normalized': unrooted/(2*(len(a[0])-3)),
            'quartet_error': wrong/total, 'quartets': total,
            'root_correct': a[3] == b[3], 'topology_exact': unrooted == 0,
            'rooted_tree_exact': rooted == 0}


def nj_start(sequences, seed, states=4):
    """Neighbor joining of equal-state corrected p-distances; random edge root.

    Uses sequences only. Does not read the true gene or species tree.
    Negative NJ limbs are clamped to 1e-6 before inference, identically for tools.
    """
    labels = sorted(sequences); n = len(labels); active = list(range(n))
    adjacent = {i: [] for i in active}; d = {}; length = len(sequences[labels[0]])
    for i in active:
        for j in active:
            p = sum(x != y for x,y in zip(sequences[labels[i]], sequences[labels[j]]))/length
            d[i,j] = -(states-1)/states*math.log(max(1e-8,1-states*p/(states-1))) if i != j else 0.0
    def connect(a,b,t): adjacent[a].append((b,t)); adjacent[b].append((a,t))
    while len(active) > 2:
        m = len(active); row = {i: sum(d[i,j] for j in active) for i in active}
        i,j = min(itertools.combinations(active,2), key=lambda p: ((m-2)*d[p]-row[p[0]]-row[p[1]], p))
        k = len(adjacent); adjacent[k] = []
        li = .5*d[i,j]+(row[i]-row[j])/(2*(m-2)); lj = d[i,j]-li
        connect(i,k,max(1e-6,li)); connect(j,k,max(1e-6,lj))
        others = [x for x in active if x not in (i,j)]
        for x in others: d[k,x] = d[x,k] = .5*(d[i,x]+d[j,x]-d[i,j])
        d[k,k] = 0.0; active = others+[k]
    connect(active[0],active[1],max(1e-6,d[active[0],active[1]]))
    edges = [(a,b,t) for a in adjacent for b,t in adjacent[a] if a < b]
    a,b,t = random.Random(seed).choice(edges)
    def orient(u, previous, branch):
        children = [orient(v,u,x) for v,x in adjacent[u] if v != previous]
        token = labels[u] if u < n else '('+','.join(children)+')'
        return token+':'+format(branch,'.17g')
    return '('+orient(a,b,t/2)+','+orient(b,a,t/2)+');\n'


def self_test():
    a = parse('((a:1,b:1):1,(c:1,d:1):1);')
    b = parse('(a:0.5,(b:1,(c:1,d:1):2):0.5);')
    c = parse('((a:1,c:1):1,(b:1,d:1):1);')
    assert metrics(a,a)['rooted_rf'] == 0
    assert metrics(a,b)['unrooted_rf'] == 0 and not metrics(a,b)['root_correct']
    assert metrics(a,c)['unrooted_rf'] == 2 and metrics(a,c)['quartet_error'] == 1
    start = parse(nj_start({'a':'AAAA','b':'AAAC','c':'TTTT','d':'TTTG'},7))
    assert summary(start)[0] == summary(a)[0]

if __name__ == '__main__':
    self_test(); print('metric self-test passed')
