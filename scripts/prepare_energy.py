"""Prepare reviewed national energy views offline from Eurostat snapshots."""
import json
from functools import lru_cache
from itertools import product
from scripts.fetch_housing_sources import ROOT,read_resource
from scripts.prepare_public_finance import axis,validate,encode
@lru_cache(None)
def source(code):
 r=next(r for r in json.loads((ROOT/'data/energy-catalogue.json').read_text())['resources'] if r['id']=='eurostat-'+code)
 raw,m=read_resource(r);return json.loads(raw),dict(id=r['id'],url=r['url'],**m)
def point(code,coords):
 d,_=source(code);index=0
 for k,size in zip(d['id'],d['size']):index=index*size+d['dimension'][k]['category']['index'][coords[k]]
 key=str(index);return d['value'].get(key),dict(source=code,coordinates=coords,locator=key,status=d.get('status',{}).get(key))
FUELS=[('TOTAL','Total'),('C0000X0350-0370','Carbón y combustibles fósiles sólidos'),('G3000','Gas natural'),('O4000XBIO','Petróleo y derivados'),('RA300','Eólica'),('RA420','Solar fotovoltaica'),('RA410','Solar térmica'),('N900H','Nuclear'),('E7000','Electricidad')]
def panel(id,title,code,axes,fixed,unit,note,years=range(2017,2025),semesters=False):
 d,meta=source(code);ui=[axis(k,label,options,defaults) for k,label,options,defaults in axes]
 p=dict(schema_version=1,id=id,title=title,note=note+' España. Los huecos no son cero; las marcas de provisionalidad o definición distinta se conservan en el archivo de datos. No sumes totales y subcategorías.',years=list(years),axes=ui,units=[dict(key=unit,label={'gwh':'GWh','ktoe':'Miles de toneladas equivalentes de petróleo','percent':'Porcentaje','mw':'MW','price':'€/kWh'}[unit],chart_unit='change')],default_unit=unit,bars=True,reference=None,sources=[meta],series=[])
 statuses=set()
 for indexes in product(*[range(len(a['options'])) for a in ui]):
  selection={a['key']:a['options'][i]['code'] for a,i in zip(ui,indexes)};values=[];evidence=[]
  for y in years:
   coords={**fixed,**selection,'geo':'ES','time':f'{y}-S{selection["semester"]}' if semesters else str(y)};coords.pop('semester',None)
   if coords['time'] not in d['dimension']['time']['category']['index']:v,e=None,dict(source=code,coordinates=coords,locator=None,status='period absent')
   else:v,e=point(code,coords)
   values.append(v);evidence.append(e)
   if e['status']:statuses.add(e['status'])
  p['series'].append(dict(dimensions=list(indexes),values={unit:values},evidence={unit:evidence}))
 if 'p' in statuses:p['note']+=' Incluye datos provisionales (2025 cuando está disponible).'
 if 'd' in statuses:p['note']+=' La fuente marca diferencias de definición en parte de la serie de precios; consulta sus notas antes de comparar.'
 validate(p);return p

def capacity_snapshot():
 from scripts.audit_energy_sources import settings
 r=next(r for r in json.loads((ROOT/'data/energy-catalogue.json').read_text())['resources'] if r['id']=='ree-capacity-report');raw,m=read_resource(r);d=settings(raw)
 assert '31.12.2025' in str(d['textos32'])
 grid=d['datos32Nacional'][0];regions=list(grid);national=next(k for k in regions if k.lower()=='nacional');regions.remove(national);regions.insert(0,national)
 categories=list(grid[national]);axes=[axis('territory','Territorio',[(k,'España' if k==national else k) for k in regions],[0]),axis('technology','Tecnología',[(k,k) for k in categories],[categories.index('Eólica'),categories.index('Solar Fotovoltaica'),categories.index('Nuclear')])]
 p=dict(schema_version=1,id='capacity-regions',title='Potencia instalada por territorio · 2025',note='REE: fotografía a 31 de diciembre de 2025, provisional a enero de 2026. MW, no energía producida. Renovables, No renovables, Almacenamiento y Total incluyen subcategorías: no se suman a ellas. El almacenamiento se muestra identificado, no como generación renovable. No se empalma con la serie Eurostat.',years=[2025],axes=axes,units=[dict(key='mw',label='MW',chart_unit='change')],default_unit='mw',bars=True,reference=dict(axis='territory',id=0,label='España'),sources=[dict(id=r['id'],url=r['url'],**m)],series=[])
 for i,region in enumerate(regions):
  for j,category in enumerate(categories):
   token=grid[region][category];p['series'].append(dict(dimensions=[i,j],values={'mw':[float(token)]},evidence={'mw':[dict(source=r['id'],path=['datos32Nacional',0,region,category],raw_value=token,year=2025,unit='MW')]}))
 validate(p);return p

