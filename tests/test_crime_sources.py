"""Feature checks for the crime source audit; no notebook or website execution."""

from decimal import Decimal
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.audit_crime_sources import build_audit, crosscheck_csv, encode, OUTPUT
from scripts.crime_data import load_sources, number, read_px, territorial_rate
from scripts.fetch_crime_sources import ROOT, read_resource


class CrimeSourcesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config, cls.resources, cls.sources = load_sources()

    def test_all_snapshots_and_metadata_have_valid_provenance(self):
        for resource in self.resources.values():
            raw, manifest = read_resource(resource)
            self.assertEqual(hashlib.sha256(raw).hexdigest(), manifest["sha256"])
        resource = self.resources["interior-01001"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for key in ("path", "manifest_path"):
                path = root / resource[key]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / resource[key]).read_bytes())
            (root / resource["path"]).write_bytes(b"corrupted")
            with self.assertRaisesRegex(ValueError, "Provenance"):
                read_resource(resource, root)
        self.assertTrue(all(e["prepared_path"] and (ROOT / e["prepared_path"]).is_file() for e in self.config["datasets"]))

    def test_independent_csv_exports_match_every_value_and_category(self):
        checked = 0
        for entry in self.config["datasets"]:
            if "crosscheck_resource_id" in entry:
                raw, _ = read_resource(self.resources[entry["crosscheck_resource_id"]])
                checked += crosscheck_csv(self.sources[entry["id"]][0], raw)
        self.assertEqual(checked, 33727)

    def test_police_axis_order_and_original_codes_against_snapshot_samples(self):
        # These literal values are read directly from the saved DATA blocks.
        known = self.sources["interior-01001"][0]
        self.assertEqual(known.at(**{"Comunidades autónomas": "TOTAL NACIONAL", "Tipología penal": "1.1.1.-Homicidios dolosos/asesinatos consumados", "periodo": "2017"}), "307.0")
        investigations = self.sources["interior-03009"][0]
        self.assertEqual(investigations.at(**{"Comunidades autónomas": "TOTAL NACIONAL", "Tipología penal": "1. CONTRA LAS PERSONAS", "Grupo de edad": "14-17 años", "Sexo": "Masculino", "periodo": "2025"}), "4938.0")
        self.assertEqual(investigations.at(**{"Comunidades autónomas": "TOTAL NACIONAL", "Tipología penal": "1. CONTRA LAS PERSONAS", "Grupo de edad": "14-17 años", "Sexo": "Femenino", "periodo": "2017"}), "952.0")
        victims = self.sources["interior-04001"][0]
        self.assertEqual(victims.at(**{"Comunidad autónoma": "TOTAL NACIONAL", "Tipología penal": "1. CONTRA LAS PERSONAS", "Grupo de edad": "0-13 años", "Sexo": "Masculino", "periodo": "2025"}), "4877.0")
        self.assertEqual(victims.at(**{"Comunidad autónoma": "TOTAL NACIONAL", "Tipología penal": "1. CONTRA LAS PERSONAS", "Grupo de edad": "14-17 años", "Sexo": "Femenino", "periodo": "2024"}), "6124.0")
        self.assertEqual(known.dimensions["Comunidades autónomas"][5], {"code": "CA05", "label": "CANARIAS"})
        self.assertIsNone(known.dimensions["Tipología penal"][0]["code"])

    def test_population_dates_values_and_rate_arithmetic(self):
        population = self.sources["ine-56940"][0]
        selection = {"Edad simple": "Todas las edades", "Comunidades y ciudades autónomas": "Total Nacional", "Sexo": "Total", "Periodo": "1 de enero de 2017"}
        self.assertEqual(number(population.at(**selection)), Decimal(46497393))
        selection.update({"Comunidades y ciudades autónomas": "05 Canarias", "Periodo": "1 de enero de 2025"})
        self.assertEqual(number(population.at(**selection)), Decimal(2258866))
        self.assertEqual(territorial_rate("110152.0", population.at(**selection)), Decimal(110152) * 100000 / 2258866)
        selection["Periodo"] = "1 de julio de 2025"
        with self.assertRaises(ValueError):
            population.at(**selection)
        self.assertIsNone(territorial_rate("..", "100"))
        self.assertIsNone(territorial_rate("100", ".."))
        self.assertEqual(territorial_rate("0", "100"), 0)
        with self.assertRaises(ValueError):
            territorial_rate("10", "0")

    def test_missing_values_and_unavailable_filter_combinations(self):
        nationality = self.sources["ine-26014"][0]
        selection = {"Tipo de Delito": "A Delitos", "Nacionalidad": "País de la UE28 sin España", "Periodo": "2025"}
        self.assertEqual(nationality.at(**selection), "..")
        self.assertIsNone(number(nationality.at(**selection)))
        selection["Periodo"] = "2017"
        self.assertEqual(number(nationality.at(**selection)), 30470)
        with self.assertRaises(ValueError):
            nationality.at(**selection, Sexo="Hombres")
        for token in ("unknown", "NaN", "Infinity", "-1"):
            with self.assertRaises(ValueError):
                number(token)

    def test_reader_rejects_duplicate_categories_and_incomplete_grids(self):
        raw, _ = read_resource(self.resources["interior-01001"])
        with self.assertRaises(ValueError):
            read_px(raw.replace(b'"CA01"', b'"CA00"'))
        with self.assertRaises(ValueError):
            read_px(raw.replace(b'DATA=246308.0 ', b'DATA='))
        with self.assertRaises(ValueError):
            read_px(raw + b'CELLNOTE("x")="needs support";')

    def test_audit_is_offline_reproducible_and_retains_release_gates(self):
        before = {r["path"]: hashlib.sha256((ROOT / r["path"]).read_bytes()).hexdigest() for r in self.resources.values()}
        with patch("socket.socket", side_effect=AssertionError("Network forbidden")):
            report = build_audit()
        self.assertEqual(encode(report), OUTPUT.read_text(encoding="utf-8"))
        expected = {
            "interior-01001": (15488, 8712, 0), "interior-03009": (253440, 142560, 0),
            "interior-04001": (495616, 278784, 0), "ine-25998": (2379, 1647, 6),
            "ine-26013": (7930, 5490, 20), "ine-26014": (7930, 5490, 1114),
            "ine-56940": (1341060, 203940, 49440),
        }
        for key, (rows, selected, missing) in expected.items():
            audit = report["datasets"][key]
            self.assertEqual((audit["observations"], audit["observations_2017_2025"], sum(audit["missing_tokens_2017_2025"].values())), (rows, selected, missing))
            self.assertEqual(audit["duplicate_coordinates"], 0)
            self.assertEqual(audit["unavailable_target_years"], [])
        rates = report["territorial_rates"]
        self.assertEqual(rates["validated_territory_years"], 180)
        row = rates["national_reconciliation"][0]
        self.assertEqual(number(row["published_national"]), 2045784)
        self.assertEqual(number(row["sum_19_territories"]), 2024240)
        self.assertEqual(number(row["abroad"]), 21544)
        self.assertEqual(report["publication_gates"][0]["status"], "unresolved")
        hierarchy = report["datasets"]["interior-01001"]["offence_hierarchy"]
        fraud = next(c for c in hierarchy if c["label"] == "5.5.1.-Estafas informáticas")
        self.assertEqual(fraud["parent_label"], "5.5.-Estafas")
        after = {r["path"]: hashlib.sha256((ROOT / r["path"]).read_bytes()).hexdigest() for r in self.resources.values()}
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
