"""Offline readers for housing audit snapshots; never refresh or publish data.

Coordinates retain source labels/codes. Excel locators are sheet/cell addresses,
not invented statistical identifiers. Readers do not aggregate observations.
"""

import csv
from decimal import Decimal, InvalidOperation
from io import BytesIO, StringIO
from itertools import product
import json
import math
import re

import openpyxl
import xlrd
from openpyxl.utils import get_column_letter

MISSING = {"", ".", "..", "...", ":", "ND", "N.D.", "n.d.", "null"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def numeric(token, spanish=False):
    if token is None or str(token).strip() in MISSING:
        return None
    text = str(token).strip()
    if spanish:
        text = text.replace(".", "").replace(",", ".")
    try:
        value = Decimal(text)
    except InvalidOperation as error:
        raise ValueError(f"Unknown numeric/status token {token!r}") from error
    require(value.is_finite(), "Non-finite observation")
    # Negative published price changes are valid; count/rate ranges are audited separately.
    return value


def csv_rows(raw):
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig")), delimiter=";")
    require(reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames), "Invalid CSV header")
    rows = list(reader)
    require(rows and all(None not in row and None not in row.values() for row in rows), "Ragged/empty CSV")
    return reader.fieldnames, rows


def px_data(raw):
    """Dense INE PX subset, including negative annual changes and original notes."""
    declaration = re.search(rb'CODEPAGE="([^"]+)"', raw[:2000])
    require(declaration is not None, "Missing PX encoding")
    text = raw.decode(declaration[1].decode("ascii"))
    fields, position = {}, 0
    pattern = re.compile(r'\s*([A-Z][A-Z0-9_-]*(?:\("[^"]*"(?:,"[^"]*")*\))?)\s*=((?:"[^"]*"|[^";])*);')
    for match in pattern.finditer(text):
        require(not text[position:match.start()].strip(), "Unsupported PX syntax")
        key, value = match.groups()
        require(key not in fields, "Duplicate PX field")
        fields[key] = value.strip()
        position = match.end()
    require(not text[position:].strip(), "Unparsed PX content")
    require(not any(k.startswith(("CELLNOTE", "DATANOTE", "VALUESX")) for k in fields), "Unsupported cell metadata")

    def strings(key):
        value = fields.get(key, "")
        require(not re.sub(r'"[^"]*"|[\s,]', '', value), f"Invalid PX list: {key}")
        return re.findall(r'"([^"]*)"', value)

    dimensions = {}
    for name in strings("STUB") + strings("HEADING"):
        labels = strings(f'VALUES("{name}")')
        codes = strings(f'CODES("{name}")')
        require(name not in dimensions and labels and len(set(labels)) == len(labels), "Invalid PX axis")
        require(not codes or (len(codes) == len(labels) and len(set(codes)) == len(codes)), "Invalid PX codes")
        dimensions[name] = [{"label": label, "code": codes[i] if codes else None} for i, label in enumerate(labels)]
    require(dimensions, "No PX dimensions")
    tokens = [m[1] if m[1] is not None else m[2] for m in re.finditer(r'"([^"]*)"|([^\s"]+)', fields.pop("DATA"))]
    require(len(tokens) == math.prod(map(len, dimensions.values())), "Incomplete PX grid")
    return fields, dimensions, tokens


def crosscheck_ine(rows, px_raw):
    metadata, axes, tokens = px_data(px_raw)
    require(len(rows) == len(tokens), "CSV/PX grid differs")
    for row, categories, token in zip(rows, product(*axes.values()), tokens, strict=True):
        for axis, category in zip(axes, categories, strict=True):
            if axis in row:
                label = row[axis]
            elif axis in {"Comunidades, Ciudades Autónomas y Provincias", "Comunidades y ciudades autónomas"}:
                label = next(row[k] for k in ["Provincias", "Comunidades y Ciudades Autónomas", "Total Nacional"] if row.get(k))
            elif axis == "Comunidades Autónomas, Provincias y Municipios":
                label = next(row[k] for k in ["Municipios", "Provincias", "Comunidades y Ciudades Autónomas", "Total Nacional"] if row.get(k))
            else:
                raise ValueError(f"Unmapped CSV/PX dimension: {axis}")
            require(label == category["label"], f"CSV/PX coordinate mismatch: {axis}")
        require(numeric(row["Total"], spanish=True) == numeric(token), "CSV/PX value mismatch")
    return metadata, axes


