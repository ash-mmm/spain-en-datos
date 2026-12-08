"""Explicit network acquisition: python -m scripts.fetch_labour_sources --missing."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from urllib.request import urlopen

from scripts.labour_data import ROOT, load_catalogue, load_raw, validate_raw_shape


def fetch(entry):
    with urlopen(entry["source_url"], timeout=90) as response:
        raw = response.read()
    validate_raw_shape(json.loads(raw))
    manifest = {
        **{field: entry[field] for field in ("table_id", "source_url", "table_url")},
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sha256": hashlib.sha256(raw).hexdigest(), "byte_length": len(raw),
    }
    contents = [(entry["raw_path"], raw), (entry["manifest_path"],
                 (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))]
    # Individual replacements are atomic; load_raw detects interrupted source/manifest pairs.
    for name, content in contents:
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_bytes(content)
        temporary.replace(path)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--missing", action="store_true", help="Acquire only absent snapshot pairs")
    group.add_argument("--refresh", metavar="TABLE_ID", help="Explicitly replace one snapshot; review before preparing")
    args = parser.parse_args()
    entries = load_catalogue()
    if args.refresh:
        entries = [entry for entry in entries if entry["table_id"] == args.refresh]
        if not entries:
            parser.error("Table ID is not in the catalogue")
    for entry in entries:
        present = [(ROOT / entry[field]).exists() for field in ("raw_path", "manifest_path")]
        if args.missing and any(present):
            load_raw(entry)  # Also detects partial pairs; never silently repairs/replaces inputs.
            print(f"{entry['table_id']}: verified existing snapshot; unchanged", flush=True)
            continue
        manifest = fetch(entry)
        print(f"{entry['table_id']}: saved {manifest['byte_length']:,} bytes, SHA-256 {manifest['sha256']}", flush=True)


if __name__ == "__main__":
    main()
