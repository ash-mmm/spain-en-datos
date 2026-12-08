"""Explicit acquisition of official Energía files; audit is separately offline."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from scripts.fetch_housing_sources import ROOT, read_resource, validate_response

CATALOGUE = ROOT / 'data/energy-catalogue.json'


def catalogue():
    return json.loads(CATALOGUE.read_text(encoding='utf-8'))


def validate(raw, kind):
    if kind == 'ree-json':
        data=json.loads(raw)
        if not isinstance(data.get('included'),list) or not data['included']:
            raise ValueError('Empty REData response')
    elif kind == 'ods':
        from io import BytesIO
        from zipfile import ZipFile
        with ZipFile(BytesIO(raw)) as archive:
            if archive.read('mimetype') != b'application/vnd.oasis.opendocument.spreadsheet':
                raise ValueError('Not ODS')
    else: validate_response(raw,kind)


def fetch(resource):
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / 'source'
        response = subprocess.run([
            '/usr/bin/curl', '--fail', '--location', '--silent', '--show-error',
            '--max-time', '90', '--output', str(output),
            '--write-out', '%{url_effective}\n%{content_type}', resource['url'],
        ], check=True, capture_output=True, text=True)
        raw = output.read_bytes()
    validate(raw, resource['format'])
    resolved, content_type = response.stdout.split('\n', 1)
    manifest = dict(source_url=resource['url'], resolved_url=resolved,
                    retrieved_at=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                    content_type=content_type, byte_length=len(raw),
                    sha256=hashlib.sha256(raw).hexdigest())
    for key, content in [('path', raw), ('manifest_path',
            (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode())]:
        path = ROOT / resource[key]
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + '.tmp')
        temporary.write_bytes(content)
        temporary.replace(path)
    print(f"Saved {resource['id']}: {len(raw):,} bytes", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--missing', action='store_true')
    group.add_argument('--refresh', metavar='RESOURCE_ID')
    args = parser.parse_args()
    resources = catalogue()['resources']
    if args.refresh:
        resources = [r for r in resources if r['id'] == args.refresh]
        if not resources:
            parser.error('Unknown resource ID')
    failures = []
    for resource in resources:
        try:
            if args.missing and any((ROOT / resource[k]).exists()
                                   for k in ('path', 'manifest_path')):
                raw, _ = read_resource(resource)
                validate(raw, resource['format'])
                print(f"Verified unchanged: {resource['id']}", flush=True)
            else:
                fetch(resource)
        except Exception as error:
            failures.append(resource['id'])
            print(f"FAILED {resource['id']}: {error}", flush=True)
    if failures:
        raise SystemExit(f"Incomplete acquisition: {', '.join(failures)}")


if __name__ == '__main__':
    main()
