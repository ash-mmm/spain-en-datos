"""Source-to-export checks for the nine public-finance pages."""
from decimal import Decimal
import hashlib
from io import BytesIO
import json
import re
import unittest
from unittest.mock import patch

import openpyxl
import xlrd
from scripts.prepare_public_finance import prepare, encode, OUTPUT, validate
from scripts.fetch_public_finance_sources import catalogue
from scripts.fetch_housing_sources import ROOT, read_resource


class PublicFinancePreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.resources={r['id']:r for r in catalogue()['resources']}
        cls.before={k:hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest() for k,r in cls.resources.items()}
        with patch('socket.socket',side_effect=AssertionError('Network forbidden')):
            cls.panels={p['id']:p for p in prepare()}
        cls.books={}

    def original(self,e):
        key=e['source']
        if key not in self.books:
            raw,manifest=read_resource(self.resources[key])
            if self.resources[key]['format']=='xlsx':
                self.books[key]=openpyxl.load_workbook(BytesIO(raw),data_only=True)
            else:
                self.books[key]=xlrd.open_workbook(file_contents=raw)
            self.assertEqual(manifest['sha256'],e['source_sha256'])
        b=self.books[key]
        if isinstance(b,xlrd.book.Book):
            row,col=openpyxl.utils.cell.coordinate_to_tuple(e['cell'])
            return b.sheet_by_name(e['sheet']).cell_value(row-1,col-1)
        return b[e['sheet']][e['cell']].value

    def test_every_exported_value_period_and_unit_conversion_against_source(self):
        for p in self.panels.values():
            for s in p['series']:
                for unit,values in s['values'].items():
                    for year,v,e in zip(p['years'],values,s['evidence'][unit]):
                        raw=self.original(e)
                        self.assertEqual(raw,e['source_value'])
                        self.assertIn(str(year),str(e['source_context']['period']))
                        expected=None if raw in (None,'','-','..',':') else float(Decimal(str(raw))*Decimal(str(e['scale'])))
                        if 'denominator' in e:
                            d=self.original(e['denominator'])
                            expected=None if expected is None or d is None or d<=0 else expected/d*100
                        self.assertEqual(v,expected,(p['id'],year,unit,e['cell']))
                        if unit=='gdp':self.assertIn('Porcentaje',e['source_context']['unit'])
                        elif unit=='million':self.assertIn('euros',e['source_context']['unit'])

    def test_exports_repeat_identically_offline_without_changing_sources(self):
        with patch('socket.socket',side_effect=AssertionError('Network forbidden')):
            repeated=prepare()
        for p in repeated:
            self.assertEqual(encode(p),encode(self.panels[p['id']]))
            self.assertEqual(encode(p),(OUTPUT/f'public-finance-{p["id"]}.json').read_text())
        for key,r in self.resources.items():
            self.assertEqual(hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest(),self.before[key])

    def test_known_values_and_signs_identify_the_correct_measure(self):
        def value(key,dims,unit='million'):
            return next(s for s in self.panels[key]['series'] if s['dimensions']==dims)['values'][unit][-1]
        self.assertEqual(value('economic',[0,0]),766296)
        self.assertEqual(value('revenue',[0,0]),725655)
        self.assertEqual(value('balance',[0,0]),-40641)
        self.assertEqual(value('interest',[0,0]),40432)
        self.assertEqual(value('budget',[2]),248695.435)
        self.assertEqual(value('regions',[0,0]),246662.9681)
        self.assertEqual(value('debt',[0]),1698354.77559)
        self.assertEqual(value('debt',[0],'gdp'),100.49)
        self.assertEqual(value('social-budget',[2]),225587.15)
        self.assertAlmostEqual(value('pensions',[0]),172653.62)
        self.assertAlmostEqual(value('tax',[23]),325355.829)

    def test_cofog_shares_use_their_own_vintage_and_subsector(self):
        p=self.panels['destination']
        for scope in range(5):
            selected=[s for s in p['series'] if s['dimensions'][0]==scope]
            for i in range(len(p['years'])):
                self.assertAlmostEqual(sum(s['values']['share'][i] for s in selected),100,places=2)
        total=sum(s['values']['million'][-1] for s in p['series'] if s['dimensions'][0]==0)
        self.assertEqual(total,725001)
        newer=self.panels['economic']['series'][0]['values']['million'][-2]
        self.assertEqual(newer-total,121)

    def test_missing_categories_and_actual_coverage_are_preserved(self):
        p=self.panels['tax']
        cat=next(o['id'] for o in p['axes'][0]['options'] if o['label']=='Impuesto sobre Servicios Digitales')
        self.assertIsNone(next(s for s in p['series'] if s['dimensions']==[cat])['values']['million'][0])
        self.assertEqual(self.panels['pensions']['years'],list(range(2020,2025)))
        self.assertEqual(self.panels['destination']['years'],list(range(2017,2025)))
        regions=self.panels['regions']['axes'][0]['options']
        self.assertEqual(len(regions),18)
        self.assertNotIn('18',[o['code'] for o in regions])
        self.assertIn('Madrid',regions[12]['label'])
        for p in self.panels.values():
            self.assertFalse({'age','sex','nationality'} & {a['key'] for a in p['axes']})

    def test_invalid_grid_is_rejected(self):
        p=json.loads(encode(self.panels['budget']))
        p['series'].append(p['series'][0])
        with self.assertRaisesRegex(ValueError,'Duplicate'):validate(p)

if __name__=='__main__':unittest.main()