def jsonstat_records(raw):
    data = json.loads(raw)
    require(data["class"] == "dataset", "Not JSON-stat")
    axes = {}
    for name, size in zip(data["id"], data["size"], strict=True):
        category = data["dimension"][name]["category"]
        index = category["index"]
        require(sorted(index.values()) == list(range(size)), "Invalid JSON-stat index")
        axes[name] = sorted(index, key=index.get)
    grid_size = math.prod(data["size"])
    for field in ["value", "status"]:
        require(all(0 <= int(k) < grid_size for k in data.get(field, {})), "JSON-stat cell outside grid")
    records = []
    for i, values in enumerate(product(*axes.values())):
        records.append({"coordinates": dict(zip(axes, values, strict=True)),
                        "source_value": data["value"].get(str(i)),
                        "status": data.get("status", {}).get(str(i)), "locator": str(i)})
    return data, records


def excel_cell(sheet, row, column):
    cell = sheet.cell(row, column)
    require(cell.ctype != xlrd.XL_CELL_ERROR, f"Excel error at {sheet.name}/{row+1}/{column+1}")
    return {"source_value": cell.value, "cell_type": cell.ctype,
            "locator": f"{sheet.name}!{get_column_letter(column+1)}{row+1}"}


def xls_records(raw, layout):
    book = xlrd.open_workbook(file_contents=raw)
    records, inventory, notes = [], [], []
    for sheet in book.sheets():
        inventory.append({"sheet": sheet.name, "rows": sheet.nrows, "columns": sheet.ncols})
        # Preserve all text, including notes, headers, periods and footnotes, in the audit.
        text = [{"row": r+1, "text_cells": {get_column_letter(c+1): sheet.cell_value(r, c)
                                          for c in range(sheet.ncols) if sheet.cell(r,c).ctype == xlrd.XL_CELL_TEXT}}
                for r in range(sheet.nrows) if any(sheet.cell(r, c).ctype == xlrd.XL_CELL_TEXT
                                                  and str(sheet.cell_value(r, c)).strip() for c in range(sheet.ncols))]
        notes.append({"sheet": sheet.name, "text_rows": text})
        if layout == "year_columns":
            headers = [(r, [(c, int(sheet.cell_value(r,c))) for c in range(sheet.ncols)
                            if sheet.cell(r,c).ctype == xlrd.XL_CELL_NUMBER
                            and 1900 <= sheet.cell_value(r,c) <= 2100]) for r in range(min(20,sheet.nrows))]
            header, years = max(headers, key=lambda item: len(item[1]))
            require(len(years) >= 9, "Expected annual year columns")
            first = header + 1
            require(str(sheet.cell_value(first,1)).strip().upper() in {"TOTAL NACIONAL", "ESPAÑA"}, "Missing national row")
            for r in range(first, sheet.nrows):
                label = str(sheet.cell_value(r,1))
                if not label.strip() or label.startswith(("NOTA", "(*)", "(1)", "ND", "Fuente")):
                    break
                for c, year in years:
                    records.append({"coordinates": {"territory": label, "year": str(year)},
                                    **excel_cell(sheet,r,c)})
        elif layout == "monthly_protection":
            require(str(sheet.cell_value(12,1)).strip() == "TOTAL NACIONAL", "Unexpected monthly header")
            months = ["Ene.", "Feb.", "Mar.", "Abr.", "May.", "Jun.",
                      "Jul.", "Ago.", "Sep.", "Oct.", "Nov.", "Dic."]
            year = None
            for c in range(2,sheet.ncols):
                heading = str(sheet.cell_value(10,c))
                if heading:
                    match = re.fullmatch(r"(\d{4}) por meses", heading.strip())
                    require(match is not None, "Unknown monthly year header")
                    year = match[1]
                month_label = str(sheet.cell_value(11,c)).strip()
                if month_label == "Agos.":
                    month_label = "Ago."
                if not month_label:
                    continue
                require(year and month_label in months, "Unknown monthly period")
                # Full source is archived; this reader audits target years only.
                if not 2017 <= int(year) <= 2025:
                    continue
                for r in range(12,sheet.nrows):
                    label = str(sheet.cell_value(r,1))
                    if not label.strip() or label.startswith(("NOTA", "(*)", "(1)", "ND", "Fuente")):
                        break
                    records.append({"coordinates": {"territory":label, "year":year,
                                                     "month":str(months.index(month_label)+1)},
                                    **excel_cell(sheet,r,c)})
        elif layout in {"promoter", "tenure"}:
            year = sheet.name.strip()
            require(re.fullmatch(r"\d{4}", year), "Expected year sheet")
            # Layout before 2017 differs; retain full worksheets but audit target-period cells only.
            if not 2017 <= int(year) <= 2025:
                continue
            require(str(sheet.cell_value(15,1)).strip() == "España", "Unexpected sheet header")
            for r in range(15,35):
                label = sheet.cell_value(r,1)
                require(isinstance(label,str) and label.strip() and not label.startswith("ND"), "Unexpected territory row")
                for c in range(2,14 if layout == "promoter" else 6):
                    group = str(sheet.cell_value(11,2+((c-2)//4)*4)) if layout == "promoter" else "Total"
                    category = str(sheet.cell_value(13,c)) + str(sheet.cell_value(14,c))
                    require(category.strip(), "Unlabelled category")
                    records.append({"coordinates": {"territory": label, "year": year,
                                                     "plan": group, "category": category},
                                    **excel_cell(sheet,r,c)})
        else:
            raise ValueError(f"Unsupported XLS layout {layout}")
    return records, inventory, notes


def stock_records(raw, categories):
    """Modern Excel served under .XLS URLs; respect its published national rows."""
    book = openpyxl.load_workbook(BytesIO(raw), read_only=True, data_only=True)
    try:
        sheet = book.worksheets[0]
        rows = list(sheet.values)
        years = [(c, int(v)) for c,v in enumerate(rows[11]) if isinstance(v,(int,float)) and 1900 <= v <= 2100]
        require(years and len({y for _,y in years}) == len(years), "Invalid stock years")
        first = 14 if categories else 13
        require(rows[first][1] == "TOTAL NACIONAL", "Unexpected stock layout")
        records = []
        for r in range(first,len(rows)):
            label = rows[r][1]
            if not label or str(label).startswith(("NOTA", "Fuente", "(", "ND")):
                break
            for c,year in years:
                for offset in range(3 if categories else 1):
                    category = ((str(rows[12][c+offset] or '') + str(rows[13][c+offset] or '')).strip()
                                if categories else "Total")
                    require(category in {"Total", "Principales", "No principales"}, "Unknown stock category")
                    records.append({"coordinates": {"territory": label, "category": category, "year":str(year)},
                                    "source_value":rows[r][c+offset],
                                    "locator":f"{sheet.title}!{get_column_letter(c+offset+1)}{r+1}"})
        notes = [{"row":r+1,"text_cells": {get_column_letter(c+1):v for c,v in enumerate(row) if isinstance(v,str) and v.strip()}}
                 for r,row in enumerate(rows) if any(isinstance(v,str) and v.strip() for v in row)]
        return records,[{"sheet":sheet.title,"rows":sheet.max_row,"columns":sheet.max_column}],notes
    finally:
        book.close()


def serpavi_records(raw):
    book = openpyxl.load_workbook(BytesIO(raw), read_only=True, data_only=True)
    try:
        inventory = [{"sheet": s.title, "rows": s.max_row, "columns": s.max_column} for s in book]
        metadata = list(book["Metadatos"].values)
        sheet = book["CCAA"]
        rows = list(sheet.values)
        headers = rows[0]
        require(headers[:2] == ("CCAA", "LITCCAA") and len(set(headers)) == len(headers), "Unexpected SERPAVI header")
        records, territories = [], []
        for r, row in enumerate(rows[1:],start=2):
            if all(value is None for value in row):
                continue
            if row[0] is None and row[1] is None:
                # The source includes an unlabelled count-summary row. Preserve
                # it as metadata; it cannot supply a labelled national median.
                metadata.append({"unlabelled_row":r,"cells":{get_column_letter(c+1):v for c,v in enumerate(row) if v is not None}})
                continue
            require(row[0] is not None and row[1], "Missing region identifier")
            territories.append({"code": row[0], "label": row[1]})
            for c, (header, value) in enumerate(zip(headers[2:],row[2:],strict=True), start=3):
                match = re.fullmatch(r'(.+)_(\d{2})',header)
                require(match is not None,"Unknown SERPAVI field")
                records.append({"coordinates": {"territory_code": str(row[0]).zfill(2),
                                                "territory": row[1], "measure": match[1],
                                                "year": str(2000+int(match[2]))},
                                "source_value": value, "source_code": row[0],
                                "locator": f"CCAA!{get_column_letter(c)}{r}"})
        require(len(territories) == 19, "Unexpected regional coverage")
        return records, inventory, metadata, territories
    finally:
        book.close()


def complete_period_sum(period_values, expected):
    """Only for additive flows; reject partial/duplicate periods, preserve missing."""
    periods = [period for period, _ in period_values]
    require(len(set(periods)) == len(periods), "Duplicate period")
    require(set(periods) == set(expected), "Incomplete period coverage")
    values = [numeric(value) for _, value in period_values]
    return None if any(v is None for v in values) else sum(values, Decimal(0))
