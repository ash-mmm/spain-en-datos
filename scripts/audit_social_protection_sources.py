"""Offline source inventory; never refreshes sources or creates dashboard exports."""

from collections import Counter
from io import BytesIO
import json
import posixpath
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import xlrd

from scripts.fetch_housing_sources import ROOT, read_resource
from scripts.fetch_social_protection_sources import catalogue
from scripts.audit_health_sources import pdf_pages

N = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
OUTPUT = ROOT / 'data/social-protection-source-audit.json'


def workbook_cells(raw):
    """Read populated original cells, avoiding huge formatted empty XLSX ranges.

    Cached formula values are inspected, not recalculated. Source error tokens
    remain strings. These cells are evidence, not normalised website data.
    Check OLE first: some binary XLS files contain embedded ZIP drawing objects.
    """
    if raw.startswith(bytes.fromhex('d0cf11e0a1b11ae1')):
        book = xlrd.open_workbook(file_contents=raw)
        result = {}
        for sheet in book.sheets():
            cells = []
            for i in range(sheet.nrows):
                for j in range(sheet.ncols):
                    cell = sheet.cell(i, j)
                    if cell.value == '':
                        continue
                    value = (xlrd.error_text_from_code[cell.value]
                             if cell.ctype == xlrd.XL_CELL_ERROR else cell.value)
                    cells.append(dict(row=i + 1, column=j + 1, value=value))
            result[sheet.name] = cells
        return result
    with ZipFile(BytesIO(raw)) as archive:
        strings = []
        if 'xl/sharedStrings.xml' in archive.namelist():
            strings = [''.join(t.text or '' for t in si.iter('{' + N['m'] + '}t'))
                       for si in ET.fromstring(archive.read('xl/sharedStrings.xml'))]
        rels = {r.get('Id'): r.get('Target') for r in
                ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))}
        result = {}
        for sheet in ET.fromstring(archive.read('xl/workbook.xml')).find('m:sheets', N):
            target = rels[sheet.get(R)]
            path = (target.lstrip('/') if target.startswith('/') else
                    posixpath.normpath('xl/' + target))
            cells = []
            for cell in ET.fromstring(archive.read(path)).iter('{' + N['m'] + '}c'):
                v, inline = cell.find('m:v', N), cell.find('m:is', N)
                if v is None and inline is None:
                    continue
                kind = cell.get('t')
                token = v.text if v is not None else None
                if kind == 's':
                    value = strings[int(token)]
                elif kind == 'inlineStr':
                    value = ''.join(t.text or '' for t in inline.iter('{' + N['m'] + '}t'))
                elif kind in ('str', 'e', 'b'):
                    value = token
                else:
                    value = float(token) if token is not None else None
                match = re.fullmatch(r'([A-Z]+)(\d+)', cell.get('r'))
                column = 0
                for character in match[1]:
                    column = column * 26 + ord(character) - 64
                cells.append(dict(row=int(match[2]), column=column, value=value))
            result[sheet.get('name')] = cells
        return result


def at(cells, row, column):
    matches = [c['value'] for c in cells if c['row'] == row and c['column'] == column]
    if len(matches) != 1:
        raise ValueError(f'Missing/duplicate source cell {row}/{column}')
    return matches[0]


def sheet_inventory(cells):
    numeric = [c for c in cells if isinstance(c['value'], (int, float))]
    # Candidate labels only: a count of 2025 is NOT proof of coverage in 2025.
    years = sorted({int(str(c['value'])[:4]) for c in cells
                    if re.fullmatch(r'(?:19|20)\d{2}(?:\.0)?', str(c['value']))})
    strings = [c for c in cells if isinstance(c['value'], str)]
    samples = [c for c in numeric if c['row'] > 8
               and not (1900 <= c['value'] <= 2100 and c['column'] == 1)][:3]
    return dict(
        populated_cells=len(cells), numeric_cells=len(numeric), year_like_labels=years,
        missing_markers=dict(Counter(c['value'] for c in strings if c['value'].strip()
                                    in ('..', '...', '-', '—', ':', 'n.d.', 's.d.'))),
        excel_errors=[c for c in strings if c['value'].startswith(
            ('#REF!', '#DIV/0!', '#VALUE!', '#N/A', '#NUM!'))],
        header_cells=[c for c in cells if c['row'] <= 8],
        samples=[dict(**c, row_context=[x for x in cells if x['row'] == c['row']])
                 for c in samples],
        notes=[c for c in strings if c['value'].strip().startswith(
            ('NOTA', 'FUENTE', 'Nota', 'Fuente', '(1)', '(2)', '(3)', '(*)'))])


