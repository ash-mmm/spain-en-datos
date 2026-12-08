"""Explicit population-source acquisition; audits run offline without this command."""

import argparse
import json

from scripts.fetch_crime_sources import ROOT, fetch, read_resource

CATALOGUE = ROOT / "data/population-catalogue.json"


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
