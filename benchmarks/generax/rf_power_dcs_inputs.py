"""Export receipt-verified final-G trees for the dated DCS analysis.

Run on the host holding the original execution folders. GeneRax's rooted
reconciliation XML is retained so the root conversion can be verified locally.
No inference is performed and original outputs are never modified.
"""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from trees import parse, summary


def digest(data):
    return hashlib.sha256(data).hexdigest()


def reconciled_G(xml):
    root = ET.fromstring(xml)
    for node in root.iter():
        node.tag = node.tag.split('}')[-1]

    def visit(clade):
        events = clade.find('eventsRec')
        if events is not None and any(e.tag == 'loss' for e in events):
            return None
        children = clade.findall('clade')
        if not children:
            label = clade.findtext('name')
            assert label
            return "'" + label.replace("'", "''") + "'"
        kept = []
        for child in children:
            tree = visit(child)
            if tree is not None:
                kept.append(tree)
        if not kept:
            return None
        assert len(kept) <= 2
        return kept[0] if len(kept) == 1 else '(' + ','.join(kept) + ')'

    gene = visit(root.find('.//recGeneTree/phylogeny/clade'))
    assert gene
    return gene + ';'


def export(base, output):
    receipts = base / 'confirmation/execution/results.json'
    raw = {(r['dataset'], r['method']): r for r in json.loads(receipts.read_text())
           if r['repetition'] == 0 and not r['warmup']}
    parsed = [r for r in json.loads((base / 'parsed.json').read_text()) if r['repetition'] == 0]
    assert len(raw) == len(parsed) == 1440
    records = []
    root_checks = root_changes = 0
    for row in parsed:
        receipt = raw[row['dataset'], row['method']]
        folder = Path(receipt['measurement']['folder'])
        relative = ('aioi.gene_tree.nwk' if row['method'].startswith('aioi')
                    else 'generax/results/family/geneTree.newick')
        data = (folder / relative).read_bytes()
        assert digest(data) == receipt['inventory'][relative]
        mapping_path = base / 'confirmation/data' / row['family'].split(':', 1)[1] / row['profile'] / 'mapping.tsv'
        mapping = mapping_path.read_bytes()
        assert digest(mapping) == receipt['key']['inputs']['mapping']
        record = {key: row[key] for key in ('dataset', 'family', 'method', 'profile', 'generator', 'regime')}
        record.update(G_newick=data.decode(), G_sha256=digest(data),
                      mapping=dict(line.split() for line in mapping.decode().splitlines()[1:]))
        if row['method'].startswith('GeneRax'):
            relative = 'generax/reconciliations/family_reconciliated.xml'
            xml = (folder / relative).read_bytes()
            assert digest(xml) == receipt['inventory'][relative]
            rooted = reconciled_G(xml)
            a, b = summary(parse(data.decode())), summary(parse(rooted))
            assert a[0] == b[0] and a[2] == b[2], (row['dataset'], row['method'], a[0] ^ b[0])
            changed = a[1] != b[1]
            root_checks += 1
            root_changes += changed
            record.update(XML=xml.decode(), XML_sha256=digest(xml),
                          G_reconciled_newick=rooted, G_root_changed=changed)
        records.append(record)
    pack = dict(source_results_sha256=digest(receipts.read_bytes()),
                exporter_sha256=digest(Path(__file__).read_bytes()),
                all_G_inventories_verified=True, GeneRax_rooted_G_checks=root_checks,
                GeneRax_root_changes=root_changes, all_unrooted_topologies_unchanged=True,
                rows=records)
    compressed = io.BytesIO()
    with gzip.GzipFile(fileobj=compressed, mode='wb', mtime=0) as stream:
        stream.write(json.dumps(pack).encode())
    output.write_bytes(compressed.getvalue())
    print(dict(status='passed',rows=len(records),root_checks=root_checks,root_changes=root_changes,
               pack_sha256=digest(output.read_bytes())))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    export(args.base, args.output or args.base / 'final-G-dcs-inputs-rooted-verified.json.gz')
