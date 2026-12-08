"""Offline Sanidad source inventory and evidence checks; no website exports."""

import argparse
from collections import Counter
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

import openpyxl

from scripts.fetch_health_sources import catalogue, validate
from scripts.fetch_housing_sources import ROOT, read_resource

OUTPUT = ROOT / 'data/health-source-audit.json'
REGIONS = ['ANDALUC', 'ARAG', 'ASTURIAS', 'BALEARES', 'CANARIAS', 'CANTABRIA',
           'CASTILLA', 'CATALU', 'VALENCIANA', 'EXTREMADURA', 'GALICIA', 'MADRID',
           'MURCIA', 'NAVARRA', 'VASCO', 'RIOJA', 'CEUTA', 'MELILLA']


def pdf_tool(name):
    configured = os.environ.get('HEALTH_POPPLER_BIN')
    candidates = [Path(configured) / name] if configured else []
    found = shutil.which(name)
    if found:
        candidates.append(Path(found))
    candidates.append(Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/poppler/bin' / name)
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    raise RuntimeError('Poppler is needed to inspect PDFs. Set HEALTH_POPPLER_BIN to its bin directory.')


def pdf_pages(path):
    text = subprocess.run([pdf_tool('pdftotext'), '-layout', str(path), '-'],
                          check=True, capture_output=True, text=True).stdout
    pages = text.split('\f')
    if not pages[-1].strip():
        pages.pop()
    if not pages or not any(p.strip() for p in pages):
        raise ValueError(f'No extractable PDF text: {path}')
    return pages


def pdf_inventory(resource):
    pages = pdf_pages(ROOT / resource['path'])
    result = dict(page_count=len(pages), pages=[])
    for number, page in enumerate(pages, 1):
        lines = [' '.join(line.split()) for line in page.splitlines() if line.strip()]
        rows = []
        if resource.get('family') == 'waiting-list':
            for line in lines:
                if (any(region in line.upper()[:35] for region in REGIONS)
                        or line.startswith('TOTAL ')) and re.search(r'\d|--', line):
                    rows.append(line)
        result['pages'].append(dict(page=number, heading=lines[:6],
            # Counts of printed tokens, NOT counts of missing observations.
            printed_missing_tokens=dict(Counter(re.findall(r'(?<!\S)(?:-|--|\.\.|n\.d\.|s\.d\.)(?!\S)', page, re.I))),
            table_rows=rows,
            notes=[line for line in lines if re.search(
                r'provisional|sin datos|no disponible|no incluye|no incluid|no se incluye|rectific|poblaci.n informante|hasta el a.o|fuente:|nota:|glosario|rotura|c.mputo|en esta edici.n|sin cita asignada', line, re.I)]))
    if resource.get('family') == 'waiting-list':
        if not any(p['table_rows'] for p in result['pages']):
            raise ValueError(f"No waiting-list evidence rows: {resource['id']}")
        year = resource['period'][:4]
        month = 'junio' if resource['period'][5:7] == '06' else 'diciembre'
        if year not in pages[0] or month not in pages[0].lower():
            raise ValueError(f"Unexpected reporting period: {resource['id']}")
        result['period'] = resource['period']
        result['supported_dimensions'] = ['territory', 'specialty or selected procedure', 'indicator']
        result['units'] = ['patients on list', 'days', 'patients per 1,000 people in the SNS health-card database', 'percent']
        result['demographic_filters'] = []
        if resource['geography'] == 'regional':
            result['mapped_samples'] = []
            for number, unit in [(3, 'patients on surgical waiting list'), (4, 'days waiting at reporting date')]:
                lines = pages[number-1].splitlines()
                row = next(line for line in lines if line.strip().startswith('CANARIAS '))
                token = row.split()[1]
                if not re.fullmatch(r'\d[\d.]*', token):
                    raise ValueError('Unexpected Canarias general-surgery sample')
                result['mapped_samples'].append(dict(page=number, territory='Canarias',
                    category='Cirugía General y de Digestivo', period=resource['period'],
                    unit=unit, raw_token=token, value=int(token.replace('.', '')),
                    row=' '.join(row.split())))
    if resource.get('family') == 'siap':
        intro = ' '.join(pages[0].split())
        result['intro'] = intro
        result['territory'] = resource['territory']
        result['coverage_status'] = 'Graphical report; labels are not a complete machine-readable observation grid'
        result['stated_years_in_introduction'] = sorted(set(map(int,re.findall(r'\b20\d{2}\b', intro))))
    return result


def workbook_inventory(raw):
    book = openpyxl.load_workbook(BytesIO(raw), data_only=True, read_only=True)
    results = []
    for sheet in book:
        rows = list(sheet.values)
        numeric = []
        markers = Counter()
        years = set()
        for r, row in enumerate(rows, 1):
            for c, value in enumerate(row, 1):
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    numeric.append(dict(cell=f'{openpyxl.utils.get_column_letter(c)}{r}', value=value))
                if isinstance(value, str):
                    if value.strip() in ('-', '--', '..', '...', 'n.d.', 's.d.') or value.startswith('#'):
                        markers[value] += 1
                    years.update(map(int,re.findall(r'\b(?:19|20)\d{2}\b', value)))
                elif isinstance(value, int) and 1990 <= value <= 2026 and r <= 10:
                    years.add(value)
        # Full labels remain in the raw workbook; header and cell coordinates make
        # the audit inspectable without treating every number (e.g. a year) as data.
        annual_blocks = []
        for i, row in enumerate(rows):
            if len(row) >= 12 and list(row[2:12]) == list(range(2014, 2024)):
                end = next((j for j in range(i+1, len(rows))
                            if len(rows[j]) < 2 or rows[j][1] is None), len(rows))
                entries = []
                for j in range(i+1, end):
                    entries.append(dict(row=j+1, label=rows[j][1], values=list(rows[j][2:12])))
                title = next((rows[j][1] for j in range(i-1,-1,-1)
                              if len(rows[j])>1 and isinstance(rows[j][1],str)
                              and 'TABLA' in rows[j][1]), None)
                annual_blocks.append(dict(header_row=i+1, title=title,
                    years=list(range(2014,2024)), rows=entries,
                    blank_year_cells_including_headings=sum(v is None for entry in entries for v in entry['values']),
                    partial_numeric_rows=[entry['row'] for entry in entries
                        if any(isinstance(v,(int,float)) for v in entry['values'])
                        and any(v is None for v in entry['values'])]))
        results.append(dict(sheet=sheet.title, rows=len(rows),
            columns=max((len(r) for r in rows),default=0),
            header_rows=[dict(row=i,values=list(r)) for i,r in enumerate(rows[:12],1)],
            years_mentioned=sorted(years), explicit_missing_or_error_tokens=dict(markers),
            numeric_cell_count=len(numeric), samples=numeric[:3] + numeric[-3:],
            annual_blocks=annual_blocks))
    book.close()
    return dict(sheets=results, warning='Blank layout cells are not a missing-observation count. Years mentioned include notes; audited data coverage is recorded in the source report.')


def audit():
    config = catalogue()
    ids = [r['id'] for r in config['resources']]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate resource IDs')
    result = dict(schema_version=1, scope=config['scope'], resources={}, source_bytes=0)
    for resource in config['resources']:
        raw, manifest = read_resource(resource)
        validate(raw, resource['format'])
        entry = dict(sha256=manifest['sha256'], byte_length=len(raw), role=resource['role'])
        result['source_bytes'] += len(raw)
        if resource['format'] == 'pdf':
            entry.update(pdf_inventory(resource))
        elif resource['format'] == 'xlsx':
            entry.update(workbook_inventory(raw))
        elif resource['format'] == 'json':
            entry['inventory'] = json.loads(raw)
        result['resources'][resource['id']] = entry
    for family in ['regional','national']:
        actual = sorted(r['period'] for r in config['resources']
                        if r.get('family') == 'waiting-list' and r['geography'] == family
                        and r['role'] == 'data')
        if actual != [f'{y}-12-31' for y in config['target_years']]:
            raise ValueError(f'Incomplete December archive: {family}')
    result['resource_count'] = len(ids)
    duplicates = {}
    for key, entry in result['resources'].items():
        duplicates.setdefault(entry['sha256'], []).append(key)
    result['identical_originals'] = [keys for keys in duplicates.values() if len(keys)>1]
    result['general_surgery_count_crosschecks'] = []
    for year in config['target_years']:
        page = pdf_pages(ROOT/f'data/raw/health/wait-regional-{year}/source.pdf')[2]
        first_table = page[page.index('ANDALUC'):]
        first_table = re.split(r'Tasas? ', first_table, maxsplit=1)[0]
        counts = []
        for line in first_table.splitlines():
            match = re.search(r'^\s*([A-ZÁÉÍÓÚÑ .-]+?)\s{2,}(\d[\d.]*)\s', line)
            if match:
                counts.append(dict(territory=match[1].strip(), raw_token=match[2],
                                   value=int(match[2].replace('.', ''))))
        national = pdf_pages(ROOT/f'data/raw/health/wait-national-{year}/source.pdf')[2]
        line = next(l for l in national.splitlines() if 'Cirugía General y de Digestivo' in l)
        value = int(re.search(r'\d[\d.]*', line)[0].replace('.', ''))
        if len(counts) != 19 or sum(c['value'] for c in counts) != value:
            raise ValueError(f'General-surgery territorial count mismatch in {year}')
        result['general_surgery_count_crosschecks'].append(dict(
            period=f'{year}-12-31', category='Cirugía General y de Digestivo',
            unit='patients on surgical waiting list', regional_page=3,
            national_page=3, regional_counts=counts, national_value=value))
    return result


def render(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    content = render(audit())
    if args.check:
        if OUTPUT.read_text(encoding='utf-8') != content:
            raise SystemExit('Health audit differs; review sources before regenerating')
        print('Health sources and saved audit match; no files changed.')
    else:
        OUTPUT.write_text(content, encoding='utf-8')
        print(f'Wrote {OUTPUT.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
