"""Independent small-tree checks of inside/outside and shared IQ-TREE rates."""

import json
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from common import HERE, Ledger, generate, key, safe_unquote
from rate import posterior

# isort: split
from event_counts import shape

sys.path.insert(0, str(HERE.parent / "transfer_history_diagnostics"))
from masses import SplitMasses, observed_splits


def verify_posterior():
    species = "((A,B),(C,D));"
    mapping = {"a": "A", "b": "B", "c": "C", "d": "D", "a2": "A"}
    count = 0
    max_prob_error = 0.0
    max_ll_error = 0.0
    for raw in ["(((a,c),(d,b)),a2);", "(((a,a2),b),(c,d));"]:
        for t in (0, 0.03, 0.2):
            rates = {"duplication": 0.1, "transfer": t, "loss": 0.5}
            ll, events = posterior(species, mapping, raw, rates)
            solver = SplitMasses(species, mapping, rates)
            expected = {}
            for s in observed_splits(shape(raw)):
                ref = solver.evaluate(shape(raw), 0, s)
                expected.update({key(k): v for k, v in ref[3].items()})
                max_ll_error = max(max_ll_error, abs(ref[0] - ll))
                count += 1
            for k in expected.keys() | events.keys():
                max_prob_error = max(
                    max_prob_error, abs(expected.get(k, 0) - events.get(k, 0))
                )
    assert max_ll_error < 1e-9 and max_prob_error < 1e-9
    return {
        "splits": count,
        "max_logL_error": max_ll_error,
        "max_probability_error": max_prob_error,
    }


def verify_iq(iq):
    with TemporaryDirectory() as t:
        root = Path(t)
        case = generate(0, 0, root)
        n = case["sites"]
        start = root / "initial.nwk"
        start.write_text(safe_unquote(start.read_text()))
        fixed = "GTR{1.3,2.7,.8,.7,2.5}+F{.1,.2,.3,.4}"
        p = root / "parts.nex"
        p.write_text(
            "#nexus\nbegin sets;\n"
            + "".join(f"charset p{j} = {j}-{n}\\3;\n" for j in range(1, 4))
            + "charpartition scheme = "
            + ", ".join(f"{fixed}:p{j}" for j in range(1, 4))
            + ";\nend;\n"
        )
        Ledger().run(
            [
                iq,
                "-s",
                root / "alignment.fasta",
                "-p",
                p,
                "-nt",
                "1",
                "-seed",
                "7",
                "--keep-ident",
                "-t",
                start,
                "-pre",
                root / "test",
            ],
            root,
        )
        # The fitted per-partition substitution models are printed in the
        # simulation command or in the machine-readable best_scheme.nex.
        scheme = root / "test.best_model.nex"
        if not scheme.exists():
            scheme = root / "test.best_scheme.nex"
        model = scheme.read_text()
        fits = re.findall(r"GTR\{([^}]+)\}\+FU?\{([^}]+)\}", model, re.IGNORECASE)
        assert len(fits) == 3, model
        for rates, freq in fits:
            assert np.allclose(
                list(map(float, rates.split(","))), [1.3, 2.7, 0.8, 0.7, 2.5]
            )
            assert np.allclose(list(map(float, freq.split(","))), [0.1, 0.2, 0.3, 0.4])
        return {"shared_models": len(fits), "model": fixed, "scheme": model}


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "posterior": verify_posterior(),
                "partition": verify_iq(Path(sys.argv[1])),
            },
            indent=2,
        )
    )
