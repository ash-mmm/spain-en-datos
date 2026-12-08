"""Deterministic public-finance dashboards from checksum-verified saved workbooks."""
import argparse
from decimal import Decimal
from functools import lru_cache
import json
import math
import re

from scripts.audit_public_finance_sources import excel, year_columns, require
from scripts.fetch_housing_sources import ROOT, read_resource
from scripts.fetch_public_finance_sources import catalogue

OUTPUT = ROOT / 'data/processed'
SCOPES = [('aapp', 'Todas las administraciones'), ('aacc', 'Administración central'),
          ('ccaa', 'Comunidades autónomas (conjunto)'), ('ccll', 'Administraciones locales'),
          ('aass', 'Fondos de la Seguridad Social')]
MONEY = {'key': 'million', 'label': 'Millones de euros', 'chart_unit': 'change'}
GDP = {'key': 'gdp', 'label': '% del PIB (publicado)', 'chart_unit': 'percent-change'}
SHARE = {'key': 'share', 'label': '% del gasto del mismo ámbito', 'chart_unit': 'percent'}


@lru_cache(maxsize=None)
def source(key):
    resource = next(r for r in catalogue()['resources'] if r['id'] == key)
    raw, manifest = read_resource(resource)
    return excel(raw, resource['format']), {'id': key, 'url': resource['url'], **manifest}


def axis(key, label, options, defaults):
    return {'key': key, 'label': label, 'defaults': defaults,
            'options': [{'id': i, 'code': str(code), 'label': label} for i, (code, label) in enumerate(options)]}


def panel(key, title, note, years, axes, units=None, bars=False, reference=None):
    return {'schema_version': 1, 'id': key, 'title': title, 'note': note, 'years': list(years),
            'axes': axes, 'units': units or [MONEY], 'default_unit': 'million',
            'bars': bars, 'reference': reference, 'sources': [], 'series': []}


def point(key, sheet, row, column, scale=1):
    sheets, metadata = source(key)
    rows = sheets[sheet]
    raw = rows[row-1][column-1]
    if raw in (None, '', '-', '..', ':'):
        value = None
    else:
        require(isinstance(raw, (float, int)) and math.isfinite(raw), f'Non-numeric value: {key}/{sheet}/{row}/{column}')
        value = float(Decimal(str(raw)) * Decimal(str(scale)))
    from openpyxl.utils import get_column_letter
    if key.startswith('igae-a_'):
        context = {'code': rows[row-1][0], 'label': rows[row-1][1], 'unit': rows[2][0],
                   'period': rows[5][column-1], 'scope': rows[0][0]}
    elif key.startswith('igae-cofog_'):
        context = {'code': rows[7][column-1], 'economic_code': rows[row-1][0],
                   'unit': rows[3][0], 'period': rows[6][0], 'scope': rows[0][0]}
    elif key == 'bde-debt':
        context = {'code': rows[0][column-1], 'label': rows[3][column-1],
                   'unit': rows[4][column-1], 'period': rows[row-1][0]}
    elif key == 'aeat-annual-tables':
        context = {'label': rows[row-1][1], 'unit': rows[2][1], 'period': rows[5][column-1]}
    elif key.startswith('regional-'):
        context = {'label': rows[row-1][0], 'scope': rows[9][0], 'unit': 'Miles de euros',
                   'period': rows[13][column-1], 'territory_code': key.rsplit('-',1)[1] if key.endswith(tuple(f'{i:02}' for i in range(1,18))) else '00'}
    else:
        context = {'label': rows[row-1][1 if key.startswith('ss-') else 0],
                   'unit': 'Millones de euros' if key.startswith('ss-') else 'Miles de euros',
                   'period': int(key.rsplit('-',1)[1]), 'column': column}
    return value, {'source': key, 'sheet': sheet, 'cell': f'{get_column_letter(column)}{row}',
                   'source_value': raw, 'scale': scale, 'source_sha256': metadata['sha256'],
                   'source_context': context}


def append(p, dimensions, observations):
    values, evidence = {}, {}
    for unit, points in observations.items():
        require(len(points) == len(p['years']), 'Wrong year coverage')
        values[unit] = [v for v, _ in points]
        evidence[unit] = [e for _, e in points]
        for e in evidence[unit]:
            key = e['source']
            if not any(s['id'] == key for s in p['sources']):
                p['sources'].append(source(key)[1])
    p['series'].append({'dimensions': dimensions, 'values': values, 'evidence': evidence})


