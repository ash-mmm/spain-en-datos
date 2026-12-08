"""Reproducible offline source audit, not a website export or a source refresh."""

import argparse
from collections import Counter
import csv
from decimal import Decimal
import io
import json
import re

from scripts.crime_data import load_sources, number, require, territorial_rate
from scripts.fetch_crime_sources import ROOT, read_resource

OUTPUT = ROOT / "data/crime-source-audit.json"
YEARS = set(range(2017, 2026))


def crosscheck_csv(cube, raw):
    """Independent row-oriented export checks dense cube order and labels.

    INE's CSV splits offence hierarchies across four columns. The last populated
    level is the category selected by the corresponding PC-Axis coordinate.
    """
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";")
    count = 0
    for record, (coordinates, token) in zip(reader, cube.records(), strict=True):
        for dimension, category in coordinates.items():
            if dimension == "Tipo de Delito":
                levels = [record[f"Tipo de Delito: Nivel {i}"] for i in range(1, 5)]
                label = next(value for value in reversed(levels) if value)
            else:
                label = record[dimension]
            require(label == category["label"], f"CSV category mismatch: {dimension}")
        value = record["Total"]
        csv_value = None if value in {"", "..", ".", "..."} else Decimal(value.replace(".", "").replace(",", "."))
        require(csv_value == number(token), "CSV/PC-Axis value mismatch")
        count += 1
    return count


def hierarchy(cube):
    dimension = next((d for d in cube.dimensions if d in {"Tipología penal", "Tipo de Delito"}), None)
    if dimension is None:
        return []
    labels = [item["label"] for item in cube.dimensions[dimension]]
    root = "TOTAL INFRACCIONES PENALES" if dimension == "Tipología penal" else "A Delitos"
    codes = {}
    for label in labels:
        match = re.match(r"^(\d+(?:\.\d+)*)", label)
        if match:
            codes[match[1]] = label
    result = []
    for label in labels:
        match = re.match(r"^(\d+(?:\.\d+)*)", label)
        code = match[1] if match else None
        parent_code = code.rpartition(".")[0] if code else ""
        parent = codes.get(parent_code, root) if label != root else None
        result.append({"label": label, "classification_prefix": code, "parent_label": parent})
    return result


def audit_cube(cube, manifest):
    period = next(d for d in cube.dimensions if d.lower() == "periodo")
    years = sorted({int(re.search(r"\d{4}$", c["label"])[0]) for c in cube.dimensions[period]})
    missing, selected_missing = Counter(), Counter()
    by_year, target = Counter(), 0
    examples = []
    for coordinates, token in cube.records():
        year = int(re.search(r"\d{4}$", coordinates[period]["label"])[0])
        by_year[year] += 1
        selected = year in YEARS
        target += selected
        if number(token) is None:
            missing[token] += 1
            if selected:
                selected_missing[token] += 1
            if len(examples) < 3:
                examples.append({"coordinates": coordinates, "source_token": token})
    first = next(cube.records())
    return {
        "source": manifest, "encoding": cube.encoding, "metadata": cube.metadata,
        "dimensions": cube.dimensions, "years": years,
        "observations": len(cube.tokens), "observations_2017_2025": target,
        "observations_per_year": dict(sorted(by_year.items())),
        "unavailable_target_years": sorted(YEARS - set(years)),
        "missing_tokens_all": dict(missing), "missing_tokens_2017_2025": dict(selected_missing),
        "missing_examples": examples,
        "first_observation": {"coordinates": first[0], "source_token": first[1]},
        "duplicate_coordinates": 0,  # Unique axes + exact dense-grid length verified by reader.
        "offence_hierarchy": hierarchy(cube),
        "hierarchy_rule": "Preserve published totals; never sum parents and descendants. Prefixes are not API IDs.",
    }


