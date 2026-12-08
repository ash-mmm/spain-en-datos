"""Prepare Economía dashboards offline from verified originals, retaining evidence."""
import argparse
from decimal import Decimal
from functools import lru_cache
from itertools import product
import json
import re

from scripts.audit_economy_sources import cube, annual_columns
from scripts.audit_public_finance_sources import excel, require
from scripts.fetch_economy_sources import catalogue
from scripts.fetch_housing_sources import ROOT, read_resource
from scripts.housing_data import numeric, jsonstat_records
from scripts.prepare_public_finance import axis, validate, encode

YEARS=list(range(2017,2026))
UNITS={
 'million':('Millones de euros corrientes','change'),
 'euros':('Euros corrientes','euros'), 'real':('Euros de 2017 (calculado con IPC)','euros'),
 'growth':('Variación anual real (%)','percent-change'),
 'inflation':('Variación de la media anual (%)','percent-change'),
 'percent':('Porcentaje','percent'), 'index':('Índice','change'),
 'count':('Número','count'), 'ratio':('Ratio','change'),
}

@lru_cache(None)
def source(key):
 r=next(r for r in catalogue()['resources'] if r['id']==key)
 raw,m=read_resource(r)
 return raw,{'id':key,'url':r['url'],**m}

@lru_cache(None)
def px(key):return cube(source(key)[0])

@lru_cache(None)
def book(key):return excel(source(key)[0],'xlsx')


def panel(id,title,note,years,axes,units,bars=False):
 reference=next(({'axis':a['key'],'id':o['id'],'label':'España'} for a in axes if a['key']=='territory' for o in a['options'] if o['code'] in ['CA00','00']),None)
 return dict(schema_version=1,id=id,title=title,note=note,years=list(years),axes=axes,
             units=[dict(key=u,label=UNITS[u][0],chart_unit=UNITS[u][1]) for u in units],
             default_unit=units[0],bars=bars,reference=reference,sources=[],series=[])


def point(key,selection,scale=1):
 c=px(key);token=c.at(**selection);v=numeric(token)
 coords={k:next(o for o in c.dimensions[k] if o['label']==label) for k,label in selection.items()}
 return (None if v is None else float(v*Decimal(str(scale))),
         dict(source=key,coordinates=coords,raw_token=token,source_units=c.metadata['UNITS'],scale=scale))


def xpoint(key,sheet,row,col,year,unit,scale=1):
 rows=book(key)[sheet];raw=rows[row-1][col-1]
 from openpyxl.utils import get_column_letter
 v=numeric(raw)
 return (None if v is None else float(v*Decimal(str(scale))),
         dict(source=key,sheet=sheet,cell=f'{get_column_letter(col)}{row}',source_value=raw,
              year=year,unit=unit,scale=scale,row_labels=[v for v in rows[row-1][:3] if isinstance(v,str)]))


def append(p,dims,obs):
 def sources(e):
  if isinstance(e,dict):
   if 'source' in e:yield e['source']
   for v in e.values():yield from sources(v)
  elif isinstance(e,list):
   for v in e:yield from sources(v)
 evidence={u:[e for _,e in points] for u,points in obs.items()}
 for key in sorted(set(sources(evidence))):
  if not any(s['id']==key for s in p['sources']):p['sources'].append(source(key)[1])
 p['series'].append(dict(dimensions=dims,values={u:[v for v,_ in points] for u,points in obs.items()},evidence=evidence))


def pxpanel(id,title,note,table,axes,units,years=YEARS,fixed=None,scale=None,year_offset=0,bars=False):
 """axes: (source dimension, UI key, label, source category indexes, defaults)."""
 key=f'ine-{table}';c=px(key); ui=[];choices=[]
 for name,uid,label,indices,defaults in axes:
  cats=c.dimensions[name];indices=list(range(len(cats))) if indices is None else list(indices)
  choices.append([cats[i] for i in indices]);ui.append(axis(uid,label,[(cats[i]['code'] or cats[i]['label'],cats[i]['label']) for i in indices],defaults))
 p=panel(id,title,note,years,ui,list(units),bars)
 for indexes in product(*[range(len(cs)) for cs in choices]):
  base={axes[i][0]:choices[i][idx]['label'] for i,idx in enumerate(indexes)}
  observations={}
  for unit,selection in units.items():
   observations[unit]=[point(key,{**(fixed or {}),**base,**selection,**({'Periodo':str(y+year_offset)} if 'Periodo' in c.dimensions else {})},(scale or {}).get(unit,1)) for y in years]
  append(p,list(indexes),observations)
 return p


