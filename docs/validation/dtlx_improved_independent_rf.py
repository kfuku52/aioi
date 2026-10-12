"""Independent DendroPy topology verification, after primary timing."""
import json
from pathlib import Path

import dendropy
from dendropy.calculate import treecompare

base = Path('benchmarks/results/dtlx-improved-heldout')
data = {d['id']: d for d in json.loads((base / 'datasets.json').read_text())}
rows = json.loads((base / 'results.json').read_text())
checks = 0
for row in rows:
    if 'metrics' not in row:
        continue
    truth = Path(data[row['dataset']]['truth']).read_text()
    estimated = Path(row['tree_path']).read_text()
    for rooted, name in [(True, 'rooted_rf'), (False, 'unrooted_rf')]:
        taxa = dendropy.TaxonNamespace()
        options = dict(schema='newick', taxon_namespace=taxa,
                       rooting='force-rooted' if rooted else 'force-unrooted')
        a = dendropy.Tree.get(data=truth, **options)
        b = dendropy.Tree.get(data=estimated, **options)
        a.encode_bipartitions(); b.encode_bipartitions()
        assert treecompare.symmetric_difference(a, b) == row['metrics'][name]
        checks += 1
(base / 'independent-RF-verification.json').write_text(json.dumps(dict(status='passed', checks=checks,
                                                                    oracle='DendroPy independent split sets'), indent=2) + '\n')
print(json.dumps(dict(status='passed', checks=checks)))
