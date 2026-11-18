"""Shared fixed-tree likelihood and bounded local re-fitting."""

from contextlib import contextmanager
import json
import math
import subprocess

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp


class Profile:
    def __init__(self, process):
        self.process = process
        self.calls = 0
        self.inadmissible = 0
        self.memo = {}

    def values(self, rates, eta):
        key = (*map(float, rates), float(eta))
        if key not in self.memo:
            self.process.stdin.write(" ".join(format(v, ".17g") for v in key) + "\n")
            self.process.stdin.flush()
            line = self.process.stdout.readline().strip()
            if not line:
                raise RuntimeError("Likelihood server terminated")
            self.calls += 1
            if line == "inadmissible":
                self.inadmissible += 1
                values = [-math.inf]
            else:
                values = list(map(float, line.split()))
                if any(math.isnan(v) or v == math.inf for v in values):
                    raise ValueError("Invalid root score")
            self.memo[key] = values
        return self.memo[key]

    def refit(self, initial, axes, eta, mode):
        def value(rates):
            scores = self.values(rates, eta)
            return max(scores) if mode == "max" else float(logsumexp(scores))

        best = (value(initial), tuple(initial))

        def loss(x):
            nonlocal best
            rates = list(initial)
            for axis, coordinate in zip(axes, x):
                rates[axis] = min(20.0, max(0.0, float(np.expm1(coordinate))))
            ll = value(rates)
            if ll > best[0]:
                best = ll, tuple(rates)
            return -ll if math.isfinite(ll) else 1e10

        x = np.log1p([initial[i] for i in axes])
        simplex = np.tile(x, (len(x) + 1, 1))
        for i in range(len(x)):
            simplex[i + 1, i] += 0.04 if x[i] < 2.9 else -0.04
        minimize(
            loss,
            x,
            method="Nelder-Mead",
            bounds=[(0, np.log(21.0))] * len(x),
            options={
                "initial_simplex": simplex,
                "maxiter": 180,
                "xatol": 2e-6,
                "fatol": 1e-8,
            },
        )
        return best


@contextmanager
def server(binary, inputs, tree, mode):
    args = [binary, inputs / "species.nwk", inputs / "mapping.tsv", tree, mode]
    with subprocess.Popen(
        args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    ) as process:
        try:
            yield Profile(process)
        finally:
            process.stdin.close()
            if process.wait(timeout=10):
                raise RuntimeError("Likelihood server failed")


def save(path, data):
    path.write_text(json.dumps(data, allow_nan=False, indent=2) + "\n")


def finite(x):
    return x if math.isfinite(x) else None