def accounts(key, title, note, rows, defaults, bars=False):
    p = panel(key, title, note, range(2017, 2026),
              [axis('scope', 'Administraciones', SCOPES, [0]),
               axis('category', 'Conceptos', [(str(r), label) for r, label in rows], defaults)],
              [MONEY, GDP], bars)
    for scope, (suffix, _) in enumerate(SCOPES):
        resource = 'igae-a_' + suffix
        book, _ = source(resource)
        for category, (row, label) in enumerate(rows):
            require(str(book['Tabla1a'][row-1][1]).strip() == label, f'Account category changed: {resource}/{row}')
            units = {}
            for sheet, unit in [('Tabla1a', 'million'), ('Tabla1b', 'gdp')]:
                require(book[sheet][2][0] == ('Millones de euros' if unit == 'million' else 'Porcentaje del PIB'), 'Account units changed')
                columns = year_columns(book[sheet], 6)
                units[unit] = [point(resource, sheet, row, columns[y]) for y in p['years']]
            append(p, [scope, category], units)
    return p


def cofog():
    labels = ['Servicios públicos generales', 'Defensa', 'Orden público y seguridad', 'Asuntos económicos',
              'Protección del medio ambiente', 'Vivienda y servicios comunitarios', 'Salud',
              'Ocio, cultura y religión', 'Educación', 'Protección social']
    p = panel('destination', 'El gasto por finalidad',
              '2017–2024 · 2024 provisional. Cada finalidad se muestra por separado. El porcentaje usa el gasto total del mismo año y ámbito, en esta misma publicación (28/11/2025). No mide la calidad del servicio. Defensa sigue COFOG, no la definición de la OTAN.',
              range(2017, 2025), [axis('scope', 'Administraciones', SCOPES, [0]),
              axis('category', 'Finalidades', [(f'{i+1:02}', label) for i, label in enumerate(labels)], [6,8,9])], [MONEY, SHARE], True)
    for scope, (suffix, _) in enumerate(SCOPES):
        key = 'igae-cofog_a_' + suffix
        book, _ = source(key)
        for category in range(10):
            amounts, shares = [], []
            for year in p['years']:
                sheet = str(year); rows = book[sheet]
                require(rows[3][0] == 'Millones de euros', 'COFOG units changed')
                column = next(i for i,v in enumerate(rows[7],1) if v == f'Total {category+1:02}')
                total_col = next(i for i,v in enumerate(rows[6],1) if str(v).strip() == 'TOTAL')
                v,e = point(key,sheet,9,column); denominator,de = point(key,sheet,9,total_col)
                amounts.append((v,e))
                shares.append((None if v is None or denominator is None or denominator <= 0 else v/denominator*100,
                               {**e, 'calculation': 'numerator / same-source total * 100', 'denominator': de}))
            append(p,[scope,category],{'million':amounts,'share':shares})
    return p


def tax():
    rows = [9,10,11,12,13,17,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,38,42]
    key='aeat-annual-tables'; book,_=source(key); s=book['0']
    options=[(str(r),str(s[r-1][1]).strip()) for r in rows]
    p=panel('tax','La recaudación gestionada por la AEAT',
            'Recaudación tributaria neta de caja, antes del reparto territorial. No incluye todos los impuestos de las haciendas forales, comunidades y ayuntamientos. IVA es la serie publicada sin corregir el efecto temporal del SII en 2017–2018. Impuestos especiales incluye sus subcategorías: no los sumes. Los huecos de impuestos recientes no se convierten en ceros.',
            range(2017,2026),[axis('category','Impuestos',options,[0,1,5])],bars=True)
    # First 31 year columns only: subsequent blocks repeat years for growth rates.
    columns=year_columns([s[5][:33]],1)
    for i,row in enumerate(rows):
        append(p,[i],{'million':[point(key,'0',row,columns[y]) for y in p['years']]})
    from scripts.prepare_money_comparisons import add_per_resident
    return add_per_resident(p)


def state():
    options=[('initial','Créditos iniciales'),('final','Créditos definitivos'),('obligations','Obligaciones reconocidas netas'),('payments','Pagos')]
    p=panel('budget','Presupuesto y gasto no financiero del Estado',
            'Solo el presupuesto del Estado; no todas las administraciones. Créditos son autorización para gastar; obligaciones son gasto reconocido y pagos son salidas de caja. Se excluyen los capítulos financieros 8 y 9. Se conservan los créditos definitivos publicados: no se reconstruyen sumando modificaciones, porque los resúmenes presentan diferencias de conciliación. Última liquidación guardada: 2024.',
            range(2017,2025),[axis('stage','Fases del presupuesto',options,[0,1,2,3])])
    for category,column in enumerate([2,4,5,6]):
        obs=[]
        for y in p['years']:
            key=f'state-liquidation-{y}';book,_=source(key)
            sheet=next(n for n in book if re.sub(r'\s','',n)=='LIQ002');rows=book[sheet]
            require('Miles de euros' in str(rows[0]),'State units changed')
            row=next(i for i,r in enumerate(rows,1) if str(r[0]).strip()=='Presupuesto de gastos (2)')
            obs.append(point(key,sheet,row,column,0.001))
        append(p,[category],{'million':obs})
    return p


