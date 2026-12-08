"""Prepare only complete, supported social-protection views from saved originals."""
import argparse
from decimal import Decimal
from functools import lru_cache
from itertools import product
import json
import math
import re

from scripts.audit_social_protection_sources import workbook_cells
from scripts.audit_health_sources import pdf_pages
from scripts.fetch_social_protection_sources import catalogue
from scripts.fetch_housing_sources import ROOT, read_resource
from scripts.prepare_public_finance import axis, validate, encode

OUTPUT = ROOT / 'data/processed'
YEARS = list(range(2017, 2026))
SEX = [('total', 'Ambos sexos'), ('men', 'Hombres'), ('women', 'Mujeres')]
TERRITORIES = ['TOTAL', 'ANDALUCÍA', 'ARAGÓN', 'ASTURIAS (PRINCIPADO DE)',
 'BALEARS (ILLES)', 'CANARIAS', 'CANTABRIA', 'CASTILLA-LA MANCHA', 'CASTILLA Y LEÓN',
 'CATALUÑA', 'COMUNITAT VALENCIANA', 'EXTREMADURA', 'GALICIA', 'MADRID (COMUNIDAD DE)',
 'MURCIA (REGIÓN DE)', 'NAVARRA (C. FORAL DE)', 'PAÍS VASCO', 'RIOJA (LA)', 'CEUTA', 'MELILLA']
LABELS = ['España', 'Andalucía', 'Aragón', 'Asturias', 'Illes Balears', 'Canarias',
 'Cantabria', 'Castilla-La Mancha', 'Castilla y León', 'Cataluña', 'Comunitat Valenciana',
 'Extremadura', 'Galicia', 'Comunidad de Madrid', 'Región de Murcia', 'Navarra',
 'País Vasco', 'La Rioja', 'Ceuta', 'Melilla']
UNITS = {'million':'Millones de euros', 'pensions':'Pensiones · media anual',
 'pensioners':'Pensionistas · media anual', 'monthly-euros':'Euros por mes',
 'beneficiaries-mean':'Personas beneficiarias · media anual', 'people':'Personas',
 'holders':'Titulares', 'households':'Hogares con prestación', 'benefits':'Prestaciones',
 'causantes':'Personas causantes · media anual'}
REFERENCE = dict(axis='territory', id=0, label='España')


def require(condition, message):
    if not condition:
        raise ValueError(message)


@lru_cache(None)
def source(key):
    resource = next(r for r in catalogue()['resources'] if r['id'] == key)
    raw, manifest = read_resource(resource)
    return raw, dict(id=key, url=resource['url'], **manifest)


@lru_cache(None)
def book(key):
    return {name: {(c['row'], c['column']): c['value'] for c in cells}
            for name, cells in workbook_cells(source(key)[0]).items()}


@lru_cache(None)
def pages(key):
    source(key)
    resource = next(r for r in catalogue()['resources'] if r['id'] == key)
    return pdf_pages(ROOT / resource['path'])


def cell(key, sheet, row, column):
    return book(key)[sheet].get((row, column))


def point(key, sheet, row, column, year, unit, scale=1):
    raw = cell(key, sheet, row, column)
    if raw in (None, '', '-', '..', '...'):
        value = None
    else:
        require(isinstance(raw, (int, float)) and math.isfinite(raw),
                f'Invalid observation {key}/{sheet}/{row}/{column}: {raw}')
        value = float(Decimal(str(raw)) * Decimal(str(scale)))
    return value, dict(source=key, sheet=sheet, row=row, column=column,
                       source_value=raw, year=year, unit=unit, scale=scale,
                       row_label=cell(key, sheet, row, 1))


def base(id, title, note, years, axes, units, bars=False, reference=None):
    return dict(schema_version=1, id=id, title=title, note=note, years=list(years),
                axes=axes, units=[dict(key=u, label=UNITS[u], chart_unit='change') for u in units],
                default_unit=units[0], bars=bars, reference=reference, sources=[], series=[])


def add(panel, dims, observations):
    panel['series'].append(dict(dimensions=dims,
        values={u:[v for v,e in points] for u,points in observations.items()},
        evidence={u:[e for v,e in points] for u,points in observations.items()}))
    for points in observations.values():
        for value, evidence in points:
            key = evidence['source']
            if not any(s['id'] == key for s in panel['sources']):
                panel['sources'].append(source(key)[1])