def territories(table):
 c=px(f'ine-{table}');name=next(k for k in c.dimensions if k.startswith('Comunidades'))
 return (name,'territory','Territorios',[i for i,o in enumerate(c.dimensions[name]) if o['code'] in [f'CA{n:02}' for n in range(20)]],[0])


def income_real(p):
 p['units'].append(dict(key='real',label=UNITS['real'][0],chart_unit='euros'))
 c=px('ine-76150');group=list(c.dimensions)[1]
 for s in p['series']:
  if p['axes'][0]['key']=='territory':
   code=p['axes'][0]['options'][s['dimensions'][0]]['code']
  else:code='CA00'
  geo=next(o['label'] for o in c.dimensions[next(iter(c.dimensions))] if o['code']==code)
  def price(y):return point('ine-76150',{next(iter(c.dimensions)):geo,group:'Índice general','Tipo de dato':'Media anual','Periodo':str(y)})
  base,be=price(2017);values=[];evidence=[]
  for y,v,e in zip(p['years'],s['values']['euros'],s['evidence']['euros'],strict=True):
   index,ie=price(y)
   values.append(None if v is None or not index or base is None else float(Decimal(str(v))*Decimal(str(base))/Decimal(str(index))))
   evidence.append(dict(calculation='income * CPI(2017) / CPI(income year)',income=e,base=be,price=ie))
  s['values']['real']=values;s['evidence']['real']=evidence
 if not any(s['id']=='ine-76150' for s in p['sources']):p['sources'].append(source('ine-76150')[1])
 return p


def national_accounts(id,title,note,rows,defaults,bars=False):
 key='cna-pib';sheet='Tabla_1';data=book(key)[sheet];columns=annual_columns(data,10)
 p=panel(id,title,note,YEARS,[axis('category','Conceptos',[(str(r),data[r-1][2].strip()) for r in rows],defaults)],['million'],bars)
 for i,row in enumerate(rows):append(p,[i],{'million':[xpoint(key,sheet,row,columns[y]['column'],y,'millones de euros') for y in YEARS]})
 return p


def investment():
 rows=book('cna-inversion')['Hoja1'];indexes=[9,11,12,13,14,15,16,17,18,19,20]
 p=panel('investment','La inversión por tipo de activo','Formación bruta de capital fijo de toda la economía, no solo del sector público. Viviendas, equipos y propiedad intelectual incluyen subcategorías: no los sumes a sus componentes. Volúmenes encadenados no aditivos. 2024 provisional; 2025 avance.',YEARS,[axis('asset','Activos',[(str(r),str(rows[r-1][1]).strip()) for r in indexes],[1,2,3,7])],['million','index','growth'],True)
 p['units'][1]['label']='Índice de volumen, 2020 = 100'
 for i,row in enumerate(indexes):
  obs={}
  for u,header,shift in [('million',7,0),('index',24,17),('growth',41,34)]:
   columns=annual_columns(rows,header)
   obs[u]=[xpoint('cna-inversion','Hoja1',row+shift,columns[y]['column'],y,u) for y in YEARS]
  append(p,[i],obs)
 return p


