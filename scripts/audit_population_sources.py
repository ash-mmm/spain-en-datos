"""Audit saved population sources offline; never fetch or publish website data."""

import argparse
from collections import Counter
from decimal import Decimal, InvalidOperation
from itertools import product
import json
import math
import re

from scripts.crime_data import number, read_px, require
from scripts.fetch_crime_sources import ROOT, read_resource
from scripts.fetch_population_sources import CATALOGUE, catalogue

OUTPUT = ROOT / "data/population-source-audit.json"
SIGNED_TABLES = {"ine-6567", "ine-69762", "ine-24319", "ine-24370"}
MISSING = {"..", ".", "...", "....", ".....", "......", ":", ""}
TARGET = range(2017, 2026)


def signed_number(token):
    if token in MISSING:
        return None
    try:
        value = Decimal(token)
    except InvalidOperation as error:
        raise ValueError(f"Unrecognised source value: {token!r}") from error
    require(value.is_finite(), f"Invalid observation: {token}")
    return value


def encode(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def year_of(label):
    match = re.search(r"(\d{4})$", label)
    require(match is not None, f"Unknown period: {label}")
    return int(match[1])


def annual_period(label):
    return label.isdigit() or label.startswith("1 de enero de ")


def coordinate(cube, offset):
    result = {}
    for name, categories in reversed(list(cube.dimensions.items())):
        offset, position = divmod(offset, len(categories))
        result[name] = categories[position]
    require(offset == 0, "Observation index outside cube")
    return {name: result[name] for name in cube.dimensions}


def value(cube, year, **overrides):
    # Only used for audit comparisons. The first category is verified separately
    # for every audit selection; this is not a dashboard defaulting adapter.
    labels = {d: v[0]["label"] for d, v in cube.dimensions.items()}
    labels["Periodo"] = (f"1 de enero de {year}" if any(
        x["label"].startswith("1 de enero") for x in cube.dimensions["Periodo"])
        else str(year))
    require(set(overrides) <= set(labels), "Unsupported filter combination")
    labels.update(overrides)
    return signed_number(cube.at(**labels))


def geography(cube):
    matches = [d for d in cube.dimensions if "comunidad" in d.lower()]
    require(len(matches) == 1, "Expected one territorial axis")
    return matches[0]


def population_share(part, total):
    if part is None or total is None or total == 0:
        return None
    require(0 <= part <= total and total > 0, "Invalid population-share denominator")
    return part * Decimal(100) / total


def single_age_labels(cube):
    """Disjoint age leaves; the overlapping 85+ subtotal must never be added."""
    labels = [v["label"] for v in cube.dimensions["Edad simple"]]
    leaves = [s for s in labels if re.fullmatch(r"\d+ años?", s) or s == "100 y más años"]
    require(len(leaves) == 101 and "85 y más años" not in leaves,
            "Unexpected single-age classification")
    return leaves


def inventory(entry, cube, manifest):
    periods = cube.dimensions["Periodo"]
    years = sorted({year_of(v["label"]) for v in periods})
    names = list(cube.dimensions)
    stride = math.prod(len(cube.dimensions[d]) for d in names[names.index("Periodo") + 1:])
    selected = {i for i, p in enumerate(periods)
                if year_of(p["label"]) in TARGET and annual_period(p["label"])}
    counts, selected_counts = Counter(cube.tokens), Counter()
    missing_categories = {d: Counter() for d in names}
    sample_indices = []
    for i, token in enumerate(cube.tokens):
        if (i // stride) % len(periods) in selected:
            selected_counts[token] += 1
            if token in MISSING:
                for d, category in coordinate(cube, i).items():
                    missing_categories[d][category["label"]] += 1
            # Choose distributed, nonmissing samples, not just national totals.
            if token not in MISSING and (not sample_indices or i - sample_indices[-1] >= len(cube.tokens) // 3):
                sample_indices.append(i)
    samples = [{"flat_index": i, "coordinates": coordinate(cube, i),
                "source_token": cube.tokens[i], "value": str(signed_number(cube.tokens[i]))}
               for i in sample_indices[:3]]
    filters = [d for d in names if d != "Periodo"]
    return {
        "source_url": entry["table_url"], "provenance": manifest,
        "years": years,
        "target_annual_years": sorted({year_of(periods[i]["label"]) for i in selected}),
        "annual_selection": "1 January" if entry["operation"] in {"ecp", "census"} else "calendar year",
        "units": cube.metadata.get("UNITS"), "dimensions": cube.dimensions,
        "compatible_dimensions": filters,
        "filter_rule": "Only dimensions in this table can be combined; no joins invent demographic intersections.",
        "observations": len(cube.tokens), "target_annual_observations": sum(selected_counts.values()),
        "missing_tokens": {t: counts[t] for t in sorted(MISSING) if counts[t]},
        "target_missing_tokens": {t: selected_counts[t] for t in sorted(MISSING) if selected_counts[t]},
        "target_missing_by_dimension": {d: dict(v) for d, v in missing_categories.items() if v},
        "geography": {d: {"national_and_regions": [v for v in categories if (v["code"] or "").startswith("CA")],
                           "other_entries": [v for v in categories if not (v["code"] or "").startswith("CA")]}
                      for d, categories in cube.dimensions.items()
                      if "comunidad" in d.lower() or d == "Totales Territoriales"},
        "negative_observations": sum(n for t, n in counts.items() if t not in MISSING and signed_number(t) < 0),
        "duplicate_coordinates": 0,  # read_px validates unique labels/codes and a complete dense grid.
        "metadata": cube.metadata, "samples": samples,
    }


def crosschecks(load):
    results = {}
    pop = load(56940)
    geo = geography(pop)
    ages = single_age_labels(pop)
    rows = []
    for year, territory, sex in product(TARGET, pop.dimensions[geo], pop.dimensions["Sexo"]):
        selection = {geo: territory["label"], "Sexo": sex["label"]}
        total = value(pop, year, **selection)
        leaves = [value(pop, year, **selection, **{"Edad simple": a}) for a in ages]
        require(all(v is not None for v in leaves), "Unavailable single age in target January data")
        require(sum(leaves) == total, "Population age leaves do not reconcile")
        require(total is not None and total > 0, "Missing/nonpositive resident denominator")
        if territory == pop.dimensions[geo][0] and sex == pop.dimensions["Sexo"][0]:
            rows.append({"year": year, "residents": str(total)})
    results["population"] = {"territory_sex_year_totals_checked": 540, "national": rows,
                             "excluded_overlapping_age": "85 y más años"}

    shares = []
    for table, dimension, domestic, foreign in [
        (56942, "Nacionalidad", "Española", "Extranjera"),
        (56943, "País de nacimiento", "España", "Extranjero"),
    ]:
        cube = load(table)
        g = geography(cube)
        checked = 0
        for year, territory, sex, age in product(TARGET, cube.dimensions[g], cube.dimensions["Sexo"],
                                                 cube.dimensions["Grupo quinquenal de edad"]):
            selection = {g: territory["label"], "Sexo": sex["label"],
                         "Grupo quinquenal de edad": age["label"]}
            total = value(cube, year, **selection)
            home = value(cube, year, **selection, **{dimension: domestic})
            abroad = value(cube, year, **selection, **{dimension: foreign})
            require(None not in (total, home, abroad) and home + abroad == total,
                    "Population domestic/foreign partition does not reconcile")
            population_share(abroad, total)
            if age == cube.dimensions["Grupo quinquenal de edad"][0]:
                require(total == value(pop, year, **{geo: territory["label"], "Sexo": sex["label"]}),
                        "ECP total differs between snapshots")
            checked += 1
        shares.append({"table": table, "matched_denominators": checked,
                       "denominator": "Same table, date, territory, sex and age; all nationalities/birthplaces"})
    results["population_shares"] = shares
    # Country-level census uses its own denominator, never a different ECP vintage.
    census = []
    for table, dimension in [(68521, "País de nacionalidad"), (68522, "País de nacimiento")]:
        cube = load(table)
        g = geography(cube)
        rows = []
        partitions = 0
        regions = [r for r in cube.dimensions[g] if (r["code"] or "").startswith("CA")]
        require(len(regions) == 20, "Census requires Spain and 19 communities/cities")
        for year, territory, sex in product(range(2021, 2026), regions, cube.dimensions["Sexo"]):
            select = {g: territory["label"], "Sexo": sex["label"]}
            total = value(cube, year, **select)
            parts = [value(cube, year, **select, **{dimension: c["label"]})
                     for c in cube.dimensions[dimension][1:]]
            require(None not in parts and sum(parts) == total, "Country leaves do not partition census total")
            for part in parts:
                population_share(part, total)
            partitions += 1
        for year in range(2021, 2026):
            total = value(cube, year)
            spain = value(cube, year, **{dimension: "España"})
            population_share(spain, total)
            rows.append({"year": year, "census_total": str(total), "ecp_total": str(value(pop, year)),
                         "difference": str(total - value(pop, year))})
        census.append({"table": table, "national_totals": rows,
                       "country_partitions_checked": partitions,
                       "territory_axis": g, "territory_count": len(cube.dimensions[g])})
    results["census_comparison"] = census
    del pop

    old_in, old_out, old_balance = [load(n) for n in (24312, 24316, 24319)]
    new_in, new_out, new_balance = [load(n) for n in (69691, 69706, 69762)]
    balance_counts = {}
    for kind, inc, out, bal, years in [("em", old_in, old_out, old_balance, range(2017, 2022)),
                                      ("emcr", new_in, new_out, new_balance, range(2021, 2025))]:
        count = 0
        age_dim = "Edad" if kind == "emcr" else "Grupo quinquenal de edad"
        for year, territory, sex, age, nationality in product(years, bal.dimensions[geography(bal)],
                bal.dimensions["Sexo"], bal.dimensions[age_dim], bal.dimensions["Nacionalidad"]):
            select = {"Sexo": sex["label"], age_dim: age["label"], "Nacionalidad": nationality["label"]}
            incoming = value(inc, year, **select, **{geography(inc): territory["label"]})
            outgoing = value(out, year, **select, **{geography(out): territory["label"]})
            expected = value(bal, year, **select, **{geography(bal): territory["label"]},
                             **({"Tipo de saldo": "Saldo exterior"} if kind == "emcr" else {}))
            require(None not in (incoming, outgoing, expected) and incoming - outgoing == expected,
                    f"{kind} exterior migration balance mismatch")
            count += 1
        balance_counts[kind] = count
    results["external_balance_checks"] = balance_counts
    results["migration_overlap_2021"] = {
        "old_em": {"immigration": str(value(old_in, 2021)), "emigration": str(value(old_out, 2021)),
                   "balance": str(value(old_balance, 2021))},
        "new_emcr": {"immigration": str(value(new_in, 2021)), "emigration": str(value(new_out, 2021)),
                     "balance": str(value(new_balance, 2021, **{"Tipo de saldo": "Saldo exterior"}))},
        "publication_rule": "Separate historical EM 2017–2020 and EMCR from 2021; no continuous line or growth across the break.",
    }
    internal = []
    for table, years, balance in [(24369, range(2017, 2022), load(24370)), (69741, range(2021, 2025), new_balance)]:
        cube = load(table)
        # Axis names/order differ in old EM; identify by meaning, never position.
        origin = next(d for d in cube.dimensions if "procedencia" in d.lower() or "origen" in d.lower())
        destination = next(d for d in cube.dimensions if "destino" in d.lower())
        regions = [c["label"] for c in cube.dimensions[origin] if re.match(r"\d{2} ", c["label"])]
        require(len(regions) == 19, "Expected 19 regions in origin/destination matrix")
        count = 0
        for year, sex in product(years, cube.dimensions["Sexo"]):
            balances = []
            for region in regions:
                incoming = sum(value(cube, year, **{origin: other, destination: region, "Sexo": sex["label"]})
                               for other in regions if other != region)
                outgoing = sum(value(cube, year, **{origin: region, destination: other, "Sexo": sex["label"]})
                               for other in regions if other != region)
                expected = value(balance, year, **{geography(balance): region, "Sexo": sex["label"]},
                                 **({"Tipo de saldo": "Saldo interior"} if table == 69741 else {}))
                require(incoming - outgoing == expected, "Origin/destination regional balance mismatch")
                if table == 69741:
                    # Totals in this matrix are interautonomous, not within-region moves.
                    require(incoming == value(cube, year, **{destination: region, "Sexo": sex["label"]}),
                            "Matrix incoming total mismatch")
                balances.append(expected)
                count += 1
            require(sum(balances) == 0, "Internal moves must not increase Spain's population")
        internal.append({"table": table, "region_sex_year_balances_checked": count})
    results["internal_migration"] = internal

    mnp = load(6567)
    regions = [c["label"] for c in mnp.dimensions[geography(mnp)] if re.match(r"\d{2} ", c["label"])]
    rows = []
    for year in range(2017, 2025):
        totals = {}
        for name, operation, concept in [
            ("births", "MNP Estadística de Nacimientos", "Nacimiento"),
            ("deaths", "MNP Estadística de Defunciones", "Defunción"),
            ("natural_change", "MNP Estadística de Nacimientos", "Crecimiento vegetativo"),
        ]:
            select = {"Operación": operation, "Conceptos Demográficos": concept}
            domestic = sum(value(mnp, year, **select, **{geography(mnp): r}) for r in regions)
            abroad = value(mnp, year, **select, **{geography(mnp): "Extranjero"})
            published = value(mnp, year, **select)
            require(domestic + abroad == published, "MNP resident and abroad partition mismatch")
            totals[name] = domestic
        require(totals["births"] - totals["deaths"] == totals["natural_change"], "MNP resident balance mismatch")
        rows.append({"year": year, **{k: str(v) for k, v in totals.items()}})
    results["resident_mnp"] = rows
    require(rows[-1]["natural_change"] == "-116056.0", "Resident MNP differs from saved 2024 release")

    acquisitions = load(15083)
    count = 0
    for year, territory, sex in product(TARGET, acquisitions.dimensions[geography(acquisitions)], acquisitions.dimensions["Sexo"]):
        select = {geography(acquisitions): territory["label"], "Sexo": sex["label"]}
        require(value(acquisitions, year, **select) == sum(value(acquisitions, year, **select,
                **{"Modo de adquisición": mode}) for mode in ("Residencia", "Otros")),
                "Acquisition routes do not reconcile")
        count += 1
    results["nationality_acquisition_mode_checks"] = count
    return results


def build_audit():
    config = catalogue()
    resources = {r["id"]: r for r in config["resources"]}
    require(len(resources) == len(config["resources"]), "Duplicate resources")
    require(len({d["id"] for d in config["datasets"]}) == len(config["datasets"]), "Duplicate datasets")
    manifests = {}
    for key, resource in resources.items():
        _, manifests[key] = read_resource(resource)

    def load(table):
        key = f"ine-{table}"
        raw, _ = read_resource(resources[key])
        return read_px(raw, parse_number=signed_number if key in SIGNED_TABLES else number)

    datasets = {}
    for entry in config["datasets"]:
        cube = load(entry["id"].removeprefix("ine-"))
        datasets[entry["id"]] = inventory(entry, cube, manifests[entry["resource_id"]])
    return {"schema_version": 1, "target_years": list(TARGET), "resources": manifests,
            "datasets": datasets, "checks": crosschecks(load)}


def audited_catalogue(report):
    config = catalogue()
    for entry in config["datasets"]:
        audit = report["datasets"][entry["id"]]
        entry["audit"] = {k: audit[k] for k in ("years", "target_annual_years", "annual_selection", "units", "geography",
                                                "compatible_dimensions", "target_missing_tokens")}
        entry["audit"]["dimension_sizes"] = {k: len(v) for k, v in audit["dimensions"].items()}
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = build_audit()
    for path, content in [(OUTPUT, encode(report)), (CATALOGUE, encode(audited_catalogue(report)))]:
        if args.write:
            path.write_text(content, encoding="utf-8")
        else:
            require(path.read_text(encoding="utf-8") == content, f"Stale audit: {path}")
    print(f"Verified {len(report['datasets'])} tables and {len(report['resources'])} source manifests offline.")


if __name__ == "__main__":
    main()
