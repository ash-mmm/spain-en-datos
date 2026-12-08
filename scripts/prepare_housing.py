"""Prepare reviewed housing panels offline; originals are never modified."""

import argparse
from collections import defaultdict
from functools import lru_cache
from itertools import product
import json
import math
from decimal import Decimal

from scripts.fetch_housing_sources import ROOT, catalogue, read_resource
from scripts.housing_data import (
    complete_period_sum, crosscheck_ine, csv_rows, jsonstat_records, numeric,
    require, serpavi_records, stock_records, xls_records,
)

YEARS = list(range(2017, 2026))
TERRITORIES = dict(enumerate([
    'España', 'Andalucía', 'Aragón', 'Asturias', 'Illes Balears', 'Canarias',
    'Cantabria', 'Castilla y León', 'Castilla-La Mancha', 'Cataluña',
    'Comunitat Valenciana', 'Extremadura', 'Galicia', 'Comunidad de Madrid',
    'Región de Murcia', 'Comunidad Foral de Navarra', 'País Vasco', 'La Rioja',
    'Ceuta', 'Melilla', 'Ceuta y Melilla',
]))
TERRITORIES = {str(k).zfill(2): v for k, v in TERRITORIES.items()}
XLS_REGIONS = {
    'TOTAL NACIONAL':'00', 'España':'00', 'Andalucía':'01', 'Aragón':'02',
    'Asturias (Principado de )':'03', 'Asturias (Principado de)':'03', 'Asturias (Ppdo. de )':'03',
    'Balears (Illes)':'04', 'Canarias':'05', 'Cantabria':'06', 'Castilla y León':'07',
    'Castilla-La Mancha':'08', 'Castilla-La Mancha (1)':'08', 'Cataluña':'09',
    'Comunidad Valenciana':'10', 'Comunitat Valenciana':'10', 'Extremadura':'11',
    'Galicia':'12', 'Madrid (Comunidad de)':'13', 'Murcia (Región de)':'14',
    'Navarra (Comunidad Foral de)':'15', 'País Vasco':'16', 'Rioja (La)':'17',
    'Ceuta':'18', 'Melilla':'19', 'Ceuta y Melilla':'20',
}
RESOURCES = {r['id']:r for r in catalogue()['resources']}
DATASETS = {d['id']:d for d in catalogue()['datasets']}


@lru_cache(maxsize=None)
def source_records(source_id):
    entry = DATASETS[source_id]
    raw, _ = read_resource(RESOURCES[source_id])
    kind = entry['reader']
    if kind in {'ine_csv', 'mivau_csv'}:
        _, rows = csv_rows(raw)
        field = entry.get('value_column', 'Total')
        records = [{'coordinates':{k:v for k,v in row.items() if k != field},
                    'source_value':row[field], 'locator':f'CSV record {i}'}
                   for i,row in enumerate(rows, start=1)]
        if kind == 'ine_csv':
            metadata, axes = crosscheck_ine(rows, read_resource(RESOURCES[source_id+'-px'])[0])
            expected_units = {'ine-79540':'Índice, Tasas', 'ine-59056':'Índice', 'ine-9997':'% hogares',
                              'ine-6155':'Vivienda', 'ine-3223':'Hipotecas, Miles €', 'ine-census-59531':'viviendas y kwh'}
            require(metadata['UNITS'].strip('"') == expected_units[source_id], 'Changed INE units need review')
            for record, categories in zip(records, product(*axes.values()), strict=True):
                record['source_categories'] = dict(zip(axes, categories, strict=True))
    elif kind == 'xls':
        records, _, _ = xls_records(raw, entry['layout'])
    elif kind == 'stock_xlsx':
        records, _, _ = stock_records(raw, source_id == 'mivau-33102000')
    elif kind == 'xlsx':
        records, _, _, _ = serpavi_records(raw)
    elif kind == 'jsonstat':
        _, records = jsonstat_records(raw)
    else:
        raise ValueError(kind)
    return [{**r, 'source_id':source_id} for r in records]


def observation(record, keys, year, *, withheld=None):
    value = numeric(record['source_value'], spanish=DATASETS[record['source_id']]['reader']=='ine_csv')
    return {'keys':keys, 'year':int(year), 'value':None if withheld else as_number(value),
            'missing_reason':withheld or ('source_missing' if value is None else None),
            'derivation':None, 'source_refs':[record]}


def as_number(value):
    return None if value is None else int(value) if value == int(value) else float(value)


