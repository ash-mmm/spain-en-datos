"""Prepare matched adult population denominators offline, never refresh sources."""

import argparse
import json
import re

from scripts.crime_data import number, read_px, require
from scripts.fetch_crime_sources import ROOT, catalogue, read_resource
from scripts.prepare_crime import YEARS, encode

OUTPUT = ROOT / "data/processed/crime-demographic-population.json"
TABLES = {"sex": "ine-25998", "age": "ine-26013", "nationality": "ine-26014"}


def age_labels(cube, lower, upper=200):
    """Select disjoint single ages, including the source's final open band."""
    result = []
    categories = cube.dimensions["Edad simple"]
    for category in categories:
        label = category["label"]
        match = re.fullmatch(r"(\d+)( y más)? años?", label)
        if match and match[2] and category != categories[-1]:
            continue  # 56940 also publishes overlapping 85+ alongside 85..100+.
        if match and lower <= int(match[1]) <= upper:
            require(not match[2] or upper == 200, "Open age band crosses selected boundary")
            result.append(label)
    require(result and int(result[0].split()[0]) == lower, "Unmatched lower age boundary")
    require(upper == 200 or int(result[-1].split()[0]) == upper, "Unmatched upper age boundary")
    starts = [int(label.split()[0]) for label in result]
    require(starts == list(range(lower, starts[-1] + 1)), "Age gaps or overlaps")
    return result


def sum_tokens(tokens):
    values = [number(token) for token in tokens]
    if any(v is None for v in values):
        return None
    total = sum(values)
    require(total > 0 and total == total.to_integral_value(), "Invalid adult population")
    return int(total)


def prepare():
    resources = {r["id"]: r for r in catalogue()["resources"]}
    cubes, sources = {}, {}
    for identifier in ("ine-56940", "ine-56938"):
        raw, manifest = read_resource(resources[identifier])
        cubes[identifier] = read_px(raw)
        sources[identifier] = {**manifest, "table_url": f"https://www.ine.es/jaxiT3/Tabla.htm?t={identifier[4:]}"}
    groups = {}
    for axis, table in TABLES.items():
        crime = json.loads((ROOT / f"data/processed/crime-{table}.json").read_text())
        options = next(a["options"] for a in crime["axes"] if a["key"] == axis)
        source_id = "ine-56938" if axis == "nationality" else "ine-56940"
        cube = cubes[source_id]
        rows = []
        for option in options:
            label = option["label"].strip()
            lower, upper = 18, 200
            if axis == "age" and label != "Total":
                bounds = [int(n) for n in re.findall(r"\d+", label)]
                require(len(bounds) in (1, 2), "Unknown conviction age group")
                lower, upper = bounds[0], bounds[1] if len(bounds) == 2 else 200
            ages = age_labels(cube, lower, upper)
            base = {"Sexo": label if axis == "sex" and label != "Total" else "Total"}
            countries = [label] if axis == "nationality" else []
            if label == "De América":
                countries = ["De América del Norte", "De Centro América y Caribe", "De Sudamérica"]
            if axis == "nationality":
                base["País de nacimiento"] = "Total"
            else:
                base["Comunidades y ciudades autónomas"] = "Total Nacional"
            selections = [{**base, "Edad simple": age, **({"Nacionalidad": n} if countries else {})}
                          for age in ages for n in (countries or [None])]
            tokens = [[cube.at(**selection, Periodo=f"1 de enero de {year}") for selection in selections] for year in YEARS]
            values = [sum_tokens(items) for items in tokens]
            reasons = [None] * len(YEARS)
            if axis == "nationality":
                for i, year in enumerate(YEARS):
                    if "Europa menos" in label or label == "De Asia":
                        reasons[i] = "Turkey Europe/Asia classification not reconciled between sources"
                    elif ("UE28" in label and year >= 2020) or ("UE27_2020" in label and year <= 2020):
                        reasons[i] = "EU grouping unavailable or incompatible at 1 January"
                    if reasons[i]:
                        values[i] = None
            rows.append({**option, "source_id": source_id, "selections": selections,
                         "source_tokens_by_year": tokens, "values": values, "unavailable_reasons": reasons})
        groups[axis] = rows
    # Independent national sources must agree before accepting nationality rates.
    national = next(r["values"] for r in groups["nationality"] if r["label"].strip() == "Total")
    require(national == next(r["values"] for r in groups["sex"] if r["label"].strip() == "Total"),
            "Adult national populations disagree across sources")
    return {"schema_version": 1, "years": YEARS, "sources": sources,
            "reference_date": "1 January of the same year", "unit": "resident persons",
            "definition": "Age 18+; matching sex or nationality, or exact selected adult age band. Disjoint age/country counts only.",
            "metadata": {k: v.metadata for k, v in cubes.items()}, "groups": groups}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "check"])
    args = parser.parse_args()
    content = encode(prepare())
    if args.command == "prepare":
        OUTPUT.write_text(content, encoding="utf-8")
    else:
        require(OUTPUT.read_text(encoding="utf-8") == content, "Demographic export differs")
    print(f"Demographic denominators: {len(content.encode()):,} bytes; 23 groups × 9 years")


if __name__ == "__main__":
    main()
