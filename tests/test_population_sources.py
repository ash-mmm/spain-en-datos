"""Focused offline checks for population snapshots and the source audit."""

from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from scripts.audit_population_sources import (
    OUTPUT, audited_catalogue, build_audit, encode, number, population_share,
    read_px, signed_number, single_age_labels, value,
)
from scripts.fetch_population_sources import CATALOGUE, catalogue
from scripts.fetch_crime_sources import ROOT, read_resource


class PopulationSourcesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = catalogue()
        cls.resources = {r["id"]: r for r in cls.config["resources"]}
        cls.before = {r["path"]: hashlib.sha256((ROOT / r["path"]).read_bytes()).hexdigest()
                      for r in cls.resources.values()}
        with patch("socket.socket", side_effect=AssertionError("Network forbidden")):
            cls.report = build_audit()

    def test_snapshots_provenance_and_existing_sources_are_reused(self):
        self.assertEqual(len(self.report["datasets"]), 30)
        self.assertEqual(len(self.report["resources"]), 35)
        for key, resource in self.resources.items():
            raw, manifest = read_resource(resource)
            self.assertEqual(hashlib.sha256(raw).hexdigest(), self.before[resource["path"]])
            self.assertEqual(manifest, self.report["resources"][key])
        for n in (56940, 56938):
            self.assertTrue(self.resources[f"ine-{n}"]["reused"])
            self.assertEqual(self.resources[f"ine-{n}"]["path"], f"data/raw/ine-{n}/source.px")
        resource = self.resources["ine-1414"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for key in ("path", "manifest_path"):
                target = root / resource[key]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / resource[key]).read_bytes())
            (root / resource["path"]).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Provenance"):
                read_resource(resource, root)

    def test_audit_and_catalogue_are_reproducible_without_writing_inputs(self):
        self.assertEqual(encode(self.report), OUTPUT.read_text(encoding="utf-8"))
        self.assertEqual(encode(audited_catalogue(self.report)), CATALOGUE.read_text(encoding="utf-8"))
        self.assertTrue(all(d["prepared_path"] is None or (ROOT / d["prepared_path"]).is_file() for d in self.config["datasets"]))

    def test_samples_against_original_headers_and_data_without_cube_reader(self):
        # Independent spot check: derive row-major offsets from the original PX
        # declarations, compare tokens and original IDs, rather than trust the
        # reader's Cube.at() to validate itself.
        for key, audit in self.report["datasets"].items():
            raw, _ = read_resource(self.resources[key])
            encoding = re.search(rb'CODEPAGE="([^"]+)"', raw)[1].decode("ascii")
            header, data = raw.decode(encoding).split("DATA=", 1)
            tokens = data.strip().removesuffix(";").split()
            axes = re.findall(r'"([^"]+)"', re.search(r'STUB=(.*?);', header, re.S)[1])
            axes += re.findall(r'"([^"]+)"', re.search(r'HEADING=(.*?);', header, re.S)[1])
            labels, codes = {}, {}
            for axis in axes:
                for prefix, mapping in [("VALUES", labels), ("CODES", codes)]:
                    match = re.search(re.escape(f'{prefix}("{axis}")') + r'=((?:"[^"]*"|[^";])*);', header, re.S)
                    mapping[axis] = re.findall(r'"([^"]*)"', match[1]) if match else []
            self.assertEqual(len(tokens), math.prod(len(v) for v in labels.values()))
            self.assertEqual(audit["units"], re.search(r'UNITS=(.*?);', header, re.S)[1].strip())
            for sample in audit["samples"]:
                offset = 0
                for axis in axes:
                    category = sample["coordinates"][axis]
                    index = labels[axis].index(category["label"])
                    offset = offset * len(labels[axis]) + index
                    if codes[axis] and set(codes[axis]) != {"null"}:
                        self.assertEqual(category["code"], codes[axis][index])
                    else:
                        self.assertIsNone(category["code"])
                self.assertEqual(offset, sample["flat_index"])
                self.assertEqual(tokens[offset].strip('"'), sample["source_token"])
                self.assertEqual(signed_number(tokens[offset].strip('"')), Decimal(sample["value"]))

    def test_coverage_and_missing_conventions_are_preserved(self):
        data = self.report["datasets"]
        self.assertEqual(data["ine-56940"]["target_annual_observations"], 55620)
        self.assertEqual(data["ine-56940"]["target_missing_tokens"], {})
        self.assertEqual(data["ine-68521"]["target_annual_years"], list(range(2021, 2026)))
        self.assertEqual(data["ine-69691"]["target_annual_years"], list(range(2021, 2025)))
        self.assertEqual(data["ine-6567"]["target_annual_years"], list(range(2017, 2025)))
        self.assertEqual(data["ine-15798"]["target_annual_years"], list(range(2017, 2026)))
        for key, expected in [("ine-56942", 21600), ("ine-56943", 21600),
                              ("ine-15798", 2386), ("ine-6567", 2016), ("ine-24369", 285)]:
            self.assertEqual(data[key]["target_missing_tokens"], {"..": expected})
        self.assertIsNone(signed_number(".."))
        self.assertEqual(signed_number("0"), 0)
        self.assertEqual(signed_number("-1"), -1)
        for token in ("NaN", "Infinity", "unexpected"):
            with self.assertRaises(ValueError):
                signed_number(token)
        with self.assertRaises(ValueError):
            number("-1")  # Crime counts remain nonnegative by default.

    def test_disjoint_ages_and_supported_filter_combinations(self):
        raw, _ = read_resource(self.resources["ine-56940"])
        cube = read_px(raw)
        self.assertNotIn("85 y más años", single_age_labels(cube))
        self.assertEqual(len(single_age_labels(cube)), 101)
        self.assertEqual(value(cube, 2025), 49128297)
        self.assertEqual(value(cube, 2017, **{"Comunidades y ciudades autónomas": "05 Canarias"}), 2115233)
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            value(cube, 2025, Nacionalidad="Española")
        self.assertNotIn("Sexo", self.report["datasets"]["ine-69693"]["compatible_dimensions"])
        self.assertNotIn("Nacionalidad", self.report["datasets"]["ine-15082"]["compatible_dimensions"])

    def test_denominators_and_country_partitions(self):
        self.assertEqual(population_share(Decimal(25), Decimal(100)), 25)
        self.assertIsNone(population_share(None, Decimal(100)))
        self.assertIsNone(population_share(Decimal(0), Decimal(0)))
        with self.assertRaises(ValueError):
            population_share(Decimal(101), Decimal(100))
        for check in self.report["checks"]["population_shares"]:
            self.assertEqual(check["matched_denominators"], 10800)
        for check in self.report["checks"]["census_comparison"]:
            self.assertEqual(check["country_partitions_checked"], 300)
            self.assertTrue(all(row["difference"] == "0" for row in check["national_totals"]))

    def test_migration_break_and_balance_arithmetic(self):
        checks = self.report["checks"]
        self.assertEqual(checks["external_balance_checks"], {"em": 18000, "emcr": 14400})
        overlap = checks["migration_overlap_2021"]
        self.assertEqual(Decimal(overlap["old_em"]["balance"]), 148070)
        self.assertEqual(Decimal(overlap["new_emcr"]["balance"]), 191094)
        self.assertNotEqual(overlap["old_em"]["immigration"], overlap["new_emcr"]["immigration"])
        self.assertEqual([x["region_sex_year_balances_checked"] for x in checks["internal_migration"]], [285, 228])

    def test_resident_events_exclude_abroad_and_reconcile(self):
        row = self.report["checks"]["resident_mnp"][-1]
        self.assertEqual(row["year"], 2024)
        self.assertEqual(Decimal(row["births"]), 317255)
        self.assertEqual(Decimal(row["deaths"]), 433311)
        self.assertEqual(Decimal(row["natural_change"]), -116056)
        self.assertEqual(self.report["checks"]["nationality_acquisition_mode_checks"], 540)


if __name__ == "__main__":
    unittest.main()
