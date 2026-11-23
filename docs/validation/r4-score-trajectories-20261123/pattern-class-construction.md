# Constructing subtree site classes on 10,000-tip trees

The fixed-tree model fitter groups patterns that have identical observations throughout a subtree. The current constructor assigns identifiers on the first occurrence of each tip mask or pair of child identifiers using a hash map. Four prototypes changed how an existing identifier is found. All preserved the first-encounter order, both members of every child pair, tip masks, the root map, traversal order and buffer slots.

The table gives median constructor process CPU in milliseconds. Each dataset and alphabet had two separate processes per executable in forward and reversed order, with three timed constructions after a warm-up in each process. The timing includes creating the temporary lookup tables. Input parsing, global pattern compression and the independent output checks are outside the timed component.

| Dataset and alignment | Stock | Bounded child-pair table | Direct tip masks | Both | Both plus unique-child rule | Stock / last |
|---|---:|---:|---:|---:|---:|---:|
| Multicopy B, protein | 122.98 | 146.27 | 87.82 | 81.61 | 79.19 | 1.55× |
| Multicopy B, DNA | 248.95 | 215.16 | 183.85 | 132.40 | 129.44 | 1.92× |
| Kew 4757, protein | 99.11 | 93.01 | 61.53 | 61.38 | 57.39 | 1.73× |
| Kew 4757, DNA | 249.57 | 211.72 | 136.69 | 105.03 | 104.92 | 2.38× |
| Multicopy A, protein | 155.54 | 155.63 | 89.23 | 87.94 | 89.36 | 1.74× |
| Multicopy A, DNA | 249.54 | 215.78 | 168.50 | 131.56 | 131.49 | 1.90× |
| TL17, protein | 90.28 | 80.79 | 63.80 | 57.76 | 58.93 | 1.53× |
| TL17, DNA | 222.69 | 211.82 | 120.89 | 98.10 | 97.00 | 2.30× |

The pair table uses at most 4,096 labels, and only uses direct indexing when the Cartesian product of the two child classes fits. The direct tip table covers small masks and singleton observations, with the hash-map path for other masks. When one child already has a distinct identifier for every global pattern, every pair at its parent is distinct and can be assigned directly in site order.

All 100 measured processes produced the same complete array fingerprint as their corresponding stock input. The four 16-tip fixtures exercised one, 128, 256 and 4,104 patterns, ambiguous and mostly missing observations, duplicated tips and reversed child order. Their class labels were independently checked at every node. All five probes also reproduced the input parser's rejection of a wholly missing taxon on the original fixture. The initial interruption and all 40 large successful measurements before it are identified in the archive. On the small ambiguous protein fixture the last prototype took 0.247 versus 0.182 ms. The four 10,000-tip protein inputs had zero joins eligible for the original bounded dense pair table. Whole-search timing and likelihood require separate runs of the actual inference executable. [Sources, inputs, construction and end-to-end process timing, memory and hashes](pattern-class-construction.json.gz)