def household():
 p=panel('household','Consumo, renta y ahorro de los hogares','Hogares e instituciones sin fines de lucro a su servicio (S.14+S.15). Totales anuales publicados; no se promedian tasas trimestrales. Millones de euros corrientes. La renta disponible es el ingreso después de impuestos y transferencias; el ahorro es la parte no consumida, con el ajuste por derechos de pensión.',YEARS,[axis('category','Conceptos',[('P.3','Consumo final'),('B.6b','Renta disponible bruta'),('B.8b','Ahorro bruto')],[0,1,2])],['million'])
 for i,(r,col,code) in enumerate([(106,2,'P.3'),(104,17,'B.6b'),(111,2,'B.8b')]):
  for y in YEARS:require(book('cuentas-hogares')[str(y)][r-1][7]==code,'Changed household row mapping')
  append(p,[i],{'million':[xpoint('cuentas-hogares',str(y),r,col,y,'millones de euros') for y in YEARS]})
 q=panel('saving-rate','¿Qué parte de la renta se ahorra?','Tasa calculada: ahorro bruto / (renta disponible bruta + ajuste por derechos de pensión) × 100. Misma cobertura de hogares e ISFLSH y mismo año; no es la proporción de hogares que ahorran.',YEARS,[axis('category','Medida',[('saving','Tasa de ahorro calculada')],[0])],['percent'])
 q['units'][0]['chart_unit']='percent-change'
 obs=[]
 for y in YEARS:
  pts=[xpoint('cuentas-hogares',str(y),r,col,y,'millones de euros') for r,col in [(111,2),(104,17),(109,17)]]
  saving,income,adjustment=[v for v,_ in pts]
  obs.append((None if any(v is None for v,_ in pts) or income+adjustment<=0 else saving/(income+adjustment)*100,dict(calculation='100 * B.8b / (B.6b + D.8)',inputs=[e for _,e in pts])))
 append(q,[0],{'percent':obs});return [p,q]


def productivity():
 d,records=jsonstat_records(source('eurostat-productividad')[0])
 p=panel('productivity','Productividad real','Producción real por hora trabajada o por persona ocupada: son denominadores distintos. Índice 2020 = 100 y variación anual publicados por Eurostat. No mide el esfuerzo individual ni equivale al salario. Eurostat marca 2024 y 2025 como provisionales; datos sujetos a revisión.',YEARS,[axis('measure','Denominador',[('RLPR_HW','Por hora trabajada'),('RLPR_PER','Por persona ocupada')],[0])],['index','growth'])
 p['units'][0]['label']='Índice real, 2020 = 100'
 lookup={(r['coordinates']['na_item'],r['coordinates']['unit'],r['coordinates']['time']):r for r in records}
 for i,code in enumerate(['RLPR_HW','RLPR_PER']):
  obs={}
  for u,unit in [('index','I20'),('growth','PCH_PRE')]:
   obs[u]=[]
   for y in YEARS:
    r=lookup[(code,unit,str(y))];obs[u].append((r['source_value'],{'source':'eurostat-productividad',**r}))
  append(p,[i],obs)
 return p


def survival():
 key='ine-tpx-76650';c=px(key);name=next(iter(c.dimensions));indices=[0,*range(2,len(c.dimensions[name]))]
 p=panel('survival','Supervivencia de las empresas nacidas en 2018','Una misma cohorte: empresas nacidas en 2018 que siguen activas en los años posteriores, hasta 2023. No son todos los nacimientos de cada año. Vista nacional; el total incluye las actividades. Se conserva la clasificación de actividad publicada.',range(2018,2024),[axis('activity','Actividad',[(c.dimensions[name][i]['label'],c.dimensions[name][i]['label']) for i in indices],[0])],['count'])
 for i,index in enumerate(indices):
  append(p,[i],{'count':[point(key,{name:c.dimensions[name][index]['label'],'Periodo':f'Supervivencias en {y}' if y>2018 else 'Nacidas en 2018'}) for y in p['years']]})
 return p


def trade_detail():
 key='aeat-comercio';rows=book(key)['TABLA 8']
 indices=[i+1 for i,r in enumerate(rows) if isinstance(r[0],str) and re.fullmatch(r'[A-Z]{2}',r[0])]
 codes=[rows[r-1][0] for r in indices]
 if len(codes)!=len(set(codes)):raise ValueError('Duplicate trade partner')
 p=panel('trade-partners','Comercio declarado por país o territorio · 2025','España con cada socio, no la nacionalidad de las personas. Acumulado de los doce meses hasta diciembre de 2025. Solo comercio declarado; datos provisionales. Las áreas y totales supranacionales se excluyen de este selector para no duplicar países. Los valores publicados se conservan sin forzar la coincidencia entre tablas redondeadas.',[2025],[axis('partner','Países y territorios',[(rows[r-1][0],rows[r-1][2]) for r in indices],[codes.index(code) for code in ['DE','FR','CN']]),axis('flow','Flujos',[('exports','Exportaciones'),('imports','Importaciones')],[0,1])],['million'],True)
 if '12 meses' not in str(rows[4][10]):raise ValueError('Changed trade period')
 for i,r in enumerate(indices):
  for j,col in enumerate([11,13]):append(p,[i,j],{'million':[xpoint(key,'TABLA 8',r,col,2025,'miles de euros',.001)]})
 rows=book(key)['Tabla 9'];indices=list(range(9,19))
 q=panel('trade-products','Comercio declarado por productos','Grupos de productos publicados por Aduanas. Acumulados enero–diciembre de 2024 y 2025; 2025 provisional. Se usan las columnas anuales, no el dato de diciembre ni el año móvil. No hay cruce de producto con comunidad o país en esta vista.',[2024,2025],[axis('product','Grupos de productos',[(rows[r-1][2],rows[r-1][3]) for r in indices],[0,2,7,8]),axis('flow','Flujos',[('exports','Exportaciones'),('imports','Importaciones')],[0])],['million'],True)
 for i,r in enumerate(indices):
  if rows[r-1][2]!=rows[r+12-1][2]:raise ValueError('Changed product mapping')
  for j,shift in enumerate([0,12]):append(q,[i,j],{'million':[xpoint(key,'Tabla 9',r+shift,col,y,'miles de euros',.001) for y,col in [(2024,14),(2025,12)]]})
 return [p,q]


