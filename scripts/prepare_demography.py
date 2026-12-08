"""Prepare the demographic section from saved sources, without network access."""

import argparse
from functools import lru_cache
from itertools import product
import json
import math
import re

from scripts.crime_data import read_px, require, number
from scripts.audit_population_sources import signed_number
from scripts.fetch_crime_sources import ROOT, read_resource
from scripts.fetch_population_sources import catalogue

OUTPUT = ROOT / 'data/processed/demography'


class Reader:
    def __init__(self, cube):
        self.cube = cube
        self.names = list(cube.dimensions)
        self.positions = {d: {v['label']: i for i, v in enumerate(vs)} for d, vs in cube.dimensions.items()}
        self.strides = {d: math.prod(len(cube.dimensions[k]) for k in self.names[i+1:]) for i, d in enumerate(self.names)}
    def at(self, labels):
        require(set(labels) == set(self.names), 'Incomplete source coordinates')
        return signed_number(self.cube.tokens[sum(self.positions[d][labels[d]] * self.strides[d] for d in self.names)])


@lru_cache(maxsize=3)
def source(key):
    config = catalogue() if key.startswith('ine-') else json.loads((ROOT/'data/population-administrative-catalogue.json').read_text())
    resource = next(r for r in config['resources'] if r['id'] == key)
    raw, manifest = read_resource(resource)
    cube = read_px(raw, parse_number=signed_number)
    return Reader(cube), {'id': key, **manifest, 'label': ('INE · '+key[4:]) if key.startswith('ine-') else 'OPI · '+resource.get('label', key),
                          'table_url': f'https://www.ine.es/jaxiT3/Tabla.htm?t={key[4:]}' if key.startswith('ine-') else 'https://www.inclusion.gob.es/web/opi/estadisticas/catalogo/stock_documentacion',
                          'metadata': cube.metadata}


def options(cube, dimension, regions=False, broad=False):
    categories = cube.dimensions[dimension]
    if regions: categories = [c for c in categories if re.fullmatch(r'CA\d{2}', c['code'] or '') and int(c['code'][2:]) <= 19]
    if broad:
        leaves = [c for c in categories if c['label'].startswith('De ') or re.match(r'\d+ y más años', c['label'])]
        grouped = [[categories[0]], *[[c for c in leaves if (int(re.search(r'\d+', c['label'])[0]) < 15 if b == 0 else
                     15 <= int(re.search(r'\d+', c['label'])[0]) < 65 if b == 1 else int(re.search(r'\d+', c['label'])[0]) >= 65)] for b in range(3)]]
        require(sum(len(g) for g in grouped[1:]) == len(categories)-1, 'Unrecognised age bands')
        return [{'id': i, 'label': label, 'members': g} for i, (label, g) in enumerate(zip(
            ['Todas las edades', 'De 0 a 14 años', 'De 15 a 64 años', '65 y más años'], grouped, strict=True))]
    return [{'id': i, 'label': 'España' if c['code'] == 'CA00' else re.sub(r'^\d{2} ', '', c['label']) if regions else c['label'], 'members': [c]}
            for i, c in enumerate(categories)]


def axis(reader, key, dimension, label, *, regions=False, broad=False, defaults=None):
    return {'key': key, 'label': label, 'source_dimension': dimension,
            'options': options(reader.cube, dimension, regions, broad), 'defaults': [0] if defaults is None else defaults}


def px_panel(key, table, title, axes, *, fixed=None, years=None, unit='count', unit_label='Personas', note='', share=None, national=True, chart='line', date='year', breaks=None):
    reader, manifest = source(table)
    fixed = fixed or {}
    period = 'Fecha' if 'Fecha' in reader.names else 'Periodo'
    available = {int(re.search(r'\d{4}', p['label'])[0]): p['label'] for p in reader.cube.dimensions[period]
                 if (date == 'year' and re.fullmatch(r'\d{4}', p['label'])) or
                    (date == 'january' and p['label'].startswith('1 de enero')) or
                    (date == 'december' and p['label'].endswith('-12-31'))}
    years = sorted(set(years or range(2017,2026)) & available.keys())
    require(len(years) > 0, f'No annual coverage: {key}')
    base = {d: vs[0]['label'] for d, vs in reader.cube.dimensions.items()}
    base.update(fixed)
    require(set(base) == set(reader.names), 'Unknown fixed dimension')
    series = []
    for choices in product(*(a['options'] for a in axes)):
        vals = []
        for year in years:
            labels = {**base, period: available[year]}
            components = []
            for members in product(*(o['members'] for o in choices)):
                labels.update({a['source_dimension']: m['label'] for a, m in zip(axes, members, strict=True)})
                components.append(reader.at(labels))
            value = None if any(v is None for v in components) else sum(components)
            require(value is None or value >= 0 or unit == 'change', f'Negative count in {key}')
            vals.append(None if value is None else int(value) if value == value.to_integral_value() else float(value))
        series.append({'dimensions': [o['id'] for o in choices], 'values': vals})
    return {'schema_version': 1, 'id': key, 'title': title, 'unit': unit, 'unit_label': unit_label,
            'note': note, 'years': years, 'date_basis': date, 'national_reference': national,
            'chart': chart, 'share_axis': share, 'axes': axes, 'sources': [manifest],
            'source_selection': base, 'source_periods': {str(y): available[y] for y in years},
            'breaks': breaks or [], 'series': series}