def denominator_audit(crime, population):
    regions = population.dimensions["Comunidades y ciudades autónomas"]
    require({r["code"] for r in regions} == {f"CA{i:02}" for i in range(20)}, "Unexpected population territories")
    population_by_code = {r["code"]: r["label"] for r in regions}
    crime_by_code = {r["code"]: r["label"] for r in crime.dimensions["Comunidades autónomas"]}
    require(set(population_by_code) <= set(crime_by_code), "Unmatched territory identifiers")
    rows = []
    reconciliations = []
    for year in sorted(YEARS):
        counts = {}
        for code, label in crime_by_code.items():
            counts[code] = crime.at(**{"Comunidades autónomas": label, "Tipología penal": "TOTAL INFRACCIONES PENALES", "periodo": str(year)})
        domestic = sum(number(counts[f"CA{i:02}"]) for i in range(1, 20))
        require(number(counts["CA00"]) == domestic + number(counts["CA98"]) + number(counts["CA99"]),
                "National total does not reconcile with territorial and residual categories")
        reconciliations.append({"year": year, "published_national": counts["CA00"],
                                "sum_19_territories": str(domestic), "abroad": counts["CA98"], "unknown": counts["CA99"]})
        for code, label in population_by_code.items():
            date = f"1 de enero de {year}"
            denominator = population.at(**{"Edad simple": "Todas las edades", "Comunidades y ciudades autónomas": label,
                                          "Sexo": "Total", "Periodo": date})
            require(number(denominator) is not None and number(denominator) > 0, "Unavailable denominator")
            numerator = str(domestic) if code == "CA00" else counts[code]
            rate = territorial_rate(numerator, denominator)
            rows.append({"territory_code": code, "crime_label": crime_by_code[code], "population_label": label,
                         "year": year, "population_date": date, "population_source_token": denominator,
                         "numerator": numerator, "rate_per_100000_unrounded": str(rate),
                         "numerator_basis": "sum_CA01_to_CA19" if code == "CA00" else "published_territory"})
    return {
        "status": "validated_for_review_not_published", "population_source": "ine-56940",
        "population_selection": {"Edad simple": "Todas las edades", "Sexo": "Total", "date": "1 January of each offence year"},
        "formula": "offences located in the territory / resident population on 1 January of that year * 100000",
        "national_numerator": "Sum CA01..CA19; exclude CA98 (abroad) and CA99 (unknown). Label as derived domestic total.",
        "national_reconciliation": reconciliations, "validated_territory_years": len(rows), "checks": rows,
        "interpretation": "Annual registered events per resident population at a fixed date, not individual victimisation risk. Includes events involving visitors.",
        "missing_denominator_policy": "No interpolation, carry-forward or conversion to zero; unavailable rates stay missing.",
    }


def build_audit():
    config, resources, sources = load_sources()
    # Verify metadata attachments too, even when no parser is needed for the audit.
    manifests = {key: read_resource(resource)[1] for key, resource in resources.items()}
    result = {"schema_version": 1, "resources": manifests, "datasets": {},
              "publication_gates": config["publication_gates"],
              "external_evidence": config["external_evidence"]}
    for entry in config["datasets"]:
        cube, manifest = sources[entry["id"]]
        audit = audit_cube(cube, manifest)
        if "crosscheck_resource_id" in entry:
            csv_raw, _ = read_resource(resources[entry["crosscheck_resource_id"]])
            audit["independent_csv_rows_checked"] = crosscheck_csv(cube, csv_raw)
        result["datasets"][entry["id"]] = audit
    result["territorial_rates"] = denominator_audit(sources["interior-01001"][0], sources["ine-56940"][0])
    return result


def encode(result):
    return json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true", help="Write audit only; do not change source files")
    group.add_argument("--check", action="store_true", help="Compare saved audit byte for byte")
    args = parser.parse_args()
    result = build_audit()
    output = encode(result)
    if args.write:
        OUTPUT.write_text(output, encoding="utf-8")
    else:
        require(OUTPUT.read_text(encoding="utf-8") == output, "Saved audit differs; review before replacing")
    for key, value in result["datasets"].items():
        print(f"{key}: {value['observations']:,} rows, {value['observations_2017_2025']:,} target rows, "
              f"missing target {value['missing_tokens_2017_2025']}")
    print(f"Validated {result['territorial_rates']['validated_territory_years']} population denominators; no website export")


if __name__ == "__main__":
    main()
