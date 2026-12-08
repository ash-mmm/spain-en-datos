import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { buildSalaryData, selectSalarySeries, salaryStyle, MEASURE_IDS, SPAIN_ID, BOTH_SEXES_ID } from "../src/lib/salaries.ts";
import { chartScale, euroLabel, axisLabel, annotationIndex, EPA_ANNOTATION } from "../src/lib/annual-chart.ts";
import { lineSegments } from "../src/lib/annual-rates.ts";

const source = JSON.parse(readFileSync(new URL("../data/processed/salary-annual.json", import.meta.url), "utf8"));
const data = buildSalaryData(source);

test("salary browser data preserves all values and identifiers for 2017–2024", () => {
  assert.equal(data.series.length, 108);
  assert.deepEqual(data.years, [2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]);
  assert.equal(data.territories.length, 18);
  assert.equal("ages" in data, false);
  assert.deepEqual(data.measures.map((item) => item.id), MEASURE_IDS);
  const rows = new Map(source.observations.map((row) => [`${row.series_id}/${row.year}`, row]));
  for (const series of data.series) {
    for (const [index, year] of data.years.entries()) {
      const row = rows.get(`${series.id}/${year}`);
      assert.equal(series.values[index], row.gross_annual_euros);
      assert.equal(series.territoryId, row.territory_id);
      assert.equal(series.sexId, row.sex_id);
      assert.equal(series.measureId, row.measure_id);
    }
  }
  assert.equal(data.series.flatMap((item) => item.values).length, 864);
  assert.equal(data.series.some((item) => item.values.includes(null)), false);
});

test("salary defaults show Spain, both sexes, mean and median with published precision", () => {
  const selected = selectSalarySeries(data, [], [], []);
  assert.deepEqual(selected.map((item) => item.measureId), MEASURE_IDS);
  assert.ok(selected.every((item) => item.isReference && item.territoryId === SPAIN_ID && item.sexId === BOTH_SEXES_ID));
  assert.deepEqual(selected[0].values, [23646.5, 24009.12, 24395.98, 25165.51, 25896.82, 26948.87, 28049.94, 29540.26]);
  assert.deepEqual(selected[1].values, [19830.12, 20078.44, 20351.02, 20920.12, 21638.69, 22383.11, 23349, 24497.17]);
});

test("multiple regions retain exactly one matching Spain reference per sex and measure", () => {
  const selected = selectSalarySeries(data, [9001, 9009], [452, 453], MEASURE_IDS);
  assert.equal(selected.length, 12);
  assert.equal(selected.filter((item) => item.isReference).length, 4);
  for (const regional of selected.filter((item) => !item.isReference)) {
    assert.equal(selected.filter((item) => item.isReference && item.sexId === regional.sexId && item.measureId === regional.measureId).length, 1);
  }
  assert.ok(selected.every((item) => [452, 453].includes(item.sexId)));
});

test("salary filters deduplicate, restore defaults and reject unavailable dimensions", () => {
  const defaults = selectSalarySeries(data, [], [], []);
  assert.deepEqual(selectSalarySeries(data, [SPAIN_ID, SPAIN_ID], [451, 451], [...MEASURE_IDS, MEASURE_IDS[0]]), defaults);
  assert.equal(selectSalarySeries(data, [9001, 9001], [], []).length, 4);
  assert.equal(selectSalarySeries(data, [], [452, 453], []).length, 4);
  selectSalarySeries(data, [9001], [452], [MEASURE_IDS[0]]);
  assert.deepEqual(selectSalarySeries(data, [], [], []), defaults);
  for (const id of [9015, 8995]) assert.throws(() => selectSalarySeries(data, [id], [], []), /Unknown/);
  assert.throws(() => selectSalarySeries(data, [], [454], []), /Unknown/);
  assert.throws(() => selectSalarySeries(data, [], [], [298144]), /Unknown/);
  const all = selectSalarySeries(data, data.territories.map((item) => item.id), [451, 452, 453], MEASURE_IDS);
  assert.equal(all.length, 108);
  assert.equal(new Set(all.map((item) => item.id)).size, 108);
  assert.equal(all.filter((item) => item.isReference).length, 6);
});

test("salary line styles are stable and distinct across selection changes", () => {
  const all = selectSalarySeries(data, data.territories.map((item) => item.id), [451, 452, 453], MEASURE_IDS);
  assert.equal(new Set(all.map((item) => salaryStyle(item, data).color)).size, 108);
  for (const item of selectSalarySeries(data, [9001, 9009], [452, 453], MEASURE_IDS)) {
    assert.deepEqual(salaryStyle(item, data), salaryStyle(all.find((candidate) => candidate.id === item.id), data));
    if (item.isReference) assert.equal(salaryStyle(item, data).dash, "9 5");
  }
});

test("euro formatting preserves cents, handles zero/missing and uses a zero-based uncapped scale", () => {
  assert.equal(euroLabel(29540.26).replace(/\s/g, " "), "29.540,26 €");
  assert.equal(euroLabel(23349).replace(/\s/g, " "), "23.349,00 €");
  assert.equal(euroLabel(0).replace(/\s/g, " "), "0,00 €");
  assert.equal(euroLabel(null), "Sin dato");
  assert.equal(axisLabel(30000, "euros"), "30.000 €");
  for (const values of [data.series.flatMap((item) => item.values), [null, null], [0], [0.5]]) {
    const { ceiling, ticks } = chartScale(values, "euros");
    assert.ok(ceiling > Math.max(0, ...values.filter((v) => v !== null)));
    assert.equal(ticks[0], 0);
    assert.equal(ticks.at(-1), ceiling);
  }
});

test("methodology annotation is opt-in and EPA still marks 2021", () => {
  assert.equal(annotationIndex(data.years), -1);
  assert.equal(annotationIndex(data.years, EPA_ANNOTATION), 4);
  assert.equal(annotationIndex([2017, 2018], EPA_ANNOTATION), -1);
});

test("future missing salaries remain gaps through filtering and line construction", () => {
  const changed = structuredClone(source);
  const row = changed.observations.find((item) => item.year === 2020);
  row.gross_annual_euros = null;
  const changedData = buildSalaryData(changed);
  const selected = selectSalarySeries(changedData, [row.territory_id], [row.sex_id], [row.measure_id]);
  const series = selected.find((item) => item.id === row.series_id);
  assert.equal(series.values[3], null);
  const segments = lineSegments(series.values);
  assert.equal(segments.length, 2);
  assert.equal(segments.flat().length, 7);
  assert.ok(segments.flat().every((point) => point.index !== 3));
});

test("salary adapter rejects invalid values, duplicate observations, unknown categories and missing years", () => {
  for (const value of [-1, Infinity, NaN]) {
    const invalid = structuredClone(source);
    invalid.observations[0].gross_annual_euros = value;
    assert.throws(() => buildSalaryData(invalid), /Invalid salary/);
  }
  const duplicate = structuredClone(source);
  duplicate.observations.push(duplicate.observations[0]);
  assert.throws(() => buildSalaryData(duplicate), /duplicate/);
  const missing = structuredClone(source);
  missing.observations.pop();
  assert.throws(() => buildSalaryData(missing), /Incomplete/);
  const unknown = structuredClone(source);
  unknown.observations[0].measure_id = 999;
  assert.throws(() => buildSalaryData(unknown), /Unknown category/);
});
