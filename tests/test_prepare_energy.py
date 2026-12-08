import unittest,json
from unittest.mock import patch
from scripts.prepare_energy import prepare,source,ROOT,encode
class EnergyTests(unittest.TestCase):
 def test_export_mapping_reproducibility(self):
  with patch('socket.socket',side_effect=AssertionError('offline')):panels=prepare()
  for p in panels:
   self.assertEqual(encode(p),(ROOT/f'data/processed/energy-{p["id"]}.json').read_text())
   for s in p['series']:
    for unit,values in s['values'].items():
     for v,e in zip(values,s['evidence'][unit]):
      if 'numerator' in e:
       from scripts.prepare_energy import point
       n,_=point('nrg_bal_c',e['numerator']['coordinates']);den,_=point('nrg_bal_c',e['denominator']['coordinates'])
       self.assertEqual(v,None if n is None or den is None or den<=0 else n/den*100)
       continue
      if 'coordinates' not in e:continue
      d,_=source(e['source']);coords=e['coordinates']
      if e['locator'] is None:self.assertIsNone(v);continue
      i=0
      for k,n in zip(d['id'],d['size']):i=i*n+d['dimension'][k]['category']['index'][coords[k]]
      self.assertEqual(str(i),e['locator']);self.assertEqual(v,d['value'].get(str(i)))
      self.assertEqual(e['status'],d.get('status',{}).get(str(i)))
      self.assertEqual(coords['geo'],'ES')
 def test_periods_and_defaults_have_data(self):
  for p in prepare():
   defaults=[s for s in p['series'] if all(i in a['defaults'] for i,a in zip(s['dimensions'],p['axes']))]
   self.assertTrue(any(v is not None for s in defaults for vs in s['values'].values() for v in vs),p['id'])
   if p['default_unit']=='price':
    self.assertIn('semester',[a['key'] for a in p['axes']])
    self.assertTrue(all(e['coordinates']['time'].endswith(('S1','S2')) for s in p['series'] for e in s['evidence']['price']))
 def test_capacity_sample(self):
  from scripts.audit_energy_sources import settings
  from scripts.fetch_housing_sources import read_resource
  c=json.loads((ROOT/'data/energy-catalogue.json').read_text());r=next(r for r in c['resources'] if r['id']=='ree-capacity-report');d=settings(read_resource(r)[0])
  p=next(p for p in prepare() if p['id']=='capacity-regions')
  for s in p['series']:
   e=s['evidence']['mw'][0];value=d
   for key in e['path']:value=value[key]
   self.assertEqual(float(value),s['values']['mw'][0])
  self.assertIn('31.12.2025',str(d['textos32']))
if __name__=='__main__':unittest.main()
