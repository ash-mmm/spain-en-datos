import json
import unittest
from unittest.mock import patch
from scripts.audit_energy_sources import audit,ods_cells,settings
from scripts.fetch_housing_sources import ROOT,read_resource
from scripts.fetch_energy_sources import catalogue
class EnergyAuditTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  with patch('socket.socket',side_effect=AssertionError('Offline audit')):cls.result=audit()
 def test_manifest_and_reproducibility(self):
  self.assertEqual(self.result,json.loads((ROOT/'data/energy-source-audit.json').read_text()))
  self.assertEqual(self.result['resource_count'],18)
 def test_samples_match_json_coordinates(self):
  resources={r['id']:r for r in catalogue()['resources']}
  for result in self.result['resources']:
   if result['format']!='json':continue
   raw,_=read_resource(resources[result['id']]);d=json.loads(raw)
   for sample in result['samples']:
    index=0
    for k,size in zip(d['id'],d['size']):index=index*size+d['dimension'][k]['category']['index'][sample['coordinates'][k]['code']]
    self.assertEqual(str(index),sample['locator']);self.assertEqual(d['value'][str(index)],sample['value'])
    self.assertEqual(sample['coordinates']['geo']['code'],'ES')
 def test_ods_provisional_and_independent_cell(self):
  resources={r['id']:r for r in catalogue()['resources']};s=ods_cells(read_resource(resources['miteco-balance-2025'])[0])
  self.assertIn('2025_(provisional)',s)
  cell=next(c for c in s['2024'] if (c['row'],c['column'])==(6,9))
  self.assertEqual(cell['text'],'38.628,5');self.assertAlmostEqual(float(cell['raw_value']),38628.538047447815)
  self.assertTrue(any(c['text']=='PPRD' and c['row']==6 for c in s['2024']))
  self.assertTrue(any(c['text']=='ktep' for c in s['2024']))
 def test_ree_sample_and_coverage(self):
  r=next(r for r in catalogue()['resources'] if r['id']=='ree-generation-report');d=settings(read_resource(r)[0])
  self.assertEqual(d['datos36Nacional'][0],['2021','2022','2023','2024','2025'])
  self.assertEqual(len(d['datos40_year_1'][0]),20)
  self.assertAlmostEqual(d['datos35Nacional'][2]['Nuclear'][4],51846.161579)
 def test_partial_2025_not_assumed_complete(self):
  r=next(r for r in self.result['resources'] if r['id']=='eurostat-nrg_ind_ren')
  self.assertEqual(r['periods_with_values']['2025'],2);self.assertEqual(r['periods_with_values']['2024'],6)
if __name__=='__main__':unittest.main()
