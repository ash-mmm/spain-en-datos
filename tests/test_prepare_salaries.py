"""Salary export checks against saved INE records; no notebook execution."""
import copy
import unittest

from scripts.prepare_salaries import OUTPUT, MEASURE_IDS, load_snapshot, prepare_data, summary
from scripts.prepare_epa import DataValidationError, encode_json


class SalaryPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.manifest = load_snapshot()
        cls.prepared = prepare_data(cls.source, cls.manifest)
        cls.selected_index = next(i for i, item in enumerate(cls.source)
                                  if any(m["Id"] in MEASURE_IDS for m in item["MetaData"]))

    def test_coverage_and_saved_export(self):
        self.assertEqual(summary(self.prepared), {
            "series": 108, "observations": 864, "years": list(range(2017, 2025)),
            "categories": {"territory": 18, "sex": 3, "measure": 2}, "missing_values": 0,
        })
        self.assertEqual(self.prepared["source"], self.manifest)
        self.assertEqual(self.prepared["indicator"]["unit"], "EUR")
        self.assertNotIn("population_base", self.prepared["indicator"])
        self.assertEqual(encode_json(self.prepared), OUTPUT.read_bytes())

    def test_every_value_status_and_identifier_matches_source(self):
        series = {s["COD"]: s for s in self.source}
        for row in self.prepared["observations"]:
            original = series[row["series_id"]]
            point = next(p for p in original["Data"] if p["Anyo"] == row["year"])
            self.assertEqual(row["gross_annual_euros"], point["Valor"])
            self.assertEqual(row["source_value"], point["Valor"])
            self.assertIsNone(row["missing_reason"])
            self.assertEqual(row["source_attributes"],
                             {k: v for k, v in point.items() if k not in {"Valor", "Anyo"}})
            for dimension in ("territory", "sex", "measure"):
                category = next(c for c in self.prepared["dimensions"][dimension]
                                if c["id"] == row[f"{dimension}_id"])
                metadata = next(m for m in original["MetaData"] if m["Id"] == category["id"])
                self.assertEqual(category, {"id": metadata["Id"], "label": metadata["Nombre"],
                    "code": metadata["Codigo"], "source_variable": metadata["T3_Variable"]})

    def test_reproducibility_without_mutating_input(self):
        original = copy.deepcopy(self.source)
        reordered = copy.deepcopy(self.source)[::-1]
        for series in reordered:
            series["Data"].reverse()
            series["MetaData"].reverse()
        self.assertEqual(encode_json(prepare_data(reordered, self.manifest)), OUTPUT.read_bytes())
        self.assertEqual(encode_json(prepare_data(self.source, self.manifest)), OUTPUT.read_bytes())
        self.assertEqual(self.source, original)

    def selected(self, source):
        return source[self.selected_index]

    def point(self, source):
        return next(p for p in self.selected(source)["Data"] if p["Anyo"] == 2017)

    def row(self, source):
        return next(r for r in prepare_data(source, self.manifest)["observations"]
                    if r["series_id"] == self.selected(source)["COD"] and r["year"] == 2017)

    def test_null_absent_confidential_and_zero_values_remain_distinct(self):
        source = copy.deepcopy(self.source)
        point = self.point(source)
        for value, reason in [(None, "source_null"), (0, None)]:
            point["Valor"] = value
            row = self.row(source)
            self.assertEqual(row["gross_annual_euros"], value)
            self.assertEqual(row["missing_reason"], reason)
        del point["Valor"]
        self.assertEqual(self.row(source)["missing_reason"], "source_field_absent")
        point.update(Valor=12345.67, Secreto=True, T3_TipoDato="Provisional")
        row = self.row(source)
        self.assertIsNone(row["gross_annual_euros"])
        self.assertEqual(row["source_value"], 12345.67)
        self.assertEqual(row["missing_reason"], "confidential")
        self.assertEqual(row["source_attributes"]["T3_TipoDato"], "Provisional")

    def test_invalid_values_and_units_rejected(self):
        for value in [-1, True, "..", float("nan"), float("inf")]:
            source = copy.deepcopy(self.source)
            self.point(source)["Valor"] = value
            with self.subTest(value=value), self.assertRaises(DataValidationError):
                prepare_data(source, self.manifest)
        for field, value in [("T3_Unidad", "Tasas"), ("T3_Escala", "Miles")]:
            source = copy.deepcopy(self.source)
            self.selected(source)[field] = value
            with self.assertRaises(DataValidationError):
                prepare_data(source, self.manifest)

    def test_wrong_source_or_categories_rejected(self):
        with self.assertRaises(DataValidationError):
            prepare_data(self.source, {**self.manifest, "table_id": "66043"})
        for variable, value in [("Sexo", 454), ("Medidas estadísticas", 999)]:
            source = copy.deepcopy(self.source)
            metadata = self.selected(source)["MetaData"]
            item = next(m for m in metadata if m["T3_Variable"] == variable)
            item["Id"] = value
            with self.assertRaises(DataValidationError):
                prepare_data(source, self.manifest)

    def test_missing_or_duplicate_years_and_combinations_rejected(self):
        source = copy.deepcopy(self.source)
        self.selected(source)["Data"].remove(self.point(source))
        with self.assertRaisesRegex(DataValidationError, "Missing annual"):
            prepare_data(source, self.manifest)
        source = copy.deepcopy(self.source)
        self.selected(source)["Data"].append(self.point(source))
        with self.assertRaisesRegex(DataValidationError, "Duplicate observation"):
            prepare_data(source, self.manifest)
        source = copy.deepcopy(self.source)
        other = next(s for s in source if s["COD"] != self.selected(source)["COD"]
                     and any(m["Id"] in MEASURE_IDS for m in s["MetaData"]))
        other["MetaData"] = self.selected(source)["MetaData"]
        with self.assertRaisesRegex(DataValidationError, "Duplicate territory"):
            prepare_data(source, self.manifest)


if __name__ == "__main__":
    unittest.main()