def clean(label):
    return re.sub(r'\s+', ' ', str(label)).strip()


def region_key(label):
    label = clean(label).upper().replace('C.FORAL', 'C. FORAL')
    if label.startswith('TOTAL'):
        return 'TOTAL'
    return label


def region_rows(key, sheet):
    rows = {region_key(value):row for (row,col),value in book(key)[sheet].items()
            if col == 1 and region_key(value) in TERRITORIES}
    require(set(rows) == set(TERRITORIES), f'Incomplete territories: {key}/{sheet}')
    return [rows[t] for t in TERRITORIES]


def territory_axis():
    return axis('territory', 'Territorio', list(zip(TERRITORIES, LABELS)), [0])


def pension_edition(year):
    edition = next(e for e in (2018, 2020, 2022, 2024, 2025) if year <= e)
    if year == 2024:
        edition = 2025  # Latest reviewed vintage; overlap checked in tests.
    return f'mites-pen-{edition}-xlsx', 0 if year == edition - 1 else 2


def pensions():
    classes = [('total','Todas las pensiones'),('incapacity','Incapacidad permanente'),
               ('retirement','Jubilación'),('survivor','Viudedad'),('orphan','Orfandad'),('family','En favor de familiares')]
    p = base('pensions', 'Pensiones, pensionistas e importe medio',
      'España, medias de las doce mensualidades ordinarias. Una persona puede cobrar varias pensiones; el total de pensionistas elimina ese doble cómputo. No sumes pensionistas por clase. El importe medio es por pensión y mes, no por persona ni gasto anual. Ambos sexos incluye los casos sin sexo registrado.',
      YEARS, [axis('sex','Sexo',SEX,[0]), axis('category','Clase de pensión',classes,[0])],
      ['pensions','pensioners','monthly-euros'])
    for sex, category in product(range(3), range(6)):
        row = [16,23,30][sex] + category
        observations = {}
        for unit, col in [('pensions',2),('pensioners',10),('monthly-euros',6)]:
            points = []
            for year in YEARS:
                key, offset = pension_edition(year)
                require(int(cell(key,'PEN-1',14,col+offset)) == year, 'Pension year mismatch')
                points.append(point(key,'PEN-1',row,col+offset,year,unit))
            observations[unit] = points
        add(p,[sex,category],observations)
    q = base('pension-regions','Pensiones por comunidad',
      'Número medio de pensiones e importe medio en euros por mes, por territorio y clase. No son personas distintas. La fuente regional no cruza edad y sexo: esos filtros aparecen solo en sus vistas nacionales. España incluye la cobertura del total publicado; no se calcula sumando comunidades.',
      YEARS,[territory_axis(),axis('category','Clase de pensión',classes[:4]+[('orphan-family','Orfandad y favor familiar')],[0])],
      ['pensions','monthly-euros'],reference=REFERENCE)
    for territory, category in product(range(20), range(5)):
        observations = {}
        for unit, sheet, header in [('pensions','PEN-22',10),('monthly-euros','PEN-23',11)]:
            points=[]
            for year in YEARS:
                key,offset=pension_edition(year);col=2+category*4+offset
                row=region_rows(key,sheet)[territory]
                require(int(cell(key,sheet,header,col))==year,'Regional pension year mismatch')
                points.append(point(key,sheet,row,col,year,unit))
            observations[unit]=points
        add(q,[territory,category],observations)
    key='mites-pen-2025-xlsx';sheet='PEN-6';rows=list(range(15,23))
    ages=[(str(r),clean(cell(key,sheet,r,1))) for r in rows]
    a=base('retirement-age','Jubilación por edad y sexo · 2025',
      'Medias anuales de pensiones de jubilación, no personas únicas. La edad corresponde al titular. «No consta edad» conserva los registros desconocidos o no válidos. La pensión media no equivale al ingreso total del hogar.',
      [2025],[axis('sex','Sexo',SEX,[0]),axis('age','Edad',ages,list(range(len(ages))))],['pensions','monthly-euros'],bars=True)
    for sex,age in product(range(3),range(len(rows))):
        add(a,[sex,age],{u:[point(key,sheet,rows[age],c+sex*2,2025,u)] for u,c in [('pensions',2),('monthly-euros',8)]})
    return [p,q,a]


