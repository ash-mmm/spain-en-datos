"""Check inspection views against the saved source, never against live INE data."""

import copy
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.audit_labour_sources import audit_catalogue
from scripts.labour_data import (
    ROOT, load_catalogue, load_prepared, load_raw, prepared_frames, raw_frames,
)
from scripts.run_notebook import OFFLINE_GUARD


class LabourInspectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_catalogue()
        cls.sources = {entry["table_id"]: load_raw(entry)[0] for entry in cls.entries}

    def test_catalogue_and_saved_audit_match_all_nine_sources(self):
        self.assertEqual([entry["table_id"] for entry in self.entries],
                         ["66055", "66031", "66029", "66023", "66043",
                          "28191", "66050", "66060", "66041"])
        saved = json.loads((ROOT / "data/labour-source-audit.json").read_text())
        self.assertEqual(audit_catalogue(), saved)
        for report in saved.values():
            self.assertEqual(report["duplicate_series_categories"], 0)
            self.assertEqual(report["duplicate_series_year_period"], 0)
            self.assertEqual(report["series_with_incomplete_year_coverage"], 0)

    def test_all_frames_preserve_raw_records_and_preview_identifiers(self):
        for table_id, source in self.sources.items():
            with self.subTest(table=table_id):
                original = copy.deepcopy(source)
                frames = raw_frames(source)
                expected = {
                    "Series": [{k: v for k, v in series.items() if k not in ("Data", "MetaData")}
                               for series in source],
                    "Categorías": [dict(series_id=s["COD"], **category)
                                   for s in source for category in s["MetaData"]],
                    "Observaciones": [dict(series_id=s["COD"], **point)
                                      for s in source for point in s["Data"]],
                }
                for name, frame in frames.items():
                    self.assertEqual(set(frame.columns), set().union(*(row.keys() for row in expected[name])))
                    self.assertEqual(frame.to_dict("records"), expected[name])
                    self.assertEqual(frame.head(10).to_dict("records"), expected[name][:10])
                # Join a displayed observation back to the unmodified series metadata.
                observation = frames["Observaciones"].head(10).iloc[0].to_dict()
                series = next(s for s in source if s["COD"] == observation.pop("series_id"))
                self.assertEqual(observation, series["Data"][0])
                categories = frames["Categorías"]
                matched = categories[categories["series_id"] == series["COD"]].drop(columns="series_id")
                self.assertEqual(matched.to_dict("records"), series["MetaData"])
                self.assertEqual(source, original)

    def test_nulls_and_zero_remain_distinct(self):
        for source in self.sources.values():
            raw_values = [point["Valor"] for series in source for point in series["Data"]]
            values = raw_frames(source)["Observaciones"]["Valor"].tolist()
            self.assertEqual(values, raw_values)
            self.assertEqual(sum(v is None for v in values), sum(v is None for v in raw_values))
        example = copy.deepcopy(self.sources["66055"][:1])
        example[0]["Data"][0]["Valor"] = None
        example[0]["Data"][1]["Valor"] = 0
        self.assertEqual(raw_frames(example)["Observaciones"]["Valor"].tolist()[:2], [None, 0])

    def test_prepared_preview_uses_actual_website_export(self):
        entry = self.entries[0]
        source = json.loads((ROOT / entry["prepared_path"]).read_text())
        self.assertEqual(load_prepared(entry), source)
        frames = prepared_frames(source)
        expected = {"Fuente": [source["source"]], "Indicador": [source["indicator"]],
                    **{f"Categorías: {key}": value for key, value in source["dimensions"].items()},
                    "Observaciones": source["observations"]}
        for label, records in expected.items():
            self.assertEqual(frames[label].to_dict("records"), records)
            self.assertEqual(frames[label].head(10).to_dict("records"), records[:10])
        self.assertEqual(len(source["observations"]), 3780)
        for entry in self.entries[1:]:
            if entry["prepared_path"] is None:
                self.assertIsNone(load_prepared(entry))
            else:
                self.assertEqual(load_prepared(entry), json.loads((ROOT / entry["prepared_path"]).read_text()))

    def test_missing_configured_files_and_corrupted_snapshots_fail(self):
        entry = self.entries[0]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(FileNotFoundError):
                load_prepared(entry, root)
            with self.assertRaises(FileNotFoundError):
                load_raw(entry, root)
            for field in ("raw_path", "manifest_path"):
                target = root / entry[field]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / entry[field]).read_bytes())
            raw = root / entry["raw_path"]
            raw.write_bytes(raw.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "checksum/size"):
                load_raw(entry, root)

    def test_readers_need_no_network_and_refresh_missing_skips_existing(self):
        from scripts import fetch_labour_sources

        with patch.object(socket, "getaddrinfo", side_effect=AssertionError("Network forbidden")), \
                patch.object(fetch_labour_sources, "urlopen", side_effect=AssertionError("Download forbidden")), \
                patch.object(sys, "argv", ["fetch_labour_sources", "--missing"]), patch("builtins.print"):
            for entry in load_catalogue():
                raw_frames(load_raw(entry)[0])
                load_prepared(entry)
            fetch_labour_sources.main()

    def test_offline_guard_blocks_python_network_requests(self):
        code = OFFLINE_GUARD + '\nimport socket\nsocket.getaddrinfo("www.ine.es", 443)'
        result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Notebook execution is offline", result.stderr)


if __name__ == "__main__":
    unittest.main()
