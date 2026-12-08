"""Deterministic transport exports from reviewed, checksum-verified local snapshots."""
import argparse
from functools import lru_cache
from itertools import product
from io import BytesIO
import json
import re
from zipfile import is_zipfile
from scripts.fetch_transport_sources import catalogue
from scripts.fetch_housing_sources import ROOT, read_resource
from scripts.audit_economy_sources import cube
from scripts.audit_transport_sources import complete_year
from scripts.audit_public_finance_sources import excel
from scripts.audit_health_sources import pdf_pages
from scripts.prepare_public_finance import axis, validate, encode

YEARS=list(range(2017,2026))
LABELS={'thousand-passengers':'Miles de viajes','passengers':'Movimientos de pasajeros','operations':'Operaciones','kg':'Kilogramos','thousand-tonnes':'Miles de toneladas','tonnes':'Toneladas','million-pkm':'Millones de viajeros-km','million-tkm':'Millones de toneladas-km','km':'Kilómetros','vehicles':'Vehículos','people':'Personas'}
@lru_cache(None)
def source(key):
 r=next(r for r in catalogue()['resources'] if r['id']==key);raw,m=read_resource(r)
 return raw,dict(id=key,url=r['url'],**m)
@lru_cache(None)
def workbook(key):
 raw,_=source(key);return excel(raw,'xlsx' if is_zipfile(BytesIO(raw)) else 'xls')
@lru_cache(None)
def pages(key):
 source(key)
 r=next(r for r in catalogue()['resources'] if r['id']==key)
 return pdf_pages(ROOT/r['path'])
def base(id,title,note,years,axes,units,bars=False,reference=None):
 return dict(schema_version=1,id=id,title=title,note=note,years=list(years),axes=axes,units=[dict(key=u,label=LABELS[u],chart_unit='change') for u in units],default_unit=units[0],bars=bars,reference=reference,sources=[],series=[])
def add(p,dims,observations):
 p['series'].append(dict(dimensions=dims,values={u:[v for v,e in obs] for u,obs in observations.items()},evidence={u:[e for v,e in obs] for u,obs in observations.items()}))
 for obs in observations.values():
  for _,e in obs:
   if not any(s['id']==e['source'] for s in p['sources']):p['sources'].append(source(e['source'])[1])
def monthly(city=False):
 key='ine-20193' if city else 'ine-20240';c=cube(source(key)[0]);names=['Ciudad','TIPO DE TRANSPORTE'] if city else ['CCAA']
 cats=[c.dimensions[k] for k in names]
 if not city:
  suppressed=('04 ','06 ','15 ','17 ','18 ','19 ')
  cats=[[v for v in cats[0] if not v['label'].startswith(suppressed)]]
 axes=[axis('territory' if i==0 else 'mode','Ciudad' if city and i==0 else 'Territorio' if i==0 else 'Transporte',[(v['code'] or v['label'], 'España' if v['label']=='Total Nacional' else re.sub(r'^\d+ ','',v['label'])) for v in values],[0]) for i,values in enumerate(cats)]
 p=base('city' if city else 'bus','Autobús y metro por ciudad' if city else 'Viajes en autobús urbano por comunidad',
 'Suma de los doce meses, en miles de viajes, no personas distintas. Cifras provisionales. '+('Siete ciudades con metro; no representan todos los municipios. Málaga empieza en 2018 por la nota de publicación de INE, aunque el archivo contiene 2017. No se añade una referencia nacional de distinta cobertura.' if city else 'Illes Balears, Cantabria, Navarra, La Rioja, Ceuta y Melilla no se publican por secreto estadístico. El total nacional incluye cobertura no desglosada; no equivale a sumar solo las comunidades disponibles.'),YEARS,axes,['thousand-passengers'],reference=None if city else dict(axis='territory',id=0,label='España'))
 for inds in product(*[range(len(v)) for v in cats]):
  coords={k:cats[i][j]['label'] for i,(k,j) in enumerate(zip(names,inds))};obs=[]
  for y in YEARS:
   periods=[f'{y}M{m:02}' for m in range(1,13)];tokens=[c.at(**coords,**{'Viajeros y tasas':'Viajeros transportados','Periodo':t}) for t in periods];total=complete_year(tokens)
   held=city and 'Málaga' in coords['Ciudad'] and y==2017
   obs.append((None if held or total is None else float(total),dict(source=key,coordinates=coords,periods=periods,raw_tokens=tokens,unit='Miles Viajeros',formula='sum of 12 nonmissing monthly levels',withheld=held)))
  add(p,list(inds),{'thousand-passengers':obs})
 return p