SPENDING = [('pensions','Pensiones contributivas',11),('pnc','Pensiones no contributivas',17),
            ('it','Incapacidad temporal',22),('birth','Nacimiento y cuidado de menor',24),
            ('imv','Ingreso Mínimo Vital',30),('disability','Subsidios económicos por discapacidad',21)]


def spending(id='spending', categories=None):
    selected=categories or SPENDING;key='mites-css-2025-xlsx';sheet='CSS-4'
    p=base(id,'Gasto anual en prestaciones seleccionadas',
      'Liquidación del Sistema de la Seguridad Social, en millones de euros nominales. Se usa una sola publicación para 2021–2025; 2025 es provisional. Son partidas seleccionadas, no todo el gasto público en protección social. No sumes estos importes con los de otras páginas que muestran la misma prestación. Desde 2022, Invalidez, Jubilación y Viudedad incluyen complementos del artículo 60 de la LGSS. Las cifras pueden diferir de otras publicaciones por revisión o composición.',
      range(2021,2026),[axis('category','Prestación',[(k,l) for k,l,r in selected],list(range(len(selected))))],['million'])
    require(cell(key,sheet,7,3)=='En miles de euros','Spending unit changed')
    for i,(code,label,row) in enumerate(selected):
        observations=[]
        for year,column in zip(p['years'],[3,5,7,9,11]):
            require(str(year) in str(cell(key,sheet,9,column)),'Spending year mismatch')
            observations.append(point(key,sheet,row,column,year,'Miles de euros',.001))
        add(p,[i],{'million':observations})
    return p


def pnc():
    key='mites-pnc-2025-xlsx';sheet='PNC-9'
    p=base('pnc-regions','Pensiones no contributivas: personas beneficiarias · 2025',
      'Media anual de personas beneficiarias, según la tabla territorial PNC-9. Jubilación e invalidez son prestaciones distintas. Ambos sexos incluye los casos sin sexo registrado. Se conserva la precisión de esta tabla; otras tablas del anuario redondean de forma diferente. No se reconstruye una historia con los años que faltan.',
      [2025],[territory_axis(),axis('sex','Sexo',SEX,[0]),axis('category','Pensión',[('total','Total'),('invalidity','Invalidez'),('retirement','Jubilación')],[1,2])],['beneficiaries-mean'],bars=True,reference=REFERENCE)
    rows=region_rows(key,sheet)
    for territory,sex,category in product(range(20),range(3),range(3)):
        col=4+category*12+sex*4
        require(cell(key,sheet,9,col)==2025,'PNC year mismatch')
        add(p,[territory,sex,category],{'beneficiaries-mean':[point(key,sheet,rows[territory],col,2025,'Personas beneficiarias; media anual')]})
    panels=[p]
    for id,sheet,starts,n in [('pnc-invalidity-age','PNC-3',[13,21,29],6),('pnc-retirement-age','PNC-4',[13,20,27],5)]:
        ages=[(str(i),clean(cell(key,sheet,starts[0]+i,1))) for i in range(n)]
        q=base(id,('PNC de invalidez' if 'invalidity' in id else 'PNC de jubilación')+': edad y sexo · 2025',
          'España. Media anual de personas beneficiarias por edad y sexo en esta modalidad. Las bandas publicadas no incluyen todos los casos de edad desconocida; no se fuerza su suma al total ni se redistribuyen. No describe a toda la población con discapacidad.',
          [2025],[axis('sex','Sexo',SEX,[0]),axis('age','Edad',ages,list(range(n)))],['beneficiaries-mean'],bars=True)
        for sex,age in product(range(3),range(n)):
            add(q,[sex,age],{'beneficiaries-mean':[point(key,sheet,starts[sex]+age,4,2025,'Personas beneficiarias; media anual')]})
        panels.append(q)
    return panels


