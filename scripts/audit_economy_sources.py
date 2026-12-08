"""Audit Economía snapshots offline. Never fetch, refresh or publish website data."""

import argparse
from collections import Counter
from decimal import Decimal
import json
import re

from scripts.crime_data import Cube
from scripts.fetch_economy_sources import catalogue
from scripts.fetch_housing_sources import ROOT, read_resource, validate_response
from scripts.housing_data import numeric, px_data, jsonstat_records
from scripts.audit_public_finance_sources import excel, evidence

OUTPUT = ROOT / 'data/economy-source-audit.json'
TARGET = list(range(2017, 2026))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def cube(raw):
    metadata, axes, tokens = px_data(raw)
    for token in set(tokens):
        numeric(token)
    return Cube(metadata, axes, tokens, '')


def coordinate_at(axes, offset):
    """Decode row-major offset without materialising a large Cartesian product."""
    result = {}
    for name, categories in reversed(list(axes.items())):
        offset, position = divmod(offset, len(categories))
        result[name] = categories[position]
    require(offset == 0, 'Offset outside grid')
    return {name: result[name] for name in axes}


def px_audit(raw):
    data = cube(raw)
    missing = Counter(t for t in data.tokens if numeric(t) is None)
    periods = data.dimensions.get('Periodo', [])
    years = sorted({int(m[0]) for p in periods if (m := re.search(r'(?:19|20)\d{2}', p['label']))})
    target_missing = Counter()
    target_count = 0
    for i, token in enumerate(data.tokens):
        coord = coordinate_at(data.dimensions, i)
        period = coord.get('Periodo', {}).get('label', '')
        match = re.search(r'(?:19|20)\d{2}', period)
        if match and int(match[0]) in TARGET:
            target_count += 1
            if numeric(token) is None:
                target_missing[token] += 1
    indices = sorted({0, len(data.tokens) - 1,
                      next(i for i, t in enumerate(data.tokens) if numeric(t) is not None)})
    return dict(metadata=data.metadata, dimensions=data.dimensions, observation_count=len(data.tokens),
                years=years, target_years=sorted(set(years) & set(TARGET)),
                target_observation_count=target_count, missing_tokens=dict(missing),
                target_missing_tokens=dict(target_missing),
                samples=[dict(offset=i, coordinates=coordinate_at(data.dimensions, i),
                              raw_token=data.tokens[i]) for i in indices])


def annual_columns(rows, header):
    result = {}
    for column, value in enumerate(rows[header - 1], 1):
        match = re.fullmatch(r'((?:19|20)\d{2})\s*(?:\(([PA])\))?', str(value).strip())
        if match:
            year = int(match[1])
            require(year not in result, 'Duplicate annual column')
            result[year] = dict(column=column, source_label=value, status=match[2])
    require(result, 'Missing annual columns')
    return result


def cell(rows, row, column):
    return rows[row - 1][column - 1]


def annual_workbook(key, sheets):
    blocks = []
    for name, rows in sheets.items():
        if name.startswith('Lista'):
            continue
        header = 7 if key == 'cna-inversion' else 9 if key == 'cna-empleo' and name == 'Tabla_6' else 10
        years = annual_columns(rows, header)
        label_column = 2 if key == 'cna-inversion' else 3
        if key == 'cna-empleo':
            label_column = 2 if name == 'Tabla_1' else 3
        samples = []
        missing_cells = []
        for row in range(header + 1, len(rows) + 1):
            label = cell(rows, row, label_column)
            if not isinstance(label, str) or not label.strip():
                continue
            # Exclude headings/footnotes; retain blank observations on numeric rows.
            if not any(isinstance(cell(rows,row,y['column']),(int,float)) for y in years.values()):
                continue
            for year in TARGET:
                column = years[year]['column']
                value = cell(rows, row, column)
                if value is None:
                    missing_cells.append(dict(row=row,column=column,year=year,label=label))
                if isinstance(value, (int, float)):
                    samples.append(evidence(key, name, rows, row, column,
                                            year=year, label=label, source_year_label=years[year]['source_label']))
        require(samples, f'No labelled numeric samples: {key}/{name}')
        blocks.append(dict(sheet=name, annual_columns=years,
                           header_cells=[dict(row=i+1, column=j+1, value=v)
                                         for i,r in enumerate(rows[:header]) for j,v in enumerate(r)
                                         if v is not None],
                           row_labels=[dict(row=i+1,label=r[label_column-1]) for i,r in enumerate(rows)
                                       if isinstance(r[label_column-1],str)],
                           missing_cells=missing_cells,samples=samples))
    return dict(blocks=blocks)


