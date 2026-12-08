import unittest
import json
from scripts.prepare_money_comparisons import salary_factors,ROOT
from scripts.prepare_public_finance import tax
class MoneyComparisons(unittest.TestCase):
 def test_cpi_factors_and_reproducibility(self):
  result=salary_factors()
  self.assertEqual(result,json.loads((ROOT/'data/processed/salary-cpi-factors.json').read_text()))
  for factors in result['factors'].values():
   self.assertEqual(factors[0],1)
   self.assertEqual(len(factors),8)
  for e in result['evidence']:
   index=result['years'].index(e['year'])
   self.assertAlmostEqual(result['factors'][str(e['territory_id'])][index],float(e['base']['raw_token'])/float(e['index']['raw_token']))
 def test_revenue_population_mapping(self):
  p=tax();self.assertEqual(p,json.loads((ROOT/'data/processed/public-finance-tax.json').read_text()))
  population=json.loads((ROOT/'data/processed/population-residents-annual.json').read_text())
  totals={r['year']:r['value'] for r in population['observations'] if (r['territory_id'],r['age_id'],r['sex_id'])==(0,0,0)}
  for s in p['series']:
   for year,nominal,value in zip(p['years'],s['values']['million'],s['values']['per-resident']):
    if nominal is None:self.assertIsNone(value)
    else:self.assertAlmostEqual(value,nominal*1e6/totals[year],places=5)
if __name__=='__main__':unittest.main()
