"""Economía transformations: saved-source values, periods and calculations."""
import hashlib
import json
import math
import unittest
from unittest.mock import patch

from scripts import prepare_economy as prep
from scripts.fetch_housing_sources import ROOT


class EconomyPreparationTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  with patch('socket.socket',side_effect=AssertionError('Preparation must be offline')):
   cls.panels={p['id']:p for p in prep.prepare()}

 def test_complete_exports_and_reproducibility(self):
  self.assertEqual(len(self.panels),24)
  for id,p in self.panels.items():
   prep.validate(p)
   self.assertEqual((ROOT/'data/processed'/f'economy-{id}.json').read_text(),prep.encode(p))
   self.assertTrue(p['sources'])
   for s in p['sources']:
    r=next(r for r in prep.catalogue()['resources'] if r['id']==s['id'])
    self.assertEqual(hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest(),s['sha256'])

 def test_raw_points_match_saved_sources_and_source_identifiers(self):
  # Cover every selected point, retaining nulls and exclusion reasons.
  def original(e):
   if 'raw_token' in e:
    c=prep.px(e['source']);selection={k:v['label'] for k,v in e['coordinates'].items()}
    self.assertEqual(c.at(**selection),e['raw_token'])
    for name,category in e['coordinates'].items():self.assertIn(category,c.dimensions[name])
    self.assertEqual(c.metadata['UNITS'],e['source_units'])
    value=prep.numeric(e['raw_token'])
    return None if value is None else float(value)*e['scale']
   if 'cell' in e:
    from openpyxl.utils.cell import coordinate_to_tuple
    row,col=coordinate_to_tuple(e['cell']);raw=prep.book(e['source'])[e['sheet']][row-1][col-1]
    self.assertEqual(raw,e['source_value']);return None if raw is None else raw*e['scale']
   if 'locator' in e:
    d=json.loads(prep.source(e['source'])[0]);offset=0
    for axis,size in zip(d['id'],d['size'],strict=True):offset=offset*size+d['dimension'][axis]['category']['index'][e['coordinates'][axis]]
    self.assertEqual(str(offset),e['locator']);self.assertEqual(d['value'].get(str(offset)),e['source_value']);return e['source_value']
   if 'income' in e:
    v=original(e['income']);base=original(e['base']);price=original(e['price'])
    return None if v is None or base is None or not price else v*base/price
   if 'inputs' in e:
    saving,income,adjustment=[original(x) for x in e['inputs']]
    return None if any(v is None for v in [saving,income,adjustment]) or income+adjustment<=0 else 100*saving/(income+adjustment)
   self.fail(f'Unknown evidence: {e}')
  for p in self.panels.values():
   for s in p['series']:
    for u,values in s['values'].items():
     for value,e in zip(values,s['evidence'][u],strict=True):
      expected=original(e)
      if 'excluded_reason' in e:self.assertIsNone(value)
      elif expected is None:self.assertIsNone(value)
      else:self.assertTrue(math.isclose(value,expected,rel_tol=1e-12,abs_tol=1e-9),(p['id'],u,value,expected))

 def test_income_years_and_real_euros_match_same_year_and_territory(self):
  for id in ['income-household','income-person']:
   p=self.panels[id];self.assertEqual(p['years'],list(range(2017,2025)))
   for s in p['series']:
    self.assertEqual(s['values']['real'][0],s['values']['euros'][0])
    for year,e in zip(p['years'],s['evidence']['real'],strict=True):
     self.assertEqual(e['income']['coordinates']['Periodo']['label'],str(year+1))
     self.assertEqual(e['price']['coordinates']['Periodo']['label'],str(year))
     self.assertEqual(e['base']['coordinates']['Periodo']['label'],'2017')
     price_geo=next(v['code'] for k,v in e['price']['coordinates'].items() if k.startswith('Comunidades'))
     if id=='income-household':self.assertEqual(price_geo,p['axes'][0]['options'][s['dimensions'][0]]['code'])
     else:self.assertEqual(price_geo,'CA00')

 def test_conflicts_and_category_breaks_are_excluded(self):
  self.assertEqual(self.panels['per-capita']['years'][-1],2024)
  p=self.panels['trade-goods'];s=p['series'][2];i=p['years'].index(2023)
  self.assertIsNone(s['values']['million'][i]);self.assertEqual(s['evidence']['million'][i]['source_value'],-44011317)
  p=self.panels['poverty-nationality']
  for s in p['series']:
   if s['dimensions'][0] in [2,5]:
    for y,v in zip(p['years'],s['values']['percent'],strict=True):
     if (s['dimensions'][0]==2 and y>=2020) or (s['dimensions'][0]==5 and y<2020):self.assertIsNone(v)
  self.assertEqual(self.panels['business']['years'],[2022,2023,2024,2025])

 def test_gdp_mapping_units_and_demographic_scope(self):
  p=self.panels['gdp'];s=next(s for s in p['series'] if p['axes'][0]['options'][s['dimensions'][0]]['code']=='CA13')
  self.assertEqual(s['evidence']['million'][0]['coordinates']['Periodo']['label'],'2017')
  self.assertEqual(s['evidence']['million'][0]['scale'],.001)
  self.assertLess(p['series'][0]['values']['growth'][3],0)
  self.assertEqual([a['key'] for a in self.panels['income-person']['axes']],['sex','age','definition'])
  self.assertNotIn('territory',[a['key'] for a in self.panels['poverty-nationality']['axes']])
  for id in ['gdp','prices','business','investment','sectors']:
   self.assertFalse({'age','sex','nationality'} & {a['key'] for a in self.panels[id]['axes']})

 def test_annual_and_snapshot_cells_do_not_use_monthly_columns(self):
  self.assertEqual(self.panels['births']['years'],[2023]);self.assertEqual(self.panels['deaths']['years'],[2023])
  self.assertEqual(self.panels['trade-regions']['years'],[2025])
  p=self.panels['trade-products'];self.assertEqual(p['years'],[2024,2025])
  self.assertEqual(p['series'][0]['evidence']['million'][0]['cell'],'N9')
  self.assertEqual(p['series'][0]['evidence']['million'][1]['cell'],'L9')
  p=self.panels['survival'];self.assertEqual(p['years'],list(range(2018,2024)))
  self.assertEqual(p['series'][0]['values']['count'],[373310,286972,236948,206591,177171,156534])
  for p in [self.panels['household'],self.panels['saving-rate']]:self.assertEqual(p['years'],list(range(2017,2026)))


if __name__=='__main__':unittest.main()
