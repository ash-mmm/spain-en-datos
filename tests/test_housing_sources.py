"""Offline source-mapping and audit checks. No notebook or website execution."""

from copy import deepcopy
from decimal import Decimal
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import openpyxl
import xlrd

from scripts.audit_housing_sources import OUTPUT, encoded_audit
from scripts.fetch_housing_sources import ROOT, catalogue, read_resource
from scripts.housing_data import (
    complete_period_sum, crosscheck_ine, csv_rows, jsonstat_records, numeric,
    serpavi_records, stock_records, xls_records,
)


class HousingSourcesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = catalogue()
        cls.resources = {r['id']: r for r in cls.config['resources']}
        cls.saved = json.loads(OUTPUT.read_bytes())

    def raw(self, resource_id):
        return read_resource(self.resources[resource_id])[0]

    def test_complete_offline_audit_matches_and_does_not_change_inputs(self):
        paths = [ROOT / r[k] for r in self.resources.values() for k in ('path', 'manifest_path')]
        paths += list((ROOT / 'data/processed').glob('*.json'))
        import hashlib
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        with patch('socket.socket', side_effect=AssertionError('Network forbidden')):
            self.assertEqual(encoded_audit(), OUTPUT.read_bytes())
            self.assertEqual(encoded_audit(), OUTPUT.read_bytes())
        self.assertEqual(before, {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
        for dataset in self.config['datasets']:
            if dataset['prepared_path'] is not None:
                self.assertTrue((ROOT / dataset['prepared_path']).is_file())
                self.assertIn(dataset['prepared_path'], dataset['prepared_paths'])

    def test_provenance_rejects_corruption_and_missing_files(self):
        resource = self.resources['ine-9997']
        raw, manifest = read_resource(resource)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            file = root / resource['path']
            file.parent.mkdir(parents=True)
            file.write_bytes(raw + b'\n')
            (root / resource['manifest_path']).write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'Provenance mismatch'):
                read_resource(resource, root)
            file.unlink()
            with self.assertRaises(FileNotFoundError):
                read_resource(resource, root)

    def test_ine_mapping_rejects_shifted_category_and_changed_value(self):
        _, rows = csv_rows(self.raw('ine-9997'))
        raw_px = self.raw('ine-9997-px')
        # Full CSV/PX mapping for every INE source is checked by the offline audit.
        broken = deepcopy(rows)
        broken[0]['Periodo'] = '1900'
        with self.assertRaisesRegex(ValueError, 'coordinate mismatch'):
            crosscheck_ine(broken, raw_px)
        broken = deepcopy(rows)
        broken[0]['Total'] = '999'
        with self.assertRaisesRegex(ValueError, 'value mismatch'):
            crosscheck_ine(broken, raw_px)

    def test_csv_missing_and_duplicate_findings_are_preserved(self):
        datasets = self.saved['datasets']
        self.assertEqual(datasets['ine-79540']['missing_tokens_2017_2025'], {'': 72})
        _, rows = csv_rows(self.raw('ine-9997'))
        missing = [r for r in rows if r['Total'] == '..' and 2017 <= int(r['Periodo']) <= 2025]
        self.assertEqual(len(missing), 1)
        self.assertEqual(list(missing[0].values()), ['19 Melilla', 'Cesión', '2018', '..'])
        appraisals = datasets['mivau-VDP006_01']
        self.assertEqual(appraisals['duplicate_coordinates'], 142)
        self.assertEqual(appraisals['duplicate_coordinates_2017_2025'], 28)
        self.assertEqual(appraisals['conflicting_duplicate_values'], 0)

    def test_each_legacy_workbook_preview_matches_source_cell_and_territory(self):
        for entry in self.config['datasets']:
            if entry['reader'] != 'xls':
                continue
            with self.subTest(dataset=entry['id']):
                raw = self.raw(entry['resource_id'])
                records, _, _ = xls_records(raw, entry['layout'])
                record = records[len(records)//2]
                sheet_name, address = record['locator'].rsplit('!', 1)
                row, column = openpyxl.utils.cell.coordinate_to_tuple(address)
                sheet = xlrd.open_workbook(file_contents=raw).sheet_by_name(sheet_name)
                self.assertEqual(record['source_value'], sheet.cell_value(row-1, column-1))
                self.assertEqual(record['coordinates']['territory'], sheet.cell_value(row-1, 1))
                if entry['layout'] in {'promoter', 'tenure'}:
                    self.assertEqual(record['coordinates']['year'], sheet.name.strip())
                    self.assertEqual(record['coordinates']['category'],
                                     str(sheet.cell_value(13,column-1))+str(sheet.cell_value(14,column-1)))
        for code in ['31303000', '31306000']:
            records, _, _ = xls_records(self.raw('mivau-'+code), 'year_columns')
            record = next(r for r in records if r['coordinates'] == {'territory':'Canarias', 'year':'2024'})
            self.assertEqual(record['source_value'], 'ND')
            self.assertTrue(record['locator'].endswith('!AJ28'))
            self.assertIsNone(numeric(record['source_value']))

    def test_stock_workbooks_retain_published_national_and_combined_city_rows(self):
        for code in ['33100500', '33102000']:
            raw = self.raw('mivau-'+code)
            records, _, _ = stock_records(raw, code == '33102000')
            record = next(r for r in records if r['coordinates'] == {
                'territory':'TOTAL NACIONAL', 'category':'Total', 'year':'2025'})
            sheet_name, address = record['locator'].split('!')
            book = openpyxl.load_workbook(BytesIO(raw), read_only=True, data_only=True)
            try:
                self.assertEqual(record['source_value'], book[sheet_name][address].value)
            finally:
                book.close()
            self.assertTrue(any('Ceuta y Melilla' in r['coordinates']['territory'] for r in records))

    def test_serpavi_region_measure_year_mapping_and_gaps(self):
        raw = self.raw('serpavi')
        records, _, _, _ = serpavi_records(raw)
        record = next(r for r in records if r['coordinates'] == {
            'territory_code':'05', 'territory':'Canarias', 'measure':'ALQTBID12_M_VC', 'year':'2024'})
        book = openpyxl.load_workbook(BytesIO(raw), read_only=True, data_only=True)
        try:
            rows = list(book['CCAA'].values)
            column = rows[0].index('ALQTBID12_M_VC_24')
            source = next(r for r in rows if r[1] == 'Canarias')
            self.assertEqual(record['source_value'], source[column])
            self.assertEqual(record['source_code'], source[0])
        finally:
            book.close()
        for code, first_year in [('15', 2021), ('16', 2024)]:
            actual = {int(r['coordinates']['year']) for r in records
                      if r['coordinates']['territory_code'] == code
                      and r['coordinates']['measure'] == 'ALQTBID12_M_VC'
                      and r['source_value'] is not None}
            self.assertEqual(actual, set(range(first_year, 2025)))

    def test_jsonstat_identifiers_values_and_sparse_statuses(self):
        data, records = jsonstat_records(self.raw('eurostat-ilc_lvho07c'))
        record = next(r for r in records if r['coordinates']['time']=='2025'
                      and r['coordinates']['tenure']=='TOTAL')
        self.assertEqual(record['source_value'], data['value'][record['locator']])
        self.assertEqual(record['coordinates']['geo'], 'ES')
        fixture = {'class':'dataset', 'id':['time'], 'size':[3],
                   'dimension':{'time':{'category':{'index':{'2023':0,'2024':1,'2025':2}}}},
                   'value':{'0':0,'2':1.2}, 'status':{'1':'c','2':'p'}}
        _, sparse = jsonstat_records(json.dumps(fixture).encode())
        self.assertEqual([r['source_value'] for r in sparse], [0, None, 1.2])
        self.assertEqual([r['status'] for r in sparse], [None, 'c', 'p'])

    def test_complete_period_sum_rejects_partial_duplicate_and_preserves_null(self):
        months = [(m, str(m)) for m in range(1,13)]
        self.assertEqual(complete_period_sum(months, range(1,13)), Decimal(78))
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            complete_period_sum(months[:-1], range(1,13))
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            complete_period_sum(months+[months[0]], range(1,13))
        months[-1] = (12, 'ND')
        self.assertIsNone(complete_period_sum(months, range(1,13)))
        self.assertEqual(numeric('-2,5', spanish=True), Decimal('-2.5'))
        with self.assertRaises(ValueError):
            numeric('unexpected flag')

    def test_national_construction_reconciles_all_target_years(self):
        checks = self.saved['construction_annual_crosscheck']
        self.assertEqual(len(checks), 18)
        for record in checks:
            self.assertEqual(numeric(record['sum_of_52_complete_provinces']), numeric(record['published_value']))
        self.assertEqual({r['year'] for r in checks}, set(range(2017,2026)))


if __name__ == '__main__':
    unittest.main()