def disability():
    key='mites-pen-2025-xlsx';sheet='PEN-5';starts=[14,27,40];n=11
    ages=[(str(i),clean(cell(key,sheet,14+i,1))) for i in range(n)]
    p=base('incapacity-age','Incapacidad permanente: edad, sexo y grado · 2025',
      'Pensiones contributivas de incapacidad permanente, no todas las personas con discapacidad. Media anual. Los grados de incapacidad laboral no equivalen al porcentaje de discapacidad ni al grado de dependencia. Se mantienen las denominaciones publicadas. El total incluye sus grados; no los sumes entre sí. «No consta edad» incluye datos desconocidos o no válidos.',
      [2025],[axis('sex','Sexo',SEX,[0]),axis('age','Edad',ages,list(range(n))),axis('degree','Grado',[('total','Total'),('great','Gran invalidez'),('absolute','Incapacidad permanente absoluta'),('total-incapacity','Incapacidad permanente total')],[0])],['pensions','monthly-euros'],bars=True)
    for sex,age,degree in product(range(3),range(n),range(4)):
        add(p,[sex,age,degree],{u:[point(key,sheet,starts[sex]+age,c+degree*4,2025,u)] for u,c in [('pensions',2),('monthly-euros',4)]})
    return p


def spanish_number(token):
    return float(Decimal(token.replace('.','').replace(',','.')))


def pdf_point(key,page,line,column,year,unit,scale=1):
    token=re.findall(r'(?<!\S)-?\d[\d.]*(?:,\d+)?(?=\s|€|$)',line)[column]
    return float(Decimal(str(spanish_number(token)))*Decimal(str(scale))),dict(
        source=key,pdf_page=page,raw_line=line.strip(),token_index=column,raw_token=token,
        year=year,unit=unit,scale=scale)


def imv_rows(page, count):
    text=pages('imv-202509')[page-1];rows=[]
    require('septiembre de 2025' in text,'IMV date changed')
    lines=text.splitlines()
    for lineno,line in enumerate(lines):
        m=re.match(r'^\s*(.*?)\bTotal\s+(\d.*)$',line)
        if not m:continue
        label=clean(m[1])
        if not label:
            if rows:
                require(page==7 and lines[lineno-1].lstrip().startswith('CANTABRIA'), 'Unlabelled IMV region')
                label='CANTABRIA'
            else:label='España'
        if label.startswith('NAVARRA'):label='Navarra'
        tokens=re.findall(r'(?<!\S)\d[\d.]*(?:,\d+)?(?=\s|€|$)',m[2])
        require(len(tokens)==count,f'IMV column mismatch {page}/{label}: {tokens}')
        rows.append((label,line))
    require(len(rows)==20 and rows[0][0]=='España',f'IMV territories: {page}/{len(rows)}')
    require(len({n for n,l in rows})==20,'Duplicate IMV territory')
    return rows