def merge_measures(key, title, panels, labels, note, defaults=None, unit='count'):
    first = panels[0]
    signature = lambda p: [[o['label'] for o in a['options']] for a in p['axes']]
    require(all(p['years'] == first['years'] and signature(p) == signature(first) for p in panels), 'Incompatible measure grids')
    measure = {'key': 'measure', 'label': 'Medida', 'defaults': defaults if defaults is not None else list(range(len(labels))),
               'options': [{'id': i, 'label': label, 'members': []} for i, label in enumerate(labels)]}
    result = {**first, 'id': key, 'title': title, 'note': note, 'unit': unit, 'axes': [*first['axes'], measure],
              'sources': list({s['id']: s for p in panels for s in p['sources']}.values()),
              'series': [{**s, 'dimensions': [*s['dimensions'], i]} for i, p in enumerate(panels) for s in p['series']],
              'measure_sources': [{'label': label, 'source_ids': [s['id'] for s in p['sources']], 'selection': p.get('source_selection'), 'axes': p['axes']} for label, p in zip(labels, panels, strict=True)]}
    return result


def geo_dimension(reader):
    return next(d for d in reader.names if 'comunidad' in d.lower())


def demographic_axes(reader, *, age=True, category=None, broad=False):
    result = [axis(reader,'territory',geo_dimension(reader),'Territorio',regions=True)]
    if 'Sexo' in reader.names: result.append(axis(reader,'sex','Sexo','Sexo'))
    age_dim = next((d for d in reader.names if 'edad' in d.lower()), None)
    if age and age_dim: result.append(axis(reader,'age',age_dim,'Edad',broad=broad))
    if category: result.append(axis(reader,category[0],category[1],category[2]))
    return result