def prepare():
 out=[]
 def add(*args,**kwargs):out.append(panel(*args,**kwargs))
 def ax(k,label,opts,defaults=[0]):return(k,label,opts,defaults)
 energy={'freq':'A','unit':'KTOE'}
 sectors=[('FC_E','Consumo final energético'),('FC_IND_E','Industria'),('FC_TRA_E','Transporte'),('FC_OTH_HH_E','Hogares'),('FC_OTH_CP_E','Servicios comerciales y públicos')]
 add('consumption','Consumo final por sector y energía','nrg_bal_c',[ax('nrg_bal','Sector',sectors),ax('siec','Fuente',FUELS[:4]+[FUELS[-1]])],energy,'ktoe','Consumo final para usos energéticos: excluye usos no energéticos y transformación. No equivale a energía primaria.')
 add('primary','Energía disponible','nrg_bal_c',[ax('siec','Fuente',FUELS[:4])],{**energy,'nrg_bal':'GAE'},'ktoe','Energía bruta disponible según el balance Eurostat. Mantén esta magnitud separada del consumo final.')
 add('generation','Generación eléctrica bruta por fuente','nrg_bal_c',[ax('siec','Fuente',FUELS[:-1],[4,5,7])],{'freq':'A','unit':'GWH','nrg_bal':'GEP'},'gwh','Producción bruta antes de descontar consumos propios. La cobertura Eurostat incluye productores principales y autoproductores; no se empalma con REE ni se presenta como generación neta.')
 add('renewables','Participación de las renovables','nrg_ind_ren',[ax('nrg_bal','Uso', [('REN','Energía total'),('REN_ELC','Electricidad'),('REN_TRA','Transporte'),('REN_HEAT_CL','Calefacción y refrigeración')],[0,1])],{'freq':'A','unit':'PC'},'percent','Indicadores publicados de renovables: cada uso tiene su propio denominador y reglas de cálculo. No son partes que deban sumarse.',years=range(2017,2026))
 add('capacity','Capacidad eléctrica renovable por tecnología','nrg_inf_epcrw',[ax('siec','Tecnología',[('RA100','Hidráulica'),('RA300','Eólica'),('RA420','Solar fotovoltaica'),('RA410','Solar térmica'),('RA200','Geotermia')],[0,1,2])],{'freq':'A','unit':'MW','plant_tec':'CAP_NET_ELC'},'mw','Capacidad eléctrica máxima neta publicada. Esta vista cubre tecnologías renovables, no todo el parque generador. Hidráulica incluye instalaciones de bombeo; capacidad no equivale a producción ni disponibilidad efectiva.')
 add('demand','Demanda interior de electricidad','nrg_cb_e',[ax('nrg_bal','Magnitud',[('ID','Demanda interior'),('FC','Consumo final'),('LOSS','Pérdidas')])],{'freq':'A','unit':'GWH','siec':'E7000'},'gwh','Demanda interior según el balance eléctrico Eurostat, sin corrección meteorológica. Consumo final y pérdidas son magnitudes distintas, no series intercambiables.',years=range(2017,2026))
 add('dependence','Dependencia de importaciones','nrg_ind_id',[ax('siec','Fuente',FUELS[:4])],{'freq':'A','unit':'PC'},'percent','Indicador publicado: importaciones netas respecto a energía bruta disponible. Puede superar el 100 % o ser negativo; no es una cuota del mix eléctrico.')
 add('exchanges','Intercambios de electricidad','nrg_cb_e',[ax('nrg_bal','Flujo',[('IMP','Importaciones'),('EXP','Exportaciones')],[0,1])],{'freq':'A','unit':'GWH','siec':'E7000'},'gwh','Flujos eléctricos publicados por separado. Exportar electricidad no significa independencia del petróleo o gas.',years=range(2017,2026))
 add('fuel-trade','Importaciones y exportaciones de energía','nrg_bal_c',[ax('nrg_bal','Flujo',[('IMP','Importaciones'),('EXP','Exportaciones')],[0,1]),ax('siec','Fuente',FUELS[:4])],energy,'ktoe','Flujos físicos del balance, no valor monetario del comercio.')
 for code,id,title,band in [('204','electricity-households','Electricidad · hogares','KWH2500-4999'),('205','electricity-business','Electricidad · no hogares','MWH500-1999'),('202','gas-households','Gas · hogares','GJ20-199'),('203','gas-business','Gas · no hogares','GJ1000-9999')]:
  table='nrg_pc_'+code;d,_=source(table);cats=d['dimension']['nrg_cons']['category'];bands=[(k,v.replace('Consumption from','Consumo de').replace('Consumption less than','Consumo inferior a').replace('Consumption','Consumo').replace('and above','o más').replace('or over','o más').replace(' to ',' a ').replace('band','banda')) for k,v in cats['label'].items() if 'pre-2007' not in v and not k.startswith('TOT')]
  add(id,title,table,[ax('nrg_cons','Banda de consumo anual',bands,[next(i for i,o in enumerate(bands) if o[0]==band)]),ax('tax','Impuestos',[('I_TAX','Todos incluidos'),('X_TAX','Sin impuestos ni gravámenes'),('X_VAT','Sin IVA ni impuestos recuperables')]),ax('semester','Semestre',[('1','Primer semestre'),('2','Segundo semestre')],[0,1])],{'freq':'S','unit':'KWH','currency':'EUR','siec':next(iter(d['dimension']['siec']['category']['index']))},'price','Precios nominales por kWh, no importe de factura. Cada línea mantiene el mismo semestre entre años; no calculamos una media anual. Las bandas expresan consumo anual; gas usa poder calorífico superior. No hogares incluye más actividades que industria.',years=range(2017,2026),semesters=True)
 generation=next(p for p in out if p['id']=='generation')
 generation['units'].append(dict(key='percent',label='% de la producción bruta total',chart_unit='percent'))
 for series in generation['series']:
  shares=[];evidence=[]
  for value,e in zip(series['values']['gwh'],series['evidence']['gwh']):
   total,te=point('nrg_bal_c',{**e['coordinates'],'siec':'TOTAL'})
   shares.append(None if value is None or total is None or total<=0 else value/total*100)
   evidence.append(dict(numerator=e,denominator=te,formula='generation / published total * 100'))
  series['values']['percent']=shares;series['evidence']['percent']=evidence
 generation['note']+=' Porcentajes calculados sobre la producción bruta total de España del mismo año; no sobre las fuentes seleccionadas.'
 validate(generation)
 out.append(capacity_snapshot())
 return out
if __name__=='__main__':
 for p in prepare():(ROOT/f'data/processed/energy-{p["id"]}.json').write_text(encode(p))
