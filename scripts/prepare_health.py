"""Offline Sanidad exports: published observations with PX/cell/PDF evidence."""
import json
import re
from functools import lru_cache
from itertools import product
from pathlib import Path
from scripts.fetch_housing_sources import ROOT, read_resource
from scripts.audit_economy_sources import cube
from scripts.audit_public_finance_sources import excel
from scripts.audit_health_sources import pdf_pages
from scripts.prepare_public_finance import axis, validate, encode
from scripts.housing_data import numeric

RESOURCES = {r['id']: r for name in ['health-catalogue','health-supplement-catalogue'] for r in json.loads((ROOT/f'data/{name}.json').read_text())['resources']}
UNITS={'count':('Número','count'),'percent':('Porcentaje','percent'),'days':('Días','change'),'rate':('Por 1.000 habitantes','change')}
@lru_cache(None)
def source(key):
 raw,m=read_resource(RESOURCES[key]);return raw,{'id':key,'url':RESOURCES[key]['url'],**m}
@lru_cache(None)
def book(key):return excel(source(key)[0],'xlsx')
@lru_cache(None)
def pages(key):
 source(key)
 return pdf_pages(ROOT/RESOURCES[key]['path'])
def panel(id,title,note,years,axes,units,bars=False):
 return dict(schema_version=1,id=id,title=title,note=note,years=list(years),axes=axes,units=[dict(key=u,label=UNITS[u][0],chart_unit=UNITS[u][1]) for u in units],default_unit=units[0],bars=bars,reference=next((dict(axis=a['key'],id=0,label='España') for a in axes if a['key']=='territory'),None),sources=[],series=[])
def append(p,dimensions,points):
 for entries in points.values():
  for _,e in entries:
   k=e['source']
   if not any(s['id']==k for s in p['sources']):p['sources'].append(source(k)[1])
 p['series'].append(dict(dimensions=dimensions,values={u:[v for v,e in entries] for u,entries in points.items()},evidence={u:[e for v,e in entries] for u,entries in points.items()}))
def xp(key,sheet,row,col):
 raw=book(key)[sheet][row-1][col-1];v=numeric(raw)
 return (float(v) if v is not None else None,dict(source=key,sheet=sheet,row=row,column=col,raw_value=raw))

SURVEY_NOTE='ESdE 2023: encuesta a población residente en viviendas familiares. Porcentaje dentro del grupo seleccionado, no número de consultas ni de diagnósticos. Las celdas con muestra insuficiente se mantienen sin dato; los grupos pequeños tienen mayor incertidumbre. No se cruzan dimensiones de tablas distintas.'
SURVEYS=[
 ('primary-age',72155,'Consulta de medicina de familia o pediatría · edad','Consulta en las últimas cuatro semanas; todas las edades.'),
 ('primary-region',72158,'Consulta de medicina de familia o pediatría · territorio','Consulta en las últimas cuatro semanas; todas las edades.'),
 ('primary-birthplace',72157,'Consulta de medicina de familia o pediatría · nacimiento','Consulta en las últimas cuatro semanas. País de nacimiento no equivale a nacionalidad.'),
 ('health-age',71527,'Salud percibida · edad','Valoración del estado de salud en los últimos doce meses; todas las edades.'),
 ('health-region',71530,'Salud percibida · territorio','Valoración del estado de salud en los últimos doce meses; todas las edades.'),
 ('health-birthplace',71529,'Salud percibida · nacimiento','Valoración en los últimos doce meses. País de nacimiento no equivale a nacionalidad.'),
 ('mental-age',71686,'Síntomas depresivos · edad','Población de 15 años o más. Severidad en las últimas dos semanas según PHQ-8: no es un diagnóstico clínico ni abarca toda la salud mental.'),
 ('mental-region',71689,'Síntomas depresivos · territorio','Población de 15 años o más. Severidad en las últimas dos semanas según PHQ-8: no es un diagnóstico clínico.'),
 ('mental-birthplace',71688,'Síntomas depresivos · nacimiento','Población de 15 años o más. Severidad PHQ-8 en las últimas dos semanas, no diagnóstico clínico. Nacimiento no es nacionalidad.'),
 ('flu-age',72308,'Vacunación de gripe · edad','Población de 15 años o más que declara vacunación en la última campaña; no es un registro administrativo de coberturas.'),
 ('flu-region',72311,'Vacunación de gripe · territorio','Población de 15 años o más que declara vacunación en la última campaña.'),
 ('screening-colon',72331,'Prueba de sangre oculta en heces','Población de 50 a 69 años. Tiempo desde la última prueba; no equivale a participación en un programa de cribado.'),
 ('screening-breast',72339,'Mamografía','Mujeres de 50 a 69 años. Tiempo desde la última mamografía, según el periodo recomendado de cribado. Tabla rectificada el 1 de septiembre de 2025.'),
]
def survey(spec):
 id,table,title,note=spec;key=f'ine-tpx-{table}';c=cube(source(key)[0]);axes=[]
 names=list(c.dimensions)
 for i,(name,cats) in enumerate(c.dimensions.items()):
  uid,label={'SEXO':('sex','Sexo'),'EDAD':('age','Edad'),'COMUNIDAD AUTÓNOMA':('territory','Territorio'),'PAÍS DE NACIMIENTO':('birthplace','Lugar de nacimiento')}.get(name,('category',name.capitalize()))
  options=[(o['code'] or o['label'], 'España' if uid=='territory' and j==0 else 'Ambos sexos' if uid=='sex' and j==0 else o['label']) for j,o in enumerate(cats)]
  defaults=list(range(1,len(cats))) if i==len(names)-1 else [0]
  axes.append(axis(uid,label,options,defaults))
 p=panel(id,title,note+' '+SURVEY_NOTE,[2023],axes,['percent'],True)
 p['source_metadata']=c.metadata
 for dims in product(*[range(len(a['options'])) for a in axes]):
  coords={name:c.dimensions[name][dims[i]] for i,name in enumerate(names)};token=c.at(**{k:v['label'] for k,v in coords.items()});v=numeric(token)
  append(p,list(dims),{'percent':[(None if v is None else float(v),dict(source=key,coordinates=coords,raw_token=token,period=2023,unit='porcentaje'))]})
 return p

