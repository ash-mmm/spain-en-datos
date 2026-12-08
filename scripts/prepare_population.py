"""Prepare/check Habitantes from the reviewed INE 56940 snapshot, offline."""

import argparse
from itertools import product
import json

from scripts.crime_data import number, read_px, require
from scripts.fetch_crime_sources import ROOT, read_resource
from scripts.fetch_population_sources import catalogue

OUTPUT = ROOT / "data/processed/population-residents-annual.json"
YEARS = list(range(2017, 2026))
SOURCE_YEARS = [2016, *YEARS]
TERRITORY = "Comunidades y ciudades autónomas"
AGE = "Edad simple"


def load_snapshot():
    resource = next(r for r in catalogue()["resources"] if r["id"] == "ine-56940")
    raw, manifest = read_resource(resource)
    return read_px(raw), manifest


def encode(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def prepare_data(cube, manifest):
    require(manifest["source_url"] == "https://www.ine.es/jaxiT3/files/t/px/56940.px", "Wrong population source")
    require(list(cube.dimensions) == [AGE, TERRITORY, "Sexo", "Periodo"], "Unexpected population dimensions")
    require(cube.metadata["UNITS"] == '"Personas"', "Expected persons, not thousands or rates")
    territories = cube.dimensions[TERRITORY]
    require([r["code"] for r in territories] == [f"CA{i:02}" for i in range(20)], "Unexpected territories")
    sexes = cube.dimensions["Sexo"]
    require([s["label"] for s in sexes] == ["Total", "Hombres", "Mujeres"], "Unexpected sex categories")
    ages = {r["label"]: r for r in cube.dimensions[AGE]}
    leaves = [f"{age} {'año' if age == 1 else 'años'}" for age in range(100)] + ["100 y más años"]
    require(set(leaves) <= ages.keys() and "Todas las edades" in ages, "Missing source age categories")
    periods = {r["label"]: r for r in cube.dimensions["Periodo"]}
    require(all(f"1 de enero de {year}" in periods for year in SOURCE_YEARS), "Missing January/baseline period")
    bands = [
        {"id": 0, "label": "Todas las edades", "derived": False, "source_categories": [ages["Todas las edades"]]},
        {"id": 1, "label": "De 0 a 15 años", "derived": True, "source_categories": [ages[s] for s in leaves[:16]]},
        {"id": 2, "label": "De 16 a 64 años", "derived": True, "source_categories": [ages[s] for s in leaves[16:65]]},
        {"id": 3, "label": "65 y más años", "derived": True, "source_categories": [ages[s] for s in leaves[65:]]},
    ]
    observations = []
    for territory, sex, year in product(territories, sexes, SOURCE_YEARS):
        selections = {TERRITORY: territory["label"], "Sexo": sex["label"], "Periodo": f"1 de enero de {year}"}
        band_values = []
        for band in bands:
            tokens = [cube.at(**selections, **{AGE: a["label"]}) for a in band["source_categories"]]
            values = [number(t) for t in tokens]
            require(all(v is None or v == v.to_integral_value() for v in values), "Fractional resident count")
            missing = any(v is None for v in values)
            count = None if missing else int(sum(values))
            band_values.append(count)
            observations.append({
                "territory_id": int(territory["code"][2:]), "sex_id": sexes.index(sex), "age_id": band["id"],
                "year": year, "date": f"{year}-01-01", "value": count,
                "missing_reason": "missing_source_age" if missing else None,
            })
        if all(v is not None for v in band_values):
            require(sum(band_values[1:]) == band_values[0], "Disjoint age bands do not reconcile with total")
    return {
        "schema_version": 1,
        "source": {**manifest, "table_id": "56940", "table_url": "https://www.ine.es/jaxiT3/Tabla.htm?t=56940",
                   "metadata": cube.metadata},
        "indicator": {"id": "resident-population", "unit": "persons", "years": YEARS, "baseline_year": 2016,
                      "reference_date": "1 January", "source_periods": [periods[f"1 de enero de {y}"] for y in SOURCE_YEARS],
                      "derivation": "Published all-age counts; broad ages sum disjoint single ages, excluding the overlapping 85+ subtotal. Local numeric category IDs are not INE codes. Annual change compares consecutive January counts of the same territory, sex and age group."},
        "dimensions": {
            "territory": [{"id": i, "label": "España" if i == 0 else t["label"][3:], "source_category": t}
                          for i, t in enumerate(territories)],
            "sex": [{"id": i, "label": "Ambos sexos" if i == 0 else s["label"], "source_category": s}
                    for i, s in enumerate(sexes)],
            "age": bands,
        },
        "observations": observations,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "check"])
    args = parser.parse_args()
    data = prepare_data(*load_snapshot())
    content = encode(data)
    if args.command == "prepare":
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(content, encoding="utf-8")
    else:
        require(OUTPUT.read_text(encoding="utf-8") == content, "Prepared population data is stale")
    print(f"Verified {len(data['observations'])} observations, including the 2016 baseline; "
          f"{sum(r['value'] is None for r in data['observations'])} missing values.")


if __name__ == "__main__":
    main()
