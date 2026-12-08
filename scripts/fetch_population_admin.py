"""Explicit acquisition of catalogued OPI/Eurostat sources; preparation stays offline."""

import argparse
import json
import re
import hashlib
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import subprocess
import tempfile
from pathlib import Path

from scripts.fetch_crime_sources import ROOT, read_resource

CATALOGUE = ROOT / "data/population-administrative-catalogue.json"
BASE = "data/raw/population-administrative"



def resource(key, url, kind, label=None):
    return {"id": key, "url": url, "format": kind, "label": label or key,
            "path": f"{BASE}/{key}/source.{kind}", "manifest_path": f"{BASE}/{key}/source.{kind}.manifest.json"}


def fetch(r):
    if r['format'] == 'transcription':
        raise ValueError('A transcription must be reviewed manually against its linked reports, never downloaded over the saved JSON.')
    request = Request(r['url'], headers={'User-Agent': 'Mozilla/5.0 (compatible; EspanaEnDatos source snapshot)'})
    try:
        with urlopen(request, timeout=90) as response:
            raw = response.read(); resolved = response.url; content_type = response.headers.get('Content-Type')
    except HTTPError as error:
        if error.code != 403: raise
        # Some public publication servers reject urllib's TLS/client request.
        # Curl is an alternative HTTP client, not an authenticated access path.
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'download'
            result = subprocess.run(['curl', '--fail', '--location', '--max-time', '90', '--silent', '--show-error',
                                     '--user-agent', 'Mozilla/5.0', '--output', str(target), '--write-out', '%{json}', r['url']],
                                    check=True, capture_output=True)
            info = json.loads(result.stdout); raw = target.read_bytes()
            resolved = info['url_effective']; content_type = info['content_type']
    manifest = {'source_url': r['url'], 'resolved_url': resolved, 'content_type': content_type,
                'retrieved_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                'byte_length': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    if r['format'] == 'pdf' and not raw.startswith(b'%PDF'): raise ValueError('Not a PDF')
    if r['format'] == 'xlsx' and not raw.startswith(b'PK'): raise ValueError('Not an XLSX')
    if r['format'] == 'px' and not re.search(rb'DATA\s*=', raw): raise ValueError('Not PC-Axis')
    for key, content in [('path', raw), ('manifest_path', (json.dumps(manifest, ensure_ascii=False, indent=2)+'\n').encode())]:
        path = ROOT / r[key]; path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix+'.tmp'); temporary.write_bytes(content); temporary.replace(path)
    print(f"Saved {r['id']}: {len(raw):,} bytes", flush=True)


def saved(resource):
    if (ROOT / resource["path"]).exists() or (ROOT / resource["manifest_path"]).exists():
        read_resource(resource)
    else:
        fetch(resource)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--missing', action='store_true')
    group.add_argument('--refresh', metavar='RESOURCE_ID')
    args = parser.parse_args()
    resources = json.loads(CATALOGUE.read_text())['resources']
    if args.refresh:
        resources = [r for r in resources if r['id'] == args.refresh]
        if not resources: parser.error('Unknown resource')
    failures = []
    for r in resources:
        try:
            if args.refresh: fetch(r)
            else: saved(r)
        except Exception as error:
            print(f"FAILED {r['id']}: {error}", flush=True); failures.append(r['id'])
    if failures: raise SystemExit(', '.join(failures))


if __name__ == '__main__': main()