def imv():
    key='imv-202509';note='Nómina de septiembre de 2025; no es un total anual. El titular recibe la prestación para la unidad de convivencia; los beneficiarios incluyen a sus miembros. Las tablas de sexo, edad y nacionalidad son desgloses separados, no filtros combinables. Incluye la gestión de País Vasco y Navarra, incorporada a esta estadística en distintos meses de 2022. '
    panels=[]
    # Nationality and sex are separate margins in the same original table.
    specs=[('imv-nationality','Titulares por nacionalidad · septiembre 2025',6,5,'nationality','Nacionalidad del titular',[('spanish','Española',3),('foreign','Extranjera',4)],'holders'),
           ('imv-holder-sex','Titulares por sexo · septiembre 2025',6,5,'sex','Sexo del titular',[('men','Hombres',1),('women','Mujeres',2)],'holders'),
           ('imv-holder-age','Titulares por edad · septiembre 2025',7,8,'age','Edad del titular',[(str(i),label,i+1) for i,label in enumerate(['Menos de 24 años','24–35 años','36–45 años','46–55 años','56–65 años','Más de 65 años'])],'holders'),
           ('imv-member-sex','Beneficiarios por sexo · septiembre 2025',8,8,'sex','Sexo de los beneficiarios',[('men','Hombres',1),('women','Mujeres',2)],'people'),
           ('imv-member-age','Beneficiarios: adultos y menores · septiembre 2025',8,8,'age','Edad de los beneficiarios',[('adults','Adultos',3),('minors','Menores',4)],'people')]
    for id,title,page,n,dimension,label,cats,unit in specs:
        rows=imv_rows(page,n)
        # Explicit residual, never a fabricated known demographic group.
        with_unknown=id in ('imv-nationality','imv-member-sex','imv-holder-age')
        options=[(c,l) for c,l,j in cats]+([('unknown','No consta')] if with_unknown else [])
        p=base(id,title,note+('La nacionalidad corresponde solo al titular; no es su lugar de nacimiento.' if dimension=='nationality' else ''),[2025],
          [axis('territory','Territorio',[(n,n) for n,l in rows],[0]),axis(dimension,label,options,list(range(len(options))))],[unit],bars=True,reference=REFERENCE)
        for territory,(name,line) in enumerate(rows):
            vals=[]
            for category,(code,label,col) in enumerate(cats):
                v,e=pdf_point(key,page,line,col,2025,'Personas en nómina septiembre 2025');vals.append(v)
                add(p,[territory,category],{unit:[(v,e)]})
            total,te=pdf_point(key,page,line,0,2025,'Personas en nómina septiembre 2025')
            require(sum(vals)<=total,f'IMV margins exceed total: {id}/{name}')
            if with_unknown:
                add(p,[territory,len(cats)],{unit:[(total-sum(vals),dict(**te,formula='published total minus published known margins',subtract_tokens=[j for c,l,j in cats]))]})
        panels.append(p)
    rows=imv_rows(2,6)
    p=base('imv-payroll','Hogares, beneficiarios e importe · septiembre 2025',note+'El importe bruto mensual puede incluir atrasos y ajustes; no se divide por hogares para sustituir la cuantía media publicada.',[2025],[axis('territory','Territorio',[(n,n) for n,l in rows],[0])],['households','people','million'],bars=True,reference=REFERENCE)
    for i,(name,line) in enumerate(rows):
        add(p,[i],{u:[pdf_point(key,2,line,col,2025,'Nómina septiembre 2025',scale)] for u,col,scale in [('households',0,1),('people',1,1),('million',3,.000001)]})
    return [p,*panels]


def families():
    key='mites-pnm-2025-xlsx';sheet='PNM-1';rows=region_rows(key,sheet)
    p=base('birth-benefits','Nacimiento y cuidado de menor · 2025',
      'Prestaciones reconocidas durante 2025, no bebés nacidos ni hogares distintos. Primer y segundo progenitor son categorías administrativas; no se interpretan como mujer y hombre. El gasto de ambos se consulta por separado, sin atribuirlo a cada progenitor.',
      [2025],[territory_axis(),axis('parent','Progenitor',[('first','Primer progenitor'),('second','Segundo progenitor')],[0,1])],['benefits'],bars=True,reference=REFERENCE)
    q=base('birth-spending','Gasto por nacimiento y cuidado de menor · 2025',
      'Importe anual publicado en PNM-1, convertido de miles a millones de euros. No es una mensualidad multiplicada por doce. Los territorios reflejan la distribución administrativa publicada.',
      [2025],[territory_axis()],['million'],bars=True,reference=REFERENCE)
    for i,row in enumerate(rows):
        for parent,col in enumerate([9,13]):
            require(cell(key,sheet,8,col)==2025,'PNM year mismatch')
            add(p,[i,parent],{'benefits':[point(key,sheet,row,col,2025,'Prestaciones')]})
        add(q,[i],{'million':[point(key,sheet,row,17,2025,'Miles de euros',.001)]})
    key='mites-prf-2025-xlsx';sheet='PRF-3';rows=region_rows(key,sheet)
    r=base('family-allowances','Prestaciones familiares periódicas · 2025',
      'Asignaciones periódicas por hijo o menor a cargo. Beneficiario es quien recibe la prestación; causante es la persona que da derecho a ella. Son medias anuales, mientras que el importe es gasto del año. No incluye todas las ayudas familiares ni deducciones fiscales. No se usan las celdas con errores de la tabla PRF-2.',
      [2025],[territory_axis()],['beneficiaries-mean','causantes','million'],bars=True,reference=REFERENCE)
    for i,row in enumerate(rows):
        add(r,[i],{u:[point(key,sheet,row,col,2025,'Miles de euros' if u=='million' else u,scale)] for u,col,scale in [('beneficiaries-mean',4,1),('causantes',8,1),('million',12,.001)]})
    return [p,q,r]


