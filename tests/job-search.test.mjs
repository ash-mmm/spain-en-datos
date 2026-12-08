import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { buildSearchData, selectSearchSeries, searchStyle, SEARCH_IDS, DEFAULT_SEARCH_IDS,
  FOUND_JOB_ID, TOTAL_SEARCH_ID, SPAIN_ID } from "../src/lib/job-search.ts";
import { chartScale, countLabel, annotationIndex, EPA_ANNOTATION } from "../src/lib/annual-chart.ts";
import { lineSegments } from "../src/lib/annual-rates.ts";

const source = JSON.parse(readFileSync(new URL("../data/processed/epa-job-search-annual.json", import.meta.url), "utf8"));
const data = buildSearchData(source);

test("search projection preserves all non-total observations and category identifiers", () => {
  assert.equal(data.series.length, 420);
  assert.equal(data.series.flatMap((item) => item.values).length, 3780);
  assert.equal(source.observations.filter((row) => row.search_id === TOTAL_SEARCH_ID).length, 540);
  assert.equal(data.territories.length, 20);
  assert.equal("ages" in data, false);
  assert.deepEqual(data.years, [2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]);
  const rows = new Map(source.observations.map((row) => [`${row.series_id}/${row.year}`, row]));
  for (const series of data.series) {
    for (const [index, year] of data.years.entries()) {
      const row = rows.get(`${series.id}/${year}`);
      assert.equal(series.values[index], row.unemployed_thousands);
      assert.equal(series.territoryId, row.territory_id);
      assert.equal(series.sexId, row.sex_id);
      assert.equal(series.searchId, row.search_id);
    }
  }
});

test("defaults show six chronological duration bands for Spain/both sexes, with found-job separate", () => {
  assert.deepEqual(data.searches.map((item) => item.id), [10778, 10779, 10780, 10774, 10775, 10776, 10777]);
  const selected = selectSearchSeries(data, [], [], []);
  assert.deepEqual(selected.map((item) => item.searchId), DEFAULT_SEARCH_IDS);
  assert.ok(selected.every((item) => item.isReference && item.territoryId === SPAIN_ID && item.sexId === 454));
  assert.equal(selected.some((item) => item.searchId === FOUND_JOB_ID), false);
  assert.deepEqual(selectSearchSeries(data, [], [], [...SEARCH_IDS].reverse()).map((item) => item.searchId), SEARCH_IDS);
  const found = selectSearchSeries(data, [], [], [FOUND_JOB_ID]);
  assert.equal(found.length, 1);
  assert.equal(found[0].searchId, FOUND_JOB_ID);
});

test("multiple regions retain exactly one matching Spain reference per sex and category", () => {
  const selected = selectSearchSeries(data, [9001, 9009], [452, 453], [10775, FOUND_JOB_ID]);
  assert.equal(selected.length, 12);
  assert.equal(selected.filter((item) => item.isReference).length, 4);
  for (const regional of selected.filter((item) => !item.isReference)) {
    assert.equal(selected.filter((item) => item.isReference && item.sexId === regional.sexId && item.searchId === regional.searchId).length, 1);
  }
  assert.ok(selected.every((item) => [452, 453].includes(item.sexId)));
});

test("empty/reset selections restore six defaults, duplicates collapse and all categories stay selectable", () => {
  const defaults = selectSearchSeries(data, [], [], []);
  assert.deepEqual(selectSearchSeries(data, [SPAIN_ID, SPAIN_ID], [454, 454], [...DEFAULT_SEARCH_IDS, 10778]), defaults);
  assert.equal(selectSearchSeries(data, [9001, 9001], [], []).length, 12);
  assert.equal(selectSearchSeries(data, [], [452, 453], []).length, 12);
  selectSearchSeries(data, [8995], [453], [FOUND_JOB_ID]);
  assert.deepEqual(selectSearchSeries(data, [], [], []), defaults);
  const all = selectSearchSeries(data, data.territories.map((item) => item.id), [454, 452, 453], SEARCH_IDS);
  assert.equal(all.length, 420);
  assert.equal(new Set(all.map((item) => item.id)).size, 420);
  assert.equal(all.filter((item) => item.isReference).length, 21);
  assert.throws(() => selectSearchSeries(data, [], [], [TOTAL_SEARCH_ID]), /Unknown/);
  assert.throws(() => selectSearchSeries(data, [999], [], []), /Unknown/);
  assert.throws(() => selectSearchSeries(data, [], [451], []), /Unknown/);
});

test("line styles remain stable when optional categories or additional regions are selected", () => {
  const all = selectSearchSeries(data, data.territories.map((item) => item.id), [454, 452, 453], SEARCH_IDS);
  assert.equal(new Set(all.map((item) => searchStyle(item, data).color)).size, 420);
  for (const item of selectSearchSeries(data, [9001, 9009], [452, 453], [])) {
    assert.deepEqual(searchStyle(item, data), searchStyle(all.find((other) => other.id === item.id), data));
    if (item.isReference) assert.equal(searchStyle(item, data).dash, "9 5");
  }
});

test("Melilla/women/found-job/2025 remains missing through filtering and line construction", () => {
  const selected = selectSearchSeries(data, [8995], [453], [FOUND_JOB_ID]);
  const regional = selected.find((item) => item.territoryId === 8995);
  assert.equal(selected.length, 2);
  assert.equal(regional.values.at(-1), null);
  assert.equal(countLabel(regional.values.at(-1)), "Sin dato");
  assert.equal(data.series.flatMap((item) => item.values).filter((value) => value === null).length, 1);
  const points = lineSegments(regional.values).flat();
  assert.equal(points.length, 8);
  assert.ok(points.every((point) => point.index < 8));
  const interior = [...regional.values];
  interior[3] = null;
  assert.equal(lineSegments(interior).length, 2);
  assert.equal(lineSegments(interior).flat().length, 7);
});

test("count scale starts at zero, fits national counts above 100 and retains the EPA annotation", () => {
  const values = data.series.flatMap((item) => item.values);
  const { ceiling, ticks } = chartScale(values, "thousands");
  assert.ok(ceiling > Math.max(...values.filter((value) => value !== null)));
  assert.ok(ceiling > 100);
  assert.equal(ticks[0], 0);
  assert.equal(ticks.at(-1), ceiling);
  assert.equal(countLabel(1234.5), "1.234,5");
  assert.equal(countLabel(0), "0,0");
  assert.equal(annotationIndex(data.years, EPA_ANNOTATION), 4);
});

test("adapter rejects wrong units, invalid counts, duplicate rows and incomplete or unknown categories", () => {
  const wrongUnit = structuredClone(source);
  wrongUnit.indicator.unit = "percent";
  assert.throws(() => buildSearchData(wrongUnit), /Unexpected search unit/);
  for (const value of [-1, NaN, Infinity]) {
    const changed = structuredClone(source);
    changed.observations.find((row) => row.search_id !== TOTAL_SEARCH_ID).unemployed_thousands = value;
    assert.throws(() => buildSearchData(changed), /Invalid count/);
  }
  const duplicate = structuredClone(source);
  duplicate.observations.push(duplicate.observations.find((row) => row.search_id !== TOTAL_SEARCH_ID));
  assert.throws(() => buildSearchData(duplicate), /duplicate/);
  const missing = structuredClone(source);
  missing.observations.pop();
  assert.throws(() => buildSearchData(missing), /Incomplete/);
  const unknown = structuredClone(source);
  unknown.observations[0].search_id = 999;
  assert.throws(() => buildSearchData(unknown), /Unknown category/);
});
