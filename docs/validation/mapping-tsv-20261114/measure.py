import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

root = Path(sys.argv[1])
phase = sys.argv[2]
fixtures = root / "inputs"
fixtures.mkdir(exist_ok=True)
cases = ("short512", "long30000", "independent120000")
if phase == "baseline":
    for n, name in zip((512, 30000, 120000), cases):
        rng = random.Random(5671 + n)
        order = rng.sample(range(n), n)
        with (fixtures / name).open("wb") as f:
            crlf = n == 120000
            sep = b"\r\n" if crlf else b"\n"
            f.write(b"gene\tspecies" + sep)
            for j, i in enumerate(order):
                gene = f"gene_{i:06d}"
                species = f"sp_{i % 173:03d}"
                if n == 30000 or (crlf and i % 5):
                    gene += "_genome_annotation_long_isoform"
                    species += "_sample_with_reference_transcript"
                if crlf and i % 7 == 0:
                    gene += "_遺伝子"
                    species += "_種"
                f.write(f"{gene}\t{species}".encode() + sep)
                if crlf and j % 127 == 11:
                    f.write(sep)
    rng = random.Random(175262)
    header = ["gene\tspecies", "species\tgene", "gene\tgene", "gene\t", "", "gene\tspecies\tother"]
    pool = ["", "g\ts", "g\tt", "h\ts", " \t ", "\tx", "x\t", "NA\tx", "x\tNA",
            "too\tmany\tfields", "only_one", "x\r\ts", "遺伝子\t種", "\t", " g\t s ", "g\ts\t"]
    guaranteed = [b"", b"\n", b"gene\tspecies", b"gene\tspecies\na\tx\na\tz\nwrong\n",
                  b"gene\tspecies\nNA\tx\n\nbad", b"gene\tspecies\r\na\tb\r\r\n\r\n",
                  b"\xef\xbb\xbfgene\tspecies\na\tb", b"gene\tspecies\n\x00\tx",
                  b"gene\tspecies\n\xff\tx", b"g\ts\na\tb\ninvalid", b"gene\tspecies\na\tb\na\tc"]
    for i in range(400):
        if i < len(guaranteed):
            data = guaranteed[i]
        else:
            lines = [rng.choice(header[:1] if i % 3 else header)]
            lines.extend(rng.choices(pool, k=rng.randrange(0, 9)))
            sep = rng.choice(("\r\n", "\n"))
            data = (sep.join(lines) + (sep if rng.randrange(2) else "")).encode()
        (fixtures / f"edge{i:03d}").write_bytes(data)

def run(arm, path, rep):
    exe = root / ("base/probe" if arm == "before" else "probe")
    output = root / f"out-{arm}"
    start = time.monotonic()
    with output.open("wb") as out, subprocess.Popen([exe, path], stdout=out) as child:
        _, code, usage = os.wait4(child.pid, 0)
        child.returncode = os.waitstatus_to_exitcode(code)
        wall = time.monotonic() - start
    assert child.returncode == 0, (arm, path)
    return output.read_bytes(), dict(arm=arm, case=path.name, rep=rep, wall=wall,
                                    cpu=usage.ru_utime + usage.ru_stime, rss=usage.ru_maxrss)

arms = ["before"] if phase == "baseline" else ["before", "after"]
for arm in arms:
    exe = root / ("base/probe" if arm == "before" else "probe")
    output = subprocess.check_output([exe, *sorted(fixtures.glob("edge*"))])
    (root / f"edges-{arm}.txt").write_bytes(output)
if len(arms) == 2:
    assert (root / "edges-before.txt").read_bytes() == (root / "edges-after.txt").read_bytes()
rows = []
for case in cases:
    for rep in range(8):
        result = []
        for arm in (arms if rep % 2 == 0 else reversed(arms)):
            output, row = run(arm, fixtures / case, rep)
            result.append(output)
            rows.append(row)
        assert all(o == result[0] for o in result)
summary = {}
for case in cases:
    pairs = {(r["rep"], r["arm"]): r for r in rows if r["case"] == case}
    summary[case] = {
        metric: {
            "before": statistics.median(pairs[j, "before"][metric] for j in range(1, 8)),
            **({"after": statistics.median(pairs[j, "after"][metric] for j in range(1, 8)),
                "paired_ratio": statistics.median(pairs[j, "after"][metric] / pairs[j, "before"][metric]
                                                  for j in range(1, 8))} if len(arms) == 2 else {})
        } for metric in ("cpu", "wall", "rss")
    }
(root / f"{phase}-results.json").write_text(json.dumps(dict(summary=summary, rows=rows), indent=2) + "\n")
print(json.dumps(summary))
