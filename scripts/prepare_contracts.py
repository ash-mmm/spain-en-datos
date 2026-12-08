"""Prepare/check saved INE 66050 annual contract counts and shares; no network access."""

import argparse
import itertools
import json
import math

from scripts.labour_data import ROOT, load_catalogue, load_raw
from scripts.prepare_epa import encode_json, require, YEARS, METHODOLOGY_URL

OUTPUT = ROOT / "data/processed/epa-contracts-annual.json"
TOTAL_CONTRACT_ID = 10739
EXPECTED_IDS = {
    "territory": {16473, 8995, 9015, *range(8997, 9014)},
    "sex": {454, 452, 453},
    "contract": {TOTAL_CONTRACT_ID, 10746, 10755},
    "measure": {20258, 284300},
}
VARIABLES = {
    "territory": {"Total Nacional", "Comunidades y Ciudades Autónomas"},
    "sex": {"Sexo"},
    "contract": {"Tipo de contrato o relación laboral"},
    "measure": {"Tipo de dato"},
}

MEASURES = {
    20258: {"unit": "thousands", "source_unit": "Personas", "source_scale": "Miles"},
    284300: {"unit": "percent", "source_unit": "Porcentaje", "source_scale": " "},
}


def load_snapshot():
    entry = next(entry for entry in load_catalogue() if entry["table_id"] == "66050")
    return load_raw(entry)