def sepe():
    key='sepe-202512';p=pages(key)[61];q=pages(key)[63]
    require('DICIEMBRE 2025' in p and 'DICIEMBRE 2025' in q,'SEPE month mismatch')
    def rows(text):
        found=[]
        for line in text.splitlines():
            m=re.match(r'^\s*([A-ZÁÉÍÓÚÑ. \-]+?)\s{2,}(\d.*)$',line)
            if m and not m[1].strip().startswith('Fuente'):
                tokens=re.findall(r'(?<!\S)\d[\d.]*(?:,\d+)?(?=\s|$)',m[2])
                if len(tokens)>=4:found.append((clean(m[1]),line,tokens))
        return found
    counts=rows(p);expenses=rows(q)
    require(len(counts)==20 and len(expenses)==20,'SEPE regional row count')
    require(counts[-1][0]=='TOTAL' and expenses[-1][0]=='TOTAL NACIONAL','SEPE national labels')
    counts=[counts[-1]]+counts[:-1];expenses=[expenses[-1]]+expenses[:-1]
    titles=[('unemployment-recipients','Personas con prestación por desempleo · diciembre 2025',counts,'people',62,-1,1),
            ('unemployment-spending','Gasto en prestaciones por desempleo · diciembre 2025',expenses,'million',64,0,.001)]
    result=[]
    for id,title,records,unit,page,col,scale in titles:
        panel=base(id,title,'SEPE, datos provisionales de diciembre de 2025. Beneficiarios de alta el último día del mes. Gastos devengados en diciembre y contabilizados en enero; incluyen cotizaciones a la Seguridad Social. No son totales anuales ni todas las personas desempleadas. Incluye prestaciones contributivas y asistenciales publicadas. Los cambios normativos alteran las categorías; no se enlaza con una serie anterior de distinta cobertura. El desglose demográfico no se infiere de las tablas de paro registrado.',[2025],
          [axis('territory','Territorio',[(name,'España' if i==0 else name.title()) for i,(name,l,t) in enumerate(records)],[0])],[unit],bars=True,reference=REFERENCE)
        for i,(name,line,tokens) in enumerate(records):
            add(panel,[i],{unit:[pdf_point(key,page,line,col,2025,'Personas' if unit=='people' else 'Miles de euros',scale)]})
        result.append(panel)
    text=pages(key)[67]
    line=next(l for l in text.splitlines() if l.strip().startswith('TOTAL NACIONAL'))
    total,_=pdf_point(key,68,line,0,2025,'Personas')
    eu=pdf_point(key,68,line,1,2025,'Personas')
    other=pdf_point(key,68,line,2,2025,'Personas')
    require(eu[0]+other[0]==total==239124,'SEPE foreign-nationality totals')
    f=base('unemployment-nationality','Beneficiarios extranjeros por grupo · diciembre 2025',
      'España. Solo personas beneficiarias de nacionalidad extranjera: grupos comunitarios y no comunitarios publicados por SEPE, no lugar de nacimiento. No incluye a las personas españolas y no es una tasa sobre la población de cada grupo. Es una vista nacional independiente, sin cruce por edad o sexo. Situación al cierre de diciembre de 2025; datos provisionales.',
      [2025],[axis('nationality','Grupo de nacionalidad',[('eu','Comunitarios'),('non-eu','No comunitarios')],[0,1])],['people'],bars=True)
    for i,observation in enumerate([eu,other]):add(f,[i],{'people':[observation]})
    result.append(f)
    return result


