"""Inspect reviewed public-finance files offline; no website exports or refreshes."""

import argparse
from collections import Counter
from io import BytesIO
import json
import re

import openpyxl
import xlrd

from scripts.fetch_housing_sources import ROOT, read_resource
from scripts.fetch_public_finance_sources import catalogue

OUTPUT = ROOT / "data/public-finance-source-audit.json"
TARGET = list(range(2017, 2026))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def numeric(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def excel(raw, kind):
    if kind == "xlsx":
        book = openpyxl.load_workbook(BytesIO(raw), data_only=True)
        return {s.title: list(s.values) for s in book}
    book = xlrd.open_workbook(file_contents=raw)
    return {s.name: [s.row_values(i) for i in range(s.nrows)] for s in book.sheets()}


def cell(rows, row, column):
    return rows[row - 1][column - 1]


def evidence(resource, sheet, rows, row, column, **dimensions):
    return {"resource": resource, "sheet": sheet,
            "cell": f"{openpyxl.utils.get_column_letter(column)}{row}",
            **dimensions, "value": cell(rows, row, column)}


def year_columns(rows, header):
    result = {}
    for column, value in enumerate(rows[header - 1], 1):
        match = re.fullmatch(r"(19\d{2}|20\d{2})(?:\([^)]*\))?", str(value).strip())
        if match:
            year = int(match[1])
            require(year not in result, f"Repeated year in header: {year}")
            result[year] = column
    return result


def accounts(key, sheets):
    records = []
    for sheet in ("Tabla1a", "Tabla1b"):
        rows = sheets[sheet]
        years = year_columns(rows, 6)
        require(set(TARGET) <= years.keys(), f"Incomplete accounts: {key}")
        labels = {str(row[1]).strip(): i for i, row in enumerate(rows, 1) if len(row) > 1}
        selected = ["RECURSOS NO FINANCIEROS", "EMPLEOS NO FINANCIEROS",
                    "CAPACIDAD (+) O NECESIDAD (-) DE FINANCIACIÓN"]
        require(all(label in labels for label in selected), f"Changed accounts labels: {key}")
        for year in TARGET:
            values = [cell(rows, labels[label], years[year]) for label in selected]
            require(all(numeric(v) for v in values), f"Missing account total: {key}/{year}")
            tolerance = 1 if sheet == "Tabla1a" else 0.02
            require(abs(values[0] - values[1] - values[2]) <= tolerance,
                    f"Resources minus expenditure != balance: {key}/{year}/{sheet}")
            for label in selected:
                records.append(evidence(key, sheet, rows, labels[label], years[year],
                                        year=year, period_label=rows[5][years[year]-1],
                                        scope=rows[0][0], category=label, unit=rows[2][0]))
    return {"years": sorted(years), "updated": sheets["Tabla1a"][3][0],
            "dimensions": ["institutional subsector", "resource/use", "SEC code", "year", "unit"],
            "checks": "Resources minus uses equals B.9 in both units", "samples": records}


def cofog(key, sheets):
    years = sorted(int(s) for s in sheets if s.isdigit())
    records = []
    for year in [y for y in years if y in TARGET]:
        rows = sheets[str(year)]
        divisions = [i for i, v in enumerate(rows[7], 1)
                     if re.fullmatch(r"Total \d{2}", str(v))]
        total_columns = [i for i, v in enumerate(rows[6], 1) if str(v).strip() == "TOTAL"]
        require(len(divisions) == 10 and len(total_columns) == 1, "Changed COFOG hierarchy")
        total_col = total_columns[0]
        values = [cell(rows, 9, c) for c in divisions]
        require(all(numeric(v) for v in values), "Missing COFOG division total")
        require(abs(sum(values) - cell(rows, 9, total_col)) <= 5, "COFOG division sum differs")
        for column in divisions + [total_col]:
            records.append(evidence(key, str(year), rows, 9, column, year=year,
                                    period_label=rows[6][0], scope=rows[0][0],
                                    category=rows[7][column-1] or "TOTAL", unit=rows[3][0]))
    return {"years": years, "updated": sheets[str(years[-1])][4][0],
            "dimensions": ["institutional subsector", "COFOG division/group", "SEC category", "year"],
            "checks": "Ten division totals sum to overall expenditure (rounding tolerance 5 million)",
            "samples": records}


def debt(key, sheets):
    name, rows = next(iter(sheets.items()))
    codes = [v for v in rows[0][1:] if v]
    require(len(codes) == len(set(codes)), "Duplicate BdE series identifiers")
    selected = ["DTNPDE2010_P00000_PS_APU", "DTNPDE2010_P0000P_PS_APU"]
    records = []
    series = []
    for column, code in enumerate(rows[0], 1):
        if column == 1 or not code:
            continue
        observed = [(r, row[0], row[column-1]) for r, row in enumerate(rows[6:], 7)
                    if numeric(row[column-1])]
        series.append({"code": code, "label": rows[3][column-1], "unit": rows[4][column-1],
                       "frequency": rows[5][column-1],
                       "first_observation": observed[0][1] if observed else None,
                       "last_observation": observed[-1][1] if observed else None})
        if code in selected:
            for year in TARGET:
                candidates = [(r, p) for r, p, v in observed if p == f"DIC {year}"]
                require(len(candidates) == 1, f"Missing year-end debt: {code}/{year}")
                row, period = candidates[0]
                records.append(evidence(key, name, rows, row, column, year=year, period=period,
                                        code=code, category=rows[3][column-1], unit=rows[4][column-1]))
    require(len(records) == 18, "Missing national debt series")
    return {"series_count": len(series), "series": series, "samples": records,
            "dimensions": ["series-specific government perimeter", "instrument", "period", "unit"],
            "checks": "Unique series codes; national debt in euros and % GDP has every target December"}


def tax(key, sheets):
    rows = sheets["0"]
    # The first block contains amounts. Later blocks repeat years for growth rates.
    first = next(i for i, v in enumerate(rows[5][3:], 4) if v in (None, ""))
    years = year_columns([rows[5][:first-1]], 1)
    require(set(TARGET) <= years.keys(), "Incomplete AEAT annual amounts")
    records = []
    for row, values in enumerate(rows, 1):
        if row < 9 or not values[1] or not any(numeric(values[c-1]) for c in years.values()):
            continue
        for year in TARGET:
            records.append(evidence(key, "0", rows, row, years[year], year=year,
                                    category=values[1], unit="Millones de euros, salvo indicación"))
    return {"years": sorted(years), "dimensions": ["tax category", "year", "amount/growth block"],
            "samples": records, "checks": "Annual amount block separated from repeated growth-rate columns"}


def social_security(key, sheets):
    year = int(key.rsplit("-", 1)[1])
    rows = sheets["CAP-GTOS"]
    records = []
    for row, values in enumerate(rows, 1):
        if len(values) >= 6 and all(numeric(v) for v in values[2:6]):
            require(abs(values[2] + values[3] - values[4]) < 0.02, "SS budget identity changed")
            records.append(evidence(key, "CAP-GTOS", rows, row, 6, year=year,
                                    category=values[1], unit="Millones de euros",
                                    measure="Obligaciones reconocidas"))
    require(records, "No SS expenditure observations")
    return {"years": [year], "dimensions": ["budget chapter/benefit", "budget stage", "year"],
            "checks": "Initial budget plus modifications equals final budget (0.02 million tolerance)",
            "samples": records}


def regional(key, sheets):
    name, rows = next(iter(sheets.items()))
    years = year_columns(rows, 14)
    require(years == year_columns(rows, 33), "Regional income/expenditure periods differ")
    if key not in {"regional-liquidation-18", "regional-liquidation-19"}:
        require(set(range(2017, 2025)) <= years.keys(), f"Incomplete regional series: {key}")
    records = []
    for year in [y for y in TARGET if y in years]:
        for row, measure in [(25, "Derechos reconocidos netos"), (44, "Obligaciones reconocidas netas")]:
            require(str(rows[row-1][0]).strip() == "Operaciones no financieras", "Changed regional row")
            records.append(evidence(key, name, rows, row, years[year], year=year,
                                    territory_label=rows[9][0], category=rows[row-1][0],
                                    measure=measure, unit="Miles de euros"))
    return {"years": sorted(years), "target_years_available": sorted(set(TARGET) & years.keys()),
            "territory_label": rows[9][0],
            "dimensions": ["Hacienda territory code", "income/expenditure chapter", "year"],
            "samples": records,
            "checks": "Same annual headers for income/expenditure; non-financial totals identified separately"}


def state(key, sheets):
    year = int(key.rsplit("-", 1)[1])
    names = [s for s in sheets if re.sub(r"\s", "", s) == "LIQ002"]
    require(len(names) == 1, f"Missing state summary: {key}")
    name = names[0]
    rows = sheets[name]
    require("Miles de euros" in str(rows[0]), "State units changed")
    records = []
    for row, values in enumerate(rows, 1):
        if not str(values[0]).strip().startswith("Presupuesto de gastos (2)"):
            continue
        for column, measure in [(2, "Créditos iniciales"), (3, "Modificaciones"),
                                (4, "Créditos definitivos"), (5, "Obligaciones reconocidas netas"),
                                (6, "Pagos")]:
            records.append(evidence(key, name, rows, row, column, year=year,
                                    category="Presupuesto de gastos: operaciones no financieras",
                                    unit="Miles de euros", measure=measure))
    require(len(records) == 5, "Missing state non-financial expenditure row")
    return {"years": [year], "dimensions": ["State budget chapter/section", "budget stage", "year"],
            "samples": records,
            "budget_identity_difference_thousand_euros": records[0]["value"] + records[1]["value"] - records[2]["value"],
            "checks": "Non-financial expenditure and five budget stages located in original summary"}


def inventory(sheets):
    result = []
    for name, rows in sheets.items():
        markers = Counter(str(v) for row in rows for v in row
                          if isinstance(v, str) and v.strip() in {"-", "..", "...", ":", "n.d.", "s.d."})
        result.append({"sheet": name, "rows": len(rows), "columns": max(map(len, rows), default=0),
                       "blank_cells": sum(v in (None, "") for row in rows for v in row),
                       "marker_cells": dict(sorted(markers.items()))})
    return result


def audit():
    result = {"schema_version": 1, "purpose": "Source audit, not website-ready observations",
              "target_years": TARGET, "resources": [], "cross_source_findings": []}
    resources = catalogue()["resources"]
    require(len({r["id"] for r in resources}) == len(resources), "Duplicate catalogue resource")
    require(len({r["path"] for r in resources}) == len(resources), "Duplicate snapshot path")
    for resource in resources:
        raw, manifest = read_resource(resource)
        key = resource["id"]
        entry = {"id": key, "path": resource["path"], "format": resource["format"],
                 "sha256": manifest["sha256"], "byte_length": len(raw),
                 "retrieved_at": manifest["retrieved_at"]}
        if resource["format"] in ("xls", "xlsx"):
            sheets = excel(raw, resource["format"])
            entry["inventory"] = inventory(sheets)
            if key.startswith("igae-a_"):
                entry.update(accounts(key, sheets))
            elif key.startswith("igae-cofog_"):
                entry.update(cofog(key, sheets))
            elif key == "bde-debt":
                entry.update(debt(key, sheets))
            elif key == "aeat-annual-tables":
                entry.update(tax(key, sheets))
            elif key.startswith("ss-liquidation-"):
                entry.update(social_security(key, sheets))
            elif key.startswith("regional-liquidation-"):
                entry.update(regional(key, sheets))
            elif key.startswith("state-liquidation-"):
                entry.update(state(key, sheets))
            else:
                entry["review_status"] = "Workbook inventoried; semantic mapping documented separately"
        else:
            entry["review_status"] = "Preserved original documentation/index; not an observation table"
            if key.startswith("ss-liquidation-"):
                entry["review_status"] = "Original PDF table saved; text samples reviewed in audit notes; automated extraction deferred"
        if "samples" in entry:
            entry["missing_sample_values"] = sum(s["value"] in (None, "", "-", "..", ":") for s in entry["samples"])
        result["resources"].append(entry)
    indexed = {r["id"]: r for r in result["resources"]}
    account = next(s for s in indexed["igae-a_aapp"]["samples"] if s["year"] == 2024
                   and s["category"] == "EMPLEOS NO FINANCIEROS" and s["sheet"] == "Tabla1a")
    functional = next(s for s in indexed["igae-cofog_a_aapp"]["samples"]
                      if s["year"] == 2024 and s["category"] == "TOTAL")
    result["cross_source_findings"].append({"finding": "Different publication vintages; do not splice",
                                          "accounts": account, "cofog": functional,
                                          "difference_million_euros": account["value"] - functional["value"]})
    regional_differences = []
    for year in range(2017, 2025):
        for measure in ("Derechos reconocidos netos", "Obligaciones reconocidas netas"):
            def value(key):
                return next(s["value"] for s in indexed[key]["samples"]
                            if s["year"] == year and s["measure"] == measure)
            difference = value("regional-liquidation-series") - sum(
                value(f"regional-liquidation-{i:02d}") for i in range(1, 18))
            require(abs(difference) < 1, "17-community aggregate mismatch exceeds rounding tolerance")
            regional_differences.append({"year": year, "measure": measure,
                                         "difference_thousand_euros": difference})
    result["cross_source_findings"].append({"finding": "Regional aggregate matches 17 communities, not the two cities",
                                          "rounding_differences": regional_differences})
    return result


def encoded(result):
    return json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare with saved audit without writing")
    args = parser.parse_args()
    output = encoded(audit())
    if args.check:
        require(OUTPUT.read_text() == output, "Saved audit differs; review before regeneration")
    else:
        OUTPUT.write_text(output)
    print(f"Verified {len(catalogue()['resources'])} saved sources; {'matched' if args.check else 'saved'} offline audit")


if __name__ == "__main__":
    main()
