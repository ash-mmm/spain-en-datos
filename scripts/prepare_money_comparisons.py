"""Offline CPI factors and AEAT revenue per resident; published inputs retained."""
import json
from scripts.fetch_housing_sources import ROOT, read_resource
from scripts.audit_economy_sources import cube
from scripts.prepare_economy import point, px, source

def salary_factors():
 salary=json.loads((ROOT/'data/processed/salary-annual.json').read_text())
 c=px('ine-76150');geo,group=list(c.dimensions)[:2];factors={};evidence=[]
 for territory in salary['dimensions']['territory']:
  code='CA00' if territory['id']==16473 else 'CA'+territory['code']
  label=next(o['label'] for o in c.dimensions[geo] if o['code']==code)
  def price(year):return point('ine-76150',{geo:label,group:'Índice general','Tipo de dato':'Media anual','Periodo':str(year)})
  base,be=price(2017);values=[]
  for year in salary['indicator']['years']:
   index,ie=price(year)
   assert base is not None and index is not None and index>0
   values.append(base/index);evidence.append(dict(territory_id=territory['id'],year=year,base=be,index=ie))
  factors[str(territory['id'])]=values
 return dict(years=salary['indicator']['years'],base_year=2017,factors=factors,source=source('ine-76150')[1],evidence=evidence)

def add_per_resident(p):
 catalogue=json.loads((ROOT/'data/population-catalogue.json').read_text())
 resource=next(r for r in catalogue['resources'] if r['id']=='ine-56940')
 raw,manifest=read_resource(resource);c=cube(raw)
 population=[];evidence=[]
 for year in p['years']:
  coords={'Edad simple':'Todas las edades','Comunidades y ciudades autónomas':'Total Nacional','Sexo':'Total','Periodo':f'1 de enero de {year}'}
  token=c.at(**coords);value=float(token);assert value>0
  population.append(value);evidence.append(dict(coordinates=coords,raw_token=token))
 p['units'].append(dict(key='per-resident',label='Euros por residente (población a 1 de enero)',chart_unit='euros'))
 p['sources'].append(dict(id='ine-56940',url=resource['url'],**manifest))
 p['note']+=' Euros por residente = recaudación AEAT × 1.000.000 / residentes en España a 1 de enero del mismo año (INE 56940). Es una normalización por el tamaño de España, no el impuesto medio pagado por cada persona ni toda la recaudación pública; incluye residentes de territorios con régimen foral.'
 for s in p['series']:
  s['values']['per-resident']=[None if v is None else v*1e6/n for v,n in zip(s['values']['million'],population)]
  s['evidence']['per-resident']=[dict(calculation='million euros * 1000000 / January 1 residents',revenue=e,population=pe) for e,pe in zip(s['evidence']['million'],evidence)]
 return p
if __name__=='__main__':
 (ROOT/'data/processed/salary-cpi-factors.json').write_text(json.dumps(salary_factors(),ensure_ascii=False,indent=2)+'\n')