def euro(id,title,code,axes,units,fixed,note,years=YEARS):
 key='eurostat-'+code;d=json.loads(source(key)[0])
 if not axes:axes=[axis('geo','Territorio',[('ES','España')],[0])]
 flags=set(d.get('status',{}).values())
 if any('p' in f for f in flags):note+=' Incluye cifras provisionales.'
 if any('b' in f for f in flags):note+=' La fuente señala rupturas de serie; consulta la metodología antes de comparar.'
 if any('d' in f for f in flags):note+=' Algunas observaciones tienen una definición distinta según la fuente.'
 p=base(id,title,note+' España. Se conservan los huecos y las marcas de revisión en el archivo preparado; no sumes totales y subcategorías.',years,axes,[u for u,c in units])
 for inds in product(*[range(len(a['options'])) for a in axes]):
  selected={a['key']:a['options'][i]['code'] for a,i in zip(axes,inds)};observations={}
  for u,codeunit in units:
   obs=[]
   for y in years:
    coords={**fixed,**selected,'freq':'A','geo':'ES','time':str(y),'unit':codeunit};index=0
    for k,size in zip(d['id'],d['size']):index=index*size+d['dimension'][k]['category']['index'][coords[k]]
    loc=str(index);obs.append((d['value'].get(loc),dict(source=key,coordinates=coords,locator=loc,status=d.get('status',{}).get(loc))))
   observations[u]=obs
  add(p,list(inds),observations)
 return p

def cnmc():
 key='cnmc-passengers';records=json.loads(source(key)[0])['result']['records']
 products=['Cercanías','MD Convencional','MD AV','LD Convencional'];labels=['Cercanías','Media distancia convencional','Media distancia de alta velocidad','Larga distancia convencional']
 p=base('rail-services','Viajes por servicio ferroviario','CNMC: Red Ferroviaria de Interés General; no incluye operadores que circulan solo por redes autonómicas. OSP significa obligación de servicio público. Cada cifra suma cuatro trimestres completos, con empresa y corredor Total. La alta velocidad de larga distancia por corredores queda fuera de esta comparación. No se empalma con INE ni Eurostat.',YEARS,[axis('service','Servicio',list(zip(products,labels)),[0])],['passengers'])
 for i,prod in enumerate(products):
  obs=[]
  for y in YEARS:
   rows=[r for r in records if r['tipo_de_producto']==prod and r['corredor']=='Total' and r['empresa']=='Total' and r['trimestre'].startswith(str(y))]
   assert len({r['trimestre'] for r in rows})==len(rows)
   value=sum(r['viajeros'] for r in rows) if len(rows)==4 and all(r['viajeros'] is not None for r in rows) else None
   obs.append((value,dict(source=key,year=y,product=prod,field='viajeros',record_ids=[r['_id'] for r in rows],quarters=[r['trimestre'] for r in rows],formula='sum of four complete quarters')))
  add(p,[i],{'passengers':obs})
 return p

def airport_name(label):
 text=str(label).strip().upper()
 aliases={'ALMERIA':'ALMERÍA','CORDOBA':'CÓRDOBA','FGL GRANADA-JAEN':'FGL GRANADA-JAÉN','LEON':'LEÓN','MALAGA-COSTA DEL SOL':'MÁLAGA-COSTA DEL SOL','SAN SEBASTIAN':'SAN SEBASTIÁN','ALGECIRAS /HELIPUERTO':'ALGECIRAS-HELIPUERTO','CEUTA /HELIPUERTO':'CEUTA-HELIPUERTO','TENERIFE-SUR':'TENERIFE SUR'}
 text=aliases.get(text,text)
 if text in ('TOTAL','TOTAL AEROPUERTOS ESPAÑOLES'):return 'España · aeropuertos Aena'
 for prefix,name in [('AEROPUERTO INTL. REGIÓN MURCIA','Región de Murcia'),('LANZAROTE','Lanzarote-César Manrique'),('GIRONA','Girona-Costa Brava'),('SANTIAGO','Santiago-Rosalía de Castro'),('TENERIFE NORTE','Tenerife Norte-Ciudad de La Laguna'),('BARCELONA','Barcelona-El Prat'),('ALICANTE','Alicante-Elche'),('MURCIA-SAN','Murcia-San Javier'),('REGIÓN DE MURCIA','Región de Murcia'),('AEROPUERTO INTERNACIONAL REGIÓN','Región de Murcia')]:
  if text.startswith(prefix):return name
 return text

