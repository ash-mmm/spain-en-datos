"""Feature checks against saved originals; no network or notebook execution."""
from decimal import Decimal
import hashlib
import json
import re
import unittest
from unittest.mock import patch

from scripts.prepare_social_protection import (
    prepare, book, cell, pages, point, source, encode, ROOT, YEARS, pension_edition,
    spending_comparison,
)
from scripts.fetch_social_protection_sources import catalogue


class SocialProtectionPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths=[ROOT/r['path'] for r in catalogue()['resources']]
        cls.hashes={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in cls.paths}
        with patch('socket.socket',side_effect=AssertionError('Must stay offline')):
            cls.panels={p['id']:p for p in prepare()}

    def test_exports_are_reproducible_without_source_changes(self):
        for id,p in self.panels.items():
            self.assertEqual(encode(p),(ROOT/f'data/processed/social-protection-{id}.json').read_text())
        self.assertEqual(self.hashes,{p:hashlib.sha256(p.read_bytes()).hexdigest() for p in self.paths})

    def test_every_value_matches_original_cell_or_pdf_token(self):
        for p in self.panels.values():
            for series in p['series']:
                for unit,observations in series['evidence'].items():
                    for value,e in zip(series['values'][unit],observations):
                        if 'sheet' in e:
                            raw=cell(e['source'],e['sheet'],e['row'],e['column'])
                            self.assertEqual(raw,e['source_value'])
                            self.assertEqual(e['row_label'],cell(e['source'],e['sheet'],e['row'],1))
                            expected=None if raw in (None,'','-','..','...') else float(Decimal(str(raw))*Decimal(str(e['scale'])))
                        else:
                            self.assertIn(e['raw_line'],pages(e['source'])[e['pdf_page']-1])
                            tokens=re.findall(r'(?<!\S)-?\d[\d.]*(?:,\d+)?(?=\s|€|$)',e['raw_line'])
                            token=tokens[e['token_index']]
                            self.assertEqual(token,e['raw_token'])
                            raw=Decimal(token.replace('.','').replace(',','.'))
                            if 'subtract_tokens' in e:
                                raw-=sum(Decimal(tokens[i].replace('.','').replace(',','.')) for i in e['subtract_tokens'])
                            expected=float(raw*Decimal(str(e['scale'])))
                        self.assertEqual(value,expected,(p['id'],e))

    def test_pension_category_sex_year_and_national_regional_mapping(self):
        p=self.panels['pensions'];self.assertEqual(p['years'],YEARS)
        self.assertEqual(p['series'][0]['values']['pensions'][-1],10354588.416667)
        self.assertEqual(p['series'][0]['values']['pensioners'][-1],9368380.5)
        for s in p['series']:
            sex,category=s['dimensions']
            for year in YEARS:
                key,offset=pension_edition(year)
                self.assertEqual(str(cell(key,'PEN-1',[16,23,30][sex],1)).strip(),['TOTAL (2)','VARONES','MUJERES'][sex])
                self.assertIn(str(year),str(cell(key,'PEN-1',14,4 if offset else 2)))
            if category:
                labels=[e['row_label'].strip().lower() for e in s['evidence']['pensions']]
                self.assertEqual(len(set(labels)),1)
        q=self.panels['pension-regions']
        self.assertEqual(q['series'][0]['values']['pensions'],p['series'][0]['values']['pensions'])
        self.assertEqual(len(q['axes'][0]['options']),20)
        self.assertEqual(q['axes'][0]['options'][5]['label'],'Canarias')
        self.assertEqual(self.panels['retirement-age']['series'][18]['values']['pensions'],[695020.75])

    def test_latest_pension_overlap_agrees_with_previous_edition(self):
        for row in [16,17,18,19,20,21,23,24,25,26,27,28,30,31,32,33,34,35]:
            for left,right in [(4,2),(8,6),(12,10)]:
                self.assertAlmostEqual(cell('mites-pen-2024-xlsx','PEN-1',row,left),
                                       cell('mites-pen-2025-xlsx','PEN-1',row,right),places=6)

    def test_complete_snapshot_views_do_not_fabricate_history(self):
        for id in ['pnc-regions','incapacity-age','birth-benefits','imv-payroll','unemployment-recipients']:
            self.assertEqual(self.panels[id]['years'],[2025]);self.assertTrue(self.panels[id]['bars'])
        for p in self.panels.values():
            self.assertNotIn('clases-pasivas',p['id'])
            self.assertNotIn('cese-actividad',p['id'])
            for s in p['series']:
                for obs in s['evidence'].values():
                    self.assertFalse(any(e.get('sheet')=='PRF-2' for e in obs))

    def test_imv_unknown_margins_and_wrapped_cantabria_label(self):
        p=self.panels['imv-nationality'];self.assertEqual([s['values']['holders'][0] for s in p['series'][:3]],[640528,136135,261])
        p=self.panels['imv-holder-age'];self.assertEqual(sum(s['values']['holders'][0] for s in p['series'][:7]),776924)
        self.assertEqual(p['axes'][0]['options'][6]['label'],'CANTABRIA')
        p=self.panels['imv-member-sex'];self.assertEqual([s['values']['people'][0] for s in p['series'][:3]],[1102560,1267130,289])
        p=self.panels['imv-payroll'];self.assertEqual(p['series'][0]['values']['million'],[426.30551079])
        self.assertEqual(p['series'][0]['values']['people'],[2369979])

    def test_sepe_monthly_counts_and_foreign_groups(self):
        p=self.panels['unemployment-recipients'];v=[s['values']['people'][0] for s in p['series']]
        self.assertEqual(v[0],1786087);self.assertEqual(sum(v[1:]),v[0])
        self.assertEqual(self.panels['unemployment-spending']['series'][0]['values']['million'],[2107.347])
        self.assertEqual([s['values']['people'][0] for s in self.panels['unemployment-nationality']['series']],[85494,153630])

    def test_spending_units_and_rmi_reconciliation(self):
        p=self.panels['spending'];self.assertEqual(p['years'],list(range(2021,2026)))
        self.assertAlmostEqual(p['series'][0]['values']['million'][-1],191221.55823704)
        p=self.panels['rmi'];self.assertEqual(p['years'],YEARS)
        self.assertEqual(p['series'][0]['values']['people'][-1],454618)
        self.assertAlmostEqual(p['series'][0]['values']['million'][-1],1446.24323787)

    def test_missing_and_formula_errors_are_never_silently_zero(self):
        v,e=point('mites-css-2025-xlsx','CSS-4',20,3,2021,'thousand euros')
        self.assertIsNone(v);self.assertEqual(e['source_value'],'-')
        with self.assertRaises(ValueError):
            point('mites-prf-2025-xlsx','PRF-2',14,10,2025,'people')

    def test_spending_comparison_preserves_both_sources_without_adjustment(self):
        comparison=spending_comparison()
        self.assertEqual(comparison,json.loads((ROOT/'data/social-protection-spending-comparison.json').read_text()))
        for row in comparison['observations']:
            for value,locator in [('css','css_locator'),('liquidation_pensions','liquidation_locator'),('liquidation_minimum_supplements','minimum_locator')]:
                e=row[locator];raw=cell(e['source'],e['sheet'],e['row'],e['column'])
                self.assertEqual(row[value],raw*(.001 if value=='css' else 1))
            self.assertGreater(row['residual'],0)
            self.assertLess(row['residual'],1)


if __name__=='__main__':unittest.main()
