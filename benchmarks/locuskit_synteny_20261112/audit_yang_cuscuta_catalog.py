"""Count coding transfer candidates and recipient coordinates in Yang et al. Table S2."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from openpyxl import load_workbook


WORKBOOK_SHA256 = "5c65c5b556694f2a63c9ea1a13d0253acca7e21b77144b0220864d3eebcda665"
CONTIG_INTERVAL = re.compile(r"Cc_v0\.1_Contig\d+:\d+-\d+")
CODING_EVENT = re.compile(r"HGT coding event(\d+)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if hashlib.sha256(args.workbook.read_bytes()).hexdigest() != WORKBOOK_SHA256:
        raise ValueError("Unexpected publisher workbook")

    book = load_workbook(args.workbook, read_only=True, data_only=True)
    try:
        coding = [row for row in book["TableS2"].values if CODING_EVENT.fullmatch(str(row[2]))]
    finally:
        book.close()
    events = {int(CODING_EVENT.fullmatch(row[2])[1]) for row in coding}
    if events != set(range(1, 109)) or len({row[0] for row in coding}) != len(coding):
        raise ValueError("Unexpected coding event or recipient inventory")

    coordinate_rows = [row for row in coding if CONTIG_INTERVAL.fullmatch(str(row[14]))]
    report = {
        "article_doi": "10.1038/s41477-019-0458-0",
        "workbook_sha256": WORKBOOK_SHA256,
        "sheet": "TableS2",
        "coding_records": len(coding),
        "coding_event_ids": len(events),
        "orthofinder_groups": len({row[3] for row in coding}),
        "recipient_annotation_classes": dict(Counter(row[13] for row in coding)),
        "single_contig_interval_records": len(coordinate_rows),
        "events_with_single_contig_interval": len({row[2] for row in coordinate_rows}),
        "donor_labels": dict(Counter(str(row[15]) if row[15] is not None else "missing" for row in coding)),
        "scope": "The workbook annotates candidates. A contig interval alone is not a validated junction, "
                 "and the donor column is not independent validation of direction.",
    }
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