def prepare_data(source, manifest):
    """Pure transformation; preserves published values and never fetches/writes files."""
    table_id = "66050"
    require(manifest.get("table_id") == table_id, "Unexpected table for contract counts and shares")
    require(manifest.get("source_url") == f"https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/{table_id}?tip=AM", "Unexpected source URL")
    require(manifest.get("table_url") == f"https://www.ine.es/jaxiT3/Tabla.htm?t={table_id}", "Unexpected table URL")
    require(isinstance(source, list) and len(source) == 360,
            "Expected 360 source series; review any structural change")
    categories = {dimension: {} for dimension in VARIABLES}
    observations = []
    series_ids, series_keys = set(), set()
    for series in source:
        series_id = series["COD"]
        require(isinstance(series_id, str) and series_id not in series_ids,
                f"Duplicate or invalid series identifier: {series_id}")
        series_ids.add(series_id)
        metadata = series["MetaData"]
        metric = [m for m in metadata if m["T3_Variable"] == "Tipo de dato"]
        require(len(metadata) == 5 and len(metric) == 1 and metric[0]["Id"] in MEASURES,
                f"Unexpected measure/metadata: {series_id}")
        units = MEASURES[metric[0]["Id"]]
        require(series.get("T3_Unidad") == units["source_unit"], f"Unexpected unit: {series_id}")
        require(series.get("T3_Escala") == units["source_scale"], f"Unexpected scale: {series_id}")
        activity = [m for m in metadata if m["T3_Variable"] == "SITUACIÓN PROFESIONAL"]
        require(len(activity) == 1 and activity[0]["Id"] == 283979, f"Expected employees: {series_id}")
        selected = {}
        for dimension, variables in VARIABLES.items():
            matches = [m for m in metadata if m["T3_Variable"] in variables]
            require(len(matches) == 1, f"Expected one {dimension} in {series_id}")
            item = matches[0]
            require(type(item["Id"]) is int and item["Id"] in EXPECTED_IDS[dimension],
                    f"Unexpected {dimension} category: {item}")
            require(isinstance(item["Nombre"], str) and item["Nombre"].strip(),
                    f"Missing {dimension} label")
            category = {
                "id": item["Id"], "label": item["Nombre"],
                "code": item["Codigo"], "source_variable": item["T3_Variable"],
            }
            if dimension == "measure":
                category.update(MEASURES[item["Id"]])
            previous = categories[dimension].setdefault(item["Id"], category)
            require(previous == category, f"Inconsistent category metadata: {item['Id']}")
            selected[dimension] = item["Id"]
        key = tuple(selected[d] for d in VARIABLES)
        require(key not in series_keys, f"Duplicate territory/sex/contract/measure series: {key}")
        series_keys.add(key)
        seen_years = set()
        for point in series["Data"]:
            year = point["Anyo"]
            require(type(year) is int, f"Invalid year in {series_id}")
            if year not in YEARS:
                continue
            require(year not in seen_years, f"Duplicate observation: {series_id}/{year}")
            seen_years.add(year)
            require(point.get("T3_Periodo") == "A", f"Nonannual point: {series_id}/{year}")
            value = point.get("Valor")
            require(value is None or (type(value) in (int, float) and
                    math.isfinite(value) and 0 <= value and
                    (units["unit"] != "percent" or value <= 100)),
                    f"Invalid value or unrecognised missing marker: {series_id}/{year}: {value}")
            confidential = point.get("Secreto") is True
            missing_reason = ("confidential" if confidential else
                              "source_field_absent" if "Valor" not in point else
                              "source_null" if value is None else None)
            observations.append({
                "series_id": series_id,
                "territory_id": selected["territory"],
                "sex_id": selected["sex"], "contract_id": selected["contract"],
                "measure_id": selected["measure"],
                "year": year, "value": None if confidential else value,
                "source_value": value, "missing_reason": missing_reason,
                "source_attributes": {k: v for k, v in point.items() if k not in {"Valor", "Anyo"}},
            })
        require(seen_years == set(YEARS), f"Missing annual observations: {series_id}")
    expected_keys = set(itertools.product(*(EXPECTED_IDS[d] for d in VARIABLES)))
    require(series_keys == expected_keys, "Missing territory/sex/contract/measure combinations")
    require(len(observations) == 3240, "Expected 3,240 observations for 2017–2025")
    observations.sort(key=lambda r: (r["territory_id"], r["sex_id"], r["contract_id"], r["measure_id"], r["year"]))
    return {
        "schema_version": 1,
        "source": dict(manifest),
        "indicator": {
            "id": "epa-employees-by-contract", "label": "Personas asalariadas por tipo de contrato",
            "definition": "Personas asalariadas por tipo de contrato, en miles y como porcentaje del total de asalariados del mismo territorio y sexo. Valores anuales publicados por el INE.",
            "definition_url": "https://www.ine.es/dynt3/metadatos/es/RespuestaDatos.htm?oe=30308",
            "total_contract_id": TOTAL_CONTRACT_ID,
            "frequency": "annual", "years": list(YEARS),
            "methodology_url": METHODOLOGY_URL,
            "population_base": [{"from": 2017, "to": 2020, "base": 2011},
                                {"from": 2021, "to": 2025, "base": 2021}],
            "notes": [
                "Cifras anuales publicadas por el INE; no se recalculan a partir de datos trimestrales.",
                "El total publicado se conserva por separado; no se añade a indefinidos y temporales. No se agregan grupos ni se recalculan porcentajes.",
                "La base poblacional cambia desde 2021; debe tenerse en cuenta al interpretar la evolución.",
                "Se conservan los valores ausentes y los estados de la fuente; no se imputan ceros.",
            ],
        },
        "dimensions": {d: sorted(items.values(), key=lambda c: c["id"])
                       for d, items in categories.items()},
        "observations": observations,
    }


def summary(dataset):
    rows = dataset["observations"]
    return {"series": len({row["series_id"] for row in rows}), "observations": len(rows),
            "years": dataset["indicator"]["years"],
            "categories": {key: len(value) for key, value in dataset["dimensions"].items()},
            "missing_values": sum(row["value"] is None for row in rows)}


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
                "Prepared contract export differs from the validated snapshot")
        print("Checksum, data validation and byte-for-byte export comparison passed.")
    print(json.dumps(summary(dataset), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
