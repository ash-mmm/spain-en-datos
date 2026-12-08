"""Scoped offline checks for the social-protection audit; no website/notebook tests."""
from io import BytesIO
import json
import unittest
from unittest.mock import patch

import openpyxl

from scripts.audit_social_protection_sources import audit, OUTPUT, workbook_cells, at
from scripts.fetch_social_protection_sources import catalogue, validate, fetch
from scripts.fetch_housing_sources import ROOT, read_resource


class SocialProtectionAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = catalogue()
        cls.resources = {r['id']: r for r in cls.config['resources']}
        cls.before = {k: read_resource(r)[1]['sha256'] for k, r in cls.resources.items()}
        with patch('socket.socket', side_effect=AssertionError('Network forbidden')):
            cls.result = audit()
        cls.by_id = {r['id']: r for r in cls.result['resources']}

    def test_saved_audit_reproducible_and_sources_unchanged(self):
        self.assertEqual(self.result, json.loads(OUTPUT.read_text()))
        self.assertEqual(self.before, {k: read_resource(r)[1]['sha256']
                                      for k, r in self.resources.items()})

    def test_source_values_labels_periods_against_independent_excel_reader(self):
        for check in self.result['representative_cell_checks']:
            raw, _ = read_resource(self.resources[check['resource']])
            book = openpyxl.load_workbook(BytesIO(raw), read_only=True, data_only=True)
            try:
                sheet = book[check['sheet']]
                self.assertEqual(sheet.cell(check['row'], check['column']).value, check['value'])
                self.assertEqual(sheet.cell(*check['label_cell']).value, check['observed_label'])
                self.assertEqual(sheet.cell(*check['period_cell']).value, check['observed_period'])
            finally:
                book.close()

    def test_pension_years_and_distinct_count_concepts(self):
        self.assertEqual({r['year'] for r in self.result['pension_year_headers']},
                         set(range(2017, 2026)))
        pensions, people = self.result['representative_cell_checks'][:2]
        self.assertGreater(pensions['value'], people['value'])
        self.assertNotEqual(pensions['unit'], people['unit'])

    def test_source_errors_and_missing_tokens_preserved(self):
        raw, _ = read_resource(self.resources['mites-prf-2025-xlsx'])
        self.assertEqual(at(workbook_cells(raw)['PRF-2'], 14, 10), '#REF!')
        self.assertEqual(len(self.by_id['mites-prf-2025-xlsx']['sheets']['PRF-2']['excel_errors']), 17)
        raw, _ = read_resource(self.resources['mites-css-2025-xlsx'])
        self.assertEqual(at(workbook_cells(raw)['CSS-4'], 20, 3), '-')

    def test_binary_xls_with_embedded_zip_is_read_as_xls(self):
        raw, _ = read_resource(self.resources['ss-liquidation-2024'])
        self.assertTrue(raw.startswith(bytes.fromhex('d0cf11e0a1b11ae1')))
        self.assertTrue(workbook_cells(raw))

    def test_imv_margins_not_invented_joint_counts(self):
        holders, members = self.by_id['imv-202509']['imv_samples']
        h, m = holders['values'], members['values']
        self.assertEqual(h['holders'], 776924)
        self.assertEqual(h['holders'] - h['Spanish'] - h['foreign'], 261)
        self.assertEqual(m['beneficiaries'], 2369979)
        self.assertEqual(m['beneficiaries'] - m['men'] - m['women'], 289)
        self.assertEqual(m['adults'] + m['minors'], m['beneficiaries'])

    def test_all_page_sources_exist_and_blocked_sources_are_explicit(self):
        self.assertEqual(len(self.config['pages']), 12)
        for page in self.config['pages']:
            self.assertTrue(set(page['source_ids']) <= self.resources.keys())
            for path in page.get('prepared_exports', []):
                self.assertTrue((ROOT/path).is_file())
            if page['prepared_export'] is not None:
                self.assertIn(page['prepared_export'],page['prepared_exports'])
        self.assertEqual(len(self.config['unavailable_requests']), 4)
        self.assertTrue(self.by_id['pnc-index']['access_error'])
        self.assertEqual(self.by_id['pnc-index']['role'], 'access_error')

    def test_rejections_and_refresh_of_reused_sources_are_refused(self):
        with self.assertRaises(ValueError):
            validate(b'<html><title>Request Rejected</title></html>', 'html')
        with patch('subprocess.run', side_effect=AssertionError('Must not download')):
            with self.assertRaises(ValueError):
                fetch(self.resources['ss-liquidation-2024'])


if __name__ == '__main__':
    unittest.main()
