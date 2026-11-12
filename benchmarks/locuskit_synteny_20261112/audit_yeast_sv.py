"""Inventory the independent yeast structural-variant reference without scoring it."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import tarfile


PUBLISHED_MD5 = "4a1efe5f848159dbbe4f62d3405b0c95"


def digest(path, algorithm):
    value = hashlib.new(algorithm)
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def read_vcf(archive):
    declared = defaultdict(set)
    types = defaultdict(Counter)
    chromosomes = set()
    ids = set()
    with gzip.open(archive.extractfile("SVcalls/SV.1087Samples.vcf.gz"), "rt") as stream:
        for line in stream:
            if line.startswith("##"):
                if match := re.match(r"##(INFO|FORMAT)=<ID=([^,]+),", line):
                    section, field = match.groups()
                    declared[section].add(field)
                continue
            fields = line.rstrip("\r\n").split("\t")
            if line.startswith("#CHROM"):
                samples = fields[9:]
                if len(samples) != len(set(samples)):
                    raise ValueError("Nonunique VCF samples")
                continue
            chrom, start, identifier, _, _, _, _, tags, _ = fields[:9]
            if len(fields) != 9 + len(samples) or identifier in ids or int(start) < 1:
                raise ValueError(f"Malformed or repeated VCF record {identifier}")
            ids.add(identifier)
            chromosomes.add(chrom)
            info = dict(tag.split("=", 1) for tag in tags.split(";") if "=" in tag)
            row = types[info["SVTYPE"]]
            row["records"] += 1
            row["reference_end"] += bool(info.get("END"))
            row["query_interval"] += all(info.get(key) not in ("", ".", None)
                                         for key in ("qCHR", "qSTART", "qEND"))
    return ({"samples": len(samples), "chromosomes": sorted(chromosomes), "records": len(ids),
             "fields": {kind: sorted(names) for kind, names in declared.items()}, "types": types},
            set(samples))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    checksum = digest(args.archive, "md5")
    if checksum != PUBLISHED_MD5:
        raise ValueError("SV archive differs from Zenodo 15698884")
    with tarfile.open(args.archive, "r:gz") as archive:
        vcf, samples = read_vcf(archive)
        result = {"zenodo": 15698884, "archive_bytes": args.archive.stat().st_size,
                  "archive_md5": checksum, "archive_sha256": digest(args.archive, "sha256"),
                  "archive_members": sorted(member.name for member in archive if member.isfile()),
                  "vcf": vcf}
        prefix = "SVcalls/full1086.CNVs.MAC1.plink."
        with archive.extractfile(prefix + "bim") as stream:
            result["plink_bim_rows"] = sum(bool(line.strip()) for line in stream)
        with archive.extractfile(prefix + "fam") as stream:
            pairs = [line.decode().split()[:2] for line in stream if line.strip()]
        result["plink_fam_rows"] = len(pairs)
        for column, label in enumerate(("FID", "IID")):
            values = {row[column] for row in pairs}
            result[label] = {"unique": len(values), "exact_matches_to_vcf": len(samples & values)}
    args.output.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k.startswith("plink")}))
    print(json.dumps(result["vcf"]["types"], sort_keys=True))


if __name__ == "__main__":
    main()
