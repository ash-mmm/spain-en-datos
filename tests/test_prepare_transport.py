import json
import unittest
from unittest.mock import patch
from scripts.prepare_transport import prepare, source, workbook, pages, YEARS
from scripts.prepare_public_finance import encode
from scripts.fetch_housing_sources import ROOT

class TransportPreparationTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  with patch('socket.socket',side_effect=AssertionError('Offline only')):
   cls.panels={p['id']:p for p in prepare()}
 def test_deterministic_exports(self):
  for id,p in self.panels.items():self.assertEqual(encode(p),(ROOT/f'data/processed/transport-{id}.json').read_text())
 def test_every_workbook_and_eurostat_value_matches_source(self):
  for p in self.panels.values():
   for s in p['series']:
    for unit,observations in s['evidence'].items():
     for value,e in zip(s['values'][unit],observations):
      if 'sheet' in e:
       rows=workbook(e['source'])[e['sheet']]
       self.assertEqual(value,rows[e['row']-1][e['column']-1])
       if 'raw_label' in e:self.assertEqual(e['raw_label'],rows[e['row']-1][e['label_column']-1])
      elif 'locator' in e:
       d=json.loads(source(e['source'])[0]);index=0
       for key,size in zip(d['id'],d['size']):index=index*size+d['dimension'][key]['category']['index'][e['coordinates'][key]]
       self.assertEqual(str(index),e['locator']);self.assertEqual(value,d['value'].get(str(index)))
 def test_monthly_coverage_and_suppression(self):
  p=self.panels['bus'];self.assertEqual(len(p['series']),14)
  self.assertEqual(p['series'][0]['values']['thousand-passengers'][0],1742019)
  self.assertEqual(p['axes'][0]['options'][0]['code'],'CA00')
  from scripts.audit_economy_sources import cube
  for key in ['bus','city']:
   c=cube(source('ine-20240' if key=='bus' else 'ine-20193')[0])
   for s in self.panels[key]['series']:
    for value,e in zip(s['values']['thousand-passengers'],s['evidence']['thousand-passengers']):
     tokens=[c.at(**e['coordinates'],**{'Periodo':t,'Viajeros y tasas':'Viajeros transportados'}) for t in e['periods']]
     self.assertEqual(tokens,e['raw_tokens'])
     self.assertEqual(len(tokens),12)
     if e['withheld']:self.assertIsNone(value)
     else:self.assertAlmostEqual(value,sum(map(float,tokens)))
  self.assertEqual(sum(v is None for s in self.panels['city']['series'] for v in s['values']['thousand-passengers']),2)
 def test_cnmc_uses_exactly_four_distinct_quarters(self):
  records={r['_id']:r for r in json.loads(source('cnmc-passengers')[0])['result']['records']}
  for s in self.panels['rail-services']['series']:
   for v,e in zip(s['values']['passengers'],s['evidence']['passengers']):
    rows=[records[i] for i in e['record_ids']]
    if v is not None:
     self.assertEqual({r['trimestre'] for r in rows},{f'{e["year"]}T{i}' for i in range(1,5)})
     self.assertEqual(v,sum(r['viajeros'] for r in rows))
    self.assertTrue(all(r['tipo_de_producto']==e['product'] and r['empresa']=='Total' and r['corredor']=='Total' for r in rows))
 def test_airport_scope_aliases_and_different_rankings(self):
  p=self.panels['airports'];opts=p['axes'][0]['options'];names=[o['label'] for o in opts]
  self.assertEqual(len(names),50)
  self.assertIn('Murcia-San Javier',names);self.assertIn('Región de Murcia',names)
  total=p['series'][0]['values']['passengers'];self.assertEqual(total[-1],321588154)
  madrid=next(s for s in p['series'] if s['dimensions']==[names.index('ADOLFO SUÁREZ MADRID-BARAJAS')])
  self.assertEqual(madrid['values']['operations'][-1],430618)
  for s in p['series']:
   for obs in s['evidence'].values():
    for e in obs:
     self.assertNotIn('LUTON',e.get('raw_label',''))
 def test_pdf_traceability_and_totals(self):
  for id in ['ports','port-cargo']:
   for s in self.panels[id]['series']:
    for unit,obs in s['evidence'].items():
     for v,e in zip(s['values'][unit],obs):
      self.assertIn(e['raw_line'],pages(e['source'])[e['pdf_page']-1])
      self.assertIn(f'{v:,}'.replace(',','.'),e['raw_line'])
  self.assertEqual(self.panels['ports']['series'][2]['values']['passengers'],[42490823])
  trend=self.panels['safety-trend'];self.assertEqual(trend['years'],list(range(2017,2025)))
  self.assertEqual(trend['series'][0]['values']['people'],[1830,1806,1755,1370,1533,1746,1806,1785])
  d=self.panels['safety-demographics'];self.assertEqual(sum(s['values']['people'][0] for s in d['series']),1783)
  self.assertEqual(d['years'],[2024]);self.assertEqual(self.panels['fleet']['years'],[2025])
  self.assertEqual(self.panels['roads']['years'][-1],2024)

if __name__=='__main__':unittest.main()
