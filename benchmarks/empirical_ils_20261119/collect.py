"""Recover published hg18 insertions and flanks; no reconciliation inputs in eligibility."""

import argparse
import hashlib
import json
import re
import sqlite3
import threading
import time
import zlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import openpyxl
import requests
import xlrd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/validation/empirical-ils-20261119"
APES = {"hg18": "H", "panTro2": "C", "gorGor1": "G", "ponAbe2": "O"}
HASH = lambda b: hashlib.sha256(b).hexdigest()
STATE = threading.local()


def registry(cache):
    w = openpyxl.load_workbook(
        BytesIO((cache / "xlsx.file").read_bytes()), data_only=True
    )
    candidates = {}
    snps = []
    allranges = set()
    for name in ("HG_BCO", "BCG_HO"):
        sh = w[name]
        legend = {r[1].value: r[0].fill.fgColor.value for r in list(sh.rows)[-3:]}
        assert set(legend) == {
            "Validated as True ILS",
            "Invalidated as True ILS",
            "Did not test",
        }
        for row in list(sh.rows)[2:]:
            if not row[0].value:
                continue
            m = re.fullmatch(r"(chr\w+):(\d+)-(\d+)", row[0].value.strip())
            ch, a, b = m.groups()
            key = (name, ch, int(a), int(b))
            assert key not in candidates
            (stat,) = [
                s for s, color in legend.items() if color == row[0].fill.fgColor.value
            ]
            candidates[key] = stat
            allranges.add(key[1:])
        for ch, a, b, ch2, u, v, sn, _ in list(w[name + "_With_SNP_ILS"].values)[2:]:
            assert ch == ch2 and u <= a <= b <= v
            key = (name, ch, a, b)
            allranges.add((ch, a, b))
            snps.append(
                {
                    "pattern": name,
                    "chrom": ch,
                    "a": a,
                    "b": b,
                    "lo": u,
                    "hi": v,
                    "snp_count": sn,
                    "pcr": candidates.get(key, "unmatched"),
                }
            )
    assert len({(r["chrom"], r["a"], r["b"], r["pattern"]) for r in snps}) == len(snps)
    snp_keys = {(r["pattern"], r["chrom"], r["a"], r["b"]) for r in snps}
    extra = [
        {"pattern": p, "chrom": c, "a": a, "b": b, "pcr": s, "qc": "no SNP row"}
        for (p, c, a, b), s in candidates.items()
        if (p, c, a, b) not in snp_keys
    ]
    chosen = []
    for r in sorted(
        snps, key=lambda r: (r["pcr"] != "Validated as True ILS", r["chrom"], r["a"])
    ):
        c, a, b = r["chrom"], r["a"], r["b"]
        if r["snp_count"] < 1:
            r["qc"] = "zero SNP support"
            continue
        if r["pcr"] not in ("Validated as True ILS", "Did not test"):
            r["qc"] = "invalidated or unmatched"
            continue
        if not re.fullmatch(r"chr\d+", c):
            r["qc"] = "not autosomal"
            continue
        if any(
            c == o["chrom"] and a <= o["b"] + 100000 and o["a"] <= b + 100000
            for o in chosen
        ):
            r["qc"] = "linked"
            continue
        left = (max(r["lo"], a - 100 - 2000), a - 100)
        right = (b + 100, min(r["hi"], b + 100 + 2000))
        start, end = max((left, right), key=lambda q: q[1] - q[0])
        if end - start < 250:
            r["qc"] = "short source interval"
            continue
        r.update(start=start, end=end, id=f"{r['pattern']}-{c}-{a}")
        chosen.append(r)
    return snps + extra, chosen, allranges


def fetch(session, url, headers=None):
    if headers is None:
        headers = {}
    for i in range(3):
        try:
            r = session.get(url, headers=headers, timeout=(8, 28))
            r.raise_for_status()
            return r
        except requests.RequestException:
            if i == 2:
                raise
            time.sleep(1 + i)


