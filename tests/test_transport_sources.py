"""Checks scoped to the saved transport source audit; no network or website tests."""
import json
import unittest
from unittest.mock import patch
from scripts.audit_transport_sources import audit, complete_year
from scripts.fetch_transport_sources import catalogue
from scripts.fetch_housing_sources import ROOT, read_resource
from scripts.audit_economy_sources import cube


class TransportAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch('socket.socket', side_effect=AssertionError('Network forbidden')):
            cls.result = audit()
        cls.by_id = {r['id']: r for r in cls.result['resources']}

    def test_saved_audit_is_reproducible(self):
        self.assertEqual(self.result, json.loads((ROOT/'data/transport-source-audit.json').read_text()))
        self.assertEqual(self.result['resource_count'], 30)

    def test_annual_completeness_and_missing(self):
        self.assertEqual(complete_year(['0']*12), '0')
        self.assertIsNone(complete_year(['1']*11))
        self.assertIsNone(complete_year(['1']*11+['..']))
        checks=self.by_id['ine-20240']['monthly_level_checks']
        self.assertEqual(sum(c['sum_in_source_units'] is None for c in checks),54)
        self.assertEqual(checks[0]['sum_in_source_units'],'1742019.0')

    def test_px_coordinates_and_tokens_against_original(self):
        for resource in catalogue()['resources']:
            if resource['format'] != 'px': continue
            raw,_=read_resource(resource); c=cube(raw)
            row=self.by_id[resource['id']]['monthly_level_checks'][0]
            labels={k:v['label'] for k,v in row['coordinates'].items()}
            for period, token in zip(row['periods'],row['raw_tokens']):
                self.assertEqual(token,c.at(**labels,**{'Periodo':period,'Viajeros y tasas':'Viajeros transportados'}))
            for k,v in row['coordinates'].items(): self.assertIn(v,c.dimensions[k])
        self.assertEqual(self.by_id['ine-20240']['monthly_level_checks'][0]['raw_tokens'][0],'141045.0')

    def test_source_units_and_snapshots(self):
        row=self.by_id['aena-2025']['sheets'][0]['sample_rows'][0]
        self.assertEqual(row['row'],8)
        self.assertEqual(row['values'][1],'ADOLFO SUÁREZ MADRID-BARAJAS')
        self.assertEqual(row['values'][2],68178927)
        self.assertEqual(row['values'][6],430618)
        self.assertEqual(list(self.by_id['eurostat-road_if_motorwa']['periods_with_values'])[-1],'2024')
        self.assertEqual(self.by_id['ports-2025']['sample']['unit'],'toneladas')
        self.assertEqual(self.by_id['dgt-safety-2024']['sample']['value'],1785)

    def test_ckan_records_preserve_nulls_and_identifiers(self):
        for resource in catalogue()['resources']:
            if resource['format']!='ckan-json': continue
            raw,_=read_resource(resource); d=json.loads(raw)['result']; a=self.by_id[resource['id']]
            self.assertEqual(a['record_count'],d['total'])
            self.assertEqual(a['samples'],d['records'][:3])
            self.assertGreater(sum(a['missing_by_field'].values()),0)


if __name__=='__main__': unittest.main()
