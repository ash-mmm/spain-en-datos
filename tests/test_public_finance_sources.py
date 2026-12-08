"""Focused checks for the public-finance source audit; no website or notebook tests."""

from copy import deepcopy
import hashlib
from io import BytesIO
import unittest
from unittest.mock import patch

import openpyxl

from scripts.audit_public_finance_sources import OUTPUT, audit, cofog, encoded, excel
from scripts.fetch_housing_sources import ROOT, read_resource
from scripts.fetch_public_finance_sources import catalogue


class PublicFinanceSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.resources = {r["id"]: r for r in catalogue()["resources"]}
        cls.before = {r["path"]: hashlib.sha256((ROOT / r["path"]).read_bytes()).hexdigest()
                      for r in cls.resources.values()}
        with patch("socket.socket", side_effect=AssertionError("Audit must be offline")):
            cls.report = audit()
        cls.entries = {r["id"]: r for r in cls.report["resources"]}

    def test_reproducible_offline_audit_preserves_sources(self):
        self.assertEqual(encoded(self.report), OUTPUT.read_text())
        self.assertEqual(len(self.resources), len(self.entries))
        for resource in self.resources.values():
            raw, manifest = read_resource(resource)
            self.assertEqual(hashlib.sha256(raw).hexdigest(), self.before[resource["path"]])
            self.assertEqual(manifest["sha256"], self.entries[resource["id"]]["sha256"])

    def test_independent_account_value_year_category_and_units(self):
        raw, _ = read_resource(self.resources["igae-a_aapp"])
        sheet = openpyxl.load_workbook(BytesIO(raw), data_only=True)["Tabla1a"]
        self.assertEqual(sheet["AG6"].value, "2025(P)")
        self.assertEqual(sheet["B36"].value.strip(), "EMPLEOS NO FINANCIEROS")
        self.assertEqual(sheet["A3"].value, "Millones de euros")
        self.assertEqual(sheet["AG36"].value, 766296)
        sample = next(s for s in self.entries["igae-a_aapp"]["samples"]
                      if s["cell"] == "AG36" and s["sheet"] == "Tabla1a")
        self.assertEqual(sample["year"], 2025)
        self.assertEqual(sample["value"], sheet["AG36"].value)
        self.assertEqual(sample["category"], sheet["B36"].value.strip())

    def test_cofog_hierarchy_guard_and_revision_difference(self):
        raw, _ = read_resource(self.resources["igae-cofog_a_aapp"])
        sheets = excel(raw, "xlsx")
        changed = deepcopy(sheets)
        row = list(changed["2024"][8])
        row[-1] += 100
        changed["2024"][8] = tuple(row)
        with self.assertRaisesRegex(ValueError, "division sum"):
            cofog("igae-cofog_a_aapp", changed)
        finding = self.report["cross_source_findings"][0]
        self.assertEqual(finding["difference_million_euros"], 121)

    def test_debt_is_december_stock_with_original_series_ids(self):
        samples = self.entries["bde-debt"]["samples"]
        self.assertEqual(len(samples), 18)
        self.assertEqual({s["period"] for s in samples}, {f"DIC {y}" for y in range(2017, 2026)})
        sample = next(s for s in samples if s["year"] == 2025 and s["unit"] == "Miles de euros")
        self.assertEqual(sample["code"], "DTNPDE2010_P00000_PS_APU")
        self.assertEqual(sample["value"], 1698354775.59)

    def test_tax_amounts_not_growth_columns_and_preserve_absence(self):
        samples = self.entries["aeat-annual-tables"]["samples"]
        total = next(s for s in samples if s["year"] == 2025 and s["category"] == "Total Ingresos Tributarios")
        self.assertEqual(total["cell"], "AG42")
        self.assertAlmostEqual(total["value"], 325355.829)
        new_tax = next(s for s in samples if s["year"] == 2017 and s["category"] == "Impuesto sobre Servicios Digitales")
        self.assertIsNone(new_tax["value"])
        self.assertTrue(all(s["cell"].startswith("AG") for s in samples if s["year"] == 2025))

    def test_regions_keep_source_codes_and_do_not_invent_city_coverage(self):
        self.assertIn("Madrid", self.entries["regional-liquidation-12"]["territory_label"])
        for code in (18, 19):
            entry = self.entries[f"regional-liquidation-{code}"]
            self.assertEqual(entry["target_years_available"], [])
            self.assertEqual(entry["years"], list(range(2005, 2013)))
            self.assertEqual(entry["samples"], [])

    def test_budget_samples_keep_stages_and_unit_scales_separate(self):
        state = next(s for s in self.entries["state-liquidation-2024"]["samples"]
                     if s["measure"] == "Obligaciones reconocidas netas")
        self.assertEqual((state["cell"], state["value"], state["unit"]),
                         ("E8", 248695435, "Miles de euros"))
        social = next(s for s in self.entries["ss-liquidation-2024"]["samples"] if s["cell"] == "F27")
        self.assertEqual(social["value"], 225587.15)
        self.assertEqual(social["unit"], "Millones de euros")
        regional = next(s for s in self.entries["regional-liquidation-series"]["samples"]
                        if s["year"] == 2024 and s["measure"] == "Obligaciones reconocidas netas")
        self.assertEqual(regional["cell"], "AP44")
        self.assertEqual(regional["value"], 246662968.1)


if __name__ == "__main__":
    unittest.main()