def window(cache, c, a, b):
    if not hasattr(STATE, "db"):
        STATE.db = sqlite3.connect(cache / "maf-cache.sqlite", timeout=40)
        STATE.session = requests.Session()
    db = STATE.db
    k = f"{c}:{a}-{b}"
    row = db.execute("select payload from windows where k=?", (k,)).fetchone()
    if row:
        return json.loads(zlib.decompress(row[0]))
    idx = fetch(
        STATE.session,
        f"https://api.genome.ucsc.edu/getData/track?genome=hg18;track=multiz44way;chrom={c};start={a};end={b}",
    ).json()
    blocks = idx["multiz44way"]
    seq = {t: [] for t in APES.values()}
    raw_hash = None
    if blocks:
        assert not idx.get("maxItemsLimit") and all(s["chrom"] == c for s in blocks)
        blocks.sort(key=lambda s: s["offset"])
        off = blocks[0]["offset"]
        end = blocks[-1]["offset"] + 262143
        url = f"https://hgdownload.soe.ucsc.edu/gbdb/hg18/multiz44way/maf/{c}.maf"
        res = fetch(
            STATE.session,
            url,
            {"Range": f"bytes={off}-{end}", "Accept-Encoding": "identity"},
        )
        assert res.status_code == 206 and res.headers["Content-Range"].startswith(
            f"bytes {off}-"
        )
        buf = res.content
        raw_hash = HASH(buf)
        last = -1
        trajectories = {}
        for blk in blocks:
            p = blk["offset"] - off
            end = buf.find(b"\n\n", p)
            assert end > p and buf[p : p + 2] == b"a "
            seen = {}
            duplicate = False
            for line in buf[p:end].decode().splitlines():
                if not line.startswith("s "):
                    continue
                _, src, pos, size, strand, _, s = line.split()
                dbs = src.split(".")[0]
                if dbs not in APES:
                    continue
                if dbs in seen:
                    duplicate = True
                seen[dbs] = (src, int(pos), int(size), strand, s.upper())
            ref = seen["hg18"]
            assert (
                ref[0] == "hg18." + c
                and ref[1] == blk["chromStart"]
                and ref[3] == "+"
                and ref[1] + ref[2] == blk["chromEnd"]
                and ref[1] >= last
            )
            last = blk["chromEnd"]
            if duplicate or len(seen) != 4:
                continue
            pos = ref[1] - 1
            kept = False
            for i, base in enumerate(ref[-1]):
                pos += base != "-"
                if (
                    base == "-"
                    or not a <= pos < b
                    or any(q[-1][i] not in "ACGT" for q in seen.values())
                ):
                    continue
                kept = True
                for dbs, q in seen.items():
                    seq[APES[dbs]].append(q[-1][i])
            if kept:
                for dbs, (src, pos, size, st, _) in seen.items():
                    prev = trajectories.get(dbs)
                    if prev and (prev[:2] != (src, st) or prev[2] > pos):
                        return {"qc": "non-collinear mapping"}
                    trajectories[dbs] = (src, st, pos + size)
    seq = {t: "".join(s) for t, s in seq.items()}
    n = len(seq["H"])
    x = {
        "qc": "ok"
        if n >= 250 and any(len(set(col)) > 1 for col in zip(*seq.values()))
        else "short or invariant flank",
        "sites": n,
        "seq": seq,
        "maf_range_sha256": raw_hash,
    }
    db.execute(
        "insert or replace into windows values (?,?)",
        (k, zlib.compress(json.dumps(x).encode())),
    )
    db.commit()
    return x


def run(cache):
    OUT.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(cache / "maf-cache.sqlite")
    db.execute("pragma journal_mode=WAL")
    db.execute("create table if not exists windows(k text primary key,payload blob)")
    db.close()
    rows, chosen, regions = registry(cache)

    def work(r):
        c, a, b = r["chrom"], r["start"], r["end"]
        results = []
        for kind, offset in [("positive", 0), ("background", 1000000)]:
            if kind == "background" and any(
                c == ch and a + offset < e + 100000 and s - 100000 < b + offset
                for ch, s, e in regions
            ):
                r["background_qc"] = "candidate nearby"
                continue
            q = window(cache, c, a + offset, b + offset)
            r["qc" if not offset else "background_qc"] = q["qc"]
            if q["qc"] != "ok":
                if not offset:
                    break
                continue
            results.append(
                {
                    "id": r["id"] + ("-bg" if offset else ""),
                    "kind": kind,
                    "chrom": c,
                    "start": a + offset,
                    "end": b + offset,
                    "tier": r["pcr"],
                    "marker_pattern": r["pattern"] if not offset else None,
                    **q,
                }
            )
        return results

    with ThreadPoolExecutor(6) as pool:
        data = [x for batch in pool.map(work, chosen) for x in batch]
    with ZipFile(OUT / "registry.zip", "w", compression=ZIP_DEFLATED) as z:
        z.writestr("apes.json", json.dumps(rows))
        z.writestr("quartets.json", json.dumps(data))
        s = xlrd.open_workbook(cache / "s007").sheet_by_index(0)
        z.writestr(
            "birds.json",
            json.dumps(
                [dict(zip(s.row_values(1), s.row_values(i))) for i in range(2, s.nrows)]
            ),
        )
    print(
        len(data),
        Counter(q["kind"] for q in data),
        Counter(r["qc"] for r in rows),
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cache", type=Path)
    run(p.parse_args().cache)