def airports():
 years={};metas=[]
 for y in YEARS:
  key=f'aena-{y}';sheets=workbook(key);sheet=next(n for n in sheets if n!='Mozart Reports');rows=sheets[sheet]
  header=next(i for i,row in enumerate(rows) if sum('AEROPUERTOS'==str(v).strip().upper() for v in row)>=3)
  names=[j for j,v in enumerate(rows[header]) if str(v).strip().upper()=='AEROPUERTOS']; totals=[j for j,v in enumerate(rows[header]) if str(v).strip().upper()=='TOTAL'];assert len(totals)==3
  assert str(y) in str(rows[:header])
  blocks={}
  for u,nc,vc in zip(['passengers','operations','kg'],names,totals):
   block={}
   for i,row in enumerate(rows[header+1:],header+1):
    if not isinstance(row[vc],(int,float)) or not row[nc]:continue
    label=airport_name(row[nc]);assert label not in block
    block[label]=(row[vc],dict(source=key,sheet=sheet,row=i+1,column=vc+1,label_column=nc+1,raw_label=row[nc],year=y,unit=u))
    if label=='España · aeropuertos Aena':break
   assert 'España · aeropuertos Aena' in block
   assert abs(sum(v for k,(v,e) in block.items() if k!='España · aeropuertos Aena')-block['España · aeropuertos Aena'][0])<1
   blocks[u]=block
  years[y]=blocks
 names=['España · aeropuertos Aena']+sorted(set().union(*(set(b['passengers']) for b in years.values()))-{'España · aeropuertos Aena'})
 p=base('airports','Tráfico en los aeropuertos españoles de Aena','Llegadas y salidas: son movimientos, no personas únicas. Un vuelo interior puede contarse en ambos aeropuertos. Solo red española de Aena; no el total internacional del grupo ni todos los aeropuertos de España. Mercancía en kg. Los aeropuertos sin fila en un año quedan sin dato; Murcia-San Javier y Región de Murcia permanecen separados.',YEARS,[axis('airport','Aeropuerto',[(n,n) for n in names],[0])],['passengers','operations','kg'])
 for i,n in enumerate(names):
  add(p,[i],{u:[years[y][u].get(n,(None,dict(source=f'aena-{y}',year=y,airport=n,status='airport absent'))) for y in YEARS] for u in ['passengers','operations','kg']})
 return p

def pdf_rows(page,columns):
 out=[]
 for lineno,line in enumerate(page.splitlines(),1):
  m=re.match(r'^\s*(\S.*?)\s{2,}([\d.]+(?:\s+[\d.]+){'+str(columns-1)+r'})\s*$',line)
  if not m:continue
  label=m[1].strip();tokens=m[2].split()
  if label.isdigit():continue
  out.append((label,[int(v.replace('.','')) for v in tokens],lineno,line.strip()))
 return out

