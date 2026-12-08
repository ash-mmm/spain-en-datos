"""Offline source inventory; annual sums below are audit evidence, not exports."""
from collections import Counter
from decimal import Decimal
from io import BytesIO
from itertools import product
import json
from zipfile import is_zipfile

from scripts.fetch_transport_sources import catalogue, validate
from scripts.fetch_housing_sources import ROOT, read_resource
from scripts.audit_economy_sources import cube, px_audit
from scripts.audit_energy_sources import json_inventory
from scripts.audit_public_finance_sources import excel
from scripts.audit_health_sources import pdf_pages
from scripts.housing_data import numeric


def complete_year(tokens):
    values = [numeric(t) for t in tokens]
    return str(sum(values, Decimal(0))) if len(values) == 12 and all(v is not None for v in values) else None


def monthly_inventory(raw):
    c = cube(raw)
    axes = {k: v for k, v in c.dimensions.items() if k not in ('Periodo', 'Viajeros y tasas')}
    results = []
    for combination in product(*axes.values()):
        coordinates = dict(zip(axes, combination))
        labels = {k: v['label'] for k, v in coordinates.items()}
        for year in range(2017, 2026):
            periods = [f'{year}M{m:02}' for m in range(1, 13)]
            tokens = [c.at(**labels, **{'Viajeros y tasas': 'Viajeros transportados', 'Periodo': p}) for p in periods]
            results.append(dict(coordinates=coordinates, year=year, periods=periods,
                                raw_tokens=tokens, complete_months=sum(numeric(t) is not None for t in tokens),
                                sum_in_source_units=complete_year(tokens)))
    return results


def workbook_inventory(raw):
    sheets = excel(raw, 'xlsx' if is_zipfile(BytesIO(raw)) else 'xls')
    return [dict(name=name, rows=len(rows), columns=max(map(len, rows), default=0),
                 header_rows=[list(row) for row in rows[:7]], sample_rows=[dict(row=i+1, values=list(row)) for i, row in enumerate(rows[7:10], 7)])
            for name, rows in sheets.items() if name != 'Mozart Reports']


def ckan_inventory(raw):
    d = json.loads(raw)['result']; records = d['records']
    fields = d['fields']; names = [f['id'] for f in fields]
    return dict(fields=fields, record_count=len(records),
                periods=sorted({r['trimestre'] for r in records}),
                dimensions={f['id']: sorted({r[f['id']] for r in records if r[f['id']] is not None}) for f in fields if f['type']=='text'},
                missing_by_field={k: sum(r[k] is None for r in records) for k in names},
                samples=records[:3])


def audit():
    out = []
    for r in catalogue()['resources']:
        raw, m = read_resource(r); validate(raw, r['format'])
        item = dict(id=r['id'], url=r['url'], sha256=m['sha256'], bytes=len(raw), retrieved_at=m['retrieved_at'], format=r['format'])
        if r['format']=='px':
            item.update(px_audit(raw)); item['monthly_level_checks']=monthly_inventory(raw)
        elif r['format']=='json': item.update(json_inventory(raw))
        elif r['format']=='ckan-json': item.update(ckan_inventory(raw))
        elif r['format'] in ('xls','xlsx'): item['sheets']=workbook_inventory(raw)
        elif r['format']=='pdf':
            pages=pdf_pages(ROOT/r['path']); item['page_count']=len(pages)
            item['scope']='Original saved; full table extraction remains a dashboard preparation step.'
            if r['id']=='ports-2025':
                assert '556.202.879' in pages[20]
                item['sample']=dict(pdf_page=21, year=2025, territory='Sistema Portuario de Titularidad Estatal', category='TOTAL tráfico', unit='toneladas', value=556202879)
            if r['id']=='dgt-safety-2024':
                assert '1.785' in pages[68]
                item['sample']=dict(pdf_page=69, year=2024, territory='España', category='Personas fallecidas en siniestros viales', unit='personas', value=1785)
        out.append(item)
    return dict(schema_version=1, resource_count=len(out), source_bytes=sum(r['bytes'] for r in out), resources=out)


if __name__=='__main__':
    result=audit()
    (ROOT/'data/transport-source-audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(f"Audited {result['resource_count']} originals, {result['source_bytes']:,} bytes")
