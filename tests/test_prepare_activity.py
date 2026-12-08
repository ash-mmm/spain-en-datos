"""Activity export checks against the saved official source; no notebook execution."""

import copy
import unittest

from scripts.prepare_activity import OUTPUT, load_snapshot, prepare_data
from scripts.prepare_epa import DataValidationError, encode_json, summary


class ActivityPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.manifest = load_snapshot()
        cls.prepared = prepare_data(cls.source, cls.manifest)

    def test_grid_coverage_missing_values_and_saved_export(self):
        report = summary(self.prepared)
        self.assertEqual(report["series"], 420)
        self.assertEqual(report["observations"], 3780)
        self.assertEqual(report["years"], list(range(2017, 2026)))
        self.assertEqual(report["categories"], {"territory": 20, "sex": 3, "age": 7})
        self.assertEqual(report["missing_rates"], 0)
        self.assertEqual(self.prepared["indicator"]["id"], 283908)
        self.assertEqual(self.prepared["source"], self.manifest)
        self.assertEqual(encode_json(self.prepared), OUTPUT.read_bytes())

    def test_every_value_status_and_category_matches_the_raw_source(self):
        series = {item["COD"]: item for item in self.source}
        points = {(item["COD"], point["Anyo"]): point
                  for item in self.source for point in item["Data"]}
        for row in self.prepared["observations"]:
            point = points[row["series_id"], row["year"]]
            self.assertEqual(row["rate"], point["Valor"])
            self.assertEqual(row["source_value"], point["Valor"])
            self.assertEqual(row["missing_reason"], "source_null" if point["Valor"] is None else None)
            self.assertEqual(row["source_attributes"],
                             {key: value for key, value in point.items() if key not in {"Valor", "Anyo"}})
            metadata = series[row["series_id"]]["MetaData"]
            for dimension in ("territory", "sex", "age"):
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
            self.assertEqual(row["rate"], value)
            self.assertEqual(row["missing_reason"], reason)


if __name__ == "__main__":
    unittest.main()
