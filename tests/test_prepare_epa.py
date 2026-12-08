"""Data-integrity regression checks, using only the saved official snapshot."""

import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.prepare_epa import (
    DataValidationError, OUTPUT, RAW_DIR, encode_json, load_snapshot,
    prepare_data, refresh, summary,
)


class PreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.manifest = load_snapshot()

    def setUp(self):
        self.source_copy = copy.deepcopy(self.source)

    def selected_point(self):
        return next(p for p in self.source_copy[0]["Data"] if p["Anyo"] == 2017)

    def test_complete_grid_and_saved_export(self):
        dataset = prepare_data(self.source, self.manifest)
        report = summary(dataset)
        self.assertEqual(report["categories"], {"territory": 20, "sex": 3, "age": 7})
        self.assertEqual(report["observations"], 3780)
        self.assertEqual(encode_json(dataset), OUTPUT.read_bytes())

    def test_all_values_match_original_observations(self):
        originals = {(s["COD"], p["Anyo"]): p
                     for s in self.source for p in s["Data"]}
        for row in prepare_data(self.source, self.manifest)["observations"]:
            original = originals[row["series_id"], row["year"]]
            self.assertEqual(row["rate"], original["Valor"])
            self.assertEqual(row["source_attributes"]["T3_TipoDato"], original["T3_TipoDato"])

    def test_order_independent_and_deterministic(self):
        first = encode_json(prepare_data(self.source, self.manifest))
        for series in self.source_copy:
            series["Data"].reverse()
            series["MetaData"].reverse()
        self.source_copy.reverse()
        self.assertEqual(first, encode_json(prepare_data(self.source_copy, self.manifest)))

    def test_missing_and_zero_remain_distinct(self):
        point = self.selected_point()
        for value, reason in [(None, "source_null"), (0, None)]:
            point["Valor"] = value
            row = next(r for r in prepare_data(self.source_copy, self.manifest)["observations"]
                       if r["series_id"] == self.source_copy[0]["COD"] and r["year"] == 2017)
            self.assertEqual(row["rate"], value)
            self.assertEqual(row["missing_reason"], reason)
        del point["Valor"]
        row = next(r for r in prepare_data(self.source_copy, self.manifest)["observations"]
                   if r["series_id"] == self.source_copy[0]["COD"] and r["year"] == 2017)
        self.assertIsNone(row["rate"])
        self.assertEqual(row["missing_reason"], "source_field_absent")

    def test_source_flags_and_status_are_preserved(self):
        point = self.selected_point()
        point.update(Secreto=True, T3_TipoDato="Provisional", Nota="Ejemplo de prueba")
        row = next(r for r in prepare_data(self.source_copy, self.manifest)["observations"]
                   if r["series_id"] == self.source_copy[0]["COD"] and r["year"] == 2017)
        self.assertIsNone(row["rate"])
        self.assertEqual(row["source_value"], point["Valor"])
        self.assertEqual(row["missing_reason"], "confidential")
        self.assertEqual(row["source_attributes"]["Nota"], "Ejemplo de prueba")
        self.assertEqual(row["source_attributes"]["T3_TipoDato"], "Provisional")

    def test_duplicate_year_rejected(self):
        self.source_copy[0]["Data"].append(self.selected_point())
        with self.assertRaisesRegex(DataValidationError, "Duplicate observation"):
            prepare_data(self.source_copy, self.manifest)

    def test_missing_year_rejected(self):
        self.source_copy[0]["Data"].remove(self.selected_point())
        with self.assertRaisesRegex(DataValidationError, "Missing annual"):
            prepare_data(self.source_copy, self.manifest)

    def test_duplicate_series_combination_rejected(self):
        self.source_copy[1]["MetaData"] = self.source_copy[0]["MetaData"]
        with self.assertRaisesRegex(DataValidationError, "Duplicate territory"):
            prepare_data(self.source_copy, self.manifest)

    def test_unknown_category_rejected(self):
        next(m for m in self.source_copy[0]["MetaData"] if m["T3_Variable"] == "Sexo")["Id"] = 999
        with self.assertRaisesRegex(DataValidationError, "Unexpected sex"):
            prepare_data(self.source_copy, self.manifest)

    def test_invalid_rates_and_quarterly_period_rejected(self):
        point = self.selected_point()
        for value in [-1, 101, float("nan"), float("inf"), True, ".."]:
            point["Valor"] = value
            with self.subTest(value=value), self.assertRaises(DataValidationError):
                prepare_data(self.source_copy, self.manifest)
        point.update(Valor=10.0, T3_Periodo="T1")
        with self.assertRaisesRegex(DataValidationError, "Nonannual"):
            prepare_data(self.source_copy, self.manifest)

    def test_checksum_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory)
            (raw / "source.json").write_bytes((RAW_DIR / "source.json").read_bytes() + b" ")
            (raw / "manifest.json").write_bytes((RAW_DIR / "manifest.json").read_bytes())
            with self.assertRaisesRegex(DataValidationError, "checksum mismatch"):
                load_snapshot(raw)

    def test_invalid_refresh_does_not_replace_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory)
            (raw / "source.json").write_text("original")
            with patch("scripts.prepare_epa.urlopen") as request:
                request.return_value.__enter__.return_value.read.return_value = b"[]"
                with self.assertRaises(DataValidationError):
                    refresh(raw)
            self.assertEqual((raw / "source.json").read_text(), "original")


if __name__ == "__main__":
    unittest.main()
