"""Prepare/check saved INE 28191 annual salary statistics; no network access."""

import argparse
import itertools
import json
import math

from scripts.labour_data import ROOT, load_catalogue, load_raw
from scripts.prepare_epa import encode_json, require

OUTPUT = ROOT / "data/processed/salary-annual.json"
YEARS = tuple(range(2017, 2025))
METHODOLOGY_URL = "https://www.ine.es/dynt3/metadatos/es/RespuestaDatos.html?oe=30189"
MEASURE_IDS = {298419, 298185}
ALL_MEASURE_IDS = {298419, 298144, 298160, 298185, 298212, 298228}
EXPECTED_IDS = {
    "territory": {16473, *range(8997, 9014)},
    "sex": {451, 452, 453},
    "measure": MEASURE_IDS,
}
VARIABLES = {
    "territory": {"Total Nacional", "Comunidades y Ciudades Autónomas"},
    "sex": {"Sexo"},
    "measure": {"Medidas estadísticas", "Percentiles simples"},
}


def load_snapshot():
    entry = next(entry for entry in load_catalogue() if entry["table_id"] == "28191")
    return load_raw(entry)


def prepare_data(source, manifest):
    """Pure transformation; preserves published values and never fetches/writes files."""
    table_id = "28191"
    require(manifest.get("table_id") == table_id, "Unexpected table for salary statistics")
    require(manifest.get("source_url") == f"https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/{table_id}?tip=AM", "Unexpected source URL")
    require(manifest.get("table_url") == f"https://www.ine.es/jaxiT3/Tabla.htm?t={table_id}", "Unexpected table URL")
    require(isinstance(source, list) and len(source) == 324,
            "Expected 324 source series; review any structural change")
    categories = {dimension: {} for dimension in VARIABLES}
    observations = []
    series_ids, series_keys = set(), set()
    for series in source:
        series_id = series["COD"]
        require(isinstance(series_id, str) and series_id not in series_ids,
                f"Duplicate or invalid series identifier: {series_id}")
        series_ids.add(series_id)
        require(series.get("T3_Unidad") == "Euros", f"Unexpected unit: {series_id}")
        require(series.get("T3_Escala", "").strip() == "", f"Unexpected scale: {series_id}")
        metadata = series["MetaData"]
        metric = [m for m in metadata if m["T3_Variable"] == "Tipo de dato"]
        require(len(metadata) == 4 and len(metric) == 1 and metric[0]["Id"] == 72,
                f"Unexpected measure/metadata: {series_id}")
        measures = [m for m in metadata if m["T3_Variable"] in VARIABLES["measure"]]
        require(len(measures) == 1 and measures[0]["Id"] in ALL_MEASURE_IDS,
                f"Unexpected salary measure: {series_id}")
        if measures[0]["Id"] not in MEASURE_IDS:
            continue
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
            previous = categories[dimension].setdefault(item["Id"], category)
            require(previous == category, f"Inconsistent category metadata: {item['Id']}")
            selected[dimension] = item["Id"]
        key = tuple(selected[d] for d in VARIABLES)
        require(key not in series_keys, f"Duplicate territory/sex/measure series: {key}")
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
                    math.isfinite(value) and 0 <= value),
                    f"Invalid salary or unrecognised missing marker: {series_id}/{year}: {value}")
            confidential = point.get("Secreto") is True
            missing_reason = ("confidential" if confidential else
                              "source_field_absent" if "Valor" not in point else
                              "source_null" if value is None else None)
            observations.append({
                "series_id": series_id,
                "territory_id": selected["territory"],
                "sex_id": selected["sex"], "measure_id": selected["measure"],
                "year": year, "gross_annual_euros": None if confidential else value,
                "source_value": value, "missing_reason": missing_reason,
                "source_attributes": {k: v for k, v in point.items() if k not in {"Valor", "Anyo"}},
            })
        require(seen_years == set(YEARS), f"Missing annual observations: {series_id}")
    expected_keys = set(itertools.product(*(EXPECTED_IDS[d] for d in VARIABLES)))
    require(series_keys == expected_keys, "Missing territory/sex/measure combinations")
    require(len(observations) == 864, "Expected 864 observations for 2017–2024")
    observations.sort(key=lambda r: (r["territory_id"], r["sex_id"], r["measure_id"], r["year"]))
    return {
        "schema_version": 1,
        "source": dict(manifest),
        "indicator": {
            "id": "annual-gross-earnings", "label": "Salario bruto anual", "unit": "EUR",
            "source_unit": "Euros", "source_scale": " ",
            "definition": "Media y mediana de la ganancia bruta anual por persona asalariada, en euros nominales, según el INE.",
            "frequency": "annual", "years": list(YEARS),
            "methodology_url": METHODOLOGY_URL,
            "notes": [
                "Se conservan los importes publicados; no se calculan medias o medianas entre grupos.",
                "Euros nominales, sin ajuste por inflación. Importes brutos anuales, no salarios netos ni por hora.",
                "La encuesta cubre personas asalariadas dentro de su ámbito de estudio, no toda la población ocupada.",
                "Los datos de 2018 y 2022 proceden de la encuesta cuatrienal de estructura salarial.",
                "El periodo seleccionado termina en 2024; no se inventan datos de 2025.",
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
            "missing_values": sum(row["gross_annual_euros"] is None for row in rows)}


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
                "Prepared salary export differs from the validated snapshot")
        print("Checksum, data validation and byte-for-byte export comparison passed.")
    print(json.dumps(summary(dataset), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
