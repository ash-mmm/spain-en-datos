"""Focused offline source-audit checks; no application or notebook execution."""

from copy import deepcopy
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import openpyxl

from scripts import audit_economy_sources as audit
from scripts.fetch_economy_sources import catalogue
from scripts.fetch_housing_sources import ROOT, read_resource
from scripts.housing_data import numeric


class EconomySourcesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config=catalogue()
        cls.resources={r['id']:r for r in cls.config['resources']}
        cls.saved=json.loads(audit.OUTPUT.read_text())

    def test_offline_reproducibility_and_originals_unchanged(self):
        paths=[ROOT/r[k] for r in self.resources.values() for k in ['path','manifest_path']]
        before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        with patch('socket.socket',side_effect=AssertionError('Audit must be offline')):
            result=audit.render(audit.audit())
        self.assertEqual(result,audit.OUTPUT.read_text())
        self.assertEqual(before,{p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})

    def test_every_manifest_and_raw_px_sample(self):
        for key,r in self.resources.items():
            raw,manifest=read_resource(r)
            self.assertEqual(len(raw),manifest['byte_length'])
            if r['format']!='px':continue
            encoding=re.search(rb'CODEPAGE="([^"]+)"',raw)[1].decode()
            text=raw.decode(encoding)
            tokens=re.findall(r'"[^"]*"|[^\s;]+',text.split('DATA=',1)[1].strip().rstrip(';'))
            entry=self.saved['resources'][key]
            for sample in entry['samples']:
                self.assertEqual(tokens[sample['offset']].strip('"'),sample['raw_token'])
                offset=0
                for name,categories in entry['dimensions'].items():
                    category=sample['coordinates'][name]
                    offset=offset*len(categories)+categories.index(category)
                    values=re.search(r'VALUES\("'+re.escape(name)+r'"\)=((?:"[^"]*"|[^";])*);',text,re.S)[1]
                    self.assertIn('"'+category['label']+'"',values)
                    if category['code'] is not None:
                        codes=re.search(r'CODES\("'+re.escape(name)+r'"\)=((?:"[^"]*"|[^";])*);',text,re.S)[1]
                        self.assertIn('"'+category['code']+'"',codes)
                self.assertEqual(offset,sample['offset'])

    def test_excel_samples_match_original_cells(self):
        for key,r in self.resources.items():
            if r['format']!='xlsx':continue
            book=openpyxl.load_workbook(BytesIO((ROOT/r['path']).read_bytes()),data_only=True,read_only=True)
            sheets={s.title:list(s.values) for s in book};book.close()
            entry=self.saved['resources'][key]
            samples=entry.get('samples',[])+[s for b in entry.get('blocks',[]) for s in b['samples']]
            self.assertTrue(samples,key)
            for sample in samples:
                row,col=openpyxl.utils.cell.coordinate_to_tuple(sample['cell'])
                self.assertEqual(sheets[sample['sheet']][row-1][col-1],sample['value'])

    def test_eurostat_coordinates_values_units_and_status(self):
        raw=json.loads((ROOT/self.resources['eurostat-productividad']['path']).read_bytes())
        for sample in self.saved['resources']['eurostat-productividad']['samples']:
            offset=0
            for axis,size in zip(raw['id'],raw['size'],strict=True):
                offset=offset*size+raw['dimension'][axis]['category']['index'][sample['coordinates'][axis]]
            self.assertEqual(str(offset),sample['locator'])
            self.assertEqual(raw['value'].get(str(offset)),sample['source_value'])
            self.assertEqual(raw.get('status',{}).get(str(offset)),sample['status'])
            self.assertIn(sample['coordinates']['unit'],['I20','PCH_PRE'])

    def test_known_source_conflicts_are_not_silently_repaired(self):
        rows=self.saved['crosschecks']['gdp_and_population']
        self.assertEqual([r['year'] for r in rows if r['per_capita_conflict']],[2025])
        self.assertEqual(rows[-1]['cre_per_capita_euros'],'34237.0')
        self.assertEqual(rows[-1]['cna_per_capita_euros'],34365)
        self.assertEqual(self.saved['resources']['aeat-comercio']['balance_discrepancies'],[
            dict(year=2023,published_balance=-44011317,exports_minus_imports=-44273787)])

    def test_missing_negative_and_sparse_values(self):
        self.assertIsNone(numeric('..'));self.assertEqual(numeric('0'),0)
        self.assertLess(numeric('-12.4'),0)
        self.assertEqual(sum(self.saved['resources']['ine-80109']['target_missing_tokens'].values()),129)
        self.assertEqual(sum(self.saved['resources']['ine-60258']['target_missing_tokens'].values()),24)
        self.assertGreater(self.saved['resources']['eurostat-productividad']['missing_count'],0)

    def test_quarters_snapshots_and_combined_filters_remain_distinct(self):
        r=self.saved['resources']
        self.assertIn('2026T2',[p['label'] for p in r['ine-62275']['dimensions']['Periodo']])
        self.assertEqual(r['cuentas-hogares']['audited_annual_years'],list(range(2017,2026)))
        self.assertNotIn('Periodo',r['ine-tpx-76646']['dimensions'])
        self.assertEqual(r['ine-73020']['years'],list(range(2020,2026)))
        self.assertIn('Sexo',r['ine-9942']['dimensions'])
        self.assertNotIn('Comunidades y Ciudades Autónomas',r['ine-9942']['dimensions'])
        units=[b['unit'] for b in r['cna-inversion']['blocks']]
        self.assertEqual(len(set(units)),3)

    def test_tampered_snapshot_rejected(self):
        resource=deepcopy(self.resources['ine-80111'])
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            for key in ['path','manifest_path']:
                target=root/resource[key];target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes((ROOT/resource[key]).read_bytes())
            (root/resource['path']).write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'Provenance mismatch'):
                read_resource(resource,root)


if __name__=='__main__':
    unittest.main()