def withheld_qualification(territory, year):
    # Annual source says ND in Canarias; numeric national total lacks this region.
    return 'incomplete_or_conflicting_coverage_2024' if str(year)=='2024' and territory in {'00','05'} else None


def ine_territory(c):
    if c.get('Municipios') or c.get('Provincias'):
        return None
    label = c.get('Comunidades y Ciudades Autónomas') or c.get('Total Nacional')
    if label in {'Nacional', 'Total Nacional'}:
        return '00'
    require(label and label[:2].isdigit(), 'Unknown INE territory')
    return label[:2]


def panel(id, title, unit, unit_label, rows, defaults, note, *, labels=None, reference=True, snapshot=False):
    require(rows, f'Empty panel {id}')
    labels = labels or {}
    axis_names = {'territory':'Territorios', 'category':'Qué quieres comparar',
                  'plan':'Plan de vivienda', 'building':'Tipo de vivienda'}
    axes = []
    for key in rows[0]['keys']:
        present = {r['keys'][key] for r in rows}
        ordered = sorted(present) if key == 'territory' else list(dict.fromkeys(defaults[key]+sorted(present)))
        options = [{'id':i, 'key':k, 'label':(TERRITORIES[k] if key=='territory' else labels.get(k,k))}
                   for i,k in enumerate(ordered)]
        require(set(defaults[key]) <= present, f'Missing default {id}/{key}')
        axes.append({'key':key, 'label':axis_names[key], 'options':options,
                     'defaults':[o['id'] for o in options if o['key'] in defaults[key]]})
    years = sorted({r['year'] for r in rows})
    expected_years = [2021] if snapshot else YEARS[:-1] if id in {'rent-monthly','rent-m2','rent-index'} else YEARS
    require(years == expected_years, f'Changed year coverage needs review: {id}')
    expected_regions = ['00'] if id == 'overburden' else [str(i).zfill(2) for i in (
        range(1,20) if id in {'rent-monthly','rent-m2'} else list(range(15))+[17,18,19]
        if id == 'rent-index' else list(range(18))+[20] if id == 'stock' else range(20))]
    require([o['key'] for o in axes[0]['options']] == expected_regions, f'Changed regional coverage: {id}')
    lookups = {a['key']:{o['key']:o['id'] for o in a['options']} for a in axes}
    seen = set()
    for r in rows:
        r['dimensions'] = {k:lookups[k][v] for k,v in r.pop('keys').items()}
        identity = tuple(r['dimensions'].items())+(('year',r['year']),)
        require(identity not in seen, f'Duplicate {id}: {identity}')
        seen.add(identity)
        require(r['value'] is None or (r['value'] >= 0 and (unit!='percent' or r['value']<=100)), f'Invalid value {id}')
        require(unit != 'count' or r['value'] is None or r['value'] == int(r['value']), f'Fractional count {id}')
    require(len(rows) == len(years)*math.prod(len(a['options']) for a in axes), f'Incomplete grid {id}')
    if id == 'rent-index':
        axes[0]['options'][0]['label'] = 'España (sin Navarra ni País Vasco)'
    source_ids = sorted({ref['source_id'] for r in rows for ref in r['source_refs']})
    sources = []
    for source_id in source_ids:
        _, manifest = read_resource(RESOURCES[source_id])
        sources.append({'id':source_id, 'label':DATASETS[source_id]['label'],
                        'units':DATASETS[source_id]['units'], **manifest})
    return {'schema_version':1, 'id':id, 'title':title, 'unit':unit, 'unit_label':unit_label,
            'years':years, 'snapshot':snapshot, 'note':note, 'axes':axes,
            'national_reference':reference and any(o['key']=='00' for o in axes[0]['options']),
            'sources':sources, 'observations':sorted(rows, key=lambda r:(tuple(r['dimensions'].values()),r['year']))}


def excel_rows(source_id, *, category=None, protected=False):
    for record in source_records(source_id):
        c = record['coordinates']
        territory = XLS_REGIONS.get(c['territory'].strip())
        if territory is None or int(c['year']) not in YEARS:
            continue
        keys = {'territory':territory}
        if category is not None:
            keys['category'] = category
        elif 'category' in c:
            keys['category'] = c['category']
        if 'plan' in c and source_id.endswith('31307000'):
            keys['plan'] = c['plan']
        yield observation(record, keys, c['year'], withheld=withheld_qualification(territory,c['year']) if protected else None)


