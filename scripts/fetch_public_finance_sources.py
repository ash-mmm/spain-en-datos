"""Explicit source acquisition; audits and notebook execution remain offline."""

import argparse
import json
import hashlib
from datetime import datetime, timezone
from http.cookiejar import CookieJar
from urllib.request import build_opener, HTTPCookieProcessor
from scripts.fetch_housing_sources import ROOT, read_resource, validate_response

CATALOGUE = ROOT / "data/public-finance-catalogue.json"


def catalogue():
    return json.loads(CATALOGUE.read_text())


def fetch(resource):
    opener = build_opener(HTTPCookieProcessor(CookieJar()))
    for url in resource.get("session_urls", []):
        with opener.open(url, timeout=30) as response:
            response.read()
    with opener.open(resource['url'], timeout=45) as response:
        raw = response.read()
        manifest = {'source_url': resource['url'], 'resolved_url': response.url,
                    'retrieved_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                    'content_type': response.headers.get('Content-Type'),
                    'byte_length': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
                    'session_urls': resource.get('session_urls', [])}
    validate_response(raw, resource['format'])
    if b'sesion_expirada' in raw or b'Su sesi\xc3\xb3n ha expirado' in raw:
        raise ValueError('Expired anonymous source session')
    for key, content in [('path', raw), ('manifest_path', (json.dumps(manifest, ensure_ascii=False, indent=2)+'\n').encode())]:
        path = ROOT / resource[key]
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix+'.tmp')
        temporary.write_bytes(content)
        temporary.replace(path)
    print(f"Saved {resource['id']}: {len(raw):,} bytes", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--missing", action="store_true")
    choice.add_argument("--refresh", metavar="RESOURCE_ID")
    args = parser.parse_args()
    resources = catalogue()["resources"]
    if args.refresh:
        resources = [r for r in resources if r["id"] == args.refresh]
        if not resources or resources[0].get("reused"):
            parser.error("Unknown or reused resource; preserve the owning snapshot workflow")
    failures = []
    for resource in resources:
        try:
            if resource.get("reused") or (args.missing and any(
                    (ROOT / resource[k]).exists() for k in ("path", "manifest_path"))):
                read_resource(resource)
                print(f"Verified unchanged: {resource['id']}", flush=True)
            else:
                fetch(resource)
        except Exception as error:
            failures.append(resource['id'])
            print(f"FAILED {resource['id']}: {error}", flush=True)
    if failures:
        raise SystemExit(f"Not saved: {', '.join(failures)}")


if __name__ == "__main__":
    main()
