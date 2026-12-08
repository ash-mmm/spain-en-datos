"""Explicit housing source acquisition. Audit commands never fetch data."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import is_zipfile
from io import BytesIO

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "data/housing-catalogue.json"


def catalogue():
    return json.loads(CATALOGUE.read_text(encoding="utf-8"))


def read_resource(resource, root=ROOT):
    raw = (root / resource["path"]).read_bytes()
    manifest = json.loads((root / resource["manifest_path"]).read_text(encoding="utf-8"))
    if (manifest["source_url"] != resource["url"]
            or manifest["byte_length"] != len(raw)
            or manifest["sha256"] != hashlib.sha256(raw).hexdigest()):
        raise ValueError(f"Provenance mismatch: {resource['id']}")
    if datetime.fromisoformat(manifest["retrieved_at"]).tzinfo is None:
        raise ValueError("Retrieval timestamp must include timezone")
    return raw, manifest


def validate_response(raw, kind):
    if not raw:
        raise ValueError("Empty response")
    if kind == "csv" and (b";" not in raw.splitlines()[0] or b"<html" in raw[:500].lower()):
        raise ValueError("Not a semicolon-separated CSV")
    if kind == "px" and b"DATA=" not in raw:
        raise ValueError("Not a PC-Axis table")
    if kind == "pdf" and not raw.startswith(b"%PDF"):
        raise ValueError("Not a PDF")
    if kind == "xlsx" and not is_zipfile(BytesIO(raw)):
        raise ValueError("Not an XLSX archive")
    if kind == "xls" and not (raw.startswith(bytes.fromhex("d0cf11e0a1b11ae1")) or is_zipfile(BytesIO(raw))):
        raise ValueError("Not a binary Excel workbook")
    if kind == "json":
        data = json.loads(raw)
        if data.get("class") != "dataset" or "value" not in data:
            raise ValueError("Not a JSON-stat dataset")
    if kind == "html" and b"<html" not in raw[:2000].lower():
        raise ValueError("Not HTML")


def fetch(resource):
    with urlopen(resource["url"], timeout=90) as response:
        raw = response.read()
        manifest = {
            "source_url": resource["url"], "resolved_url": response.url,
            "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "content_type": response.headers.get("Content-Type"),
            "byte_length": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
        }
    validate_response(raw, resource["format"])
    for name, content in [(resource["path"], raw), (resource["manifest_path"],
                          (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode())]:
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_bytes(content)
        temporary.replace(path)
    print(f"Saved {resource['id']}: {len(raw):,} bytes", flush=True)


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
    failures = []
    for resource in resources:
        try:
            if args.missing and any((ROOT / resource[k]).exists() for k in ("path", "manifest_path")):
                read_resource(resource)
                print(f"Verified unchanged: {resource['id']}", flush=True)
            else:
                fetch(resource)
        except Exception as error:
            failures.append(resource["id"])
            print(f"FAILED {resource['id']}: {error}", flush=True)
    if failures:
        raise SystemExit(f"Not saved: {', '.join(failures)}")


if __name__ == "__main__":
    main()
