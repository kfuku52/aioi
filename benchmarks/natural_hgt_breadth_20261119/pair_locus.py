"""Cross-check the two linked markers against the four RefSeq feature tables."""

import re

PANELS = {
    "NC_003552.1": "Methanosarcina acetivorans C2A",
    "NC_003901.1": "Methanosarcina mazei Go1",
    "NC_009012.1": "Acetivibrio thermocellus ATCC 27405",
    "NC_011898.1": "Ruminiclostridium cellulolyticum H10",
}


def linked_loci(raw, registry):
    rows, proteins = [], {}
    for genome, strain in PANELS.items():
        features = []
        feature = {}
        for line in (raw / (genome + ".ft")).read_text().splitlines():
            parts = line.split("\t")
            if len(parts) == 3 and parts[2]:
                feature = {"start": parts[0], "end": parts[1], "type": parts[2]}
                features.append(feature)
            elif len(parts) >= 5 and parts[3] in {"product", "protein_id", "locus_tag"}:
                feature[parts[3]] = parts[4]
        tags = {
            (f["start"], f["end"]): f.get("locus_tag")
            for f in features
            if f["type"] == "gene"
        }
        cds = [f for f in features if f["type"] == "CDS"]
        (index,) = [
            i
            for i, f in enumerate(cds)
            if f.get("product") == "phosphate acetyltransferase"
            and i
            and cds[i - 1].get("product")
            in {"acetate kinase", "acetate/propionate family kinase"}
        ]
        pair = cds[index - 1 : index + 1]
        assert all(int(f["start"]) > int(f["end"]) for f in pair)
        gap = int(pair[1]["end"]) - int(pair[0]["start"]) - 1
        assert 0 <= gap <= 500
        for marker, f in zip(("ackA", "pta"), pair):
            acc = re.fullmatch(r"ref\|(WP_\d+\.\d+)\|", f["protein_id"])[1]
            _desc, sequence, origin = registry[acc]
            assert origin == "methanosarcina-pair.fa"
            assert (int(f["start"]) - int(f["end"]) + 1) // 3 == len(sequence) + 1
            proteins[acc] = sequence
            rows.append(
                {
                    "group": "Methanosarcina-paired-acquisition",
                    "marker": marker,
                    "genome": genome,
                    "strain": strain,
                    "accession": acc,
                    "locus_tag": tags[f["start"], f["end"]],
                    "start_1based": f["start"],
                    "end_1based": f["end"],
                    "strand": "-",
                    "intergenic_bp": gap,
                    "product": f["product"],
                    "left_outside_pair": tags[
                        cds[index - 2]["start"], cds[index - 2]["end"]
                    ],
                    "right_outside_pair": tags[
                        cds[index + 1]["start"], cds[index + 1]["end"]
                    ],
                }
            )
    assert set(proteins) == {
        k for k, v in registry.items() if v[2] == "methanosarcina-pair.fa"
    }
    return rows, proteins
