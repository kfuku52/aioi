"""Measure each fixed-tree support calculation, verify supports and explain partial controls."""

import gzip
import json
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from analysis import read
from coding import sequences
from common import Ledger, generate, native, safe_unquote, sha
from rate import marginalize, posterior, top
from trees import nj_start


def replay(root, aioi, out):
    data = read(root / "confirmation.jsonl.gz")
    with (
        TemporaryDirectory() as tmp,
        gzip.open(out / "support-profile.jsonl.gz", "wt") as log,
    ):
        inp = Path(tmp)
        for j, r in enumerate(data):
            case = r["case"]
            k, i = case["family"].split("-")
            generate(int(k == "DTL"), int(i), inp)
            assert all(case["inputs"][k] == sha(inp / k) for k in case["inputs"])
            base = r["runs"]["ordinary"]
            expected = r["runs"]["rates"]
            species = (inp / "species.nwk").read_text()
            mapping = json.loads((inp / "mapping.json").read_text())
            row = {}
            for a in ("plugin", "mixture") if j % 2 == 0 else ("mixture", "plugin"):
                wall = time.monotonic()
                cpu = time.process_time()
                if a == "plugin":
                    score, events = posterior(
                        species, mapping, base["tree"], base["rates"]
                    )
                    actual = top(events)
                    assert abs(score - base["rec"]) < 1e-7
                else:
                    actual = marginalize(species, mapping, base["tree"])["mixture"]
                row[a] = {
                    "wall": time.monotonic() - wall,
                    "cpu": time.process_time() - cpu,
                }
                assert {k: p for k, p in actual} == dict(expected[a])
            log.write(json.dumps({"family": case["family"], **row}) + "\n")
    diagnoses = []
    for r in read(root / "coding-confirmation.jsonl.gz"):
        if r["runs"]["aioi_R3"]["status"] != "partial":
            continue
        case = r["case"]
        index = int(case["family"].split("-")[1])
        seed = case["sequence_seed"]
        with TemporaryDirectory() as tmp:
            inp = Path(tmp)
            generate(index % 2, index, inp)
            seq = sequences(
                case["tree"],
                [1, 1, 1] if case["regime"] == "equal" else [0.3, 0.6, 2.1],
                case["codons"],
                seed,
            )
            (inp / "alignment.fasta").write_text(
                "".join(f">{k}\n{v}\n" for k, v in sorted(seq.items()))
            )
            (inp / "initial.nwk").write_text(safe_unquote(nj_start(seq, seed + 91)))
            assert all(sha(inp / k) == v for k, v in case["inputs"].items())
            led = Ledger()
            doc = native(
                {"aioi": aioi}, case | {"model": "GTR+R3"}, inp, inp / "native", led
            )
            assert (
                led.evals == r["runs"]["aioi_R3"]["resources"]["evals"]
                and doc["status"] != "success"
            )
            diagnoses.append(
                {
                    "family": case["family"],
                    "status": doc["status"],
                    "evals": led.evals,
                    "search": {
                        k: v
                        for k, v in doc["search"].items()
                        if isinstance(v, (str, bool, int))
                        and any(
                            t in k
                            for t in (
                                "stop",
                                "reason",
                                "budget",
                                "round",
                                "converge",
                                "complete",
                            )
                        )
                    },
                    "diagnostics": doc.get("diagnostics"),
                    "warnings": doc.get("warnings"),
                }
            )
    (out / "partial-replay.json").write_text(json.dumps(diagnoses, indent=2) + "\n")


if __name__ == "__main__":
    replay(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[1]))
