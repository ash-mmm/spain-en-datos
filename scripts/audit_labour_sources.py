"""Audit saved sources without network access or data preparation."""

import argparse
from collections import Counter, defaultdict
import json

from scripts.labour_data import ROOT, load_catalogue, load_raw


def audit_source(source, manifest):
    dimensions = defaultdict(dict)
    points, missing_examples = [], []
    duplicate_observations = 0
    series_years = []
    for series in source:
        for category in series["MetaData"]:
            dimensions[category["T3_Variable"]][category["Id"]] = category
        keys = [(point["Anyo"], point["T3_Periodo"]) for point in series["Data"]]
        duplicate_observations += len(keys) - len(set(keys))
        series_years.append(set(point["Anyo"] for point in series["Data"]))
        for point in series["Data"]:
            points.append(point)
            if ("Valor" not in point or point["Valor"] is None) and len(missing_examples) < 3:
                missing_examples.append({"series_id": series["COD"], **point})
    years = sorted(set.union(*series_years))
    selected = [point for point in points if 2017 <= point["Anyo"] <= 2025]
    metadata_keys = [tuple(sorted((item["T3_Variable"], item["Id"]) for item in series["MetaData"]))
                     for series in source]

    def missing_counts(records):
        return {
            "null": sum("Valor" in point and point["Valor"] is None for point in records),
            "absent_field": sum("Valor" not in point for point in records),
            "nonnumeric": sum("Valor" in point and point["Valor"] is not None and
                              type(point["Valor"]) not in (int, float) for point in records),
            "confidential_flag": sum(point.get("Secreto") is True for point in records),
            "negative_values": sum(type(point.get("Valor")) in (int, float) and point["Valor"] < 0
                                   for point in records),
        }

    return {
        "source": manifest,
        "series": len(source), "observations": len(points), "years": years,
        "observations_2017_2025": len(selected),
        "unavailable_target_years": sorted(set(range(2017, 2026)) - set(years)),
        "series_with_incomplete_year_coverage": sum(value != set(years) for value in series_years),
        "duplicate_series_categories": len(metadata_keys) - len(set(metadata_keys)),
        "duplicate_series_year_period": duplicate_observations,
        "unit_scale_pairs": [list(pair) for pair in sorted({(s["T3_Unidad"], s["T3_Escala"]) for s in source})],
        "periods": dict(sorted(Counter(point["T3_Periodo"] for point in points).items())),
        "statuses": dict(sorted(Counter(str(point.get("T3_TipoDato")) for point in points).items())),
        "missing_all_years": missing_counts(points), "missing_2017_2025": missing_counts(selected),
        "missing_examples": missing_examples,
        "fields": {
            "series": sorted({field for series in source for field in series}),
            "categories": sorted({field for series in source for item in series["MetaData"] for field in item}),
            "observations": sorted({field for point in points for field in point}),
        },
        "dimensions": {name: [categories[key] for key in sorted(categories)]
                       for name, categories in sorted(dimensions.items())},
    }


def audit_catalogue():
    return {entry["table_id"]: audit_source(*load_raw(entry)) for entry in load_catalogue()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Explicitly update the saved audit report")
    args = parser.parse_args()
    result = audit_catalogue()
    content = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if args.write:
        path = ROOT / "data/labour-source-audit.json"
        path.write_text(content, encoding="utf-8")
        print(f"Wrote {path.relative_to(ROOT)}")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