SIAE_NOTE='SIAE, atención especializada: datos anuales de España, no de atención primaria. Público-SNS es una clasificación funcional, no sólo propiedad pública. Altas, consultas y urgencias son actividad, no personas distintas. La pandemia afecta a la actividad de 2020. No se ofrecen filtros demográficos que estas tablas no contienen.'
ANNUAL=[
 ('discharges','Altas hospitalarias','actividad','TABLA 3.1 3.2',4,'count'),
 ('consultations','Consultas en atención especializada','actividad','TABLA 3.11 3.12',17,'count'),
 ('emergencies','Urgencias hospitalarias atendidas','actividad','TABLA 3.15-16',4,'count'),
 ('stay','Estancia media hospitalaria','actividad','TABLA 3.4 3.5',4,'days'),
 ('doctors','Personal de medicina vinculado','personal','TABLA 2.3',4,'count'),
 ('nurses','Personal de enfermería vinculado','personal','TABLA 2.7',4,'count'),
 ('staff','Personal total en atención especializada','personal','TABLA 2.1',4,'count'),
 ('beds','Camas instaladas','dotacion','TABLA 1.3 1.4',4,'count'),
 ('bed-rate','Camas instaladas por 1.000 habitantes','dotacion','TABLA 1.3 1.4',17,'rate'),
]
def annual(spec):
 id,title,family,sheet,header,unit=spec;key=f'siae-{family}';rows=book(key)[sheet]
 columns=[(int(y),i+1) for i,y in enumerate(rows[header-1]) if isinstance(y,(int,float)) and 2017<=y<=2023]
 assert [y for y,c in columns]==list(range(2017,2024)), (key,sheet,header)
 offsets=[9,1,5];labels=['Total','Públicos-SNS','Privados']
 # Assert row identities rather than silently relying on positions.
 for off,label in zip(offsets,labels):assert str(rows[header+off-1][1]).strip().lower()==label.lower(),(sheet,header,off,rows[header+off-1])
 p=panel(id,title,SIAE_NOTE,[y for y,c in columns],[axis('scope','Dependencia funcional',list(zip(labels,labels)),[0])],[unit])
 for i,off in enumerate(offsets):append(p,[i],{unit:[xp(key,sheet,header+off,col) for y,col in columns]})
 return p

