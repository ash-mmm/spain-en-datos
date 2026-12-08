"""Explicit economy-source acquisition; audits run offline without this command."""

import argparse
import json
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import subprocess
import tempfile

from scripts.fetch_housing_sources import ROOT, fetch as urllib_fetch, read_resource, validate_response

CATALOGUE = ROOT / "data/economy-catalogue.json"


def fetch(resource):
    if resource.get("transport") != "system-curl":
        return urllib_fetch(resource)
    # System curl uses the OS certificate store for the Comercio certificate
    # chain. TLS verification remains enabled; never use --insecure.
    with tempfile.TemporaryDirectory() as temporary:
        output = Path(temporary) / "response"
        result = subprocess.run(
            ["/usr/bin/curl", "--fail", "--location", "--silent", "--show-error",
             "--max-time", "90", "--output", str(output),
             "--write-out", "%{url_effective}\\n%{content_type}", resource["url"]],
            check=True, capture_output=True, text=True)
        raw = output.read_bytes()
    validate_response(raw, resource["format"])
    resolved, content_type = result.stdout.split("\n", 1)
    manifest = dict(source_url=resource["url"], resolved_url=resolved,
                    content_type=content_type,
                    retrieved_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    byte_length=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    for name, content in [(resource["path"], raw), (resource["manifest_path"],
                          (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode())]:
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_bytes(content)
        temporary.replace(path)
    print(f"Saved {resource['id']}: {len(raw):,} bytes", flush=True)


def catalogue():
    return json.loads(CATALOGUE.read_text(encoding="utf-8"))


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
        if resources[0].get("reused"):
            parser.error("Reused snapshots cannot be refreshed here; preserve their original owner workflow")
    failures = []
    for resource in resources:
        exists = [(ROOT / resource[key]).exists() for key in ("path", "manifest_path")]
        try:
            if resource.get("reused") or (args.missing and any(exists)):
                read_resource(resource)
                print(f"Verified unchanged: {resource['id']}", flush=True)
            else:
                fetch(resource)
        except Exception as error:
            failures.append(resource['id'])
            print(f"FAILED {resource['id']}: {error}", flush=True)
    if failures:
        raise SystemExit(f"Incomplete acquisition: {', '.join(failures)}")


if __name__ == "__main__":
    main()