def debt():
    key='bde-debt';book,_=source(key);sheet,rows=next(iter(book.items()))
    scopes=[('APU','Todas las administraciones'),('AEC','Administración central'),('ACS','Comunidades autónomas (conjunto)'),('ALS','Administraciones locales'),('ASG','Fondos de la Seguridad Social')]
    p=panel('debt','Deuda pública al cierre del año',
            'Deuda según el Protocolo de Déficit Excesivo (PDE), a final de diciembre. Es un saldo pendiente, no el gasto ni la deuda emitida durante el año. No se suman trimestres ni subsectores, porque las relaciones entre administraciones requieren consolidación. El % del PIB es el publicado por el Banco de España; puede superar el 100 %. No incluye todos los pasivos públicos.',
            range(2017,2026),[axis('scope','Administraciones',scopes,[0])],[MONEY,GDP])
    for i,(code,_) in enumerate(scopes):
        values={}
        for unit,part,scale in [('million','P00000',0.001),('gdp','P0000P',1)]:
            series=f'DTNPDE2010_{part}_PS_{code}'
            require(series in rows[0],f'Missing debt series: {series}')
            column=rows[0].index(series)+1
            require(rows[4][column-1]==('Miles de euros' if unit=='million' else 'Porcentaje'),'Debt units changed')
            obs=[]
            for y in p['years']:
                row=next(j for j,r in enumerate(rows,1) if r[0]==f'DIC {y}')
                v,e=point(key,sheet,row,column,scale);obs.append((v,{**e,'series_code':series,'period':f'DIC {y}'}))
            values[unit]=obs
        append(p,[i],values)
    return p


def regional():
    labels=[('00','Conjunto de comunidades')]
    for i in range(1,18):
        book,_=source(f'regional-liquidation-{i:02}');rows=next(iter(book.values()))
        labels.append((f'{i:02}',str(rows[9][0]).strip().replace(' (miles de euros)','')))
    categories=[(44,'Gasto no financiero'),(25,'Ingresos no financieros'),(35,'Gastos de personal'),(36,'Bienes y servicios'),(37,'Gastos financieros'),(38,'Transferencias corrientes'),(41,'Inversiones reales'),(42,'Transferencias de capital')]
    p=panel('regions','Las cuentas de las comunidades autónomas',
            'Liquidaciones presupuestarias consolidadas: derechos y obligaciones reconocidos netos, no caja ni déficit SEC. Muestran las cuentas de cada administración, no todo el gasto realizado en su territorio. El tamaño, las competencias y el régimen de financiación difieren: estos importes no son un ranking de eficiencia. El conjunto reúne 17 comunidades. Ceuta y Melilla no tienen cobertura 2017–2024 en estos archivos. No hay presupuestos iniciales ni tasas por habitante en esta vista.',
            range(2017,2025),[axis('territory','Administraciones autonómicas',labels,[5]),axis('category','Conceptos',categories,[0,1])],
            reference={'axis':'territory','id':0,'label':'Conjunto de comunidades'})
    for geo in range(18):
        key='regional-liquidation-series' if geo==0 else f'regional-liquidation-{geo:02}'
        book,_=source(key);sheet,rows=next(iter(book.items()));columns=year_columns(rows,14)
        require('miles de euros' in str(rows[9][0]),'Regional units changed')
        for category,(row,_) in enumerate(categories):
            append(p,[geo,category],{'million':[point(key,sheet,row,columns[y],0.001) for y in p['years']]})
    return p