def trade():
 p=panel('trade-goods','Comercio exterior de bienes: total estimado','Incluye comercio declarado y estimaciones bajo umbral y no declarado. Miles de euros de la fuente convertidos a millones. El saldo publicado de 2023 no concuerda con exportaciones menos importaciones: se deja sin dato, conservando la cifra original en la trazabilidad. 2025 provisional. No se mezcla con los totales de contabilidad nacional.',YEARS,[axis('flow','Flujos',[('exports','Exportaciones'),('imports','Importaciones'),('balance','Saldo publicado')],[0,1])],['million'])
 for i,col in enumerate([12,22,26]):
  obs=[]
  for y in YEARS:
   v,e=xpoint('aeat-comercio','Serie Ccio total',22+(2025-y)*16,col,y,'miles de euros',.001)
   if y==2023 and col==26:v=None;e['excluded_reason']='Published balance does not reconcile'
   obs.append((v,e))
  append(p,[i],{'million':obs})
 rows=book('aeat-comercio')['TABLA 6'];indices=[31,*range(10,29),29]
 q=panel('trade-regions','Comercio declarado por comunidad · 2025','Acumulado enero–diciembre de 2025, provisional. Solo comercio declarado: el total de España incluye destino/origen no determinado y no coincide con el total estimado de la otra vista. Las cifras territoriales no describen todos los intercambios entre comunidades.',[2025],[axis('territory','Territorios',[(('CA00' if r==31 else str(r)),'España' if r==31 else str(rows[r-1][16])) for r in indices],[0]),axis('flow','Flujos',[('exports','Exportaciones'),('imports','Importaciones')],[0,1])],['million'],True)
 for i,r in enumerate(indices):
  for j,col in enumerate([29,27]):append(q,[i,j],{'million':[xpoint('aeat-comercio','TABLA 6',r,col,2025,'miles de euros',.001)]})
 return [p,q,national_accounts('trade-accounts','Bienes y servicios en contabilidad nacional','Exportaciones e importaciones nacionales de bienes y servicios, según SEC 2010. Su cobertura y valoración difieren de Aduanas. Bienes y servicios son componentes del total: no los sumes de nuevo. 2024 provisional; 2025 avance.',[25,26,27,29,30,31],[0,3])]


