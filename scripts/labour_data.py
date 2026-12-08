"""Offline catalogue/snapshot readers and lossless inspection views, not preparation."""

import hashlib
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "data/labour-catalogue.json"


def load_catalogue(path=CATALOGUE):
    catalogue = json.loads(Path(path).read_text(encoding="utf-8"))
    if catalogue["schema_version"] != 1:
        raise ValueError("Unsupported labour catalogue version")
    entries = catalogue["datasets"]
    ids = [entry["table_id"] for entry in entries]
    if not entries or len(set(ids)) != len(ids):
        raise ValueError("Empty catalogue or duplicate table IDs")
    for entry in entries:
        table = entry["table_id"]
        if not isinstance(table, str) or not table.isdecimal():
            raise ValueError("Table IDs must be numeric strings")
        if entry["source_url"] != f"https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/{table}?tip=AM":
            raise ValueError(f"Unexpected source URL for {table}")
        if entry["table_url"] != f"https://www.ine.es/jaxiT3/Tabla.htm?t={table}":
            raise ValueError(f"Unexpected table URL for {table}")
        for field in ("raw_path", "manifest_path", "prepared_path"):
            value = entry[field]
            if field == "prepared_path" and value is None:
                continue
            if not isinstance(value, str) or not value.startswith("data/") or ".." in Path(value).parts:
                raise ValueError(f"Invalid {field} for {table}")
    return entries


def validate_raw_shape(source):
    if not isinstance(source, list) or not source:
        raise ValueError("Expected a nonempty INE series list")
    identifiers = set()
    for series in source:
        identifier = series.get("COD")
        if not isinstance(identifier, str) or identifier in identifiers:
            raise ValueError("Invalid or duplicate series ID")
        identifiers.add(identifier)
        if not isinstance(series.get("MetaData"), list) or not series["MetaData"]:
            raise ValueError(f"Missing metadata: {identifier}")
        if not isinstance(series.get("Data"), list) or not series["Data"]:
            raise ValueError(f"Missing observations: {identifier}")
        for item in [*series["MetaData"], *series["Data"]]:
            if not isinstance(item, dict) or "series_id" in item:
                raise ValueError(f"Unexpected nested record: {identifier}")


def load_raw(entry, root=ROOT):
    """Missing files, mismatched provenance and damaged snapshots fail explicitly."""
    raw = (Path(root) / entry["raw_path"]).read_bytes()
    manifest = json.loads((Path(root) / entry["manifest_path"]).read_text(encoding="utf-8"))
    for field in ("table_id", "source_url", "table_url"):
        if manifest.get(field) != entry[field]:
            raise ValueError(f"Manifest {field} mismatch: {entry['table_id']}")
    if manifest.get("byte_length") != len(raw) or manifest.get("sha256") != hashlib.sha256(raw).hexdigest():
        raise ValueError(f"Snapshot checksum/size mismatch: {entry['table_id']}")
    if datetime.fromisoformat(manifest["retrieved_at"]).tzinfo is None:
        raise ValueError("Retrieval date must include timezone")
    source = json.loads(raw)
    validate_raw_shape(source)
    return source, manifest


def raw_frames(source):
    """Separate nested lists into tables, keeping every original scalar field/value."""
    import pandas as pd

    validate_raw_shape(source)
    return {
        "Series": pd.DataFrame([
            {key: value for key, value in series.items() if key not in {"MetaData", "Data"}}
            for series in source
        ], dtype=object),
        "Categorías": pd.DataFrame([
            {"series_id": series["COD"], **item}
            for series in source for item in series["MetaData"]
        ], dtype=object),
        "Observaciones": pd.DataFrame([
            {"series_id": series["COD"], **point}
            for series in source for point in series["Data"]
        ], dtype=object),
    }


def load_prepared(entry, root=ROOT):
    """None means intentionally pending; a configured but missing file is an error."""
    path = entry["prepared_path"]
    if path is None:
        return None
    return json.loads((Path(root) / path).read_text(encoding="utf-8"))


def prepared_frames(prepared):
    """Read the current website export without regenerating or transforming values."""
    import pandas as pd

    if prepared.get("schema_version") != 1:
        raise ValueError("Unsupported prepared-data schema; add an explicit reader")
    frames = {
        "Fuente": pd.DataFrame([prepared["source"]], dtype=object),
        "Indicador": pd.DataFrame([prepared["indicator"]], dtype=object),
    }
    frames.update({f"Categorías: {name}": pd.DataFrame(items, dtype=object)
                   for name, items in prepared["dimensions"].items()})
    frames["Observaciones"] = pd.DataFrame(prepared["observations"], dtype=object)
    return frames
