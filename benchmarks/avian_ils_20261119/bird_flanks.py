"""Freeze avian quartet assignments, then extract orthologous host-only flanks."""

import bisect
import csv
import gzip
import hashlib
import itertools
import json
import re
import sqlite3
import threading
import time
import zlib
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import requests
from Bio import Phylo

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "docs/validation/avian-ils-20261119"
APES = OUT.parent / "empirical-ils-20261119"
CACHE = Path.home() / ".cache/aioi/bird-ils-20261119"
UCSC = "https://hgdownload.soe.ucsc.edu"
LOCAL = threading.local()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def registry():
    with ZipFile(APES / "registry.zip") as z:
        raw = json.loads(z.read("birds.json"))
    jarvis = Phylo.read(
        StringIO((CACHE / "TENT.ExaML.tre").read_text().replace("'", "")), "newick"
    )
    jarvis.root_with_outgroup("Chicken")
    suh = Phylo.read(
        StringIO(
            next(
                s
                for s in (CACHE / "s002").read_text().splitlines()
                if s.startswith("(") and ";" in s
            )
        ),
        "newick",
    )
    codes = list(csv.DictReader((HERE / "taxa.tsv").open(), delimiter="\t"))
    names = dict(
        zip(
            *[
                [n.name for n in Phylo.read(CACHE / f, "newick").get_terminals()]
                for f in ("scientificNames.nh", "nh")
            ],
            strict=True,
        )
    )
    assemblies = {c["suh"]: names[c["ucsc_scientific"]] for c in codes}
    jcodes = {c["jarvis"]: c["suh"] for c in codes}
    jnames = {n.name for n in jarvis.get_terminals()}
    assert jcodes.keys() <= jnames and len(set(assemblies.values())) == len(codes)
    assert assemblies["gall"] == "galGal6" and assemblies["taen"] == "taeGut2"

    def clades(tree, mapping):
        return sorted(
            [
                (
                    len(cl.get_terminals()),
                    {mapping.get(t.name, t.name) for t in cl.get_terminals()},
                )
                for cl in tree.get_nonterminals()
            ],
            key=lambda x: x[0],
        )

    def projection(clades, trio):
        n = next(n for n, cl in clades if trio <= cl)
        pairs = {tuple(sorted(trio & c)) for _, c in clades if len(trio & c) == 2}
        assert len(pairs) <= 1
        return (next(iter(pairs)) if pairs else None), n

    jc, sc = clades(jarvis, jcodes), clades(suh, {})
    candidates = []
    for trio in itertools.combinations(sorted(assemblies.keys() - {"gall"}), 3):
        pair, n = projection(jc, set(trio))
        if pair is not None and pair == projection(sc, set(trio))[0]:
            candidates.append((n, trio, pair, next(iter(set(trio) - set(pair)))))
    ledger = []
    ids = Counter(r["Marker"] for r in raw)
    coords = Counter((r["taeGut2 chromosome"], r["taeGut2 coordinates"]) for r in raw)
    for idx, r in enumerate(raw):
        ch, p = r["taeGut2 chromosome"], r["taeGut2 coordinates"]
        c = str(int(ch)) if isinstance(ch, float) else ch
        ident = r["Marker"]
        row = {"id": ident, "table_row": idx + 3}
        ledger.append(row)
        if r["taen"] != 0 or r["gall"] != 0:
            row["qc"] = "reference absence not confirmed"
        elif not re.fullmatch(r"\d+A?", c) or not isinstance(p, float) or p < 2052:
            row["qc"] = "unplaced or non-autosomal"
        elif ids[ident] != 1 or coords[ch, p] != 1:
            row["qc"] = "ambiguous ID or coordinate"
        else:
            discord = r["ILS duration in speciation events"] > 1
            choices = []
            for n, trio, pair, g in candidates:
                vals = [r[t] for t in trio]
                if vals.count(1) != 2 or vals.count(0) != 1 or (r[g] == 1) != discord:
                    continue
                choices.append((n, sha(("|".join((ident, *trio))).encode()), pair, g))
            if not choices:
                row["qc"] = "no eligible quartet"
                continue
            _, _, (h, ccode), g = min(choices)
            role = {"H": h, "C": ccode, "G": g, "O": "gall"}
            row.update(
                chrom="chr" + c,
                p=int(p) - 1,
                kind="positive" if discord else "background",
                tier="Suh discordant" if discord else "Suh concordant",
                aliases=role,
                assemblies={k: assemblies[v] for k, v in role.items()},
                presence={v: int(r[v]) for v in role.values()},
                duration=r["ILS duration in speciation events"],
                marker_pattern=("HG_BCO" if r[h] else "BCG_HO") if discord else None,
            )
    prev = {}
    for r in sorted(
        (r for r in ledger if "qc" not in r),
        key=lambda r: (r["chrom"], r["p"], r["id"]),
    ):
        if r["p"] - prev.get(r["chrom"], -100001) < 100000:
            r["qc"] = "within 100 kb"
        else:
            prev[r["chrom"]] = r["p"]
    return ledger


