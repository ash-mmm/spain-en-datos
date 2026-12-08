"""Focused offline health-source audit checks; no website or notebook execution."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import openpyxl

from scripts import audit_health_sources as audit
from scripts.fetch_health_sources import catalogue
from scripts.fetch_housing_sources import ROOT, read_resource


class HealthSourcesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = catalogue()
        cls.resources = {r['id']: r for r in cls.config['resources']}
        cls.saved = json.loads(audit.OUTPUT.read_text())

    def test_offline_reproducibility_and_originals_unchanged(self):
        paths = [ROOT/r[k] for r in self.resources.values() for k in ('path','manifest_path')]
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        with patch('socket.socket', side_effect=AssertionError('Network forbidden')):
            self.assertEqual(audit.render(audit.audit()), audit.OUTPUT.read_text())
        self.assertEqual(before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})

    def test_annual_archives_and_supported_combinations(self):
        for geography in ('regional','national'):
            sources = [r for r in self.resources.values() if r.get('geography') == geography and r['role']=='data']
            self.assertEqual(sorted(r['period'] for r in sources), [f'{y}-12-31' for y in range(2017,2026)])
            for r in sources:
                self.assertEqual(r['demographic_filters'], [])
        self.assertTrue(all(p['prepared_path'] is None for p in self.config['pages']))
        self.assertEqual(self.saved['resource_count'], len(self.resources))

    def test_sample_value_period_territory_category_and_unit(self):
        # Coordinates checked visually against original page 3 (count) and page 4
        # (days); this would catch swapping year, unit, specialty or territory.
        samples = self.saved['resources']['wait-regional-2025']['mapped_samples']
        self.assertEqual([(s['page'],s['value']) for s in samples], [(3,4951),(4,73)])
        for sample in samples:
            self.assertEqual(sample['territory'],'Canarias')
            self.assertEqual(sample['category'],'Cirugía General y de Digestivo')
            self.assertEqual(sample['period'],'2025-12-31')
            raw_page = audit.pdf_pages(ROOT/self.resources['wait-regional-2025']['path'])[sample['page']-1]
            self.assertIn(sample['row'], ' '.join(raw_page.split()))
        self.assertEqual(samples[0]['unit'],'patients on surgical waiting list')
        self.assertEqual(samples[1]['unit'],'days waiting at reporting date')

    def test_national_regional_counts_reconcile_and_are_unique(self):
        rows=self.saved['general_surgery_count_crosschecks']
        self.assertEqual(len(rows),9)
        for row in rows:
            self.assertEqual(len({v['territory'] for v in row['regional_counts']}),19)
            self.assertEqual(sum(v['value'] for v in row['regional_counts']), row['national_value'])
        self.assertEqual(rows[0]['national_value'],110841)
        self.assertEqual(rows[-1]['national_value'],149836)

    def test_spreadsheet_observations_and_source_error_preserved(self):
        samples=[('siae-dotacion','TABLA 1.1 1.2','L13',754),
                 ('siae-personal','TABLA 2.1','L13',709152),
                 ('siae-actividad','TABLA 3.1 3.2','L13',5301878),
                 ('siae-ccaa','1.1','D8',35)]
        for key,sheet,cell,value in samples:
            b=openpyxl.load_workbook(ROOT/self.resources[key]['path'],data_only=True,read_only=True)
            self.assertEqual(b[sheet][cell].value,value)
            if key!='siae-ccaa':
                self.assertEqual(b[sheet]['L4'].value,2023)
                entries=self.saved['resources'][key]['sheets']
                block=next(s for s in entries if s['sheet']==sheet)['annual_blocks'][0]
                self.assertEqual(next(r for r in block['rows'] if r['row']==13)['values'][-1],value)
            else:
                self.assertEqual(b[sheet]['A8'].value,'Canarias')
                self.assertIn('2023',b[sheet]['A1'].value)
            b.close()
        b=openpyxl.load_workbook(ROOT/self.resources['siae-dotacion']['path'],data_only=True,read_only=True)
        # A published child exceeds its parent: don't silently repair or use it.
        self.assertEqual(b['TABLA 1.1 1.2']['L12'].value,509)
        self.assertGreater(b['TABLA 1.1 1.2']['L12'].value,b['TABLA 1.1 1.2']['L10'].value)
        b.close()

    def test_missing_tokens_revisions_and_snapshot_limits(self):
        pages=self.saved['resources']['wait-regional-2025']['pages']
        self.assertGreater(sum(p['printed_missing_tokens'].get('-',0) for p in pages),0)
        notes=' '.join(n for p in self.saved['resources']['wait-national-2018']['pages'] for n in p['notes'])
        self.assertIn('Andalucía',notes)
        self.assertIn('Rotura',notes)
        notes=' '.join(n for p in self.saved['resources']['wait-national-2025']['pages'] for n in p['notes'])
        self.assertIn('sin cita asignada',notes)
        self.assertEqual(self.saved['resources']['siap-05']['stated_years_in_introduction'],[2014,2019,2024])
        self.assertIn(2029,self.saved['resources']['siap-15']['stated_years_in_introduction'])
        self.assertIn(['siap-18','siap-19'],self.saved['identical_originals'])
        correction=audit.pdf_pages(ROOT/self.resources['wait-correction']['path'])[0]
        self.assertIn('853.740',correction)

    def test_checksum_mismatch_fails(self):
        resource=self.resources['siap-regions']
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for field in ['path','manifest_path']:
                p=root/resource[field];p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes((ROOT/resource[field]).read_bytes())
            (root/resource['path']).write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError,'Provenance mismatch'):
                read_resource(resource,root=root)


if __name__ == '__main__':
    unittest.main()
