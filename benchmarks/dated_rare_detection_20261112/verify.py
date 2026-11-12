"""Fixed-input CLI comparison with a scaled, independent DOP853 normalizer."""
import argparse
import json
import math
import subprocess
from dataclasses import dataclass
from pathlib import Path

from scipy.integrate import solve_ivp


@dataclass(frozen=True)
class Case:
    name: str
    detection: tuple[float, ...]
    rates: tuple[float, float, float]
    stem: float = 1.0

    @property
    def species(self):
        return "ABC"[:len(self.detection)]


def union(probabilities):
    result = 0.0
    for probability in probabilities:
        result += (1 - result) * probability
    return result


def oracle(case, origin):
    """Solve in units of maximum tip detection to keep rare values O(1)."""
    scale = max(case.detection)
    d, t, loss = case.rates
    count = len(case.detection)

    def integrate(initial, duration, transfer):
        if duration == 0:
            return initial, 0.0

        def rhs(_, state):
            y = state[:-1]
            return [
                value * (d * (1 - scale * value) - loss)
                + transfer * (1 - scale * value) * (
                    math.fsum(y[j] for j in range(len(y)) if j != i)
                    / max(1, len(y) - 1)
                )
                for i, value in enumerate(y)
            ] + [math.fsum(y)]

        result = solve_ivp(
            rhs, (0, duration), [*initial, 0.0],
            method="DOP853", rtol=2e-13, atol=2e-14,
        )
        if not result.success:
            raise RuntimeError(result.message)
        return result.y[:-1, -1], result.y[-1, -1]

    initial = [value / scale for value in case.detection]
    if count == 1:
        crown, branch_integral, branch_volume = initial[0], 0.0, 0
    else:
        branches, branch_integral = integrate(initial, 1.0, t)
        crown, branch_volume = union(branches * scale) / scale, count
    if origin == "crown":
        return crown * scale
    _, stem_integral = integrate([crown], case.stem, 0.0)
    return scale * (stem_integral + branch_integral) / (case.stem + branch_volume)


def zero_rate_raw_log(case, origin):
    present = [rho for rho in case.detection if rho]
    log_mass = math.fsum(math.log(rho) for rho in present)
    if origin == "crown" or len(case.detection) == 1:
        return log_mass
    volume = len(case.detection) + case.stem
    if len(present) == 1:
        return log_mass + math.log((1 + case.stem) / volume)
    return log_mass + math.log(case.stem / volume)


def run(binary, work, case, origin, condition):
    present = [name for name, rho in zip(case.species, case.detection) if rho]
    species_tree = {
        1: "A;",
        2: "(A:1,B:1);",
        3: "((A:1,B:1):0,C:1);",
    }[len(case.detection)]
    gene_tree = present[0].lower() + ";" if len(present) == 1 else (
        "(" + ",".join(f"{name.lower()}:0.1" for name in present) + ");"
    )
    work.mkdir(exist_ok=True)
    inputs = {
        "--species-tree": ("species.nwk", species_tree),
        "--gene-tree": ("gene.nwk", gene_tree),
        "--alignment": ("alignment.fa", "".join(f">{x.lower()}\nACGT\n" for x in present)),
        "--mapping": (
            "mapping.tsv", "gene\tspecies\n" + "".join(f"{x.lower()}\t{x}\n" for x in present),
        ),
        "--species-quality": (
            "quality.tsv",
            "species\tdetection_prob\n"
            + "".join(f"{x}\t{rho}\n" for x, rho in zip(case.species, case.detection)),
        ),
        "--dtl-parameters": (
            "rates.json", json.dumps(dict(zip(("duplication", "transfer", "loss"), case.rates))),
        ),
    }
    command = [str(binary.resolve()), "evaluate"]
    for flag, (name, content) in inputs.items():
        path = work / name
        path.write_text(content)
        command += [flag, str(path)]
    command += [
        "--datatype", "dna", "--model", "JC", "--species-units", "time",
        "--parameter-mode", "fixed", "--stem-length", str(case.stem),
        "--reconciliation", "DTL" if case.rates[1] else "DL",
        "--origin", origin, "--ascertainment", condition, "--root-support", "off",
    ]
    proc = subprocess.run(command, capture_output=True, text=True, timeout=30)
    output = json.loads(proc.stdout) if proc.stdout else {}
    return {
        "exit": proc.returncode, "stderr": proc.stderr,
        "z": output.get("solver", {}).get("ascertainment_probability"),
        "log_reconciliation": output.get("scores", {}).get("log_reconciliation"),
    }


