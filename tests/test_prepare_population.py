"""Check Habitantes preparation against the unchanged source snapshot."""

from copy import deepcopy
import hashlib
from itertools import product
import json
import unittest
from unittest.mock import patch

from scripts.prepare_population import AGE, TERRITORY, OUTPUT, SOURCE_YEARS, encode, load_snapshot, prepare_data
from scripts.crime_data import number
from scripts.fetch_population_sources import catalogue


class PreparePopulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cube, cls.manifest = load_snapshot()
        cls.prepared = prepare_data(cls.cube, cls.manifest)

    def test_grid_dates_source_identifiers_and_provenance(self):
        data = self.prepared
        self.assertEqual(len(data['observations']), 2400)
        self.assertEqual(data['indicator']['years'], list(range(2017, 2026)))
        self.assertEqual(data['source']['sha256'], self.manifest['sha256'])
        keys = {(r['territory_id'], r['sex_id'], r['age_id'], r['year']) for r in data['observations']}
        self.assertEqual(keys, set(product(range(20), range(3), range(4), SOURCE_YEARS)))
        for row in data['observations']:
            self.assertEqual(row['date'], f"{row['year']}-01-01")
            self.assertIsNone(row['missing_reason'])
        for axis, source_axis in [('territory', TERRITORY), ('sex', 'Sexo')]:
            self.assertEqual([c['source_category'] for c in data['dimensions'][axis]], self.cube.dimensions[source_axis])
        for category in data['dimensions']['age']:
            self.assertTrue(all(c in self.cube.dimensions[AGE] for c in category['source_categories']))
            self.assertNotIn('85 y más años', [c['label'] for c in category['source_categories']])

    def test_exported_counts_and_age_boundaries_against_source(self):
        # Build expected broad bands by numeric age from source labels, independent
        # of the export's source-category lists and array slices.
        bins = {1: [], 2: [], 3: []}
        for category in self.cube.dimensions[AGE]:
            label = category['label']
            if label in ('Todas las edades', '85 y más años'):
                continue
            age = int(label.split()[0])
            bins[1 if age < 16 else 2 if age < 65 else 3].append(label)
        for row in self.prepared['observations']:
            selection = {TERRITORY: self.cube.dimensions[TERRITORY][row['territory_id']]['label'],
                         'Sexo': self.cube.dimensions['Sexo'][row['sex_id']]['label'],
                         'Periodo': f"1 de enero de {row['year']}"}
            labels = ['Todas las edades'] if row['age_id'] == 0 else bins[row['age_id']]
            expected = sum(number(self.cube.at(**selection, **{AGE: label})) for label in labels)
            self.assertEqual(row['value'], expected)
        rows = {(r['territory_id'], r['sex_id'], r['age_id'], r['year']): r['value'] for r in self.prepared['observations']}
        self.assertEqual(rows[(0, 0, 0, 2025)], 49128297)
        self.assertEqual(rows[(5, 0, 0, 2025)], 2258866)
        for t, s, y in product(range(20), range(3), SOURCE_YEARS):
            self.assertEqual(sum(rows[(t, s, age, y)] for age in (1, 2, 3)), rows[(t, s, 0, y)])

    def modified_age(self, token):
        cube = deepcopy(self.cube)
        labels = {AGE: '65 años', TERRITORY: '05 Canarias', 'Sexo': 'Mujeres', 'Periodo': '1 de enero de 2024'}
        index = 0
        for name, categories in cube.dimensions.items():
            index = index * len(categories) + [c['label'] for c in categories].index(labels[name])
        cube.tokens[index] = token
        return cube

    def test_missing_component_is_not_zero_or_partial_sum(self):
        data = prepare_data(self.modified_age('..'), self.manifest)
        row = next(r for r in data['observations'] if (r['territory_id'], r['sex_id'], r['age_id'], r['year']) == (5, 2, 3, 2024))
        self.assertIsNone(row['value'])
        self.assertEqual(row['missing_reason'], 'missing_source_age')
        total = next(r for r in data['observations'] if (r['territory_id'], r['sex_id'], r['age_id'], r['year']) == (5, 2, 0, 2024))
        self.assertIsNotNone(total['value'])

    def test_invalid_units_counts_and_missing_baseline_fail(self):
        cube = deepcopy(self.cube)
        cube.metadata['UNITS'] = '"Miles"'
        with self.assertRaisesRegex(ValueError, 'persons'):
            prepare_data(cube, self.manifest)
        with self.assertRaisesRegex(ValueError, 'Fractional'):
            prepare_data(self.modified_age('1.5'), self.manifest)
        with self.assertRaises(ValueError):
            prepare_data(self.modified_age('-1'), self.manifest)
        cube = deepcopy(self.cube)
        cube.dimensions['Periodo'] = [p for p in cube.dimensions['Periodo'] if p['label'] != '1 de enero de 2016']
        with self.assertRaisesRegex(ValueError, 'baseline'):
            prepare_data(cube, self.manifest)

    def test_offline_reproducibility_and_registered_export(self):
        before = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
        with patch('socket.socket', side_effect=AssertionError('No network')):
            result = prepare_data(*load_snapshot())
        self.assertEqual(encode(result), OUTPUT.read_text())
        self.assertEqual(hashlib.sha256(OUTPUT.read_bytes()).hexdigest(), before)
        self.assertEqual(next(d for d in catalogue()['datasets'] if d['id'] == 'ine-56940')['prepared_path'], 'data/processed/population-residents-annual.json')
        self.assertEqual(json.loads(OUTPUT.read_text()), self.prepared)


if __name__ == '__main__':
    unittest.main()