def regional_hospitals():
 key='siae-ccaa';sheet='1.1';rows=book(key)[sheet];selected=[23]+list(range(4,19))+list(range(20,23))
 labels=['España']+[str(rows[r-1][0]).replace('Navarra, Comunidad Foral','Navarra, Comunidad Foral de') for r in selected[1:]]
 p=panel('regional-hospitals','Hospitales por territorio','SIAE 2023. Ceuta y Melilla se publican conjuntamente. La clasificación público/privado difiere ligeramente de la serie nacional: se mantiene esta tabla como una fotografía separada, sin empalmar sus desgloses.',[2023],[axis('territory','Territorio',list(zip(map(str,selected),labels)),[0]),axis('scope','Dependencia funcional',[('total','Total'),('sns','Públicos-SNS'),('private','Privados')],[0])],['count'],True)
 for i,row in enumerate(selected):
  for j,col in enumerate([4,2,3]):append(p,[i,j],{'count':[xp(key,sheet,row,col)]})
 return p

REGIONS=['ANDALUCÍA','ARAGON','PDO DE ASTURIAS','BALEARES','CANARIAS','CANTABRIA','CASTILLA Y LEON','CASTILLA-LA MANCHA','CATALUÑA','COMUNIDAD VALENCIANA','EXTREMADURA','GALICIA','MADRID','MURCIA','C. FORAL DE NAVARRA','PAÍS VASCO','RIOJA','CEUTA','MELILLA']
SPECIALTIES=['Cirugía General y de Digestivo','Ginecología','Oftalmología','ORL','Traumatología','Urología','Cirugía Cardiaca','Angiología /Cir. Vascular','Cirugía Maxilofacial','Cirugía Pediátrica','Cirugía Plástica','Cirugía Torácica','Neurocirugía','Dermatología']
TOKEN=re.compile(r'(?<!\S)(?:-?\d[\d.,]*|--?)(?!\S)')
def pdfnumber(token):
 if token in [None,'-','--']:return None
 return float(token.replace('.','').replace(',','.'))
@lru_cache(None)
def regional_wait(year,page,block):
 key=f'wait-regional-{year}';lines=pages(key)[page-1].splitlines()
 rows=[line for line in lines if any((line.strip().replace('Í','I')+' ').startswith(r.replace('Í','I')+' ') for r in REGIONS)]
 assert len(rows)==38,(key,page,len(rows))
 rows=rows[block*19:(block+1)*19]
 anchors=[(m.start()+m.end())/2 for m in TOKEN.finditer(max(rows,key=lambda line:len(TOKEN.findall(line))))]
 assert len(anchors) in [11,14,15],(key,page,anchors)
 result=[]
 for line in rows:
  tokens=TOKEN.findall(line)
  if len(tokens)==len(anchors):
   result.append((tokens,line));continue
  cells=[None]*len(anchors)
  for m in TOKEN.finditer(line):
   center=(m.start()+m.end())/2;j=min(range(len(anchors)),key=lambda i:abs(anchors[i]-center))
   assert cells[j] is None and abs(anchors[j]-center)<min(abs(a-anchors[j]) for a in anchors if a!=anchors[j])/2,(key,line,m.group(),j)
   cells[j]=m.group()
  result.append((cells,line))
 return result
@lru_cache(None)
def national_wait(year):
 key=f'wait-national-{year}';lines=pages(key)[2].splitlines();result=[]
 for name in SPECIALTIES:
  normalized=lambda s:s.replace('á','a').replace('í','i').lower()
  line=next(l for l in lines if normalized(l.strip()).startswith(normalized(name)))
  tokens=TOKEN.findall(line);assert len(tokens) == (8 if year==2021 else 7 if year==2025 else 6),(key,name,tokens)
  # The extra comparison with June appears in 2025; final four columns retain order.
  start=3 if year in [2021,2025] else 2
  result.append(({'count':tokens[0],'rate':tokens[start],'percent':tokens[start+1],'days':tokens[start+2]},line))
 return result