def lift(coords, file):
    """Map only requested zero-based points; preserve ambiguity between chains."""
    bychr = defaultdict(list)
    for ch, p in set(coords):
        bychr[ch].append(p)
    for v in bychr.values():
        v.sort()
    hits = defaultdict(set)
    with gzip.open(file, "rt") as f:
        for line in f:
            if line.startswith("chain "):
                _, _, ch, _, ts, t, _, qch, size, strand, q, _, _ = line.split()
                assert ts == "+"
                t, q, size = int(t), int(q), int(size)
                points = bychr.get(ch, [])
            elif line.strip() and points:
                fields = list(map(int, line.split()))
                length = fields[0]
                for p in points[
                    bisect.bisect_left(points, t) : bisect.bisect_left(
                        points, t + length
                    )
                ]:
                    qp = q + p - t
                    hits[ch, p].add(
                        (qch, qp if strand == "+" else size - 1 - qp, strand)
                    )
                if len(fields) == 3:
                    t += length + fields[1]
                    q += length + fields[2]
    return hits


def get(url, **kw):
    if not hasattr(LOCAL, "session"):
        LOCAL.session = requests.Session()
    for attempt in range(4):
        try:
            resp = LOCAL.session.get(url, timeout=(12, 45), **kw)
            resp.raise_for_status()
            return resp
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(1 + attempt)


def flank(row):
    c, p, strand = row["anchor"]
    a, b = max(0, p - 2500), p + 2501
    url = f"https://api.genome.ucsc.edu/getData/track?genome=galGal6;track=multiz77way;chrom={c};start={a};end={b}"
    index = get(url).json()
    blocks = sorted(index["multiz77way"], key=lambda r: r["chromStart"])
    assert not index.get("maxItemsLimit")
    seq = {k: [] for k in row["assemblies"]}
    need = set(row["assemblies"].values()) | {"taeGut2"}
    trajectories = {}
    if blocks:
        assert len({r["extFile"] for r in blocks}) == 1
        off = blocks[0]["offset"]
        path = f"{UCSC}/gbdb/galGal6/multiz77way/maf/{c}.maf"
        for extra in (262144, 1048576, 8388608):
            end = blocks[-1]["offset"] + extra
            response = get(
                path,
                headers={"Range": f"bytes={off}-{end}", "Accept-Encoding": "identity"},
            )
            assert response.status_code == 206 and response.headers[
                "Content-Range"
            ].startswith(f"bytes {off}-")
            data = response.content
            if data.find(b"\n\n", blocks[-1]["offset"] - off) >= 0:
                break
        for block in blocks:
            k = block["offset"] - off
            end = data.find(b"\n\n", k)
            assert data[k : k + 2] == b"a " and end > k
            found = {}
            dup = False
            for line in data[k:end].decode().splitlines():
                if line.startswith("s "):
                    _, src, x, n, sign, size, bases = line.split()
                    db, contig = src.split(".", 1)
                    if db in need:
                        dup |= db in found
                        found[db] = (
                            contig,
                            int(x),
                            int(n),
                            sign,
                            int(size),
                            bases.upper(),
                        )
            assert found["galGal6"][:4] == (
                c,
                block["chromStart"],
                block["chromEnd"] - block["chromStart"],
                "+",
            )
            if dup or set(found) != need:
                continue
            ch, x, n, sign, size, zb = found["taeGut2"]
            if ch != row["chrom"] or sign != strand:
                continue
            kept = False
            for i, base in enumerate(zb):
                if base == "-":
                    continue
                pos = x if sign == "+" else size - 1 - x
                x += 1
                if not row["p"] - 2050 <= pos < row["p"] - 150 or base not in "ACGT":
                    continue
                column = {k: found[v][-1][i] for k, v in row["assemblies"].items()}
                if any(v not in "ACGT" for v in column.values()):
                    continue
                for k, v in column.items():
                    seq[k].append(v)
                kept = True
            if kept:
                for db, (ch, x, n, sg, _, _) in found.items():
                    last = trajectories.get(db)
                    if last and (last[:2] != (ch, sg) or x < last[2]):
                        return {"qc": "non-collinear flank"}
                    trajectories[db] = (ch, sg, x + n)
    seq = {k: "".join(v) for k, v in seq.items()}
    sites = len(seq["H"])
    assert sites <= 1900
    result = {
        "qc": "ok"
        if sites >= 250 and len(set(seq.values())) > 1
        else "short or invariant flank",
        "sites": sites,
    }
    if blocks:
        result["maf_range_sha256"] = sha(data)
    if result["qc"] == "ok":
        result["seq"] = seq
    return result