def investment_audit(sheets):
    rows=sheets['Hoja1']; blocks=[]
    for header,start,end,unit in [(7,9,20,'millones de euros'),
                                (24,26,37,'índice de volumen encadenado 2020=100'),
                                (41,43,54,'variación interanual de volumen, %')]:
        years=annual_columns(rows,header); samples=[]
        for row in range(start,end+1):
            label=cell(rows,row,2)
            if not isinstance(label,str):continue
            for year in TARGET:
                col=years[year]['column']
                samples.append(evidence('cna-inversion','Hoja1',rows,row,col,
                                        year=year,label=label,unit=unit,
                                        source_year_label=years[year]['source_label']))
        blocks.append(dict(header_row=header,unit=unit,annual_columns=years,samples=samples,
                           missing_count=sum(s['value'] is None for s in samples)))
    return dict(blocks=blocks)


def household_audit(sheets):
    samples = []
    for year in TARGET:
        rows = sheets[str(year)]
        require('S.14+S.15' in str(cell(rows, 4, 2)), 'Changed household perimeter')
        for row, col, code in [(104,17,'B.6b'),(106,2,'P.3'),(109,17,'D.8'),(111,2,'B.8b')]:
            require(cell(rows,row,8) == code, 'Changed household row mapping')
            value = cell(rows,row,col)
            quarters = [cell(rows,row,c) for c in (range(13,17) if col==17 else range(3,7))]
            require(all(isinstance(v,(int,float)) for v in [value,*quarters]), 'Incomplete annual flow')
            require(abs(value-sum(quarters)) <= 2, 'Annual flow/quarter mismatch')
            samples.append(evidence('cuentas-hogares',str(year),rows,row,col,
                                    year=year,code=code,label=cell(rows,row,9),
                                    unit='millones de euros',quarter_values=quarters))
        income,consumption,adjustment,saving = [s['value'] for s in samples[-4:]]
        require(abs(income+adjustment-consumption-saving)<=2, 'Household accounting identity fails')
    return dict(sheet_names=list(sheets), audited_annual_years=TARGET,
                unit='millones de euros', samples=samples,
                scope='Hogares e ISFLSH (S.14+S.15); annual TOTAL columns, not mean quarterly rates',
                savings_rate_candidate='100 * B.8b / (B.6b + D.8); requires labelled derived export in a later task')


def trade_audit(sheets):
    rows=sheets['Serie Ccio total']
    samples=[]
    balance_discrepancies=[]
    for year in TARGET:
        row=22+(2025-year)*16
        start=row-12
        require(str(year) in str(cell(rows,start,1)), 'Changed trade year block')
        require(str(cell(rows,row,2)).upper()=='TOTAL','Changed trade annual total')
        for col,measure in [(12,'exportaciones totales'),(22,'importaciones totales'),(26,'saldo total')]:
            samples.append(evidence('aeat-comercio','Serie Ccio total',rows,row,col,
                                    year=year,measure=measure,unit='miles de euros',
                                    perimeter='declarado + estimaciones bajo umbral/no declarado'))
        exports,imports,balance=[s['value'] for s in samples[-3:]]
        if abs(exports-imports-balance)>=2:
            balance_discrepancies.append(dict(year=year,published_balance=balance,
                                             exports_minus_imports=exports-imports))
    regions=sheets['TABLA 6']
    require('Acumulado 2025' in str(cell(regions,5,17)), 'Expected annual regional trade')
    for row in range(10,30):
        for col,measure in [(27,'importaciones declaradas'),(29,'exportaciones declaradas')]:
            samples.append(evidence('aeat-comercio','TABLA 6',regions,row,col,
                                    year=2025,territory=cell(regions,row,17),measure=measure,unit='miles de euros'))
    return dict(sheet_names=list(sheets), national_annual_years=TARGET,
                regional_annual_years=[2025], samples=samples,
                balance_discrepancies=balance_discrepancies,
                limitation='Other workbook panels include December and rolling years; not interchangeable. Regional sums retain No determinado; total trade differs from declared trade.')


