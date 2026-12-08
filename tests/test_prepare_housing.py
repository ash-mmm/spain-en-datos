import hashlib
from io import BytesIO
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import openpyxl
import xlrd

from scripts.fetch_housing_sources import ROOT, read_resource
from scripts.housing_data import csv_rows, numeric
from scripts.prepare_housing import RESOURCES, build_panels, encode, source_records


class HousingPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panels = {p['id']:p for p in build_panels()}
        cls.direct = {}
        for source in {s['id'] for p in cls.panels.values() for s in p['sources']}:
            resource = RESOURCES[source]
            raw, _ = read_resource(resource)
            if resource['format']=='csv':
                cls.direct[source] = csv_rows(raw)[1]
            elif resource['format']=='json':
                cls.direct[source] = json.loads(raw)
            elif raw[:2] == b'PK':
                book = openpyxl.load_workbook(BytesIO(raw), read_only=True, data_only=True)
                cls.direct[source] = {s.title:list(s.values) for s in book if s.title != 'Secciones' and
                                      (source != 'serpavi' or s.title == 'CCAA')}
                book.close()
            else:
                cls.direct[source] = xlrd.open_workbook(file_contents=raw)

    def find(self, panel, year, **keys):
        p=self.panels[panel]
        return next(r for r in p['observations'] if r['year']==year and all(
            next(o['key'] for o in a['options'] if o['id']==r['dimensions'][a['key']]) == keys[a['key']]
            for a in p['axes']))

    def test_every_source_reference_matches_original_cell_value_and_identifiers(self):
        for panel in self.panels.values():
            for row in panel['observations']:
                for ref in row['source_refs']:
                    data=self.direct[ref['source_id']]
                    if ref['locator'].startswith('CSV record '):
                        original=data[int(ref['locator'].split()[-1])-1]
                        self.assertEqual({**ref['coordinates'], 'Valor' if ref['source_id']=='mivau-VDP006_01' else 'Total':ref['source_value']}, original)
                        for category in ref.get('source_categories',{}).values():
                            self.assertIn(category['label'], original.values())
                    elif '!' in ref['locator']:
                        sheet,address=ref['locator'].rsplit('!',1)
                        r,c=openpyxl.utils.cell.coordinate_to_tuple(address)
                        value=data[sheet][r-1][c-1] if isinstance(data,dict) else data.sheet_by_name(sheet).cell_value(r-1,c-1)
                        self.assertEqual(ref['source_value'],value)
                    else:
                        self.assertEqual(ref['source_value'], data['value'].get(ref['locator']))
                        self.assertEqual(ref['status'],data.get('status',{}).get(ref['locator']))
                if row['derivation'] in {None,'identical_duplicate_collapsed'} and not row['missing_reason']:
                    for ref in row['source_refs']:
                        self.assertAlmostEqual(row['value'],float(numeric(ref['source_value'],spanish=ref['source_id'].startswith('ine-'))))

    def test_period_territory_category_mapping_and_units(self):
        p=self.panels
        counts={'construction':360,'qualifications':360,'protected-tenure':720,'protected-promoter':2160,
                'protected-type':540,'purchase-index':540,'appraisal':360,'rent-monthly':304,
                'rent-m2':304,'rent-index':432,'tenure':1080,'overburden':45,'sales':900,
                'mortgages':180,'mortgage-amount':180,'stock':513,'vacancy':80}
        self.assertEqual({k:len(v['observations']) for k,v in p.items()},counts)
        self.assertEqual(self.find('construction',2025,territory='00',category='Terminadas')['value'],80792)
        self.assertEqual(self.find('appraisal',2025,territory='05',category='Libre')['value'],2146.1)
        self.assertEqual(self.find('appraisal',2025,territory='14',category='Libre')['value'],1264)
        self.assertEqual(self.find('vacancy',2021,territory='00',category='Viviendas vacías')['value'],3828307)
        for panel in p.values():
            for row in panel['observations']:
                for ref in row['source_refs']:
                    coords=ref['coordinates']
                    period=next((coords[k] for k in ['Periodo','year','time','Año'] if k in coords),'2021')
                    self.assertEqual(int(period),row['year'])
                    if panel['id']=='appraisal': self.assertEqual(coords['Trimestre'],'4')
        self.assertEqual(p['purchase-index']['unit'],'index')
        self.assertEqual(p['appraisal']['unit'],'euros_m2')
        self.assertEqual(p['tenure']['unit_label'],'% de hogares')
        self.assertEqual(p['overburden']['unit_label'],'% de personas')
        self.assertEqual(p['stock']['axes'][0]['options'][-1]['key'],'20')

    def test_incomplete_protected_coverage_never_becomes_a_zero(self):
        for id in ['qualifications','protected-tenure','protected-promoter','protected-type']:
            panel=self.panels[id]
            ids={o['id'] for o in panel['axes'][0]['options'] if o['key'] in {'00','05'}}
            for row in panel['observations']:
                if row['year']==2024 and row['dimensions']['territory'] in ids:
                    self.assertIsNone(row['value'])
                    self.assertEqual(row['missing_reason'],'incomplete_or_conflicting_coverage_2024')
        missing=self.find('tenure',2018,territory='19',category='Cesión')
        self.assertIsNone(missing['value']); self.assertEqual(missing['source_refs'][0]['source_value'],'..')

    def test_derived_monthly_counts_and_loan_amounts_use_exact_matching_inputs(self):
        for row in self.panels['protected-type']['observations']:
            self.assertEqual(sorted(int(r['coordinates']['month']) for r in row['source_refs']),list(range(1,13)))
            self.assertEqual(len({(r['source_id'],r['coordinates']['territory'],r['coordinates']['year']) for r in row['source_refs']}),1)
            if row['value'] is not None:
                self.assertEqual(row['value'],sum(numeric(r['source_value']) for r in row['source_refs']))
        for row in self.panels['mortgage-amount']['observations']:
            capital,count=row['source_refs']
            self.assertEqual(capital['coordinates']['Naturaleza de la finca'],'Viviendas')
            self.assertEqual(count['coordinates']['Naturaleza de la finca'],'Viviendas')
            self.assertEqual(capital['coordinates']['Comunidades y Ciudades Autónomas'],count['coordinates']['Comunidades y Ciudades Autónomas'])
            self.assertAlmostEqual(row['value'],float(1000*numeric(capital['source_value'],spanish=True)/numeric(count['source_value'],spanish=True)))
        duplicates=[r for r in self.panels['appraisal']['observations'] if len(r['source_refs'])>1]
        self.assertTrue(duplicates)
        for row in duplicates: self.assertEqual(len({r['source_value'] for r in row['source_refs']}),1)

    def test_rent_gaps_and_national_coverage_are_explicit(self):
        for id in ['rent-monthly','rent-m2']:
            panel=self.panels[id]
            self.assertFalse(panel['national_reference'])
            self.assertEqual(panel['years'],list(range(2017,2025)))
            self.assertNotIn('00',[o['key'] for o in panel['axes'][0]['options']])
            for territory,first in [('15',2021),('16',2024)]:
                for year in range(2017,2025):
                    value=self.find(id,year,territory=territory,building='Vivienda colectiva')['value']
                    self.assertEqual(value is None, year<first)
        self.assertFalse({'15','16'} & {o['key'] for o in self.panels['rent-index']['axes'][0]['options']})

    def test_reproducibility_offline_and_originals_unchanged(self):
        files=[ROOT/r['path'] for r in RESOURCES.values()]
        hashes={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
        with patch('socket.socket',side_effect=AssertionError('Network forbidden')):
            source_records.cache_clear()
            first={p['id']:encode(p) for p in build_panels()}
            second={p['id']:encode(p) for p in build_panels()}
        self.assertEqual(first,second)
        for id,content in first.items(): self.assertEqual(content,(ROOT/'data/processed'/f'housing-{id}.json').read_bytes())
        self.assertEqual(hashes,{p:hashlib.sha256(p.read_bytes()).hexdigest() for p in files})


if __name__=='__main__':
    unittest.main()