def social():
    p=panel('social-budget','Presupuesto de la Seguridad Social',
            'Sistema de la Seguridad Social: operaciones no financieras en sus liquidaciones presupuestarias. No equivale al subsector de contabilidad nacional. Se muestran 2020–2024, los años preparados desde los Excel guardados. Los PDF de 2017–2019 quedan pendientes de extracción; no se inventa 2025. Los créditos no son pagos ni gasto ejecutado.',
            range(2020,2025),[axis('stage','Fases del presupuesto',[('initial','Presupuesto inicial'),('final','Presupuesto definitivo'),('obligations','Obligaciones reconocidas')],[0,1,2])])
    q=panel('pensions','Gasto en pensiones contributivas',
            'Obligaciones reconocidas en pensiones contributivas, no número de pensionistas ni pensión media. Se distinguen las clases publicadas; el total incluye sus componentes y no debe sumarse a ellos. Los importes son nominales. En 2024 el total también incluye la pequeña partida de pensiones derivadas de la DANA. Cobertura preparada: 2020–2024.',
            range(2020,2025),[axis('category','Pensiones',[('total','Total pensiones contributivas'),('retirement','Jubilación'),('disability','Invalidez (categoría publicada)'),('survivor','Viudedad'),('orphan','Orfandad'),('family','En favor de familiares')],[1,2,3])],bars=True)
    for cat,column in enumerate([3,5,6]):
        obs=[]
        for y in p['years']:
            key=f'ss-liquidation-{y}';book,_=source(key);rows=book['CAP-GTOS']
            row=next(i for i,r in enumerate(rows,1) if len(r)>1 and str(r[1]).strip()=='SUMA OPERACIONES NO FINANCIERAS')
            require(any('Millones de euros' in str(r) for r in rows[:16]),'SS units changed')
            obs.append(point(key,'CAP-GTOS',row,column))
        append(p,[cat],{'million':obs})
    for cat,label in enumerate(['SUMA PENSIONES','Jubilación','Invalidez','Viudedad','Orfandad','En favor de familiares']):
        obs=[]
        for y in q['years']:
            key=f'ss-liquidation-{y}';book,_=source(key);sheet=next(n for n in book if n.strip()=='CAP4-GTOS')
            row=next(i for i,r in enumerate(book[sheet],1) if len(r)>1 and str(r[1]).strip()==label)
            obs.append(point(key,sheet,row,6))
        append(q,[cat],{'million':obs})
    return [p,q]


def prepare():
    source.cache_clear()
    base=source('igae-a_aapp')[0]['Tabla1a']
    labels=lambda rows:[(r,str(base[r-1][1]).strip()) for r in rows]
    common='Contabilidad nacional SEC 2010, revisión 2024; publicación del 30/09/2026. 2025 provisional. Importes nominales. Los subsectores contienen transferencias entre administraciones: no sumes sus cifras para reconstruir el total consolidado.'
    panels=[cofog(),
            accounts('economic','¿En qué tipos de gasto se emplea?',common+' La inversión se mide aquí como formación bruta de capital fijo (P.51g), distinta de transferencias de capital y de los créditos de inversión de los presupuestos.',labels([36,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,56,57,58,59,60,61]),[1,2,9,18],True),
            accounts('revenue','De dónde vienen los ingresos públicos',common+' Recursos no financieros: impuestos, cotizaciones, producción y transferencias, en criterio de devengo. No son equivalentes a la recaudación de caja de la AEAT. El total contiene sus categorías.',labels([7,*range(9,30),*range(31,35)]),[4,12,14,15],True),
            tax(),state(),
            accounts('balance','Déficit, superávit y saldo primario',common+' Un saldo negativo indica necesidad de financiación (déficit); uno positivo, capacidad (superávit). El saldo primario excluye los intereses pagados. No es la variación de la deuda ni el saldo de caja.',labels([63,64]),[0,1]),
            debt(),accounts('interest','Intereses pagados por las administraciones',common+' Intereses D.41 en criterio de devengo. No incluyen amortizar el principal de la deuda, ni son todos los gastos financieros presupuestarios.',labels([43]),[0]),
            regional(),*social()]
    for p in panels:
        validate(p)
    return panels


def validate(p):
    require(p['years']==sorted(set(p['years'])),'Duplicate or unordered periods')
    seen=set()
    for row in p['series']:
        dims=tuple(row['dimensions']);require(dims not in seen,'Duplicate financial series');seen.add(dims)
        require(len(dims)==len(p['axes']),'Wrong dimension count')
        for a,id in zip(p['axes'],dims):
            require(id in [o['id'] for o in a['options']],'Unknown financial category')
        require(set(row['values'])=={u['key'] for u in p['units']},'Missing unit')
        for unit,values in row['values'].items():
            require(len(values)==len(p['years']),'Incomplete years')
            require(all(v is None or math.isfinite(v) for v in values),'Non-finite observation')
            if unit=='share':require(all(v is None or -1e-8<=v<=100+1e-8 for v in values),'Invalid spending share')
    require(len(seen)==math.prod(len(a['options']) for a in p['axes']),'Incomplete combinations')
    for a in p['axes']:
        require(a['defaults'] and all(i in [o['id'] for o in a['options']] for i in a['defaults']),'Invalid defaults')


def encode(p):
    return json.dumps(p,ensure_ascii=False,indent=2,allow_nan=False)+'\n'


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','check']);args=parser.parse_args()
    for p in prepare():
        path=OUTPUT/f'public-finance-{p["id"]}.json';text=encode(p)
        if args.command=='check':require(path.read_text()==text,f'Export differs: {path}')
        else:path.write_text(text)
        print(f'{p["id"]}: {len(p["series"])} series, {p["years"][0]}–{p["years"][-1]}')

if __name__=='__main__':main()