def acquisition():
    CACHE.mkdir(exist_ok=True, parents=True)
    sources = json.loads((HERE / "sources.json").read_text())
    for name, entry in sources.items():
        path = CACHE / name
        if not path.exists():
            data = get(entry["url"]).content
            if sha(data) != entry["sha256"]:
                raise ValueError(f"Unexpected source digest for {name}")
            path.write_bytes(data)
        elif sha(path.read_bytes()) != entry["sha256"]:
            raise ValueError(f"Unexpected cached source digest for {name}")
    OUT.mkdir(exist_ok=True, parents=True)
    ledger = registry()
    pending = [r for r in ledger if "qc" not in r]
    first = lift(
        [(r["chrom"], r["p"] - 1100) for r in pending],
        CACHE / "taeGut2ToGalGal4.chain.gz",
    )
    second = lift(
        [v[:2] for vv in first.values() if len(vv) == 1 for v in vv],
        CACHE / "galGal4ToGalGal6.chain.gz",
    )
    work = []
    for r in pending:
        a = first[r["chrom"], r["p"] - 1100]
        if len(a) != 1:
            r["qc"] = "nonunique or absent first lift"
            continue
        u, v, s = next(iter(a))
        b = second[u, v]
        if len(b) != 1:
            r["qc"] = "nonunique or absent second lift"
            continue
        u, v, t = next(iter(b))
        r["anchor"] = (u, v, "+" if s == t else "-")
        work.append(r)
    db = sqlite3.connect(CACHE / "flanks.sqlite")
    db.execute("create table if not exists extracts(key text primary key,value blob)")
    data = []
    got = dict(db.execute("select key,value from extracts"))

    def query(r):
        key = sha(json.dumps(r, sort_keys=True).encode())
        return key, json.loads(zlib.decompress(got[key])) if key in got else flank(r)

    print("Quartets with unique anchors:", Counter(r["kind"] for r in work), flush=True)
    with ThreadPoolExecutor(5) as pool:
        for i, (r, (k, results)) in enumerate(
            zip(work, pool.map(query, work), strict=True)
        ):
            db.execute(
                "insert or replace into extracts values (?,?)",
                (k, zlib.compress(json.dumps(results).encode())),
            )
            db.commit()
            if results["qc"] == "ok":
                data.append({**r, **results})
            r.update({k: v for k, v in results.items() if k != "seq"})
            if i % 25 == 0:
                print(i, r["id"], r["qc"], flush=True)
    with ZipFile(OUT / "registry.zip", "w", compression=ZIP_DEFLATED) as z:
        z.writestr("ledger.json", json.dumps(ledger))
        z.writestr("quartets.json", json.dumps(data))
        for f in ["TENT.ExaML.tre", "s002", "nh", "scientificNames.nh"]:
            z.write(CACHE / f, f)
    print(Counter(r["qc"] for r in ledger), Counter(r["kind"] for r in data))


if __name__ == "__main__":
    acquisition()