WAIT_NOTE='SISLE-SNS: fotografía a 31 de diciembre, no promedio anual. Días medios ya transcurridos entre quienes siguen en espera estructural, no cuánto tardará una nueva cita. En 2018 cambia el cómputo de Andalucía y afecta a España. Las tasas publicadas usan población de tarjeta sanitaria del SNS, no el padrón. Los guiones y celdas vacías se conservan como ausencia de dato. Comparar especialidades no equivale a comparar necesidades clínicas. En Dermatología 2017, España publica 12.026 pacientes, frente a 12.016 al sumar los territorios: conservamos ambas publicaciones sin corregirlas.'
def waiting():
 territories=['España']+[r.title() for r in REGIONS]
 p=panel('surgical-wait','Espera para una operación · especialidades',WAIT_NOTE,range(2017,2026),[axis('territory','Territorio',list(zip(map(str,range(20)),territories)),[0]),axis('specialty','Especialidad',list(zip(SPECIALTIES,SPECIALTIES)),[0])],['days','count','rate','percent'])
 p['units'][2]['label']='Pacientes por 1.000 personas con tarjeta sanitaria';p['units'][3]['label']='Más de seis meses (%)'
 for region in range(20):
  for specialty in range(14):
   obs={}
   for u,page,block in [('count',3,0),('rate',3,1),('days',4,0),('percent',4,1)]:
    obs[u]=[]
    for year in p['years']:
     if region==0:
      cells,line=national_wait(year)[specialty];token=cells[u];key=f'wait-national-{year}';pg=3
     else:
      cells,line=regional_wait(year,page,block)[region-1];token=cells[specialty];key=f'wait-regional-{year}';pg=page
     obs[u].append((pdfnumber(token),dict(source=key,page=pg,block=block,territory=territories[region],specialty=SPECIALTIES[specialty],raw_token=token,row=line,period=f'{year}-12-31',unit=u)))
   append(p,[region,specialty],obs)
 return p

def wait_snapshot(consultations=False):
 names=['Ginecología','Oftalmología','Traumatología','Dermatología','ORL','Neurología','C.Gral y A.Digestivo','Urología','Digestivo','Cardiología'] if consultations else ['Total']
 key='wait-national-2025'
 title='Espera para una primera consulta · 2025' if consultations else 'Espera quirúrgica total · 2025'
 p=panel('consultation-wait' if consultations else 'surgical-total',title,WAIT_NOTE+' Las consultas se muestran como fotografía de 2025. El total quirúrgico es el publicado, no una suma de medias.',[2025],[axis('territory','Territorio',[(str(i),n) for i,n in enumerate(['España']+[r.title() for r in REGIONS])],[0]),axis('specialty','Especialidad',list(zip(names,names)),[0])],['days','rate'] if consultations else ['days','count','rate','percent'],True)
 p['units'][1 if consultations else 2]['label']='Pacientes por 1.000 personas con tarjeta sanitaria'
 if not consultations:p['units'][3]['label']='Más de seis meses (%)'
 lines=pages(key)[14 if consultations else 2].splitlines()
 for region in range(20):
  for j,name in enumerate(names):
   obs={}
   for u in [x['key'] for x in p['units']]:
    if region==0:
     line=next(l for l in lines if l.strip().startswith(name if consultations else 'TOTAL '));ts=TOKEN.findall(line)
     assert len(ts)==(3 if consultations else 7)
     token=ts[{'rate':0,'days':2}[u]] if consultations else ts[{'count':0,'rate':3,'percent':4,'days':5}[u]]
     src=key;pg=15 if consultations else 3
    else:
     pg,block=({'days':(8,0),'rate':(7,1)} if consultations else {'count':(3,0),'rate':(3,1),'days':(4,0),'percent':(4,1)})[u]
     cells,line=regional_wait(2025,pg,block)[region-1];token=cells[j if consultations else 14];src='wait-regional-2025'
    obs[u]=[(pdfnumber(token),dict(source=src,page=pg,row=line,raw_token=token,period='2025-12-31',unit=u,territory=region,specialty=name))]
   append(p,[region,j],obs)
 return p

def prepare():
 result=[survey(s) for s in SURVEYS]+[annual(s) for s in ANNUAL]+[regional_hospitals(),waiting(),wait_snapshot(),wait_snapshot(True)]
 for p in result:validate(p)
 return result

def main():
 panels=prepare()
 for p in panels:(ROOT/f'data/processed/health-{p["id"]}.json').write_text(encode(p))
 print(f'Prepared {len(panels)} health panels offline.')
if __name__=='__main__':main()
