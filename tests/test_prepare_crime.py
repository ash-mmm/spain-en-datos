import json
from pathlib import Path
import unittest

from scripts.crime_data import load_sources, number, read_px
from scripts.fetch_crime_sources import ROOT
from scripts.prepare_crime import YEARS, encode, filename, prepare_all, prepare_cube, prepare_population


class PrepareCrimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config, cls.resources, cls.sources = load_sources()
        cls.exports = {entry['id']: json.loads((ROOT / filename(entry['id'])).read_text()) for entry in cls.config['datasets']}

    def test_every_exported_observation_and_coordinate_matches_saved_source(self):
        for identifier, exported in self.exports.items():
            cube, manifest = self.sources[identifier]
            self.assertEqual(exported['source']['sha256'], manifest['sha256'])
            self.assertEqual(exported['metadata'], cube.metadata)
            if identifier == 'ine-56940':
                for territory in exported['territories']:
                    for i, year in enumerate(YEARS):
                        token = cube.at(**{'Edad simple': 'Todas las edades', 'Comunidades y ciudades autónomas': territory['label'], 'Sexo': 'Total', 'Periodo': f'1 de enero de {year}'})
                        self.assertEqual(territory['source_tokens'][i], token)
                        self.assertEqual(territory['values'][i], number(token))
                continue
            period = next(d for d in cube.dimensions if d.lower() == 'periodo')
            names = [axis['source_name'] for axis in exported['axes']]
            lookup = {}
            for row in exported['series']:
                self.assertEqual(len(row['values']), 9)
                self.assertEqual(len(row['source_tokens']), 9)
                labels = tuple(exported['axes'][i]['options'][idx]['label'] for i, idx in enumerate(row['key']))
                self.assertNotIn(labels, lookup)
                lookup[labels] = row
            for axis in exported['axes']:
                self.assertEqual([{k: o[k] for k in ('label', 'code')} for o in axis['options']], cube.dimensions[axis['source_name']])
            checked = 0
            for coords, token in cube.records():
                year = int(coords[period]['label'])
                if year not in YEARS:
                    continue
                row = lookup[tuple(coords[name]['label'] for name in names)]
                self.assertEqual(row['source_tokens'][year - 2017], token)
                self.assertEqual(row['values'][year - 2017], number(token))
                checked += 1
            self.assertEqual(checked, len(lookup) * 9)

    def test_all_domestic_national_categories_sum_only_the_19_regions(self):
        for identifier in ('interior-01001', 'interior-04001'):
            exported = self.exports[identifier]
            t = next(i for i, a in enumerate(exported['axes']) if a['key'] == 'territory')
            codes = {o['id']:o['code'] for o in exported['axes'][t]['options']}
            lookup = {tuple(r['key']):r for r in exported['series']}
            for row in exported['series']:
                if codes[row['key'][t]] != 'CA00':
                    self.assertNotIn('domestic_values',row)
                    continue
                children = []
                for option in exported['axes'][t]['options']:
                    if option['code'] not in {f'CA{i:02}' for i in range(1,20)}:
                        continue
                    key = row['key'].copy(); key[t] = option['id']
                    children.append(lookup[tuple(key)])
                self.assertEqual(row['domestic_values'], [sum(r['values'][i] for r in children) for i in range(9)])
            self.assertTrue(any(r.get('domestic_values',r['values']) != r['values'] for r in exported['series']))

    def test_missing_values_remain_missing_in_published_and_derived_values(self):
        raw = (ROOT / self.resources['interior-01001']['path']).read_bytes()
        cube = read_px(raw)
        # Andalucía / first offence / 2025: the first cell after Spain's 44*16 cells.
        cube.tokens[44 * 16] = '..'
        manifest = self.sources['interior-01001'][1]
        result = prepare_cube('interior-01001', cube, manifest, 'source')
        national = next(r for r in result['series'] if r['key'] == [0,0])
        regional = next(r for r in result['series'] if r['key'] == [1,0])
        self.assertIsNone(national['domestic_values'][-1])
        self.assertIsNotNone(national['values'][-1])
        self.assertIsNone(regional['values'][-1])
        self.assertEqual(regional['source_tokens'][-1], '..')
        self.assertEqual(sum(v is None for r in self.exports['ine-26014']['series'] for v in r['values']),1114)

    def test_reproducibility_and_catalogue_paths(self):
        for identifier, prepared in prepare_all().items():
            self.assertEqual(encode(prepared),(ROOT / filename(identifier)).read_text())
        for entry in self.config['datasets']:
            self.assertEqual(entry['prepared_path'],filename(entry['id']))

    def test_bad_population_and_incomplete_coverage_fail(self):
        cube, manifest = self.sources['ine-56940']
        original = cube.tokens[0]
        try:
            cube.tokens[0] = '0'
            with self.assertRaises(ValueError):
                prepare_population(cube,manifest,'source')
        finally:
            cube.tokens[0] = original
        cube, manifest = self.sources['ine-25998']
        original = cube.dimensions['Periodo'][0]['label']
        try:
            cube.dimensions['Periodo'][0]['label'] = '2026'
            with self.assertRaises(ValueError):
                prepare_cube('ine-25998',cube,manifest,'source')
        finally:
            cube.dimensions['Periodo'][0]['label'] = original


if __name__ == '__main__':
    unittest.main()