def audit():
    config = catalogue()
    out, checked_cells, pension_headers = [], [], []
    for resource in config['resources']:
        raw, manifest = read_resource(resource)
        item = dict(id=resource['id'], role=resource.get('role'),
                    reused=resource.get('reused', False), url=resource['url'],
                    sha256=manifest['sha256'], bytes=len(raw),
                    retrieved_at=manifest['retrieved_at'])
        if resource['format'] in ('xls', 'xlsx'):
            sheets = workbook_cells(raw)
            item['sheets'] = {k: sheet_inventory(v) for k, v in sheets.items()}
            for check in config['representative_cell_checks']:
                if check['resource'] != resource['id']:
                    continue
                cells = sheets[check['sheet']]
                actual = at(cells, check['row'], check['column'])
                label, period = at(cells, *check['label_cell']), at(cells, *check['period_cell'])
                if (actual != check['value'] or label != check['expected_label']
                        or period != check['expected_period']):
                    raise ValueError(f'Source sample changed: {check}')
                checked_cells.append(dict(**check, observed_label=label, observed_period=period))
            if resource['id'].startswith('mites-pen-') and resource['format'] == 'xlsx':
                cells = sheets['PEN-1']
                for column in (2, 4):
                    pension_headers.append(dict(resource=resource['id'], sheet='PEN-1',
                                                row=14, column=column,
                                                year=int(at(cells, 14, column))))
        elif resource['format'] == 'pdf':
            pages = pdf_pages(ROOT / resource['path'])
            item['page_count'] = len(pages)
            item['front_matter'] = pages[0][:1600]
            item['evidence_pages'] = [dict(page=i + 1, excerpt=text[:1800])
                for i, text in enumerate(pages) if re.search(
                    r'nacionalidad|sexo.*edad|edad.*sexo|extraordinari|País Vasco|2024|2025',
                    text, re.I)][:3]
            if resource['id'] == 'imv-202509':
                item['imv_samples'] = []
                for page, heading, names in (
                    (6, '1.5. IMV.', ['holders', 'men', 'women', 'Spanish', 'foreign']),
                    (8, '1.7. IMV.', ['beneficiaries', 'men', 'women', 'adults', 'minors']),
                ):
                    text = pages[page - 1]
                    if heading not in text or 'septiembre de 2025' not in text:
                        raise ValueError('Changed IMV table/period')
                    line = next(line for line in text.splitlines()
                                if re.match(r'^\s*Total\s+\d', line))
                    tokens = re.findall(r'\d[\d.]*', line)[:5]
                    item['imv_samples'].append(dict(
                        page=page, period='2025-09', territory='España',
                        values=dict(zip(names, [int(t.replace('.', '')) for t in tokens])),
                        source_line=line.strip(),
                        warning='Separate margins, not a joint demographic table'))
        else:
            text = raw.decode(errors='replace')
            item['html_title'] = re.findall(r'<title[^>]*>(.*?)</title>', text, re.S)
            item['access_error'] = bool(re.search(r'Request Rejected|Access Denied', text, re.I))
            if item['access_error'] and resource.get('role') != 'access_error':
                raise ValueError('Error page incorrectly catalogued: ' + resource['id'])
        out.append(item)
    years = sorted({p['year'] for p in pension_headers})
    if years != config['target_years']:
        raise ValueError(f'Incomplete pension-year headers: {years}')
    if len(checked_cells) != len(config['representative_cell_checks']):
        raise ValueError('Not all representative cells checked')
    return dict(schema_version=1, resources=out, resource_count=len(out),
                source_bytes=sum(r['bytes'] for r in out),
                representative_cell_checks=checked_cells, pension_year_headers=pension_headers,
                unavailable_requests=config['unavailable_requests'])


if __name__ == '__main__':
    result = audit()
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    print('Audited', result['resource_count'], 'saved resources;',
          len(result['unavailable_requests']), 'unavailable requests')