def prepare():
 source.cache_clear();px.cache_clear();book.cache_clear()
 out=[]
 out.append(pxpanel('gdp','PIB y crecimiento real','El PIB mide el valor de la producción dentro del territorio. Euros corrientes y crecimiento real son medidas distintas: este último descuenta los cambios de precios. 2024 provisional; 2025 avance. Las diferencias de tamaño entre territorios importan.',80109,[territories(80109)],{'million':{'Magnitud':'Valor'}},scale={'million':.001}))
 p=out[-1];p['units'].append(dict(key='growth',label=UNITS['growth'][0],chart_unit='percent-change'))
 for s in p['series']:
  code=p['axes'][0]['options'][s['dimensions'][0]]['code'];c=px('ine-80111');geo=next(o['label'] for o in c.dimensions[next(iter(c.dimensions))] if o['code']==code)
  pts=[point('ine-80111',{next(iter(c.dimensions)):geo,'Periodo':str(y)}) for y in YEARS];s['values']['growth']=[v for v,e in pts];s['evidence']['growth']=[e for v,e in pts]
 p['sources'].append(source('ine-80111')[1])
 out.append(pxpanel('per-capita','PIB por habitante','PIB dividido por la población media anual residente. No es el salario ni el dinero que recibe cada persona. Se usan valores publicados de la contabilidad regional; no se recalcula con la población del 1 de enero. 2024 provisional. Se omite 2025 por una discrepancia entre publicaciones del INE (34.237 frente a 34.365 euros para España), pendiente de aclaración.',80110,[territories(80110)],{'euros':{'Magnitud':'Valor'},'index':{'Magnitud':'Índice España = 100'}},years=range(2017,2025)))
 out[-1]['units'][1]['label']='Índice: España = 100'
 c=px('ine-76150');group=list(c.dimensions)[1]
 out.append(pxpanel('prices','Precios e inflación','IPC de los hogares: media anual, base 2025 = 100, clasificación ECOICOP v2. La variación compara medias anuales, no diciembre con diciembre. Un índice mide evolución de precios, no el coste de vida absoluto de una comunidad frente a otra.',76150,[territories(76150),(group,'category','Grupos de consumo',None,[0])],{'inflation':{'Tipo de dato':'Variación de las medias anuales'},'index':{'Tipo de dato':'Media anual'}}))
 out[-1]['units'][1]['label']='IPC, media anual 2025 = 100'
 note='Años del ingreso, no de la entrevista: 2017–2024 usan ECV 2018–2025. Renta neta media, no salario. La opción en euros de 2017 es calculada con el IPC general del mismo territorio y año del ingreso; aproxima poder adquisitivo temporal, no diferencias regionales de coste de vida. El alquiler imputado es el servicio estimado de la vivienda, no un cobro en efectivo.'
 name=list(px('ine-9949').dimensions)[1]
 out.append(income_real(pxpanel('income-household','Renta por hogar',note,9949,[territories(9949),(name,'definition','Definición',None,[0])],{'euros':{}},years=range(2017,2025),year_offset=1)))
 name=list(px('ine-9942').dimensions)[2]
 out.append(income_real(pxpanel('income-person','Renta por persona y unidad de consumo',note+' Vista nacional. La unidad de consumo ajusta por tamaño y composición del hogar. Los grupos de edad se solapan: no se agregan.',9942,[('Sexo','sex','Sexo',None,[0]),('Edad','age','Edad',None,[0]),(name,'definition','Definición',None,[0])],{'euros':{}},years=range(2017,2025),year_offset=1)))
 for id,table,title,indices,unit in [('poverty',9963,'Riesgo de pobreza',None,'percent'),('gini',67246,'Desigualdad: índice de Gini',[2,3],'index'),('s80',67246,'Desigualdad: S80/S20',[0,1],'ratio'),('arope',76847,'Riesgo de pobreza o exclusión social (AROPE)',None,'percent')]:
  name=list(px(f'ine-{table}').dimensions)[1]
  out.append(pxpanel(id,title,'Año de la encuesta ECV; las rentas corresponden al año anterior. La pobreza relativa usa el 60 % de la mediana de renta equivalente. Gini va de 0 (igualdad) a 100; S80/S20 compara renta del 20 % con más ingresos con la del 20 % con menos. AROPE (objetivo Europa 2030) combina situaciones que se solapan: no sumes sus componentes. Las estimaciones muestrales tienen incertidumbre.',table,[territories(table),(name,'measure','Medida',indices,[0])],{unit:{}}))
 name=list(px('ine-60258').dimensions)[1]
 n=pxpanel('poverty-nationality','AROPE por nacionalidad (16 años o más)','Vista nacional de personas de 16 años o más. Año ECV; ingresos del año anterior. Nacionalidad no es lugar de nacimiento. El grupo extranjero de la UE cambia de UE28 a UE27 en 2020: se muestra en dos series separadas. Los componentes se solapan y «No consta» puede estar sin dato.',60258,[('Nacionalidad','nationality','Nacionalidad',None,[1,2,3]),(name,'measure','Medida',None,[0])],{'percent':{}})
 # Split the changing EU category; preserve all original evidence, without bridging the break.
 n['axes'][0]['options'][2]['label']='Extranjera (UE28, hasta 2019)'
 n['axes'][0]['options'].append(dict(id=5,code='EU27-2020',label='Extranjera (UE27, desde 2020)'));n['axes'][0]['defaults']=[1,2,5,3]
 from copy import deepcopy
 for s in list(n['series']):
  if s['dimensions'][0]!=2:continue
  newer=deepcopy(s);newer['dimensions'][0]=5
  for i,y in enumerate(YEARS):
   target=s if y>=2020 else newer;target['values']['percent'][i]=None;target['evidence']['percent'][i]['excluded_reason']='Outside applicable EU grouping period'
  n['series'].append(newer)
 out.append(n)
 out.append(national_accounts('sectors','Valor añadido por sector','Valor añadido bruto a precios básicos: producción menos consumos intermedios. Millones de euros corrientes. No son puestos de trabajo ni PIB completo: faltan impuestos netos sobre los productos. Industria contiene manufacturas; servicios contiene sus ramas. No sumes un total y sus partes. Vista nacional. 2024 provisional; 2025 avance.',[36,37,38,39,40,41,42,43,44,45,46,47],[0,1,3,4],True))
 out.append(productivity());out.extend(household());out.append(investment())
 c=px('ine-73020');name=list(c.dimensions)[1]
 chosen=[i for i,o in enumerate(c.dimensions[name]) if i==0 or re.match(r'^(10|41|43|46|47|55|56|62|68|85|86|96) ',o['label'])]
 out.append(pxpanel('business','Empresas activas','DIRCE: empresas, no establecimientos ni sociedades creadas. Se muestra 2022–2025, tras el cambio metodológico que la nota del INE sitúa en 2022; no se enlaza con años anteriores. Consulta el total o una selección de actividades CNAE 2009. El total contiene las actividades y estratos: no se agregan entre sí.',73020,[territories(73020),(name,'activity','Actividades seleccionadas',chosen,[0]),('Estrato de asalariados','size','Asalariados',None,[0])],{'count':{}},years=range(2022,2026)))
 for table,id,title in [(76646,'births','Nacimientos de empresas · 2023'),(76648,'deaths','Muertes de empresas · 2023 (provisionales)')]:
  key=f'ine-tpx-{table}';c=px(key);names=list(c.dimensions)
  p=panel(id,title,'Fotografía de 2023, no una serie histórica. Demografía armonizada de empresas: un nacimiento o una muerte empresarial no equivale necesariamente a un alta o baja de una sociedad. Las muertes son provisionales. Selecciona territorio, actividad y tamaño sin sumar totales a sus partes.',[2023],[axis('territory','Territorios',[(o['code'],o['label']) for o in c.dimensions[names[0]]],[0]),axis('activity','Actividad',[(o['code'] or o['label'],o['label']) for o in c.dimensions[names[1]]],[0]),axis('size','Asalariados',[(o['label'],o['label']) for o in c.dimensions[names[2]]],[0])],['count'],True)
  for indexes in product(*[range(len(c.dimensions[n])) for n in names]):
   append(p,list(indexes),{'count':[point(key,{n:c.dimensions[n][i]['label'] for n,i in zip(names,indexes,strict=True)})]})
  out.append(p)
 out.append(survival());out.extend(trade());out.extend(trade_detail())
 for p in out:validate(p)
 return out


def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','check']);args=parser.parse_args()
 panels=prepare()
 for p in panels:
  path=ROOT/'data/processed'/f'economy-{p["id"]}.json';text=encode(p)
  if args.command=='check':
   if path.read_text()!=text:raise ValueError(f'Export differs: {path}')
  else:path.write_text(text)
  print(f'{p["id"]}: {len(p["series"])} series, {p["years"][0]}–{p["years"][-1]}')
 registry=dict(schema_version=1,datasets=[dict(id=p['id'],prepared_path=f'data/processed/economy-{p["id"]}.json',years=p['years'],source_ids=[s['id'] for s in p['sources']]) for p in panels])
 path=ROOT/'data/economy-dashboard-catalogue.json';text=encode(registry)
 if args.command=='check':require(path.read_text()==text,'Dashboard catalogue differs')
 else:path.write_text(text)

if __name__=='__main__':main()
