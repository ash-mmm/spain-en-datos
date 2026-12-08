"""Search export checks against the saved official source; no notebook execution."""

import copy
import unittest

from scripts.prepare_job_search import OUTPUT, load_snapshot, prepare_data, summary, TOTAL_SEARCH_ID
from scripts.prepare_epa import DataValidationError, encode_json


class SearchPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.manifest = load_snapshot()
        cls.prepared = prepare_data(cls.source, cls.manifest)

    def test_grid_coverage_missing_values_and_saved_export(self):
        report = summary(self.prepared)
        self.assertEqual(report["series"], 480)
        self.assertEqual(report["observations"], 4320)
        self.assertEqual(report["years"], list(range(2017, 2026)))
        self.assertEqual(report["categories"], {"territory": 20, "sex": 3, "search": 8})
        self.assertEqual(report["missing_counts"], 1)
        self.assertEqual(self.prepared["indicator"]["id"], "epa-unemployed-by-search-duration")
        self.assertEqual(self.prepared["source"], self.manifest)
        self.assertEqual(self.prepared["indicator"]["unit"], "miles de personas")
        totals = [row for row in self.prepared["observations"] if row["search_id"] == TOTAL_SEARCH_ID]
        self.assertEqual(len(totals), 540)
        self.assertNotIn("age", self.prepared["dimensions"])
        self.assertTrue(any(row["unemployed_thousands"] > 100 for row in totals))
        self.assertEqual(encode_json(self.prepared), OUTPUT.read_bytes())

    def test_every_value_status_and_category_matches_the_raw_source(self):
        series = {item["COD"]: item for item in self.source}
        points = {(item["COD"], point["Anyo"]): point
                  for item in self.source for point in item["Data"]}
        for row in self.prepared["observations"]:
            point = points[row["series_id"], row["year"]]
            self.assertEqual(row["unemployed_thousands"], point["Valor"])
            self.assertEqual(row["source_value"], point["Valor"])
            self.assertEqual(row["missing_reason"], "source_null" if point["Valor"] is None else None)
            self.assertEqual(row["source_attributes"],
                             {key: value for key, value in point.items() if key not in {"Valor", "Anyo"}})
            metadata = series[row["series_id"]]["MetaData"]
            for dimension in ("territory", "sex", "search"):
                category = next(c for c in self.prepared["dimensions"][dimension]
                                if c["id"] == row[f"{dimension}_id"])
                original = next(m for m in metadata if m["Id"] == category["id"])
                self.assertEqual(category, {"id": original["Id"], "label": original["Nombre"],
                                            "code": original["Codigo"], "source_variable": original["T3_Variable"]})

    def test_repeated_preparation_is_identical_and_order_independent(self):
        reordered = copy.deepcopy(self.source)
        reordered.reverse()
        for series in reordered:
            series["Data"].reverse()
            series["MetaData"].reverse()
        self.assertEqual(encode_json(prepare_data(reordered, self.manifest)), OUTPUT.read_bytes())
        self.assertEqual(encode_json(prepare_data(self.source, self.manifest)), OUTPUT.read_bytes())

    def test_wrong_table_or_measure_is_rejected(self):
        with self.assertRaisesRegex(DataValidationError, "Unexpected table"):
            prepare_data(self.source, {**self.manifest, "table_id": "66055"})
        wrong_measure = copy.deepcopy(self.source)
        metric = next(m for m in wrong_measure[0]["MetaData"] if m["T3_Variable"] == "Tipo de dato")
        metric["Id"] = 283910
        with self.assertRaisesRegex(DataValidationError, "Unexpected measure"):
            prepare_data(wrong_measure, self.manifest)

    def test_missing_observation_is_rejected_instead_of_filling_a_year(self):
        missing = copy.deepcopy(self.source)
        missing[0]["Data"] = [point for point in missing[0]["Data"] if point["Anyo"] != 2017]
        with self.assertRaisesRegex(DataValidationError, "Missing annual observations"):
            prepare_data(missing, self.manifest)

    def test_future_missing_values_and_zero_remain_distinct(self):
        source = copy.deepcopy(self.source)
        point = next(point for point in source[0]["Data"] if point["Anyo"] == 2017)
        for value, reason in [(None, "source_null"), (0, None)]:
            point["Valor"] = value
            row = next(row for row in prepare_data(source, self.manifest)["observations"]
                       if row["series_id"] == source[0]["COD"] and row["year"] == 2017)
            self.assertEqual(row["unemployed_thousands"], value)
            self.assertEqual(row["missing_reason"], reason)

    def test_invalid_counts_units_categories_and_duplicates_are_rejected(self):
        for value in [-1, True, "..", float("nan"), float("inf")]:
            source = copy.deepcopy(self.source)
            next(point for point in source[0]["Data"] if point["Anyo"] == 2017)["Valor"] = value
            with self.subTest(value=value), self.assertRaises(DataValidationError):
                prepare_data(source, self.manifest)
        for field, value in [("T3_Unidad", "Tasas"), ("T3_Escala", " ")]:
            source = copy.deepcopy(self.source)
            source[0][field] = value
            with self.assertRaises(DataValidationError):
                prepare_data(source, self.manifest)
        source = copy.deepcopy(self.source)
        source[1]["MetaData"] = source[0]["MetaData"]
        with self.assertRaisesRegex(DataValidationError, "Duplicate territory"):
            prepare_data(source, self.manifest)
        source = copy.deepcopy(self.source)
        next(item for item in source[1]["MetaData"] if item["T3_Variable"] == "Tiempo de búsqueda de empleo")["Id"] = 999
        with self.assertRaisesRegex(DataValidationError, "Unexpected search"):
            prepare_data(source, self.manifest)
        source = copy.deepcopy(self.source)
        source[0]["Data"].append(next(point for point in source[0]["Data"] if point["Anyo"] == 2017))
        with self.assertRaisesRegex(DataValidationError, "Duplicate observation"):
            prepare_data(source, self.manifest)

    def test_missing_field_and_source_flags_are_preserved(self):
        source = copy.deepcopy(self.source)
        point = next(point for point in source[0]["Data"] if point["Anyo"] == 2017)
        del point["Valor"]
        def selected():
            return next(row for row in prepare_data(source, self.manifest)["observations"]
                        if row["series_id"] == source[0]["COD"] and row["year"] == 2017)
        self.assertEqual(selected()["missing_reason"], "source_field_absent")
        point.update(Valor=1000, Secreto=True, T3_TipoDato="Provisional")
        row = selected()
        self.assertIsNone(row["unemployed_thousands"])
        self.assertEqual(row["source_value"], 1000)
        self.assertEqual(row["missing_reason"], "confidential")
        self.assertEqual(row["source_attributes"]["T3_TipoDato"], "Provisional")

    def test_known_missing_observation_and_unemployment_population(self):
        missing = [r for r in self.prepared["observations"] if r["unemployed_thousands"] is None]
        self.assertEqual(len(missing), 1)
        row = missing[0]
        self.assertEqual((row["territory_id"], row["sex_id"], row["search_id"], row["year"]),
                         (8995, 453, 10777, 2025))
        self.assertEqual(row["missing_reason"], "source_null")
        source = copy.deepcopy(self.source)
        next(m for m in source[0]["MetaData"] if m["T3_Variable"] == "RELACIÓN CON LA ACTIVIDAD ")["Id"] = 21332
        with self.assertRaisesRegex(DataValidationError, "Expected unemployed"):
            prepare_data(source, self.manifest)


if __name__ == "__main__":
    unittest.main()
