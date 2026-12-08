"""Deterministic offline inventory of housing sources, not a website export."""

import argparse
from collections import Counter, defaultdict
import json
import re

from scripts.fetch_housing_sources import ROOT, catalogue, read_resource, validate_response
from scripts.housing_data import (complete_period_sum, crosscheck_ine, csv_rows, jsonstat_records, numeric,
                                  require, serpavi_records, stock_records, xls_records)

OUTPUT = ROOT / "data/housing-source-audit.json"
YEARS = set(range(2017,2026))


def summarize(records, spanish=False):
    require(records, "No observations")
    dimensions = defaultdict(set)
    counts, missing, target_missing, flags = Counter(), Counter(), Counter(), Counter()
    duplicates, seen, examples, values = [], {}, [], []
    target_duplicates, conflicting_duplicates = 0, 0
    target, numeric_years = 0, set()
    for record in records:
        coordinates = record["coordinates"]
        for key,value in coordinates.items():
            dimensions[key].add(str(value))
        identity = tuple(sorted((k,str(v)) for k,v in coordinates.items()))
        if identity in seen:
            duplicates.append(record)
            conflicting_duplicates += record["source_value"] != seen[identity]
        period = next((coordinates[k] for k in ["Periodo","AÑO","Año","ANIO","year","time"] if k in coordinates),None)
        year = int(period) if period is not None and re.fullmatch(r"\d{4}",str(period)) else None
        if year is not None:
            counts[year] += 1
        selected = year in YEARS
        target_duplicates += selected and identity in seen
        seen[identity] = record["source_value"]
        target += selected
        value = numeric(record["source_value"],spanish=spanish)
        if value is None:
            missing[str(record["source_value"])] += 1
            if selected:
                target_missing[str(record["source_value"])] += 1
            if len(examples)<4:
                examples.append(record)
        else:
            values.append(value)
            if year is not None:
                numeric_years.add(year)
        if record.get("status"):
            flags[record["status"]] += 1
    return {
        "observations":len(records),"observations_2017_2025":target,
        "years":sorted(counts),"observations_per_year":dict(sorted(counts.items())),
        "years_with_numeric_observations":sorted(numeric_years),
        "absent_target_years":sorted(YEARS-set(counts)),
        "dimensions":{k:sorted(v) for k,v in dimensions.items()},
        "missing_tokens":dict(missing),"missing_tokens_2017_2025":dict(target_missing),
        "missing_examples":examples,"status_flags":dict(flags),
        "duplicate_coordinates":len(duplicates),"duplicate_examples":duplicates[:4],
        "duplicate_coordinates_2017_2025":target_duplicates,
        "conflicting_duplicate_values":conflicting_duplicates,
        "numeric_range":[str(min(values)),str(max(values))] if values else None,
        "sample":records[:2],
    }


def csv_records(raw,entry):
    columns, rows = csv_rows(raw)
    field = entry.get("value_column","Total")
    require(field in columns,"Missing value column")
    records = [{"coordinates":{k:v for k,v in row.items() if k != field},
                "source_value":row[field],"locator":f"CSV record {i}"}
               for i,row in enumerate(rows,start=1)]
    if entry["id"] == "ine-census-59531":
        for record in records:
            record["coordinates"]["year"] = "2021"
    return columns,rows,records


def construction_completeness(rows):
    # Only the observed Libre/Libres alias is normalised for this diagnostic.
    # No values are repaired or summed for publication.
    groups = defaultdict(list)
    for row in rows:
        if int(row["AÑO"]) in YEARS:
            require(row["TIPO_VIVIENDA"] in {"Libre","Libres"},"New construction type needs review")
            key = (row["CODAUTO"],row["CPRO"],row["ESTADO"],row["AÑO"])
            groups[key].append(int(row["MES"]))
    incomplete = [{"coordinates":list(k),"months":sorted(v)} for k,v in sorted(groups.items())
                  if sorted(v) != list(range(1,13))]
    expected = {(r["CODAUTO"],r["CPRO"],state,str(year)) for r in rows
                for state in {"Iniciadas","Terminadas"} for year in YEARS}
    return {"alias_review":"Libre and Libres both occur; source labels retained",
            "expected_province_state_years":len(expected),"observed_groups":len(groups),
            "absent_groups":len(expected-set(groups)),
            "incomplete_or_duplicate_month_groups":len(incomplete),"examples":incomplete[:10]}