def ports():
 key='ports-2025';rows=pdf_rows(pages(key)[228],3);assert len(rows)==29 and rows[-1][0]=='TOTAL'
 assert rows[-1][1]==[28377494,14113329,42490823]
 for _,v,_,_ in rows:assert v[0]+v[1]==v[2]
 for j in range(3):assert sum(v[j] for _,v,_,_ in rows[:-1])==rows[-1][1][j]
 rows=[rows[-1]]+rows[:-1]
 p=base('ports','Pasajeros por autoridad portuaria · 2025','Fotografía de 2025 del sistema portuario estatal. Régimen de transporte y cruceros son movimientos portuarios, no turistas únicos. Un trayecto interior puede figurar en dos puertos. Se usa la tabla detallada, no los resúmenes redondeados. No se inventa una serie desde 2017.',[2025],[axis('port','Autoridad portuaria',[(n,'Sistema portuario estatal' if n=='TOTAL' else n) for n,v,l,t in rows],[0]),axis('category','Tipo de pasaje',[('regular','Régimen de transporte'),('cruise','Cruceros'),('total','Total')],[0,1])],['passengers'],bars=True)
 for i,(n,values,line,text) in enumerate(rows):
  for j,v in enumerate(values):add(p,[i,j],{'passengers':[(v,dict(source=key,pdf_page=229,line=line,raw_line=text,column=j+1,year=2025,unit='pasajeros',category=n))]})
 # Independent annual cargo totals from the same report, not passenger counts.
 cargo=base('port-cargo','Tráfico portuario de mercancías','Sistema portuario de titularidad estatal. Toneladas, no toneladas-km. El total incluye pesca, avituallamiento y tráfico interior además de graneles y mercancía general. Un envío puede generar movimientos en más de un puerto.',[2024,2025],[axis('category','Mercancía',[('total','Total'),('liquid','Graneles líquidos'),('solid','Graneles sólidos'),('general','Mercancía general')],[0])],['tonnes'])
 page=pages(key)[20]
 for i,label in enumerate(['TOTAL','Graneles líquidos','Graneles sólidos','Mercancía general']):
  line=next(l for l in page.splitlines() if l.strip().startswith(label) and re.search(r'\d{1,3}\.\d{3}',l))
  tokens=re.findall(r'\d{1,3}(?:\.\d{3})+',line);assert len(tokens)==2
  add(cargo,[i],{'tonnes':[(int(v.replace('.','')),dict(source=key,pdf_page=21,raw_line=line.strip(),year=y,column=j+1,unit='toneladas')) for j,(y,v) in enumerate(zip([2024,2025],tokens))]})
 return [p,cargo]

def fleet():
 key='dgt-fleet-2025';sheet='parque5_1_agr';rows=workbook(key)[sheet]
 assert '2025' in rows[0][0] and rows[8][0]=='Total'
 ages=[str(r[0]) for r in rows[3:9]];types=[str(v).replace('\n',' ').capitalize() for v in rows[2][1:]]
 p=base('fleet','Parque de vehículos por antigüedad · 2025','DGT: vehículos registrados en 2025, por tipo y antigüedad. No son nuevas matriculaciones ni una evolución anual. Los totales incluyen sus grupos; no se suman con ellos. Este cuadro no incluye ciclomotores.',[2025],[axis('type','Vehículo',list(zip(types,types)),[3]),axis('age','Antigüedad del vehículo',list(zip(ages,ages)),list(range(5)))],['vehicles'],bars=True)
 for i in range(len(types)):
  assert sum(rows[j][i+1] for j in range(3,8))==rows[8][i+1]
  for j in range(6):add(p,[i,j],{'vehicles':[(rows[j+3][i+1],dict(source=key,sheet=sheet,row=j+4,column=i+2,year=2025,type=types[i],age=ages[j],unit='vehículos'))]})
 return p

