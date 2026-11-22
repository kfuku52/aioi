"""Reproduce the independently seeded 1,000-tip heterogeneous, correct-start control."""
import argparse
from pathlib import Path
import random
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "benchmarks/cpu_budget_r4"))
from run import generate, MODELS, run


def make_inputs(directory, datatype):
    inputs = generate(directory, 250, 1000, datatype)
    _, alphabet, length = MODELS[datatype]
    rng = random.Random(9771)
    probabilities = [.008, .035, .09, .19] * (length // 4)
    rng.shuffle(probabilities)
    sequences = {}

    def grow(first, last, sequence):
        if last - first == 1:
            sequences[first] = sequence
            return f"g{first:05d}:0.08"
        middle = (first + last) // 2
        children = []
        for start, end in [(first, middle), (middle, last)]:
            child = "".join(rng.choice(alphabet.replace(c, "")) if rng.random() < p else c
                            for c, p in zip(sequence, probabilities))
            children.append(grow(start, end, child))
        return "(" + ",".join(children) + "):0.08"

    tree = grow(0, 1000, "".join(rng.choices(alphabet, k=length)))
    inputs["gene-tree"].write_text(tree.removesuffix(":0.08") + ";\n")
    inputs["alignment"].write_text("".join(f">g{i:05d}\n{sequences[i]}\n" for i in range(1000)))
    return inputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--aioi", required=True, type=Path)
    parser.add_argument("--directory", required=True, type=Path)
    args = parser.parse_args()
    root = args.directory.resolve()
    root.mkdir(parents=True, exist_ok=False)
    controls = SimpleNamespace(sequence_only=False, wall_limit=300, fixed_work=None)
    for datatype in MODELS:
        inputs = make_inputs(root / datatype / "inputs", datatype)
        arms = [("baseline", args.baseline), ("candidate", args.aioi)]
        if datatype == "aa":
            arms.reverse()
        for arm, program in arms:
            result = run(program.resolve(), inputs, root / datatype / arm, datatype,
                         1000, 250, 90, controls)
            if result["exit"] not in (0, 6) or result["scores"] is None:
                raise RuntimeError(f"Unexpected outcome for {datatype} {arm}: {result['status']}")