def build_audit():
    config = catalogue()
    resources = {r["id"]:r for r in config["resources"]}
    require(len(resources)==len(config["resources"]),"Duplicate resource IDs")
    require(len({d['id'] for d in config['datasets']})==len(config['datasets']),"Duplicate datasets")
    manifests = {}
    for id, resource in resources.items():
        raw, manifest = read_resource(resource)
        validate_response(raw,resource["format"])
        manifests[id] = manifest
    audit = {"schema_version":1,"target_years":sorted(YEARS),"resources":manifests,"datasets":{}}
    for entry in config["datasets"]:
        raw,_ = read_resource(resources[entry["resource_id"]])
        kind = entry["reader"]
        extra = {}
        if kind in {"ine_csv","mivau_csv"}:
            columns,rows,records=csv_records(raw,entry)
            extra["columns"]=columns
            if kind == "ine_csv":
                px_raw,_=read_resource(resources[entry["id"]+"-px"])
                meta,axes=crosscheck_ine(rows,px_raw)
                extra.update(metadata=meta,source_axes=axes,crosschecked_csv_px_observations=len(rows))
            if entry["id"] == "mivau-VDP005_01":
                extra["annual_completeness"]=construction_completeness(rows)
        elif kind == "xls":
            records,inventory,notes=xls_records(raw,entry["layout"])
            extra.update(workbook=inventory,source_text=notes,audit_scope=entry["audit_scope"])
        elif kind == "stock_xlsx":
            records,inventory,notes=stock_records(raw,entry["id"] == "mivau-33102000")
            extra.update(workbook=inventory,source_text=notes)
        elif kind == "xlsx":
            records,inventory,metadata,territories=serpavi_records(raw)
            extra.update(workbook=inventory,metadata=metadata,source_territories=territories,
                         audit_scope="All CCAA observations. Other sheets archived unchanged; local-area audit deferred.")
            availability={}
            for territory in sorted({r['coordinates']['territory'] for r in records}):
                availability[territory]=sorted({int(r['coordinates']['year']) for r in records
                    if r['coordinates']['territory']==territory and r['coordinates']['measure']=='ALQTBID12_M_VC'
                    and numeric(r['source_value']) is not None})
            extra["collective_monthly_median_years_by_territory"]=availability
        elif kind == "jsonstat":
            data,records=jsonstat_records(raw)
            extra.update(metadata={k:v for k,v in data.items() if k not in {'value','status'}},
                         audit_scope="Official API response filtered only to geo=ES; all available years and tenures retained.")
        else:
            raise ValueError(f"Unknown reader {kind}")
        audit["datasets"][entry["id"]]={"label":entry["label"],"units":entry["units"],
            **summarize(records,spanish=kind=='ine_csv'),**extra}
    audit["construction_annual_crosscheck"] = construction_crosscheck(resources)
    audit["protected_type_reconciliation"] = protected_type_reconciliation(resources)
    audit["total_raw_bytes"]=sum(m['byte_length'] for m in manifests.values())
    return audit


def construction_crosscheck(resources):
    """Independent national reconciliation, not a publication transformation."""
    raw,_ = read_resource(resources["mivau-VDP005_01"])
    _,rows = csv_rows(raw)
    checks = []
    for state,source in [("Iniciadas","mivau-32200500"),("Terminadas","mivau-32201000")]:
        annual,_,_ = xls_records(read_resource(resources[source])[0],"year_columns")
        for year in sorted(YEARS):
            selected = [r for r in rows if r["ESTADO"] == state and int(r["AÑO"]) == year]
            provinces = defaultdict(list)
            for row in selected:
                provinces[row["CPRO"]].append((int(row["MES"]),row["VALOR"]))
            require(len(provinces)==52,"Incomplete provincial coverage")
            totals = [complete_period_sum(v,range(1,13)) for v in provinces.values()]
            require(all(v is not None for v in totals),"Missing construction observation")
            published = [r for r in annual if r["coordinates"]["territory"].strip() == "TOTAL NACIONAL"
                         and int(r["coordinates"]["year"]) == year]
            require(len(published)==1,"Ambiguous annual national observation")
            require(sum(totals)==numeric(published[0]["source_value"]),"Monthly/annual construction mismatch")
            checks.append({"state":state,"year":year,"sum_of_52_complete_provinces":str(sum(totals)),
                           "published_value":published[0]["source_value"],"annual_resource_id":source,
                           "locator":published[0]["locator"]})
    return checks


def protected_type_reconciliation(resources):
    """Report conflicts between monthly type subtotals and published annual totals."""
    aliases = {"Comunidad Valenciana":"Comunitat Valenciana",
               "Asturias (Principado de)":"Asturias (Principado de )",
               "Castilla-La Mancha (1)":"Castilla-La Mancha"}
    checks = {}
    for stage,annual_id,codes in [
        ("provisional","31303000",["31202510","31202520","31202530"]),
        ("definitive","31306000",["31205510","31205520","31205530"]),
    ]:
        by_category = []
        for code in codes:
            records,_,_ = xls_records(read_resource(resources['mivau-'+code])[0],"monthly_protection")
            groups = defaultdict(list)
            for record in records:
                c = record["coordinates"]
                groups[(c['territory'].strip(),c['year'])].append((int(c['month']),record['source_value']))
            by_category.append({k:complete_period_sum(v,range(1,13)) for k,v in groups.items()})
        annual,_,_ = xls_records(read_resource(resources['mivau-'+annual_id])[0],"year_columns")
        matches, conflicts, unavailable = 0, [], []
        for record in annual:
            c = record['coordinates']
            if int(c['year']) not in YEARS:
                continue
            key = (c['territory'].strip(),c['year'])
            lookup = (aliases.get(key[0],key[0]),key[1])
            parts = [g[lookup] for g in by_category]
            total = None if any(v is None for v in parts) else sum(parts)
            published = numeric(record['source_value'])
            comparison = {"territory":key[0],"year":key[1],"annual_source_value":record['source_value'],
                          "sum_monthly_types":str(total) if total is not None else None,
                          "annual_locator":record['locator']}
            if published is None or total is None:
                unavailable.append(comparison)
            elif total != published:
                conflicts.append(comparison)
            else:
                matches += 1
        checks[stage] = {"diagnostic_label_aliases":aliases,"matching_totals":matches,
                         "conflicts":conflicts,"unavailable_comparisons":unavailable}
    return checks


def encoded_audit():
    return (json.dumps(build_audit(),ensure_ascii=False,indent=2)+"\n").encode()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="Compare against saved audit without writing")
    args=parser.parse_args()
    content=encoded_audit()
    if args.check:
        require(OUTPUT.read_bytes()==content,"Audit differs: review changed sources or audit code")
        print("Housing audit matches saved sources byte-for-byte.")
    else:
        OUTPUT.write_bytes(content)
        print(f"Wrote {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