def main():
    parser = argparse.ArgumentParser()
    for argument in ("baseline", "candidate", "output"):
        parser.add_argument(f"--{argument}", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    cases = [
        Case("singleton-zero", (1e-18,), (0, 0, 0)),
        Case("singleton-birth-loss", (1e-200,), (0.7, 0, 0.2)),
        Case("singleton-critical", (1e-8,), (0.3, 0, 0.3)),
        Case("singleton-subcritical", (1e-18,), (0.2, 0, 0.7)),
        Case("two-zero", (1e-18, 2e-18), (0, 0, 0)),
        Case("two-zero-large", (1e-4, 2e-4), (0, 0, 0)),
        Case("two-zero-near-threshold", (2e-7, 4e-7), (0, 0, 0)),
        Case("simultaneous-mixed-zero", (0, 1e-18, 2e-18), (0, 0, 0)),
        Case("simultaneous-zero-stem", (0, 1e-18, 0), (0, 0, 0), 0),
        Case("two-unequal-transfer", (1e-18, 3e-22), (0.4, 0.6, 0.2)),
        Case("two-symmetric-transfer", (1e-12, 1e-12), (0.3, 0.4, 0.3)),
        Case("two-ordinary-transfer", (0.4, 0.9), (0.3, 0.4, 0.3)),
    ]
    records = []
    for case in cases:
        for origin in ("crown", "uniform"):
            z = oracle(case, origin)
            if case.name == "two-symmetric-transfer":
                birth, loss = case.rates[0] + case.rates[1], case.rates[2]
                diff = birth - loss
                rho = case.detection[0]
                endpoint = rho * math.exp(diff) / (1 + rho * birth * math.expm1(diff) / diff)
                analytic_crown = union([endpoint, endpoint])
                if origin == "crown":
                    assert math.isclose(z, analytic_crown, rel_tol=2e-12)
            arms = {}
            for arm in ("baseline", "candidate"):
                arms[arm] = {
                    condition: run(
                        getattr(args, arm), args.output / case.name, case, origin, condition,
                    )
                    for condition in ("none", "at-least-one")
                }
            expected_raw = zero_rate_raw_log(case, origin) if not any(case.rates) else None
            # For singleton models with events, the independent closed form is
            # exercised by the native unit test. Here test CLI score replay.
            raw, conditioned = (arms["candidate"][mode] for mode in ("none", "at-least-one"))
            if expected_raw is None:
                expected_raw = raw["log_reconciliation"]
            relative_error = abs(conditioned["z"] / z - 1)
            log_error = abs(conditioned["log_reconciliation"] - (expected_raw - math.log(z)))
            assert raw["exit"] == conditioned["exit"] == 0, (case, origin, arms)
            assert relative_error < 5e-8 and log_error < 5e-8, (case, origin, relative_error, log_error)
            assert abs(raw["log_reconciliation"] - expected_raw) < 5e-8
            if case.name in ("two-zero-large", "two-ordinary-transfer"):
                assert arms["candidate"] == arms["baseline"], (case, origin, arms)
            records.append({
                "case": case.name, "detection": case.detection, "rates": case.rates,
                "stem": case.stem, "origin": origin, "expected_z": z, "expected_raw": expected_raw,
                "relative_z_error": relative_error, "conditional_log_error": log_error, **arms,
            })
    summary = {
        "rows": len(records),
        "max_relative_z_error": max(row["relative_z_error"] for row in records),
        "max_conditional_log_error": max(row["conditional_log_error"] for row in records),
        "baseline_conditioned_failures": sum(row["baseline"]["at-least-one"]["exit"] != 0 for row in records),
        "candidate_conditioned_failures": sum(row["candidate"]["at-least-one"]["exit"] != 0 for row in records),
    }
    (args.output / "verification.json").write_text(json.dumps({**summary, "records": records}, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