def rmi():
    key='rmi-2025';page=45;text=pages(key)[page-1]
    require('GASTO TOTAL NACIONAL 2003-2025' in text,'RMI table changed')
    rows={}
    for line in text.splitlines():
        m=re.match(r'^\s*(20\d{2})\s+',line)
        if m and int(m[1]) in YEARS:
            # Percentages are omitted by the tokenizer; keep monetary/count columns only.
            tokens=re.findall(r'(?<!\S)\d[\d.]*(?:,\d+)?(?=\s|€|$)',line)
            require(len(tokens)==7,f'RMI columns {m[1]}: {tokens}')
            rows[int(m[1])]=(line,tokens)
    require(sorted(rows)==YEARS,'Incomplete RMI history')
    p=base('rmi','Rentas mínimas autonómicas: gasto y personas',
      'Conjunto de programas de rentas mínimas de inserción comunicados por las comunidades y ciudades autónomas. El titular recibe la ayuda; el total de personas incluye a los miembros dependientes. Las reglas y la relación con el IMV difieren entre territorios y años. No incluye todas las ayudas de emergencia social ni permite sumar sus beneficiarios con los del IMV. Solo se publica la serie nacional completa; se omiten perfiles regionales incompletos.',
      YEARS,[axis('territory','Territorio',[('ES','España')],[0])],['million','holders','people'])
    observations={u:[] for u in ['million','holders','people']}
    for year,(line,tokens) in rows.items():
        require(spanish_number(tokens[3])+spanish_number(tokens[4])==spanish_number(tokens[5]),'RMI recipient reconciliation')
        for unit,col,scale in [('million',6,.000001),('holders',3,1),('people',5,1)]:
            observations[unit].append(pdf_point(key,page,line,col,year,'Euros' if unit=='million' else 'Personas',scale))
    add(p,[0],observations)
    return p


def prepare():
    source.cache_clear();book.cache_clear();pages.cache_clear()
    panels=[spending(),*pensions(),*pnc(),disability(),*imv(),*families(),*sepe(),rmi()]
    for code,label,row in SPENDING:
        panel=spending('spending-'+code,[(code,label,row)])
        panel['title']='Gasto anual: '+label.lower()
        panels.append(panel)
    for p in panels:
        validate(p)
        require(all(any(v is not None for v in s['values'][u['key']]) for s in p['series'] for u in p['units']),f'Entirely absent series in {p["id"]}')
    return panels


def spending_comparison():
    """Evidence of different published groupings, never an adjustment to either."""
    observations=[]
    for year in range(2021,2025):
        key=f'ss-liquidation-{year}';sheets=book(key)
        sheet=next(s for s in sheets if s.strip()=='CAP4-GTOS')
        row=next(r for (r,c),value in sheets[sheet].items()
                 if c==2 and clean(value)=='SUMA PENSIONES')
        minimum_sheet=next(s for s in sheets if s.strip()=='CAP4-GTOS (2)')
        minimum_row=next(r for (r,c),value in sheets[minimum_sheet].items()
                         if c==2 and 'complemento a m' in str(value).lower())
        old=cell(key,sheet,row,6);minimum=cell(key,minimum_sheet,minimum_row,6)
        column=3+2*(year-2021)
        new=cell('mites-css-2025-xlsx','CSS-4',11,column)*.001
        observations.append(dict(year=year,unit='million euros',css=new,
          liquidation_pensions=old,liquidation_minimum_supplements=minimum,
          residual=new-old-minimum,
          css_locator=dict(source='mites-css-2025-xlsx',sheet='CSS-4',row=11,column=column),
          liquidation_locator=dict(source=key,sheet=sheet,row=row,column=6),
          minimum_locator=dict(source=key,sheet=minimum_sheet,row=minimum_row,column=6)))
    return dict(status='Different published groupings/vintages; no splice or adjustment applied. CSS preserved as its own 2021–2025 series. Minimum supplements explain most, not all, of the difference.',observations=observations)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','check']);args=parser.parse_args()
    for panel in prepare():
        path=OUTPUT/f'social-protection-{panel["id"]}.json';text=encode(panel)
        if args.command=='check':require(path.read_text()==text,f'Export differs: {path}')
        else:path.write_text(text)
        print(f'{panel["id"]}: {len(panel["series"])} series, {panel["years"][0]}–{panel["years"][-1]}')
    path=ROOT/'data/social-protection-spending-comparison.json'
    text=encode(spending_comparison())
    if args.command=='check':require(path.read_text()==text,'Spending comparison differs')
    else:path.write_text(text)


if __name__=='__main__':main()
