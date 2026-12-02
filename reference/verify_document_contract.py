#!/usr/bin/env python3
"""Development-only schema/inventory check; not a native runtime dependency."""

import argparse
import hashlib
import json
from pathlib import Path

import jsonschema


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--peer-schema-dir", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    preserved = root / "aioi_codex_spec_v0.3.0"
    if args.output and args.output.resolve().is_relative_to(preserved.resolve()):
        parser.error("Cannot overwrite preserved specification bundle")
    manifest = json.loads((root / "schemas/reconciliation_contract_manifest.json").read_text())
    schemas = {}
    for filename, digest in manifest["schemas"].items():
        path = root / "schemas" / filename
        data = path.read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest, filename
        if args.peer_schema_dir:
            assert data == (args.peer_schema_dir / filename).read_bytes(), filename
        schema = json.loads(data)
        jsonschema.Draft202012Validator.check_schema(schema)
        schemas[filename] = schema
    standalone = json.loads((root / "schemas/fixed_reconciliation_state.schema.json").read_text())
    embedded = json.loads((root / "schemas/run.schema.json").read_text())["$defs"]["fixedReconciliationState"]
    assert {k: v for k, v in standalone.items() if k not in ("$schema", "$id")} == embedded
    fixture = json.loads((root / "examples/reconciliation/toy_document.json").read_text())
    jsonschema.Draft202012Validator(schemas["reconciliation_document.schema.json"]).validate(fixture)
    original = json.loads((preserved / "manifest_sha256.json").read_text())
    for filename, digest in original["files"].items():
        assert hashlib.sha256((preserved / filename).read_bytes()).hexdigest() == digest, filename
    result = {"status": "passed", "schemas": manifest["schemas"], "peer_bytes_checked": bool(args.peer_schema_dir),
              "preserved_bundle_files_checked": len(original["files"]), "fixture": "synthetic display document, not an aioi output"}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n")
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
