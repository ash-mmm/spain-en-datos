"""Deterministic offline inventory of saved energy sources, not website exports."""
import json, math, re
from collections import Counter
from io import BytesIO
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from scripts.fetch_energy_sources import catalogue,validate
from scripts.fetch_housing_sources import ROOT,read_resource
T='urn:oasis:names:tc:opendocument:xmlns:table:1.0'
O='urn:oasis:names:tc:opendocument:xmlns:office:1.0'
def ods_cells(raw):
 with ZipFile(BytesIO(raw)) as z:root=ET.fromstring(z.read('content.xml'))
 sheets={}
 for table in root.iter('{'+T+'}table'):
  cells=[];rownum=1
  for row in table.findall('{'+T+'}table-row'):
   repeat=int(row.get('{'+T+'}number-rows-repeated','1'));col=1
   for cell in row:
    n=int(cell.get('{'+T+'}number-columns-repeated','1'));text=' '.join(cell.itertext()).strip();value=cell.get('{'+O+'}value');kind=cell.get('{'+O+'}value-type')
    if text or value is not None:
     cells.append(dict(row=rownum,column=col,row_repeat=repeat,column_repeat=n,text=text,raw_value=value,type=kind))
    col+=n
   rownum+=repeat
  sheets[table.get('{'+T+'}name')]=cells
 return sheets

def settings(raw):
 return json.loads(next(b for a,b in re.findall(r'<script([^>]*)>(.*?)</script>',raw.decode(),re.S) if 'drupal-settings-json' in a))['custom_charts_ise']

def json_inventory(raw):
 d=json.loads(raw);axes={k:d['dimension'][k]['category'] for k in d['id']};size=math.prod(d['size']);values=d['value'];assert isinstance(values,dict)
 assert all(0<=int(i)<size for i in values)
 observed=Counter();missing=Counter();samples=[]
 ti=d['id'].index('time');stride=math.prod(d['size'][ti+1:]);periods=sorted(axes['time']['index'],key=axes['time']['index'].get)
 for i,v in values.items():
  period=periods[(int(i)//stride)%d['size'][ti]]
  if v is not None:observed[period]+=1
 for i,v in sorted(values.items(),key=lambda x:int(x[0])):
  if v is None:continue
  n=int(i);coords={}
  for key,dimsize in reversed(list(zip(d['id'],d['size']))):
   pos=n%dimsize;n//=dimsize;code=next(k for k,j in axes[key]['index'].items() if j==pos);coords[key]=dict(code=code,label=axes[key].get('label',{}).get(code))
  samples.append(dict(locator=i,coordinates=coords,value=v,status=d.get('status',{}).get(i)))
  if len(samples)==3:break
 return dict(label=d.get('label'),updated=d.get('updated'),dimensions=axes,grid_cells=size,published_values=sum(v is not None for v in values.values()),missing_cells=size-sum(v is not None for v in values.values()),status_counts=dict(Counter(d.get('status',{}).values())),periods_with_values=dict(sorted(observed.items())),samples=samples)

def audit():
 out=[]
 for r in catalogue()['resources']:
  raw,m=read_resource(r);validate(raw,r['format']);item=dict(id=r['id'],url=r['url'],sha256=m['sha256'],bytes=len(raw),format=r['format'])
  if r['format']=='json':item.update(json_inventory(raw))
  elif r['format']=='ods':
   sheets=ods_cells(raw);item['sheets']=[dict(name=name,nonempty_cells=len(cells),numeric_cells=sum(c['raw_value'] is not None for c in cells),sample=cells[:8]) for name,cells in sheets.items()]
   item['years']=[int(n[:4]) for n in sheets if re.match(r'^\d{4}',n)];item['samples']=[dict(sheet=n,cell=c) for n,cells in sheets.items() if n.startswith(('2024','2025')) for c in cells if c['row']==6 and c['raw_value'] is not None][:3]
   item['missing_tokens']=dict(Counter(c['text'] for cells in sheets.values() for c in cells if c['text'] in ['..',':','-','n.d.','*']))
  elif r['id'].endswith('-report'):
   d=settings(raw);item['chart_keys']=list(d);item['titles']={k:v for k,v in d.items() if k.startswith('textos')}
   if r['id']=='ree-generation-report':
    item['explicit_years']=d['datos36Nacional'][0];item['territories']=d['datos40_year_1'][0]
    item['sample']=dict(path=['datos35Nacional',2,'Nuclear',4],value=d['datos35Nacional'][2]['Nuclear'][4],unit='GWh',year=2025,territory='Nacional')
    item['national_total_gwh']=d['datos35Nacional'][4]
    item['warnings']=['datos35 year axis is empty: cross-check against labelled chart before export','year_1 regional array needs year mapping verification','Tiny negative Fuel + Gas value in 2021 is preserved; do not silently clamp']
  out.append(item)
 return dict(schema_version=1,resources=out,resource_count=len(out),source_bytes=sum(x['bytes'] for x in out),unavailable_requests=catalogue().get('unavailable_requests',[]))
if __name__=='__main__':
 data=audit();(ROOT/'data/energy-source-audit.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');print(f"Audited {data['resource_count']} originals, {data['source_bytes']:,} bytes")
