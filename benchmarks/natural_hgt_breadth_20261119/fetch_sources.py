"""Fetch only the byte-locked public inputs; never replace a mismatched file."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen


def verify(path, entry):
    with path.open("rb") as fp:
        return (
            path.stat().st_size == entry["bytes"]
            and hashlib.file_digest(fp, "sha256").hexdigest() == entry["sha256"]
        )


def fetch(cache):
    cache.mkdir(exist_ok=True, parents=True)
    for entry in json.loads(Path(__file__).with_name("sources.json").read_text()):
        f = cache / entry["name"]
        if f.exists():
            if not verify(f, entry):
                raise ValueError(f"Existing source differs: {f}")
            continue
        with NamedTemporaryFile(dir=cache, delete=False) as target:
            part = Path(target.name)
        try:
            req = Request(
                entry["url"], headers={"User-Agent": "aioi-public-hgt-benchmark/1.0"}
            )
            with part.open("wb") as fp, urlopen(req, timeout=120) as stream:
                for chunk in iter(lambda: stream.read(1 << 20), b""):
                    fp.write(chunk)
            if not verify(part, entry):
                raise ValueError(
                    f"Upstream bytes differ for {f.name}; inspect before replacing the inventory"
                )
            part.replace(f)
        finally:
            part.unlink(missing_ok=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source_cache", type=Path)
    fetch(p.parse_args().source_cache)