def ine_rows(source_id, category_field, *, select=None, snapshot=False):
    for record in source_records(source_id):
        c = record['coordinates']
        territory = ine_territory(c)
        year = 2021 if snapshot else int(c['Periodo'])
        if territory is None or year not in YEARS or (select and not select(c)):
            continue
        yield observation(record, {'territory':territory,'category':c[category_field]}, year)


def protected_types():
    rows = []
    for code,label in [('31202510','General y concertado'),('31202520','Especial'),('31202530','Otros tipos')]:
        groups = defaultdict(list)
        for record in source_records('mivau-'+code):
            c = record['coordinates']; territory = XLS_REGIONS.get(c['territory'].strip())
            if territory is not None:
                groups[(territory,int(c['year']))].append(record)
        for (territory,year), records in groups.items():
            value = complete_period_sum([(int(r['coordinates']['month']),r['source_value']) for r in records], range(1,13))
            reason = withheld_qualification(territory,year)
            rows.append({'keys':{'territory':territory,'category':label},'year':year,
                         'value':None if reason else as_number(value), 'missing_reason':reason,
                         'derivation':'sum_complete_12_months', 'source_refs':records})
    return rows


def appraisal_rows():
    rows = {}
    for record in source_records('mivau-VDP006_01'):
        c = record['coordinates']
        if c['Trimestre']!='4' or int(c['Año']) not in YEARS:
            continue
        # Published region rows, with single-province equivalents explicitly mapped.
        if c['Provincia']=='Total CCAA':
            territory = c['CODAUTO'].zfill(2) if c['CODAUTO'] else {
                'Total nacional':'00','Murcia, Region de':'14'}[c['Comunidad_Autónoma']]
        elif (c['CODAUTO'],c['CPRO']) in {('4','7'),('6','39'),('17','26'),('18','51'),('19','52')}:
            territory = c['CODAUTO'].zfill(2)
        else:
            continue
        key = (territory,c['Régimen'],int(c['Año']))
        row = observation(record, {'territory':territory,'category':c['Régimen']}, c['Año'])
        if key in rows:
            require(rows[key]['value']==row['value'], 'Conflicting appraisal duplicate')
            rows[key]['source_refs'].append(record)
            rows[key]['derivation']='identical_duplicate_collapsed'
        else:
            rows[key]=row
    # Values of zero cannot be assumed to be genuine valuations; retain provenance.
    for row in rows.values():
        if row['value']==0:
            row['value']=None; row['missing_reason']='zero_valuation_unresolved'
    return list(rows.values())


def rental_rows(prefix):
    rows=[]
    for record in source_records('serpavi'):
        c=record['coordinates']
        if int(c['year']) not in YEARS or c['measure'] not in {prefix+'_VC',prefix+'_VU'}:
            continue
        rows.append(observation(record, {'territory':c['territory_code'],
            'building':'Vivienda colectiva' if c['measure'].endswith('_VC') else 'Vivienda unifamiliar'}, c['year']))
    return rows


def mortgage_rows(average=False):
    rows=list(ine_rows('ine-3223','Número e importe',select=lambda c:c['Naturaleza de la finca']=='Viviendas'))
    counts={(r['keys']['territory'],r['year']):r for r in rows if r['keys']['category']=='Número de hipotecas'}
    if not average:
        for r in counts.values():
            r['keys'].pop('category')
        return list(counts.values())
    results=[]
    for r in rows:
        if r['keys']['category']!='Importe de hipotecas':
            continue
        count=counts[(r['keys']['territory'],r['year'])]
        valid=r['value'] is not None and count['value'] not in {None,0}
        results.append({'keys':{'territory':r['keys']['territory']},'year':r['year'],
                        'value':float(Decimal(str(r['value']))*1000/Decimal(str(count['value']))) if valid else None,
                        'missing_reason':None if valid else 'missing_or_zero_denominator',
                        'derivation':'capital_thousand_euros_times_1000_divided_by_count',
                        'source_refs':r['source_refs']+count['source_refs']})
    return results


