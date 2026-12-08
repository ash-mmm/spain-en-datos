import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { buildHousingPanel, housingChartUnit, housingHighlights, housingHref, housingReducer, housingTopics, housingValue, selectHousingSeries } from "../src/lib/housing.ts";
import { chartScale } from "../src/lib/annual-chart.ts";
import { lineSegments } from "../src/lib/annual-rates.ts";

const ids = [...new Set(housingTopics.flatMap((p) => p.panels))];
const raw = Object.fromEntries(ids.map((id) => [id,JSON.parse(readFileSync(new URL(`../data/processed/housing-${id}.json`,import.meta.url),"utf8"))]));
const panels = Object.fromEntries(ids.map((id) => [id,buildHousingPanel(raw[id])]));
const option = (p,axis,key) => p.axes.find((a) => a.key === axis).options.find((o) => o.key === key).id;

test("all nine tabs have distinct routes and usable defaults, with source-specific dimensions", () => {
  assert.equal(housingTopics.length,9);
  assert.equal(new Set(housingTopics.map((p) => housingHref(p.id))).size,9);
  for (const p of Object.values(panels)) {
    const {series} = selectHousingSeries(p,{});
    assert.ok(series.length > 0);
    assert.ok(series.every((s) => s.values.length === p.years.length && s.values.some((v) => v !== null)));
    assert.ok(p.axes.every((a) => !["age","sex","nationality"].includes(a.key)));
    assert.ok(p.sources.length > 0);
  }
  assert.equal(housingHref("panorama"),"/vivienda");
});

test("every browser series preserves its prepared values and strips bulky provenance", () => {
  for (const id of ids) {
    const p = panels[id];
    assert.equal(p.series.length*p.years.length,raw[id].observations.length);
    for (const row of raw[id].observations) {
      const key=p.axes.map((a) => row.dimensions[a.key]).join("/");
      assert.equal(p.series.find((s) => s.id===key).values[p.years.indexOf(row.year)],row.value);
    }
    assert.equal(JSON.stringify(p).includes('"source_refs"'),false);
  }
});

test("multiple regions and categories retain matching deduplicated national references", () => {
  const p=panels.construction;
  const selection={territory:[option(p,"territory","05"),option(p,"territory","13"),option(p,"territory","05")],
    category:[option(p,"category","Iniciadas"),option(p,"category","Terminadas")]};
  const {series}=selectHousingSeries(p,selection);
  assert.equal(series.length,6);
  assert.equal(series.filter((s) => s.isReference).length,2);
  assert.equal(new Set(series.map((s) => s.id)).size,6);
  const narrowed=selectHousingSeries(p,{...selection,category:[option(p,"category","Terminadas")]}).series;
  for (const s of narrowed) assert.deepEqual(s.style,series.find((r) => r.id===s.id).style);
  assert.deepEqual(selectHousingSeries(p,{territory:[],category:[]}),selectHousingSeries(p,{}));
  assert.deepEqual(housingReducer(selection,{type:"reset"}),{});
});

test("rental amounts use Canarias defaults without an invented Spain line; effort remains national", () => {
  for (const id of ["rent-monthly","rent-m2"]) {
    const p=panels[id];
    assert.ok(selectHousingSeries(p,{}).series[0].label.startsWith("Canarias"));
    const series=selectHousingSeries(p,{territory:[option(p,"territory","15"),option(p,"territory","16")]}).series;
    assert.equal(series.length,2);
    assert.ok(series.every((s) => !s.isReference));
    assert.ok(series[0].values.slice(0,4).every((v) => v===null));
    assert.equal(p.years.at(-1),2024);
  }
  assert.equal(panels.overburden.axes[0].options.length,1);
  assert.throws(() => selectHousingSeries(panels.overburden,{age:[0]}),/Unsupported/);
});

test("coverage gaps break lines, census is a single snapshot, and units have suitable scales", () => {
  const series=selectHousingSeries(panels.qualifications,{}).series;
  assert.ok(series.every((s) => s.values[7]===null));
  assert.equal(lineSegments(series[0].values).length,2);
  assert.equal(housingValue(null,"count"),"Sin dato");
  assert.equal(housingValue(0,"count"),"0");
  assert.match(housingValue(1234.5,"euros_m2"),/1.234,50.*€\/m²/);
  assert.deepEqual(panels.vacancy.years,[2021]);
  assert.equal(panels.vacancy.snapshot,true);
  assert.equal(panels.stock.snapshot,false);
  assert.ok(chartScale([25000000],housingChartUnit("count")).ceiling>=25000000);
  assert.ok(chartScale([165],housingChartUnit("index")).ceiling>100);
});

test("overview values and years come directly from the detailed source series", () => {
  const highlights=housingHighlights(housingTopics[0].panels.map((id) => panels[id]));
  assert.equal(highlights[0].value,80792);
  assert.equal(highlights[0].year,2025);
  assert.equal(highlights[2].year,2024);
  assert.equal(highlights[3].value,73.3);
  for (const h of highlights) {
    assert.ok(panels[h.id].series.some((s) => s.values.at(-1)===h.value && s.values[0]===h.firstValue));
    assert.ok(housingTopics.some((t) => t.id===h.topic));
  }
});

test("excessive combinations are reported, and malformed exports/selections fail", () => {
  const p=panels["protected-promoter"];
  const selected=Object.fromEntries(p.axes.map((a) => [a.key,a.options.map((o) => o.id)]));
  const result=selectHousingSeries(p,selected);
  assert.equal(result.total,240); assert.deepEqual(result.series,[]);
  const duplicate=structuredClone(raw.construction);duplicate.observations.push(duplicate.observations[0]);
  assert.throws(() => buildHousingPanel(duplicate),/Duplicate/);
  const missing=structuredClone(raw.construction);missing.observations.pop();
  assert.throws(() => buildHousingPanel(missing),/Incomplete/);
  const invalid=structuredClone(raw.construction);invalid.observations[0].value=-1;
  assert.throws(() => buildHousingPanel(invalid),/Invalid housing value/);
  assert.throws(() => selectHousingSeries(p,{territory:[999]}),/Unknown/);
});
