"""Validate INE 66055 and prepare annual rates. Only `refresh` accesses the network."""

import argparse
import hashlib
import itertools
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data/raw/ine-66055"
OUTPUT = ROOT / "data/processed/epa-unemployment-annual.json"
SOURCE_URL = "https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/66055?tip=AM"
TABLE_URL = "https://www.ine.es/jaxiT3/Tabla.htm?t=66055"
METHODOLOGY_URL = "https://www.ine.es/dynt3/inebase/index.htm?capsel=10995&padre=10989"
DEFINITION_URL = "https://www.ine.es/DEFIne/es/concepto.htm?c=4460"
RATE_INDICATORS = {
    "unemployment": {
        "table_id": "66055", "id": 283910, "label": "Tasa de paro",
        "definition": "Porcentaje de personas paradas respecto a la población activa del grupo seleccionado.",
        "definition_url": DEFINITION_URL,
    },
    "employment": {
        "table_id": "66031", "id": 283909, "label": "Tasa de empleo",
        "definition": "Porcentaje de personas ocupadas respecto a la población del grupo seleccionado. El total de edades comprende a las personas de 16 y más años.",
        "definition_url": "https://www.ine.es/DEFIne/concepto.htm?c=4635",
    },
    "activity": {
        "table_id": "66023", "id": 283908, "label": "Tasa de actividad",
        "definition": "Porcentaje de personas activas (ocupadas o paradas según la EPA) respecto a la población del grupo seleccionado. El total de edades comprende a las personas de 16 y más años.",
        "definition_url": "https://www.ine.es/dynt3/metadatos/es/RespuestaDatos.htm?oe=30308",
    },
}
YEARS = tuple(range(2017, 2026))
EXPECTED_IDS = {
    "territory": {16473, 8995, 9015, *range(8997, 9014)},
    "sex": {454, 452, 453},
    "age": {15668, 10568, 10569, 10553, 15661, 10561, 10560},
}
VARIABLES = {
    "territory": {"Total Nacional", "Comunidades y Ciudades Autónomas"},
    "sex": {"Sexo"},
    "age": {"Totales de edad", "Semiintervalos de edad", "Grupos de edad"},
}


class DataValidationError(ValueError):
    """The source changed or fails a documented data contract; review it manually."""


def require(condition, message):
    if not condition:
        raise DataValidationError(message)


def encode_json(value):
    """Stable UTF-8 serialization: no build timestamp, NaN or Infinity."""
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + "\n").encode("utf-8")


def make_manifest(raw):
    return {
        "table_id": "66055",
        "source_url": SOURCE_URL,
        "table_url": TABLE_URL,
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "byte_length": len(raw),
    }


def load_snapshot(raw_dir=RAW_DIR):
    raw_dir = Path(raw_dir)
    raw = (raw_dir / "source.json").read_bytes()
    manifest = json.loads((raw_dir / "manifest.json").read_text())
    require(manifest.get("table_id") == "66055", "Unexpected table identifier")
    require(manifest.get("source_url") == SOURCE_URL, "Unexpected source URL")
    require(manifest.get("table_url") == TABLE_URL, "Unexpected table URL")
    require(manifest.get("sha256") == hashlib.sha256(raw).hexdigest(),
            "Source checksum mismatch; do not prepare modified or partial data")
    require(manifest.get("byte_length") == len(raw), "Source byte length mismatch")
    timestamp = datetime.fromisoformat(manifest["retrieved_at"])
    require(timestamp.tzinfo is not None, "Retrieval timestamp must include timezone")
    return json.loads(raw), manifest


