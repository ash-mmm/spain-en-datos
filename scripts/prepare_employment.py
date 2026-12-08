"""Prepare/check saved INE 66031 annual employment rates; never accesses the network."""

import argparse
import json

from scripts.labour_data import ROOT, load_catalogue, load_raw
from scripts.prepare_epa import encode_json, prepare_data as prepare_rates, require, summary

OUTPUT = ROOT / "data/processed/epa-employment-annual.json"


def load_snapshot():
    entry = next(entry for entry in load_catalogue() if entry["table_id"] == "66031")
    return load_raw(entry)


def prepare_data(source, manifest):
    return prepare_rates(source, manifest, indicator="employment")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "check"])
    args = parser.parse_args()
    dataset = prepare_data(*load_snapshot())
    content = encode_json(dataset)
    if args.command == "prepare":
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_bytes(content)
        print(f"Prepared {OUTPUT.relative_to(ROOT)}")
    else:
        require(OUTPUT.read_bytes() == content,
                "Prepared employment export differs from the validated snapshot")
        print("Checksum, data validation and byte-for-byte export comparison passed.")
    print(json.dumps(summary(dataset), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
