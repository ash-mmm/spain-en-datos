"""Contract export checks against the saved source; no notebook execution."""
import copy
import unittest

from scripts.prepare_contracts import OUTPUT, MEASURES, TOTAL_CONTRACT_ID, load_snapshot, prepare_data, summary
from scripts.prepare_epa import DataValidationError, encode_json


class ContractPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.manifest = load_snapshot()
        cls.prepared = prepare_data(cls.source, cls.manifest)

    def test_complete_grid_units_and_saved_export(self):
        self.assertEqual(summary(self.prepared), {
            "series": 360, "observations": 3240, "years": list(range(2017, 2026)),
            "categories": {"territory": 20, "sex": 3, "contract": 3, "measure": 2},
            "missing_values": 0,
        })
        self.assertEqual(self.prepared["source"], self.manifest)
        self.assertEqual(encode_json(self.prepared), OUTPUT.read_bytes())
        self.assertNotIn("age", self.prepared["dimensions"])
        totals = [r for r in self.prepared["observations"] if r["contract_id"] == TOTAL_CONTRACT_ID]
        self.assertEqual(len(totals), 1080)
        self.assertTrue(all(r["value"] == 100 for r in totals if r["measure_id"] == 284300))
        self.assertTrue(any(r["value"] > 100 for r in totals if r["measure_id"] == 20258))

    def test_every_value_category_status_and_unit_matches_source(self):
        originals = {s["COD"]: s for s in self.source}
        for row in self.prepared["observations"]:
            series = originals[row["series_id"]]
            point = next(p for p in series["Data"] if p["Anyo"] == row["year"])
            self.assertEqual(row["value"], point["Valor"])
            self.assertEqual(row["source_value"], point["Valor"])
            self.assertIsNone(row["missing_reason"])
            self.assertEqual(row["source_attributes"],
                             {k: v for k, v in point.items() if k not in {"Valor", "Anyo"}})
            for dimension in ("territory", "sex", "contract", "measure"):
                category = next(c for c in self.prepared["dimensions"][dimension]
                                if c["id"] == row[f"{dimension}_id"])
                original = next(m for m in series["MetaData"] if m["Id"] == category["id"])
                expected = {"id": original["Id"], "label": original["Nombre"],
                            "code": original["Codigo"], "source_variable": original["T3_Variable"]}
                if dimension == "measure":
                    expected.update(MEASURES[original["Id"]])
                    self.assertEqual(category["source_unit"], series["T3_Unidad"])
                    self.assertEqual(category["source_scale"], series["T3_Escala"])
                self.assertEqual(category, expected)

    def test_deterministic_without_mutating_source(self):
        original = copy.deepcopy(self.source)
        reordered = copy.deepcopy(self.source)[::-1]
        for series in reordered:
            series["Data"].reverse()
            series["MetaData"].reverse()
        self.assertEqual(encode_json(prepare_data(reordered, self.manifest)), OUTPUT.read_bytes())
        self.assertEqual(encode_json(prepare_data(self.source, self.manifest)), OUTPUT.read_bytes())
        self.assertEqual(self.source, original)

    def test_null_absent_confidential_and_zero_preserved_for_both_units(self):
        for unit in ("Personas", "Porcentaje"):
            source = copy.deepcopy(self.source)
            series = next(s for s in source if s["T3_Unidad"] == unit)
            point = next(p for p in series["Data"] if p["Anyo"] == 2017)
            def selected():
                return next(r for r in prepare_data(source, self.manifest)["observations"]
                            if r["series_id"] == series["COD"] and r["year"] == 2017)
            for value, reason in [(None, "source_null"), (0, None)]:
                point["Valor"] = value
                row = selected()
                self.assertEqual(row["value"], value)
                self.assertEqual(row["missing_reason"], reason)
            del point["Valor"]
            self.assertEqual(selected()["missing_reason"], "source_field_absent")
            point.update(Valor=50, Secreto=True, T3_TipoDato="Provisional")
            row = selected()
            self.assertIsNone(row["value"])
            self.assertEqual(row["source_value"], 50)
            self.assertEqual(row["missing_reason"], "confidential")
            self.assertEqual(row["source_attributes"]["T3_TipoDato"], "Provisional")

    def test_invalid_values_units_and_population_rejected(self):
        for unit, values in [("Personas", [-1, True, "..", float("nan"), float("inf")]),
                             ("Porcentaje", [-1, 100.1])]:
            for value in values:
                source = copy.deepcopy(self.source)
                series = next(s for s in source if s["T3_Unidad"] == unit)
                next(p for p in series["Data"] if p["Anyo"] == 2017)["Valor"] = value
                with self.subTest(unit=unit, value=value), self.assertRaises(DataValidationError):
                    prepare_data(source, self.manifest)
        for field, value in [("T3_Unidad", "Porcentaje"), ("T3_Escala", " ")]:
            source = copy.deepcopy(self.source)
            source[0][field] = value
            with self.assertRaises(DataValidationError):
                prepare_data(source, self.manifest)
        source = copy.deepcopy(self.source)
        next(m for m in source[0]["MetaData"] if m["T3_Variable"] == "SITUACIÓN PROFESIONAL")["Id"] = 21332
        with self.assertRaisesRegex(DataValidationError, "Expected employees"):
            prepare_data(source, self.manifest)

    def test_wrong_source_categories_and_duplicate_combinations_rejected(self):
        with self.assertRaises(DataValidationError):
            prepare_data(self.source, {**self.manifest, "table_id": "66043"})
        for variable in ["Tipo de contrato o relación laboral", "Tipo de dato"]:
            source = copy.deepcopy(self.source)
            next(m for m in source[0]["MetaData"] if m["T3_Variable"] == variable)["Id"] = 999
            with self.assertRaises(DataValidationError):
                prepare_data(source, self.manifest)
        source = copy.deepcopy(self.source)
        source[2]["MetaData"] = source[0]["MetaData"]
        with self.assertRaisesRegex(DataValidationError, "Duplicate territory"):
            prepare_data(source, self.manifest)

    def test_missing_or_duplicate_years_rejected(self):
        source = copy.deepcopy(self.source)
        source[0]["Data"] = [p for p in source[0]["Data"] if p["Anyo"] != 2017]
        with self.assertRaisesRegex(DataValidationError, "Missing annual"):
            prepare_data(source, self.manifest)
        source = copy.deepcopy(self.source)
        source[0]["Data"].append(next(p for p in source[0]["Data"] if p["Anyo"] == 2017))
        with self.assertRaisesRegex(DataValidationError, "Duplicate observation"):
            prepare_data(source, self.manifest)


if __name__ == "__main__":
    unittest.main()
