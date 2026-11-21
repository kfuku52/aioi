"""Extend the prespecified fitted-parameter comparison to the other 96 families."""
import gzip
import json
import random
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from search import HERE, OUT, METHODS, TYPES, fair, records, rowkey, sha, work


def main():
    protocol_path = OUT / 'protocol.json'
    protocol = json.loads(protocol_path.read_text())
    input_path = OUT / 'inputs.jsonl.gz'
    original_path = OUT / 'results.jsonl.gz'
    receipt = json.loads((OUT / 'receipt.json').read_text())
    assert receipt['protocol'] == sha(protocol_path) and receipt['results'] == sha(original_path)
    assert sha(input_path) == protocol['inputs']
    assert all(sha(HERE / n) == h for n, h in protocol['scripts'].items())
    binaries = {k: Path(e['path']) for k, e in protocol['engines'].items()}
    assert all(fair.engine(v) == protocol['engines'][k] for k, v in binaries.items())
    tasks = [(c, t, m, 'ml', binaries) for c in records(input_path) if c['rep'] >= 2
             for t in TYPES for m in METHODS]
    keys = {(c['family'], t, m, mode) for c, t, m, mode, _ in tasks}
    assert len(keys) == len(tasks) == 1728
    assert keys.isdisjoint(rowkey(r) for r in records(original_path))
    random.Random(219143).shuffle(tasks)
    pending, final = OUT / 'extension.pending.jsonl.gz', OUT / 'extension.jsonl.gz'
    if final.exists():
        raise FileExistsError(final)
    counts = Counter()
    with gzip.open(pending, 'xt', compresslevel=3) as out, ThreadPoolExecutor(8) as pool:
        for n, f in enumerate(as_completed([pool.submit(work, t) for t in tasks]), 1):
            r = f.result()
            out.write(json.dumps(r, separators=(',', ':')) + '\n')
            out.flush()
            counts[r['status']] += 1
            if n % 100 == 0:
                print(n, dict(counts), flush=True)
    pending.rename(final)
    evidence = dict(results=sha(final), protocol=sha(protocol_path), original=sha(original_path),
                    extension_design=sha(HERE / 'extension.md'), runner=sha(__file__), statuses=counts)
    (OUT / 'extension_receipt.json').write_text(json.dumps(evidence, indent=2) + '\n')


if __name__ == '__main__':
    main()