def build_panels():
    panels=[]
    add=lambda *args,**kwargs:panels.append(panel(*args,**kwargs))
    add('construction','Viviendas libres iniciadas y terminadas','count','Viviendas',
        list(excel_rows('mivau-32200500',category='Iniciadas'))+list(excel_rows('mivau-32201000',category='Terminadas')),
        {'territory':['00'],'category':['Iniciadas','Terminadas']},
        'Vivienda libre: las iniciadas y las terminadas son fases distintas, no cantidades que deban sumarse. No incluye vivienda protegida; sus calificaciones se consultan en la siguiente pestaña.')
    protection_note='Las calificaciones son trámites administrativos, no viviendas físicamente terminadas ni el parque protegido actual. En 2024 faltan Canarias y sus provincias: mostramos un hueco también en España porque su total no tiene cobertura completa.'
    add('qualifications','Calificaciones provisionales y definitivas','count','Viviendas calificadas',
        list(excel_rows('mivau-31303000',category='Provisionales',protected=True))+list(excel_rows('mivau-31306000',category='Definitivas',protected=True)),
        {'territory':['00'],'category':['Provisionales','Definitivas']},protection_note)
    add('protected-tenure','¿Para qué uso se promueven?','count','Viviendas · calificación provisional',
        list(excel_rows('mivau-31308000',protected=True)),
        {'territory':['00'],'category':['Propiedad','Alquiler','Autopromoción']},protection_note+' El total incluye los usos desglosados. No son cifras del parque de alquiler social existente.')
    add('protected-promoter','¿Quién promueve la vivienda protegida?','count','Viviendas · calificación provisional',
        list(excel_rows('mivau-31307000',protected=True)),
        {'territory':['00'],'category':['Promotor privado/público','Autopromotor','Cooperativas'],'plan':['Total']},
        protection_note+' La fuente agrupa promotores privados y públicos: no permite separarlos. Los planes y sus totales se solapan.')
    add('protected-type','Tipos de protección: calificaciones provisionales','count','Viviendas · calificación provisional',
        protected_types(),{'territory':['00'],'category':['General y concertado','Especial','Otros tipos']},
        protection_note+' Sumamos doce meses completos por tipo. No mostramos el desglose definitivo: sus cifras mensuales discrepan de algunos totales anuales.')
    add('purchase-index','Precio de compra: índice anual','index','Índice · 2025 = 100',
        list(ine_rows('ine-79540','General, vivienda nueva y de segunda mano',select=lambda c:c['Índices y tasas']=='Media anual')),
        {'territory':['00'],'category':['General','Vivienda nueva','Vivienda segunda mano']},
        'El índice sigue la evolución del precio de compraventa, no cuánto cuesta una vivienda en euros. Cada territorio vale 100 en 2025: sirve para comparar cambios, no niveles de precio. En Ceuta y Melilla no hay desglose nueva/usada.')
    add('appraisal','Valor tasado: cuarto trimestre de cada año','euros_m2','€/m² · cuarto trimestre',appraisal_rows(),
        {'territory':['00'],'category':['Libre']},
        'Tasaciones, no precios pagados. Cada punto corresponde al cuarto trimestre; no es una media anual. Conservamos huecos y retiramos del gráfico las valoraciones cero sin significado confirmado. Los duplicados idénticos se cuentan una sola vez.')
    rent_note='Rentas declaradas de los alquileres incluidos en SERPAVI, no anuncios ni solo contratos nuevos. Medianas mensuales, sin ajustar por inflación. Navarra empieza en 2021 y País Vasco en 2024; no rellenamos los años anteriores. No hay una mediana nacional publicada en esta tabla: empezamos en Canarias y no inventamos una referencia española.'
    add('rent-monthly','Alquiler: mediana mensual','euros','€/mes',rental_rows('ALQTBID12_M'),
        {'territory':['05'],'building':['Vivienda colectiva']},rent_note,reference=False)
    add('rent-m2','Alquiler: mediana mensual por metro cuadrado','euros_m2','€/m² al mes',rental_rows('ALQM2_LV_M'),
        {'territory':['05'],'building':['Vivienda colectiva']},rent_note,reference=False)
    add('rent-index','Cómo cambia el alquiler: índice anual','index','Índice · 2015 = 100',
        list(ine_rows('ine-59056','Tipo de edificación',select=lambda c:c['Tipo de dato']=='Índice')),
        {'territory':['00'],'category':['Total']},
        'Índice de los alquileres incluidos en la fuente fiscal. La referencia nacional excluye Navarra y País Vasco. Cada territorio tiene su propia base 2015 = 100: compara cambios, no euros ni niveles entre lugares.')
    add('tenure','Cómo viven los hogares: propiedad y alquiler','percent','% de hogares',
        list(ine_rows('ine-9997','Régimen de tenencia de la vivienda principal')),
        {'territory':['00'],'category':['Propiedad con hipoteca','Propiedad sin hipoteca','Alquiler a precio de mercado','Alquiler inferior al precio de mercado','Cesión']},
        'Porcentaje de hogares, no de viviendas ni de propietarios que alquilan a otros. Propiedad incluye las categorías con y sin hipoteca: no las sumes al total. Cesión significa uso gratuito. Melilla / Cesión / 2018 no tiene dato.')
    burden=[]
    for record in source_records('eurostat-ilc_lvho07c'):
        c=record['coordinates']
        require(c['geo']=='ES' and c['unit']=='PC' and c['freq']=='A','Unexpected Eurostat unit/geography')
        if int(c['time']) in YEARS:
            burden.append(observation(record,{'territory':'00','category':c['tenure']},c['time']))
    add('overburden','Personas con un coste de vivienda elevado','percent','% de personas',burden,
        {'territory':['00'],'category':['TOTAL','RENT_MKT']},
        'Personas en hogares cuyo coste de vivienda supera el 40 % de su renta disponible, descontadas las ayudas de vivienda según Eurostat. Esta tabla permite comparar tenencias en España, sin desglose autonómico, de edad, sexo o nacionalidad. No es el porcentaje de hogares de la pestaña anterior.',
        labels={'TOTAL':'Total','OWN_L':'Propiedad con préstamo o hipoteca','OWN_NL':'Propiedad sin préstamo ni hipoteca','RENT_MKT':'Alquiler a precio de mercado','RENT_FR':'Alquiler reducido o cesión gratuita'},reference=False)
    add('sales','Compraventas de viviendas registradas','count','Viviendas vendidas',list(ine_rows('ine-6155','Régimen y estado')),
        {'territory':['00'],'category':['Viviendas: Total']},
        'Compraventas inscritas, no todos los cambios de titularidad. Nueva/usada y libre/protegida son desgloses alternativos: no se pueden cruzar ni sumar todos juntos. El total incluye sus subcategorías.')
    add('mortgages','Hipotecas sobre viviendas','count','Hipotecas',mortgage_rows(),{'territory':['00']},
        'Número de hipotecas constituidas sobre viviendas. No incluye otras fincas. Las hipotecas y las compraventas son operaciones diferentes: estas tablas no permiten enlazarlas vivienda por vivienda.')
    add('mortgage-amount','Importe medio de las hipotecas sobre viviendas','euros','€ por hipoteca',mortgage_rows(average=True),{'territory':['00']},
        'Calculamos capital publicado (en miles de euros) × 1.000 / número de hipotecas de vivienda del mismo territorio y año. No promediamos comunidades. Es importe prestado, no precio de compra ni cuota mensual, y se expresa en euros nominales.')
    add('stock','Parque estimado de viviendas','count','Viviendas',list(excel_rows('mivau-33102000')),
        {'territory':['00'],'category':['Total','Principales','No principales']},
        'Estimación anual del parque. El total incluye principales y no principales; estas últimas no equivalen a viviendas vacías. Ceuta y Melilla se publican juntas, sin separarlas artificialmente.')
    vacancy=['Viviendas vacías','Viviendas de uso esporádico','Viviendas con bajo consumo','Viviendas totales']
    add('vacancy','Uso de las viviendas: Censo 2021','count','Viviendas · Censo 2021',
        list(ine_rows('ine-census-59531','Consumo eléctrico',select=lambda c:c['Consumo eléctrico'] in vacancy,snapshot=True)),
        {'territory':['00'],'category':['Viviendas vacías','Viviendas de uso esporádico','Viviendas con bajo consumo']},
        'Una foto de 2021, basada en consumo eléctrico de 2020, año de pandemia. No es una serie anual. Una vivienda clasificada como vacía no necesariamente está disponible para alquilar. Usamos la tabla revisada en 2024; el total incluye las demás categorías.',snapshot=True)
    return panels


def encode(panel):
    return (json.dumps(panel,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','check'])
    args=parser.parse_args()
    panels=build_panels()
    for p in panels:
        path=ROOT/'data/processed'/f"housing-{p['id']}.json"
        content=encode(p)
        if args.command=='check':
            require(path.read_bytes()==content,f'Export differs: {path.name}')
        else:
            path.write_bytes(content)
        print(f"{p['id']}: {len(p['observations'])} observations, {sum(r['value'] is None for r in p['observations'])} gaps")


if __name__=='__main__':
    main()