def crosschecks(cubes, books):
    results=[]
    nominal=cubes['ine-80109']; percap=cubes['ine-80110']; population=cubes['ine-80113']
    gdp_rows=books['cna-pib']['Tabla_1']; years=annual_columns(gdp_rows,10)
    growth_rows=books['cna-pib']['Tabla_5']; growth_years=annual_columns(growth_rows,10)
    require(cell(gdp_rows,33,3)==cell(growth_rows,35,3)=='PRODUCTO INTERIOR BRUTO A PRECIOS DE MERCADO',
            'Changed GDP row mapping')
    for key in ['ine-80109','ine-80110','ine-80111','ine-80113']:
        data=cubes[key]; axis=next(iter(data.dimensions))
        territories=[c for c in data.dimensions[axis] if c['code'] and re.fullmatch(r'CA\d{2}',c['code'])]
        require({c['code'] for c in territories}=={f'CA{i:02d}' for i in range(20)},'Changed CRE geography')
        for territory in territories:
            for year in TARGET:
                selection={axis:territory['label'],'Periodo':str(year)}
                if 'Magnitud' in data.dimensions:
                    selection['Magnitud']='Número de Habitantes' if key=='ine-80113' else 'Valor'
                require(numeric(data.at(**selection)) is not None,'Missing target CRE observation')
    for year in TARGET:
        def at(data, magnitude):
            return numeric(data.at(**{next(iter(data.dimensions)):'Total Nacional',
                                       'Magnitud':magnitude,'Periodo':str(year)}))
        gdp=at(nominal,'Valor'); people=at(population,'Número de Habitantes'); pc=at(percap,'Valor')
        # CRE population values are in thousands, despite the PX generic unit "Número".
        require(abs(gdp/people-pc)<=Decimal('0.6'),f'CRE per-capita identity fails: {year}')
        national=cell(gdp_rows,33,years[year]['column'])
        require(gdp==Decimal(national)*1000,f'CRE/CNA GDP mismatch: {year}')
        workbook_pc=cell(gdp_rows,58,years[year]['column'])
        regional_growth=numeric(cubes['ine-80111'].at(**{'Comunidades y Ciudades Autónomas':'Total Nacional','Periodo':str(year)}))
        national_growth=cell(growth_rows,35,growth_years[year]['column'])
        require(abs(regional_growth-Decimal(str(national_growth)))<=Decimal('0.051'),'Real GDP growth differs')
        results.append(dict(year=year,gdp_thousand_euros=str(gdp),population_thousands=str(people),
                            cre_per_capita_euros=str(pc),cna_per_capita_euros=workbook_pc,
                            cre_real_growth_percent=str(regional_growth),cna_real_growth_percent=national_growth,
                            per_capita_conflict=abs(pc-Decimal(workbook_pc))>1))
    a,b=cubes['ine-73020'],cubes['ine-39372']
    require(a.dimensions==b.dimensions and a.tokens==b.tokens,'Business alias snapshots diverged; re-audit')
    return dict(gdp_and_population=results, business_tables_have_identical_dimensions_and_values=True)


def audit():
    config=catalogue(); result={'schema_version':1,'target_years':TARGET,'resources':{}}
    ids=[r['id'] for r in config['resources']]
    require(len(ids)==len(set(ids)), 'Duplicate resource ID')
    for dataset in config['datasets']:
        require(dataset['resource_id'] in ids, 'Unknown dataset resource')
        require(dataset['prepared_path'] is None, 'Source audit does not approve website exports')
    for page in config['pages']:
        require(set(page['sources']) <= set(ids), 'Unknown page source')
    result['datasets']=config['datasets']
    result['page_readiness']=config['pages']
    cubes={}; books={}
    for resource in config['resources']:
        raw, manifest=read_resource(resource)
        validate_response(raw,resource['format'])
        key=resource['id']; kind=resource['format']
        entry=dict(provenance=manifest,format=kind)
        if kind=='px':
            entry.update(px_audit(raw)); cubes[key]=cube(raw)
        elif kind=='json':
            data,records=jsonstat_records(raw)
            for r in records:
                numeric(r['source_value'])
            wanted=[r for r in records if r['coordinates']['na_item']=='RLPR_HW'
                    and r['coordinates']['unit'] in ['I20','PCH_PRE']]
            require(len(wanted)==18 and all(r['source_value'] is not None for r in wanted),
                    'Incomplete annual productivity selection')
            entry.update(dimensions=data['dimension'],observation_grid_size=len(records),
                         missing_count=sum(r['source_value'] is None for r in records),
                         status_counts=dict(Counter(r['status'] for r in records if r['status'])),
                         samples=wanted)
        elif kind=='xlsx':
            sheets=excel(raw,kind); books[key]=sheets
            if key=='cna-inversion':entry.update(investment_audit(sheets))
            elif key.startswith('cna-'):entry.update(annual_workbook(key,sheets))
            elif key=='cuentas-hogares':entry.update(household_audit(sheets))
            elif key=='aeat-comercio':entry.update(trade_audit(sheets))
            else:raise ValueError(f'Unmapped workbook: {key}')
        else:
            entry['role']='Saved original methodology/index/report; not parsed into website observations'
        result['resources'][key]=entry
    result['crosschecks']=crosschecks(cubes,books)
    result['total_bytes']=sum(r['provenance']['byte_length'] for r in result['resources'].values())
    return result


def render(result):
    return json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='Compare audit without writing anything')
    args=parser.parse_args(); text=render(audit())
    if args.check:
        require(OUTPUT.read_text(encoding='utf-8')==text,'Saved audit differs; inspect before regenerating')
        print('Offline economy audit matches saved report.')
    else:
        OUTPUT.write_text(text,encoding='utf-8')
        print(f'Saved {OUTPUT.relative_to(ROOT)}')


if __name__=='__main__':
    main()
