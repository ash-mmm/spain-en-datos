"""Explicit acquisition of crime snapshots; offline audits never call this module."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "data/crime-catalogue.json"


def catalogue():
    return json.loads(CATALOGUE.read_text(encoding="utf-8"))


def read_resource(resource, root=ROOT):
    raw = (root / resource["path"]).read_bytes()
    manifest = json.loads((root / resource["manifest_path"]).read_text(encoding="utf-8"))
    if (manifest["source_url"] != resource["url"]
            or manifest["byte_length"] != len(raw)
            or manifest["sha256"] != hashlib.sha256(raw).hexdigest()):
        raise ValueError(f"Provenance mismatch: {resource['path']}")
    if datetime.fromisoformat(manifest["retrieved_at"]).tzinfo is None:
        raise ValueError("Retrieval timestamp needs a timezone")
    return raw, manifest


def fetch(resource):
    with urlopen(resource["url"], timeout=90) as response:
        raw = response.read()
        manifest = {
            "source_url": resource["url"], "resolved_url": response.url,
            "content_type": response.headers.get("Content-Type"),
            "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "byte_length": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
        }
    # Reject error pages before replacing any saved pair.
    if resource["format"] == "px" and b"DATA=" not in raw:
        raise ValueError("Response is not a PC-Axis table")
    if resource["format"] == "csv" and b";" not in raw.splitlines()[0]:
        raise ValueError("Response is not a semicolon-separated table")
    if resource["format"] == "pdf" and not raw.startswith(b"%PDF"):
        raise ValueError("Response is not a PDF")
    for name, content in [(resource["path"], raw), (resource["manifest_path"],
                          (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode())]:
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_bytes(content)
        temporary.replace(path)
    print(f"Saved {resource['path']}: {len(raw):,} bytes", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--missing", action="store_true")
    group.add_argument("--refresh", metavar="RESOURCE_ID")
    args = parser.parse_args()
    resources = catalogue()["resources"]
    if args.refresh:
        resources = [r for r in resources if r["id"] == args.refresh]
        if not resources:
            parser.error("Unknown resource ID")
    for resource in resources:
        exists = [(ROOT / resource[key]).exists() for key in ("path", "manifest_path")]
        if args.missing and any(exists):
            read_resource(resource)  # A partial pair fails; do not silently replace it.
            print(f"Verified unchanged: {resource['id']}", flush=True)
        else:
            fetch(resource)


if __name__ == "__main__":
    main()
