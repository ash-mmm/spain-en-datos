"""Prepare annual crime inputs offline; publish only after source/feature review."""

import argparse
from collections import defaultdict
import json

from scripts.crime_data import load_sources, number, require
from scripts.fetch_crime_sources import ROOT

YEARS = list(range(2017, 2026))
AXES = {
    "Comunidades autónomas": "territory", "Comunidad autónoma": "territory",
    "Tipología penal": "offence", "Tipo de Delito": "offence",
    "Grupo de edad": "age", "Edad del infractor": "age",
    "Sexo": "sex", "Sexo del infractor": "sex", "Nacionalidad": "nationality",
}


def filename(identifier):
    return f"data/processed/crime-{identifier}.json"


def prepare_cube(identifier, cube, manifest, table_url):
    period = next(d for d in cube.dimensions if d.lower() == "periodo")
    dimensions = [name for name in cube.dimensions if name != period]
    require(all(name in AXES for name in dimensions), "Unsupported source dimension")
    axes = [{"key": AXES[name], "source_name": name,
             "options": [{"id": i, **category} for i, category in enumerate(cube.dimensions[name])]} for name in dimensions]
    indices = {name: {category["label"]: i for i, category in enumerate(cube.dimensions[name])} for name in dimensions}
    grouped = {}
    for coordinates, token in cube.records():
        year = int(coordinates[period]["label"])
        if year not in YEARS:
            continue
        key = tuple(indices[name][coordinates[name]["label"]] for name in dimensions)
        points = grouped.setdefault(key, {})
        require(year not in points, "Duplicate observation")
        points[year] = token
    series = []
    for key, points in sorted(grouped.items()):
        require(set(points) == set(YEARS), "Incomplete annual coverage")
        values = [number(points[y]) for y in YEARS]
        require(all(v is None or v == v.to_integral_value() for v in values), "Non-integer event count")
        series.append({"key": list(key), "values": [None if v is None else int(v) for v in values],
                       "source_tokens": [points[y] for y in YEARS]})
    # Keep original national values. Add an explicitly derived domestic series,
    # with null propagation, using disjoint regions rather than offence sums.
    if identifier in {"interior-01001", "interior-04001"}:
        t = next(i for i, a in enumerate(axes) if a["key"] == "territory")
        codes = {o["id"]: o["code"] for o in axes[t]["options"]}
        national, children = {}, defaultdict(list)
        for row in series:
            key = tuple(row["key"][:t] + row["key"][t+1:])
            code = codes[row["key"][t]]
            if code == "CA00":
                national[key] = row
            elif code in {f"CA{i:02}" for i in range(1, 20)}:
                children[key].append(row)
        for key, row in national.items():
            require(len(children[key]) == 19, "Missing domestic territory")
            row["domestic_values"] = [None if any(r["values"][i] is None for r in children[key])
                                      else sum(r["values"][i] for r in children[key]) for i in range(9)]
        # Verify every published national category against all location categories.
        all_locations = defaultdict(list)
        for row in series:
            if codes[row["key"][t]] != "CA00":
                all_locations[tuple(row["key"][:t] + row["key"][t+1:])].append(row)
        for key, row in national.items():
            for i, value in enumerate(row["values"]):
                other = [r["values"][i] for r in all_locations[key]]
                if value is not None and all(v is not None for v in other):
                    require(value == sum(other), "National/location reconciliation failed")
    return {"schema_version": 1, "id": identifier, "years": YEARS,
            "source": {**manifest, "table_url": table_url}, "metadata": cube.metadata,
            "unit": "offences" if identifier.startswith("ine-") or identifier.endswith("01001") else "events",
            "axis_id_policy": "Local source-order indices; original labels/codes retained. These are not official API identifiers.",
            "domestic_definition": "Sum CA01..CA19, excluding CA98 abroad and CA99 unknown; missing contributors yield null.",
            "axes": axes, "series": series}


def prepare_population(cube, manifest, table_url):
    territories = cube.dimensions["Comunidades y ciudades autónomas"]
    require({o["code"] for o in territories} == {f"CA{i:02}" for i in range(20)}, "Population territory mismatch")
    records = []
    for option in territories:
        tokens = [cube.at(**{"Edad simple": "Todas las edades", "Comunidades y ciudades autónomas": option["label"],
                            "Sexo": "Total", "Periodo": f"1 de enero de {y}"}) for y in YEARS]
        values = [number(token) for token in tokens]
        require(all(v is None or v > 0 for v in values), "Invalid population denominator")
        records.append({**option, "values": [None if v is None else float(v) for v in values], "source_tokens": tokens})
    return {"schema_version": 1, "id": "ine-56940", "years": YEARS,
            "source": {**manifest, "table_url": table_url}, "metadata": cube.metadata,
            "selection": {"Edad simple": "Todas las edades", "Sexo": "Total", "reference_date": "1 January of each year"},
            "territories": records}


def prepare_all():
    config, _, sources = load_sources()
    result = {}
    for entry in config["datasets"]:
        identifier = entry["id"]
        cube, manifest = sources[identifier]
        result[identifier] = prepare_population(cube, manifest, entry["table_url"]) if identifier == "ine-56940" else prepare_cube(identifier, cube, manifest, entry["table_url"])
    return result


def encode(data):
    # Compact rows keep reviewed snapshots small; original files remain untouched.
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "check"])
    args = parser.parse_args()
    for identifier, data in prepare_all().items():
        path = ROOT / filename(identifier)
        content = encode(data)
        if args.command == "prepare":
            path.write_text(content, encoding="utf-8")
        else:
            require(path.read_text(encoding="utf-8") == content, f"Export differs: {identifier}")
        print(f"{identifier}: {len(data.get('series', data.get('territories', []))):,} annual series; {len(content.encode()):,} bytes")


if __name__ == "__main__":
    main()
