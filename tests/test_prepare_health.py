"""Sanidad mapping checks against saved originals; no network or notebooks."""
import json
import unittest
from unittest.mock import patch
from scripts import prepare_health as h
from scripts.audit_economy_sources import cube
from scripts.housing_data import numeric

class HealthPreparationTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  with patch('socket.socket',side_effect=AssertionError('Preparation must be offline')):
   cls.panels=h.prepare()
  cls.by_id={p['id']:p for p in cls.panels}
 def test_survey_year_is_backed_by_saved_catalogues(self):
  for name in ['health','mental','primary','prevention']:
   raw,_=h.source('esde-index-'+name)
   self.assertIn('Encuesta 2023',raw.decode('utf-8'))
  catalogue=json.loads((h.ROOT/'data/health-supplement-catalogue.json').read_text())
  for r in catalogue['resources']:h.read_resource(r)
  self.assertEqual(len(catalogue['prepared']),26)
 def test_reproducible_saved_exports(self):
  for p in self.panels:
   self.assertEqual(h.encode(p),(h.ROOT/f'data/processed/health-{p["id"]}.json').read_text())
  self.assertEqual([h.encode(p) for p in self.panels],[h.encode(p) for p in h.prepare()])
 def test_every_px_and_excel_observation_against_original(self):
  cubes={}
  for p in self.panels:
   for s in p['series']:
    for u,values in s['values'].items():
     for v,e in zip(values,s['evidence'][u]):
      if 'coordinates' in e:
       k=e['source']
       if k not in cubes:cubes[k]=cube(h.source(k)[0])
       token=cubes[k].at(**{key:o['label'] for key,o in e['coordinates'].items()})
       self.assertEqual(token,e['raw_token'])
       for key,o in e['coordinates'].items():self.assertIn(o,cubes[k].dimensions[key])
       raw=numeric(token)
       self.assertEqual(v,None if raw is None else float(raw))
       self.assertEqual(p['years'],[2023]);self.assertTrue(p['bars'])
      elif 'sheet' in e:
       raw=h.book(e['source'])[e['sheet']][e['row']-1][e['column']-1]
       self.assertEqual(raw,e['raw_value']);self.assertEqual(v,float(raw) if raw is not None else None)
      else:
       self.assertIn(e['row'],h.pages(e['source'])[e['page']-1])
       if e['raw_token'] is not None:self.assertIn(e['raw_token'],e['row'])
       self.assertEqual(v,h.pdfnumber(e['raw_token']))
      if v is not None:
       self.assertGreaterEqual(v,0)
       if u=='percent':self.assertLessEqual(v,100)
 def test_independent_known_values_and_labels(self):
  self.assertEqual(self.by_id['discharges']['series'][0]['values']['count'][-1],5301878)
  self.assertEqual(self.by_id['staff']['series'][0]['values']['count'][-1],709152)
  hospitals=self.by_id['regional-hospitals'];s=next(s for s in hospitals['series'] if s['dimensions']==[5,0])
  self.assertEqual(hospitals['axes'][0]['options'][5]['label'],'Canarias');self.assertEqual(s['values']['count'],[35])
  wait=self.by_id['surgical-wait'];s=next(s for s in wait['series'] if s['dimensions']==[5,0])
  self.assertEqual(s['values']['count'][-1],4951);self.assertEqual(s['values']['days'][-1],73)
  self.assertEqual(self.by_id['surgical-total']['series'][0]['values']['count'],[853740])
  self.assertEqual(self.by_id['surgical-total']['series'][0]['values']['days'],[122])
  mental=self.by_id['mental-age'];self.assertEqual([a['key'] for a in mental['axes']],['sex','age','category'])
 def test_regional_surgery_counts_reconcile_to_published_spain(self):
  p=self.by_id['surgical-wait'];grid={tuple(s['dimensions']):s for s in p['series']}
  for category in range(14):
   for i,year in enumerate(p['years']):
    # Arithmetic cross-check only: exported national figures remain published values.
    regional=[grid[r,category]['values']['count'][i] for r in range(1,20)]
    if (year,category)==(2017,13):
     self.assertEqual(sum(v for v in regional if v is not None),12016)
     self.assertEqual(grid[0,category]['values']['count'][i],12026)
    else:self.assertEqual(sum(v for v in regional if v is not None),grid[0,category]['values']['count'][i],(year,category))
 def test_missing_cells_are_not_shifted_or_zeroed(self):
  p=self.by_id['surgical-wait'];grid={tuple(s['dimensions']):s for s in p['series']}
  self.assertIsNone(grid[19,0]['values']['percent'][3]) # empty Melilla row, 2020
  self.assertIsNone(grid[6,13]['values']['days'][3]) # blank Cantabria Dermatology
  self.assertIsNone(grid[17,9]['values']['days'][3]) # blank Rioja paediatric surgery
  self.assertEqual(grid[17,10]['values']['days'][3],73) # following cell must not shift
  self.assertTrue(any(v is None for p in self.panels for s in p['series'] for vs in s['values'].values() for v in vs))
if __name__=='__main__':unittest.main()
