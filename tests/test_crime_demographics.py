import copy
import json
import unittest
from unittest.mock import patch

from scripts.crime_data import number, read_px
from scripts.fetch_crime_sources import ROOT, catalogue, read_resource
from scripts.prepare_crime import YEARS, encode
from scripts.prepare_crime_demographics import OUTPUT, age_labels, prepare, sum_tokens


class DemographicPopulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        resources = {r['id']: r for r in catalogue()['resources']}
        cls.cubes = {key: read_px(read_resource(resources[key])[0]) for key in ('ine-56940', 'ine-56938')}
        cls.saved = json.loads(OUTPUT.read_text())

    def test_every_denominator_coordinate_and_token_matches_snapshot(self):
        self.assertEqual(self.saved['years'], YEARS)
        self.assertEqual({k:len(v) for k,v in self.saved['groups'].items()}, {'sex':3,'age':10,'nationality':10})
        for axis, groups in self.saved['groups'].items():
            source = {'sex':'25998','age':'26013','nationality':'26014'}[axis]
            crime = json.loads((ROOT / f'data/processed/crime-ine-{source}.json').read_text())
            options = next(a['options'] for a in crime['axes'] if a['key'] == axis)
            self.assertEqual([{k:r[k] for k in ('id','code','label')} for r in groups], options)
            for row in groups:
                cube = self.cubes[row['source_id']]
                self.assertEqual(len(row['selections']), len({tuple(sorted(s.items())) for s in row['selections']}))
                for i, year in enumerate(YEARS):
                    tokens = [cube.at(**s, Periodo=f'1 de enero de {year}') for s in row['selections']]
                    self.assertEqual(tokens, row['source_tokens_by_year'][i])
                    self.assertEqual(row['values'][i], None if row['unavailable_reasons'][i] else sum_tokens(tokens))

    def test_adult_population_excludes_minors_and_overlapping_age_totals(self):
        for axis in ('sex', 'nationality'):
            for row in self.saved['groups'][axis]:
                cube = self.cubes[row['source_id']]
                bases = {tuple(sorted((k,v) for k,v in s.items() if k != 'Edad simple')) for s in row['selections']}
                for i, year in enumerate(YEARS):
                    if row['values'][i] is None:
                        continue
                    expected = 0
                    for base in bases:
                        coords = dict(base, Periodo=f'1 de enero de {year}')
                        total = number(cube.at(**coords, **{'Edad simple':'Todas las edades'}))
                        children = sum(number(cube.at(**coords, **{'Edad simple':label})) for label in age_labels(cube,0,17))
                        expected += total - children
                    self.assertEqual(row['values'][i], expected)
        total = self.saved['groups']['age'][0]['values']
        self.assertEqual(total, [sum(r['values'][i] for r in self.saved['groups']['age'][1:]) for i in range(9)])
        self.assertNotIn('85 y más años', age_labels(self.cubes['ine-56940'],18))
        self.assertIn('100 y más años', age_labels(self.cubes['ine-56940'],18))
        self.assertIn('90 y más años', age_labels(self.cubes['ine-56938'],18))

    def test_nationality_coverage_gates_and_americas_union(self):
        groups = {r['label']:r for r in self.saved['groups']['nationality']}
        self.assertTrue(all(v is not None for v in groups['De Africa']['values']))
        self.assertEqual(groups['De Asia']['values'],[None]*9)
        self.assertEqual(groups['País de Europa menos UE28']['values'],[None]*9)
        self.assertEqual(groups['País de la UE28 sin España']['values'][3:],[None]*6)
        self.assertEqual(groups['País de la UE27_2020 sin España']['values'][:4],[None]*4)
        self.assertTrue(all(v is not None for v in groups['País de la UE27_2020 sin España']['values'][4:]))
        self.assertEqual({s['Nacionalidad'] for s in groups['De América']['selections']},
                         {'De América del Norte','De Centro América y Caribe','De Sudamérica'})
        self.assertTrue(all(s['País de nacimiento']=='Total' for s in groups['De Africa']['selections']))

    def test_missing_invalid_values_and_age_boundaries(self):
        self.assertIsNone(sum_tokens(['100','..']))
        self.assertEqual(sum_tokens(['0','100']),100)
        with self.assertRaises(ValueError): sum_tokens(['0'])
        with self.assertRaises(ValueError): sum_tokens(['-1'])
        cube = copy.copy(self.cubes['ine-56940'])
        cube.dimensions = {**cube.dimensions, 'Edad simple':[c for c in cube.dimensions['Edad simple'] if c['label'] != '20 años']}
        with self.assertRaises(ValueError): age_labels(cube,18,20)

    def test_offline_reproducibility(self):
        with patch('socket.socket',side_effect=AssertionError('Network forbidden')):
            self.assertEqual(encode(prepare()), OUTPUT.read_text())


if __name__ == '__main__':
    unittest.main()