def prepare_data(source, manifest, *, indicator="unemployment"):
    """Pure transformation; preserves published values and never fetches/writes files."""
    specification = RATE_INDICATORS[indicator]
    table_id = specification["table_id"]
    require(manifest.get("table_id") == table_id, "Unexpected table for selected indicator")
    require(manifest.get("source_url") == f"https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/{table_id}?tip=AM",
            "Unexpected source URL for selected indicator")
    require(manifest.get("table_url") == f"https://www.ine.es/jaxiT3/Tabla.htm?t={table_id}",
            "Unexpected table URL for selected indicator")
    require(isinstance(source, list) and len(source) == 420,
            "Expected 420 source series; review any structural change")
    categories = {dimension: {} for dimension in VARIABLES}
    observations = []
    series_ids, series_keys = set(), set()
    for series in source:
        series_id = series["COD"]
        require(isinstance(series_id, str) and series_id not in series_ids,
                f"Duplicate or invalid series identifier: {series_id}")
        series_ids.add(series_id)
        require(series.get("T3_Unidad") == "Tasas", f"Unexpected unit: {series_id}")
        require(series.get("T3_Escala", "").strip() == "", f"Unexpected scale: {series_id}")
        metadata = series["MetaData"]
        metric = [m for m in metadata if m["T3_Variable"] == "Tipo de dato"]
        require(len(metadata) == 4 and len(metric) == 1 and metric[0]["Id"] == specification["id"],
                f"Unexpected measure/metadata: {series_id}")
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
        require(key not in series_keys, f"Duplicate territory/sex/age series: {key}")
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
                    math.isfinite(value) and 0 <= value <= 100),
                    f"Invalid rate or unrecognised missing marker: {series_id}/{year}: {value}")
            confidential = point.get("Secreto") is True
            missing_reason = ("confidential" if confidential else
                              "source_field_absent" if "Valor" not in point else
                              "source_null" if value is None else None)
            observations.append({
                "series_id": series_id,
                "territory_id": selected["territory"],
                "sex_id": selected["sex"], "age_id": selected["age"],
                "year": year, "rate": None if confidential else value,
                "source_value": value, "missing_reason": missing_reason,
                "source_attributes": {k: v for k, v in point.items() if k not in {"Valor", "Anyo"}},
            })
        require(seen_years == set(YEARS), f"Missing annual observations: {series_id}")
    expected_keys = set(itertools.product(*(EXPECTED_IDS[d] for d in VARIABLES)))
    require(series_keys == expected_keys, "Missing territory/sex/age combinations")
    require(len(observations) == 3780, "Expected 3,780 observations for 2017–2025")
    observations.sort(key=lambda r: (r["territory_id"], r["sex_id"], r["age_id"], r["year"]))
    return {
        "schema_version": 1,
        "source": dict(manifest),
        "indicator": {
            "id": specification["id"], "label": specification["label"], "unit": "%",
            "definition": specification["definition"],
            "definition_url": specification["definition_url"],
            "frequency": "annual", "years": list(YEARS),
            "methodology_url": METHODOLOGY_URL,
            "population_base": [{"from": 2017, "to": 2020, "base": 2011},
                                {"from": 2021, "to": 2025, "base": 2021}],
            "notes": [
                "Tasas anuales publicadas por el INE; no se recalculan a partir de tasas trimestrales.",
                "Las categorías de edad se solapan: no se suman ni se promedian tasas entre grupos.",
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
    return {
        "series": len({r["series_id"] for r in rows}),
        "observations": len(rows),
        "years": dataset["indicator"]["years"],
        "categories": {k: len(v) for k, v in dataset["dimensions"].items()},
        "missing_rates": sum(r["rate"] is None for r in rows),
        "source_statuses": sorted({str(r["source_attributes"].get("T3_TipoDato")) for r in rows}),
    }


def refresh(raw_dir=RAW_DIR):
    """Explicit source refresh. Validate before replacing the saved snapshot."""
    with urlopen(SOURCE_URL, timeout=45) as response:
        raw = response.read()
    manifest = make_manifest(raw)
    prepare_data(json.loads(raw), manifest)
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    # Individual replacements are atomic; interrupted pairs fail checksum validation.
    for filename, content in [("source.json", raw), ("manifest.json", encode_json(manifest))]:
        temporary = raw_dir / (filename + ".tmp")
        temporary.write_bytes(content)
        temporary.replace(raw_dir / filename)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "check", "refresh"])
    args = parser.parse_args()
    if args.command == "refresh":
        print(json.dumps(refresh(), ensure_ascii=False, indent=2))
        print("Snapshot refreshed. Review the raw diff, then explicitly run prepare.")
        return
    source, manifest = load_snapshot()
    dataset = prepare_data(source, manifest)
    content = encode_json(dataset)
    if args.command == "prepare":
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_bytes(content)
        print(f"Prepared {OUTPUT.relative_to(ROOT)}")
    else:
        require(OUTPUT.read_bytes() == content,
                "Prepared export differs from the validated snapshot; review and run prepare")
        print("Checksum, data validation and byte-for-byte export comparison passed.")
    print(json.dumps(summary(dataset), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
