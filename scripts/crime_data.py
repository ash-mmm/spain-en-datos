"""Offline, lossless readers for the saved crime PC-Axis tables.

This deliberately supports the dense PC-Axis subset in these snapshots, not the
entire format. Unknown values and unsupported structural features fail closed.
"""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from itertools import product
import math
import re

from scripts.fetch_crime_sources import catalogue, read_resource


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(token):
    if token in {"..", ".", "...", "....", ".....", "......", ":", ""}:
        return None
    try:
        value = Decimal(token)
    except InvalidOperation as error:
        raise ValueError(f"Unrecognised source value: {token!r}") from error
    require(value.is_finite() and value >= 0, f"Invalid count: {token}")
    return value


@dataclass
class Cube:
    metadata: dict
    dimensions: dict
    tokens: list
    encoding: str

    def records(self):
        for categories, token in zip(product(*self.dimensions.values()), self.tokens, strict=True):
            yield dict(zip(self.dimensions, categories, strict=True)), token

    def at(self, **labels):
        require(set(labels) == set(self.dimensions), "Selection must specify every source dimension")
        index = 0
        for name, categories in self.dimensions.items():
            matches = [i for i, item in enumerate(categories) if item["label"] == labels[name]]
            require(len(matches) == 1, f"Unknown/ambiguous {name}: {labels[name]}")
            index = index * len(categories) + matches[0]
        return self.tokens[index]


def read_px(raw, *, parse_number=number):
    declaration = re.search(rb'CODEPAGE="([^"]+)"', raw[:2000])
    require(declaration is not None, "Missing PC-Axis encoding")
    encoding = declaration[1].decode("ascii")
    text = raw.decode(encoding)
    fields = {}
    position = 0
    # Semicolons inside quoted metadata must not end the statement.
    pattern = re.compile(r'\s*([A-Z][A-Z0-9_-]*(?:\("[^"]*"\))?)\s*=((?:"[^"]*"|[^";])*);')
    for match in pattern.finditer(text):
        require(not text[position:match.start()].strip(), "Unsupported PC-Axis syntax")
        key, value = match.groups()
        require(key not in fields, f"Duplicate metadata field: {key}")
        fields[key] = value.strip()
        position = match.end()
    require(not text[position:].strip(), "Unparsed PC-Axis content")
    require("DATA" in fields, "Missing PC-Axis observations")
    require(not any(k.startswith(("CELLNOTE", "DATANOTE", "PRECISION", "VALUESX")) for k in fields),
            "Cell-specific metadata needs explicit reader support")

    def strings(key):
        value = fields.get(key, "")
        require(not re.sub(r'"[^"]*"|[\s,]', '', value), f"Invalid string list: {key}")
        return re.findall(r'"([^"]*)"', value)

    names = strings("STUB") + strings("HEADING")
    require(names and len(names) == len(set(names)), "Missing/duplicate dimensions")
    dimensions = {}
    for name in names:
        labels = strings(f'VALUES("{name}")')
        codes = strings(f'CODES("{name}")')
        # INE 56938 explicitly emits the literal placeholder "null" for every
        # birthplace code. Keep the declaration in metadata, not as fake IDs.
        if codes and len(codes) == len(labels) and set(codes) == {"null"}:
            codes = []
        require(labels and len(labels) == len(set(labels)), f"Duplicate/empty categories: {name}")
        require(not codes or (len(codes) == len(labels) and len(codes) == len(set(codes))),
                f"Invalid category codes: {name}")
        dimensions[name] = [{"code": codes[i] if codes else None, "label": label}
                            for i, label in enumerate(labels)]
    data = fields.pop("DATA")
    tokens = [match[1] if match[1] is not None else match[2]
              for match in re.finditer(r'"([^"]*)"|([^\s"]+)', data)]
    require(len(tokens) == math.prod(map(len, dimensions.values())), "Incomplete/extra observation grid")
    for token in set(tokens):
        parse_number(token)
    # Preserve every original metadata expression, including notes, source codes
    # and decimal precision. Raw bytes remain the authority.
    return Cube(fields, dimensions, tokens, encoding)


def load_sources():
    config = catalogue()
    resources = {r["id"]: r for r in config["resources"]}
    require(len(resources) == len(config["resources"]), "Duplicate resource IDs")
    datasets = {}
    for entry in config["datasets"]:
        raw, manifest = read_resource(resources[entry["resource_id"]])
        datasets[entry["id"]] = (read_px(raw), manifest)
    return config, resources, datasets


def territorial_rate(count, population):
    """Derived offences per 100,000 residents; never a percentage or person-risk."""
    count, population = number(count), number(population)
    if count is None or population is None:
        return None
    require(population > 0, "Population denominator must be positive")
    return count * Decimal(100000) / population