def safety():
 key='dgt-safety-2024';page=pages(key)[19]
 # Manually transcribed chart 4, visually checked against original labelled points.
 years=list(range(2017,2025));values=[1830,1806,1755,1370,1533,1746,1806,1785]
 for v in values:assert f'{v:,}'.replace(',','.') in page
 p=base('safety-trend','Personas fallecidas en siniestros viales','DGT: fallecimientos a 30 días, en vías urbanas e interurbanas de España. Serie consolidada hasta 2024. No se añaden cifras provisionales de 2025 a 24 horas. Los cambios en movilidad, exposición y notificación importan; las cifras no miden por sí solas el riesgo por viaje.',years,[axis('category','Indicador',[('deaths','Personas fallecidas')],[0])],['people'])
 add(p,[0],{'people':[(v,dict(source=key,pdf_page=20,chart=4,year=y,unit='personas',method='labelled chart transcription, visually verified')) for y,v in zip(years,values)]})
 ages=['0–14','15–24','25–34','35–44','45–54','55–64','65–74','75–84','85 y más','Edad desconocida']
 men=[18,147,183,215,281,221,153,133,62,9];women=[11,46,32,37,46,50,51,50,36,2]
 assert sum(men)==1422 and sum(women)==361
 p2=base('safety-demographics','Fallecimientos por edad y sexo · 2024','DGT, España, vías urbanas e interurbanas, fallecimientos a 30 días. Cruce publicado de edad y sexo. Se excluye el subtotal solapado de 65 y más años. Los dos fallecimientos de sexo desconocido no figuran en este gráfico: hombres y mujeres suman 1.783, frente a 1.785 en el total. Son recuentos, no tasas ajustadas por exposición.',[2024],[axis('sex','Sexo',[('male','Hombres'),('female','Mujeres')],[0,1]),axis('age','Edad',list(zip(ages,ages)),list(range(9)))],['people'],bars=True)
 for i,vals in enumerate([men,women]):
  for j,v in enumerate(vals):add(p2,[i,j],{'people':[(v,dict(source=key,pdf_page=103,chart=66,sex=['Hombre','Mujer'][i],age=ages[j],year=2024,unit='personas',method='labelled chart transcription, visually verified'))]})
 return [p,p2]

def prepare():
 out=[monthly(),monthly(True),cnmc(),airports(),*ports(),fleet(),*safety()]
 out.append(euro('rail','Viajeros en ferrocarril','rail_pa_total',[],[('thousand-passengers','THS_PAS'),('million-pkm','MIO_PKM')],{},'Eurostat: pasajeros transportados y distancia recorrida por esos pasajeros. No son magnitudes intercambiables.'))
 out.append(euro('rail-freight','Mercancías por ferrocarril','rail_go_total',[],[('thousand-tonnes','THS_T'),('million-tkm','MIO_TKM')],{},'Eurostat: volumen y trabajo de transporte ferroviario. Una tonelada-km equivale a mover una tonelada un kilómetro.'))
 out.append(euro('road-freight','Mercancías por carretera','road_go_ta_tott',[axis('tra_type','Modalidad',[('TOTAL','Total'),('OWN','Cuenta propia'),('HIRE','Cuenta ajena')],[0]),axis('tra_oper','Operación',[('LOADED','Transporte con carga total'),('LNAT','Nacional'),('LINTL','Internacional')],[0])],[('thousand-tonnes','THS_T'),('million-tkm','MIO_TKM')],{},'Transporte de vehículos de mercancías matriculados en España según Eurostat: no todo el tráfico realizado en territorio español. No incluye trayectos en vacío en esta vista.'))
 out.append(euro('roads','Longitud de autopistas y autovías','road_if_motorwa',[],[('km','KM')],{'tra_infr':'MWAY'},'Longitud publicada de motorways, no toda la red de carreteras ni kilómetros construidos ese año. No mide gasto o calidad.',range(2017,2025)))
 out.append(euro('rail-network','Longitud de la red ferroviaria','rail_if_line_tr',[axis('tra_infr','Electrificación',[('TOTAL','Total'),('RL_ELC','Electrificada'),('RL_NELC','No electrificada')],[0]),axis('n_tracks','Número de vías',[('TOTAL','Total'),('1','Vía única'),('GE2','Dos o más vías')],[0])],[('km','KM')],{},'Kilómetros de líneas, no suma de kilómetros de cada vía paralela. Las categorías Total contienen sus componentes.',range(2017,2025)))
 out.append(euro('cars','Evolución del parque de turismos','road_eqs_carmot',[axis('mot_nrg','Carburante',[('TOTAL','Total'),('PET','Gasolina'),('DIE','Diésel')],[0])],[('vehicles','NR')],{'engine':'TOTAL'},'Stock de turismos, no matriculaciones anuales. Gasolina y diésel no agotan necesariamente el total; no interpretamos el resto como vehículos eléctricos.'))
 for p in out:validate(p)
 return out

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('command',choices=['prepare','check']);args=parser.parse_args()
 for p in prepare():
  path=ROOT/f'data/processed/transport-{p["id"]}.json';text=encode(p)
  if args.command=='check':assert path.read_text()==text, f'Non-reproducible {path}'
  else:path.write_text(text,encoding='utf-8')
  print(p['id'],len(p['series']),p['years'])
