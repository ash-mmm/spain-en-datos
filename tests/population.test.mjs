import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { buildPopulationData, populationChange, populationChartUnit, populationDefaults, populationReducer, populationValue, selectPopulationSeries } from "../src/lib/population.ts";
import { chartScale, axisLabel } from "../src/lib/annual-chart.ts";
import { lineSegments } from "../src/lib/annual-rates.ts";

const raw = JSON.parse(readFileSync(new URL("../data/processed/population-residents-annual.json", import.meta.url), "utf8"));
const data = buildPopulationData(raw);
const select = (filters = {}) => selectPopulationSeries(data, { ...populationDefaults, ...filters });

test("resident series and consecutive-year changes preserve the full prepared grid", () => {
  assert.equal(data.series.length, 240);
  assert.deepEqual(data.years, [2017,2018,2019,2020,2021,2022,2023,2024,2025]);
  for (const series of data.series) for (const [i, year] of data.years.entries()) {
    const row = (y) => raw.observations.find((r) => r.year === y && r.territory_id === series.territory && r.sex_id === series.sex && r.age_id === series.age);
    assert.equal(series.values.residents[i], row(year).value);
    assert.equal(series.values.change[i], row(year).value - row(year - 1).value);
    assert.equal(series.values["percent-change"][i], (row(year).value - row(year - 1).value) / row(year - 1).value * 100);
  }
  assert.equal(JSON.stringify(data).includes("source_category"), false);
  assert.equal(JSON.stringify(data).includes("sha256"), false);
});

test("defaults, matching references, deduplication and stable styles", () => {
  assert.equal(select().series.length, 1);
  assert.equal(select().series[0].id, "0/0/0");
  assert.equal(select().series[0].values.at(-1), 49128297);
  const filters = { territory: [5, 13, 5, 0], sex: [1, 2], age: [1, 3] };
  const chosen = select(filters).series;
  assert.equal(chosen.length, 12);
  assert.equal(chosen.filter((s) => s.isReference).length, 4);
  assert.equal(new Set(chosen.map((s) => s.id)).size, 12);
  assert.ok(!chosen.some((s) => s.id === "0/0/0"));
  for (const s of select({ ...filters, territory: [5], unit: "percent-change" }).series) {
    assert.deepEqual(s.style, chosen.find((x) => x.id === s.id).style);
  }
  assert.deepEqual(select({ territory: [], sex: [], age: [] }), select());
  assert.equal(select({ sex: [1, 2], age: [3] }).series.length, 2);
});

test("units preserve filters, reset returns defaults, excessive selections are explicit", () => {
  const state = { territory: [5], sex: [2], age: [3], unit: "residents" };
  assert.deepEqual(populationReducer(state, { type: "unit", unit: "change" }), { ...state, unit: "change" });
  assert.deepEqual(populationReducer(state, { type: "reset" }), populationDefaults);
  assert.deepEqual(populationReducer(state, { type: "filter", axis: "age", values: [1, 1, 3] }).age, [1, 3]);
  const large = select({ territory: data.dimensions.territory.map((c) => c.id), sex: [0, 1, 2], age: [0, 1, 2, 3] });
  assert.equal(large.total, 240); assert.deepEqual(large.series, []);
  assert.throws(() => select({ nationality: [0] }), /Unsupported/);
  assert.throws(() => select({ age: [999] }), /Unknown/);
});

test("zero and missing baselines do not become fabricated growth rates", () => {
  assert.deepEqual(populationChange(105, 100), { change: 5, percent: 5 });
  assert.deepEqual(populationChange(80, 100), { change: -20, percent: -20 });
  assert.deepEqual(populationChange(10, 0), { change: 10, percent: null });
  assert.deepEqual(populationChange(0, 0), { change: 0, percent: null });
  assert.deepEqual(populationChange(100, null), { change: null, percent: null });
  const missing = structuredClone(raw);
  missing.observations.find((r) => r.territory_id === 0 && r.sex_id === 0 && r.age_id === 0 && r.year === 2020).value = null;
  const series = buildPopulationData(missing).series.find((s) => s.id === "0/0/0");
  assert.equal(series.values.residents[3], null);
  assert.equal(series.values.change[3], null); assert.equal(series.values.change[4], null);
  assert.equal(lineSegments(series.values.residents).length, 2);
});

test("signed scales contain negatives, zero and growth beyond 100 percent", () => {
  for (const unit of ["change", "percent-change"]) for (const values of [[-5000, 10000], [-5, -2], [0, 0], [null, null], [150, 250], [-0.05, 0.03]]) {
    const s = chartScale(values, unit);
    assert.ok(s.floor <= Math.min(0, ...values.filter((v) => v !== null)));
    assert.ok(s.ceiling >= Math.max(0, ...values.filter((v) => v !== null)));
    assert.ok(s.ceiling > s.floor); assert.ok(s.ticks.includes(0));
    assert.equal(s.ticks[0], s.floor); assert.equal(s.ticks.at(-1), s.ceiling);
    for (const v of values.filter((v) => v !== null)) assert.ok((v - s.floor) / (s.ceiling - s.floor) >= 0 && (v - s.floor) / (s.ceiling - s.floor) <= 1);
  }
  assert.equal(populationChartUnit("residents"), "count");
  assert.equal(axisLabel(-2.5, "percent-change"), "-2,5 %");
  assert.equal(populationValue(null, "residents"), "Sin dato");
  assert.equal(populationValue(1500, "residents"), "1.500");
  assert.equal(populationValue(-2.3456, "percent-change"), "-2,35 %");
});

test("invalid counts, dates, categories, duplicates and missing baseline fail", () => {
  for (const mutate of [
    (p) => { p.observations.push(p.observations[0]); },
    (p) => { p.observations.shift(); },
    (p) => { p.observations[0].value = -1; },
    (p) => { p.observations[0].value = 1.5; },
    (p) => { p.observations[0].date = "2016-07-01"; },
    (p) => { p.observations[0].sex_id = 7; },
    (p) => { p.indicator.years = [2017, 2019]; },
  ]) { const p = structuredClone(raw); mutate(p); assert.throws(() => buildPopulationData(p)); }
});