def prepare_core():
    panels = []
    for name, table, category, title in [
        ('nationality-groups',56942,'Nacionalidad','Nacionalidades: grupos publicados'),
        ('birthplace-groups',56943,'País de nacimiento','Lugar de nacimiento: grupos publicados'),
        ('nationality-countries',68521,'País de nacionalidad','Nacionalidades: países'),
        ('birthplace-countries',68522,'País de nacimiento','Lugar de nacimiento: países')]:
        reader,_ = source(f'ine-{table}')
        dim = 'nationality' if name.startswith('nationality') else 'birthplace'
        axes = demographic_axes(reader,category=(dim,category,'Nacionalidad' if dim=='nationality' else 'Lugar de nacimiento'),broad=True)
        labels = [o['label'] for o in axes[-1]['options']]
        axes[-1]['defaults'] = [labels.index('Extranjera' if dim=='nationality' else 'Extranjero')] if 'groups' in name else [labels.index('España')]
        breaks = []
        for o in axes[-1]['options']:
            if 'groups' in name and any(s in o['label'] for s in ('Asia','UE27','UE28')):
                breaks.append({'axis':dim,'category':o['id'],'year':2021})
            if 'countries' in name and ('Otros países' in o['label'] or o['label']=='Andorra'):
                breaks.append({'axis':dim,'category':o['id'],'year':2025})
        panels.append(px_panel(name,f'ine-{table}',title,axes,date='january' if 'groups' in name else 'year',share=dim,breaks=breaks,
            note='Población a 1 de enero. Los porcentajes usan el total del mismo territorio, sexo y edad. Los tramos 0–14, 15–64 y 65+ suman grupos quinquenales, sin solaparlos. '
                 + ('Las agrupaciones UE cambian tras el Brexit y Turquía pasa de Asia a Europa en 2021; las líneas afectadas se separan.' if 'groups' in name else 'Detalle disponible desde 2021. Se conservan las revisiones de Andorra y los países residuales publicadas en 2025; las líneas afectadas se separan.')))

    # Census periods are labelled as years, but their stock reference is 1 January.
    for panel in panels:
        panel['date_basis'] = 'january'

    # Five-year pyramid, from disjoint single ages in the already reviewed ECP.
    reader,_ = source('ine-56940')
    axes = demographic_axes(reader,age=False)
    simple = reader.cube.dimensions['Edad simple']
    pyramid_age = [{'id':i,'label':f'{start}–{start+4}' if start<100 else '100+',
                    'members':[c for c in simple if c['label'] not in ('Todas las edades','85 y más años') and
                               start <= int(re.search(r'\d+',c['label'])[0]) < start+5]}
                   for i,start in enumerate(range(0,101,5))]
    axes.append({'key':'age','label':'Edad','source_dimension':'Edad simple','options':pyramid_age,'defaults':list(range(21))})
    panels.append(px_panel('age-pyramid','ine-56940','Pirámide de población',axes,date='january',chart='pyramid',national=False,
        note='Personas a 1 de enero, por sexo y grupos de cinco años. Los dos lados usan la misma escala; las barras no representan valores negativos.'))
    axes = demographic_axes(reader,age=False)
    groups = [{'id':0,'label':'Todas las edades','members':[simple[0]]}]
    for i,(label,lo,hi) in enumerate([('De 0 a 15 años',0,16),('De 16 a 64 años',16,65),('65 y más años',65,101)],1):
        groups.append({'id':i,'label':label,'members':[c for c in simple if c['label'] not in ('Todas las edades','85 y más años') and lo<=int(re.search(r'\d+',c['label'])[0])<hi]})
    axes.append({'key':'age','label':'Edad','source_dimension':'Edad simple','options':groups,'defaults':[3]})
    panels.append(px_panel('age-bands','ine-56940','Edad y población de 65 años o más',axes,date='january',share='age',
        note='Cada tramo suma edades simples. El porcentaje usa todas las edades del mismo territorio y sexo; no mide participación laboral.'))

    # Resident births/deaths: exclude the abroad row from the national total.
    reader,_ = source('ine-6567'); axes = [axis(reader,'territory',geo_dimension(reader),'Territorio',regions=True)]
    events = []
    for label, operation, concept in [('Nacimientos','Nacimientos','Nacimiento'),('Defunciones','Defunciones','Defunción'),('Saldo natural','Nacimientos','Crecimiento vegetativo')]:
        p=px_panel('events','ine-6567',label,axes,unit='change',fixed={'Operación':'MNP Estadística de '+operation,'Conceptos Demográficos':concept})
        national = p['series'][0]
        for i,y in enumerate(p['years']):
            components=[s['values'][i] for s in p['series'][1:]]
            national['values'][i]=None if any(v is None for v in components) else sum(components)
        p['source_selection']['national_derivation']='Sum of the 19 resident territories, excluding Extranjero'
        events.append(p)
    panels.append(merge_measures('natural-change','Nacimientos, defunciones y saldo natural',events,
        ['Nacimientos','Defunciones','Saldo natural'], 'Nacimientos de madres residentes y defunciones de residentes. España excluye residentes en el extranjero. El saldo natural es nacimientos menos defunciones; no incluye migraciones.',unit='change'))
    reader,_=source('ine-1441')
    axes=demographic_axes(reader,age=False,category=('nationality','Nacionalidad','Nacionalidad de la madre'))
    axes.append(axis(reader,'order','Orden de nacimiento','Orden de nacimiento'))
    panels.append(px_panel('fertility','ine-1441','Indicador coyuntural de fecundidad',axes,unit_label='Hijos por mujer',
        note='Indicador publicado por el INE: número medio de hijos por mujer bajo las tasas de fecundidad del periodo. No es el número final de hijos de una generación.'))
    regional,_=source('ine-1448'); national,_=source('ine-1414')
    p=px_panel('life-expectancy','ine-1448','Esperanza de vida al nacer',demographic_axes(regional,age=False),unit_label='Años',
        note='Años de vida bajo las tasas de mortalidad del periodo. Se usa el indicador publicado, no una media de comunidades.')
    p['axes'][0]['options']=[{'id':0,'label':'España','members':national.cube.dimensions['Totales Territoriales']}] + [dict(o,id=o['id']+1) for o in p['axes'][0]['options']]
    for s in p['series']: s['dimensions'][0]+=1
    for sex in p['axes'][1]['options']:
        p['series'].append({'dimensions':[0,sex['id']], 'values':[float(national.at({'Totales Territoriales':'Total Nacional','Sexo':sex['members'][0]['label'],'Periodo':str(y)})) for y in p['years']]})
    p['sources'].append(source('ine-1414')[1]); panels.append(p)

    for label,tables,years in [('current',[69691,69706,69762],range(2021,2025)),('history',[24312,24316,24319],range(2017,2021))]:
        pieces=[]
        for n in tables:
            reader,_=source(f'ine-{n}'); axes=demographic_axes(reader,category=('nationality','Nacionalidad','Nacionalidad'))
            pieces.append(px_panel('migration',f'ine-{n}','',axes,years=years,unit='change',unit_label='Movimientos',
                                  fixed={'Tipo de saldo':'Saldo exterior'} if n==69762 else None))
        panels.append(merge_measures('external-'+label,'Migración exterior · '+('EMCR desde 2021' if label=='current' else 'Serie histórica EM'),pieces,
            ['Inmigraciones','Emigraciones','Saldo exterior'],'Movimientos durante el año, no personas distintas. La EMCR desde 2021 y la antigua EM se muestran en vistas separadas: sus cifras no forman una serie continua.',unit='change'))
    for key,n,dim,title in [('external-nationality-in',69693,'Nacionalidad','Inmigración por nacionalidad'),('external-nationality-out',69708,'Nacionalidad','Emigración por nacionalidad'),
                          ('external-origin',69695,'País de procedencia','País de procedencia'),('external-destination',69710,'País de destino','País de destino')]:
        reader,_=source(f'ine-{n}')
        panels.append(px_panel(key,f'ine-{n}',title,demographic_axes(reader,category=('nationality' if 'Nacionalidad'==dim else 'country',dim,dim)),unit_label='Movimientos',
            note='Detalle EMCR 2021–2024. Esta tabla no cruza los países con edad o sexo. Procedencia/destino es la residencia anterior/siguiente, no el lugar de nacimiento ni la nacionalidad.'))
    for label,tables,cat in [('age',[69729,69735],None),('nationality',[69730,69736],('nationality','Nacionalidad','Nacionalidad'))]:
        pieces=[]
        for n in tables:
            reader,_=source(f'ine-{n}'); pieces.append(px_panel('internal',f'ine-{n}','',demographic_axes(reader,category=cat),unit_label='Movimientos'))
        balance={**pieces[0],'series':[{**s,'values':[None if a is None or b is None else a-b for a,b in zip(s['values'],pieces[1]['series'][i]['values'],strict=True)]} for i,s in enumerate(pieces[0]['series'])],
                 'sources':[*pieces[0]['sources'],*pieces[1]['sources']]}
        panels.append(merge_measures('internal-'+label,'Movimientos entre comunidades · '+('edad' if label=='age' else 'nacionalidad'),[*pieces,balance],
            ['Llegadas','Salidas','Saldo interior'],'Traslados entre comunidades. El saldo es llegadas menos salidas y suma cero para España; no aumenta la población nacional.',unit='change'))
    for key,n,years in [('internal-matrix',69741,range(2021,2025)),('internal-matrix-history',24369,range(2017,2021))]:
        reader,_=source(f'ine-{n}')
        origin=next(d for d in reader.names if 'origen' in d or 'procedencia' in d)
        destination=next(d for d in reader.names if 'destino' in d)
        axes=[axis(reader,'origin',origin,'Comunidad de origen',regions=True,defaults=list(range(1,20))),axis(reader,'destination',destination,'Comunidad de destino',regions=True,defaults=[5]),axis(reader,'sex','Sexo','Sexo')]
        panels.append(px_panel(key,f'ine-{n}','Origen y destino · '+('EMCR' if n==69741 else 'EM histórica'),axes,years=years,national=False,chart='bar',unit_label='Movimientos',
            note='Compara los movimientos hacia la comunidad elegida en un año. No sumes totales a regiones. La diagonal no representa movimientos entre comunidades; se mantiene sin dato donde así lo publica la fuente. EM y EMCR se muestran por separado.'))
    for key,n,category in [('acquisitions-nationality',15798,('nationality','Nacionalidad','Nacionalidad anterior')),('acquisitions-age',15082,None),('acquisitions-mode',15083,('mode','Modo de adquisición','Vía de adquisición'))]:
        reader,_=source(f'ine-{n}'); axes=demographic_axes(reader,category=category)
        breaks=[]
        if n==15798:
            for o in axes[-1]['options']:
                if o['label'] in ('Otro país del resto de Europa','Otro país de Asia'): breaks.append({'axis':'nationality','category':o['id'],'year':2023})
        panels.append(px_panel(key,f'ine-{n}','Adquisiciones · '+('nacionalidad anterior' if n==15798 else 'edad' if n==15082 else 'vía'),axes,breaks=breaks,
            note='Personas residentes que adquieren la nacionalidad española durante el año. Cambia su nacionalidad, no el número de residentes. Las vistas por edad, nacionalidad anterior y vía son tablas separadas; no permiten combinar esos filtros. Hay datos ausentes y cambios de agrupación UE en 2020 y de Turquía en 2023.'))
    return panels


def encode(value): return json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n'


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('command',choices=['prepare','check']); args=parser.parse_args()
    panels=prepare_core()
    for panel in panels:
        path=OUTPUT/f"{panel['id']}.json"; content=encode(panel)
        if args.command=='prepare': path.parent.mkdir(parents=True,exist_ok=True); path.write_text(content)
        else: require(path.read_text()==content,f'Stale export: {path}')
        print(panel['id'],len(panel['series']),panel['years'],flush=True)


if __name__=='__main__': main()
