import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { buildScheduleData, selectScheduleSeries, scheduleStyle, initialScheduleSelection,
  scheduleSelectionReducer, SCHEDULE_IDS, SCHEDULE_MEASURES, TOTAL_SCHEDULE_ID, SPAIN_ID } from "../src/lib/working-time.ts";
import { chartScale, countLabel, axisLabel, annotationIndex, EPA_ANNOTATION } from "../src/lib/annual-chart.ts";
import { rateLabel, lineSegments } from "../src/lib/annual-rates.ts";

const source = JSON.parse(readFileSync(new URL("../data/processed/epa-working-time-annual.json", import.meta.url), "utf8"));
const data = buildScheduleData(source);
const defaults = initialScheduleSelection();
const select = (overrides = {}, input = data) => selectScheduleSeries(input, { ...defaults, ...overrides });

test("schedule projection preserves every published non-total observation, identifier and unit", () => {
  assert.equal(data.series.length, 240);
  assert.equal(source.observations.filter((row) => row.schedule_id === TOTAL_SCHEDULE_ID).length, 1080);
  assert.equal(data.territories.length, 20);
  assert.equal("ages" in data, false);
  assert.deepEqual(data.schedules.map((item) => item.id), SCHEDULE_IDS);
  assert.deepEqual(data.years, [2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]);
  const rows = new Map(source.observations.map((row) => [`${row.series_id}/${row.year}`, row]));
  for (const series of data.series) {
    assert.equal(series.measureId, SCHEDULE_MEASURES[series.unit]);
    for (const [index, year] of data.years.entries()) {
      const row = rows.get(`${series.id}/${year}`);
      assert.equal(series.values[index], row.value);
      assert.equal(series.territoryId, row.territory_id);
      assert.equal(series.sexId, row.sex_id);
      assert.equal(series.scheduleId, row.schedule_id);
      assert.equal(series.measureId, row.measure_id);
    }
  }
  assert.equal(data.series.flatMap((item) => item.values).length, 2160);
});

test("defaults show two national percentage lines for both sexes and exclude the total", () => {
  const series = select();
  assert.deepEqual(series.map((item) => item.scheduleId), SCHEDULE_IDS);
  assert.ok(series.every((item) => item.isReference && item.territoryId === SPAIN_ID && item.sexId === 454 && item.unit === "percent"));
  assert.ok(series.every((item) => item.values.every((value) => value >= 0 && value <= 100)));
  assert.ok(select({ unit: "thousands" }).every((item) => item.values.every((value) => value > 100)));
});

test("each region/sex/schedule combination gets one matching Spain reference in either unit", () => {
  for (const unit of ["percent", "thousands"]) {
    const selected = select({ unit, regions: [9001, 9009], sexes: [452, 453], schedules: SCHEDULE_IDS });
    assert.equal(selected.length, 12);
    assert.equal(selected.filter((item) => item.isReference).length, 4);
    assert.ok(selected.every((item) => item.unit === unit && [452, 453].includes(item.sexId)));
    for (const regional of selected.filter((item) => !item.isReference)) {
      assert.equal(selected.filter((item) => item.isReference && item.scheduleId === regional.scheduleId && item.sexId === regional.sexId).length, 1);
    }
  }
});

test("switching units preserves filters and replaces values without mixing units; reset restores defaults", () => {
  let state = initialScheduleSelection();
  for (const [type, values] of [["regions", [9001, 9015]], ["sexes", [453]], ["schedules", [10759]]]) {
    state = scheduleSelectionReducer(state, { type, values });
  }
  const percentages = selectScheduleSeries(data, state);
  const countState = scheduleSelectionReducer(state, { type: "unit", unit: "thousands" });
  assert.deepEqual(countState, { ...state, unit: "thousands" });
  const counts = selectScheduleSeries(data, countState);
  const categories = (items) => items.map((item) => [item.territoryId, item.sexId, item.scheduleId]);
  assert.deepEqual(categories(counts), categories(percentages));
  assert.ok(counts.every((item) => item.unit === "thousands" && item.measureId === 20258));
  assert.ok(percentages.every((item) => item.unit === "percent" && item.measureId === 284300));
  assert.notDeepEqual(counts.map((item) => item.values), percentages.map((item) => item.values));
  assert.deepEqual(scheduleSelectionReducer(countState, { type: "unit", unit: "percent" }), state);
  const reset = scheduleSelectionReducer(countState, { type: "reset" });
  assert.deepEqual(reset, defaults);
  assert.deepEqual(selectScheduleSeries(data, reset), select());
});

test("empty filters default, repeated choices deduplicate, and unavailable filters fail", () => {
  assert.deepEqual(select({ regions: [SPAIN_ID, SPAIN_ID], sexes: [454, 454], schedules: [...SCHEDULE_IDS, 10759] }), select());
  assert.equal(select({ regions: [9001, 9001] }).length, 4);
  assert.equal(select({ sexes: [452, 453] }).length, 4);
  for (const unit of ["percent", "thousands"]) {
    const all = select({ unit, regions: data.territories.map((item) => item.id), sexes: [454, 452, 453] });
    assert.equal(all.length, 120);
    assert.equal(new Set(all.map((item) => item.id)).size, 120);
    assert.equal(all.filter((item) => item.isReference).length, 6);
  }
  for (const invalid of [{ schedules: [TOTAL_SCHEDULE_ID] }, { sexes: [451] }, { regions: [999] }, { unit: "euros" }]) {
    assert.throws(() => select(invalid), /Unknown/);
  }
});

test("schedule colours and markers are stable across filters and unit changes", () => {
  const selection = { regions: data.territories.map((item) => item.id), sexes: [454, 452, 453] };
  const percentages = select(selection);
  const counts = select({ ...selection, unit: "thousands" });
  assert.equal(new Set(percentages.map((item) => scheduleStyle(item, data).color)).size, 120);
  for (const [i, item] of percentages.entries()) {
    assert.deepEqual(scheduleStyle(item, data), scheduleStyle(counts[i], data));
  }
  for (const item of select({ regions: [9001], sexes: [452] })) {
    assert.deepEqual(scheduleStyle(item, data), scheduleStyle(percentages.find((candidate) => candidate.id === item.id), data));
  }
});

test("existing scales, formatting and EPA annotation work with both schedule measures", () => {
  const percent = chartScale(select().flatMap((item) => item.values), "percent");
  const counts = chartScale(select({ unit: "thousands" }).flatMap((item) => item.values), "thousands");
  assert.equal(percent.ticks[0], 0);
  assert.ok(percent.ceiling <= 100);
  assert.equal(counts.ticks[0], 0);
  assert.ok(counts.ceiling > Math.max(...select({ unit: "thousands" }).flatMap((item) => item.values)));
  assert.equal(countLabel(1234.5), "1.234,5");
  assert.ok(rateLabel(13.2).includes("13,2"));
  assert.ok(rateLabel(13.2).includes("%"));
  assert.equal(axisLabel(20, "percent"), "20 %");
  assert.equal(axisLabel(5000, "thousands"), "5.000");
  assert.equal(countLabel(null), "Sin dato");
  assert.equal(rateLabel(null), "Sin dato");
  assert.equal(annotationIndex(data.years, EPA_ANNOTATION), 4);
});

test("missing values in either unit remain gaps rather than zero or computed replacements", () => {
  for (const unit of ["percent", "thousands"]) {
    const changed = structuredClone(source);
    const row = changed.observations.find((r) => r.measure_id === SCHEDULE_MEASURES[unit] && r.schedule_id !== TOTAL_SCHEDULE_ID && r.year === 2020);
    row.value = null;
    const selected = select({ unit, regions: [row.territory_id], sexes: [row.sex_id], schedules: [row.schedule_id] }, buildScheduleData(changed));
    const item = selected.find((item) => item.id === row.series_id);
    assert.equal(item.values[3], null);
    assert.equal(lineSegments(item.values).length, 2);
    assert.equal(lineSegments(item.values).flat().length, 8);
  }
});

test("adapter rejects mismatched units, invalid percentages, duplicates and incomplete grids", () => {
  const wrongUnits = structuredClone(source);
  wrongUnits.dimensions.measure[0].unit = "euros";
  assert.throws(() => buildScheduleData(wrongUnits), /units/);
  for (const value of [100.1, -1, NaN, Infinity]) {
    const invalid = structuredClone(source);
    invalid.observations.find((r) => r.measure_id === 284300 && r.schedule_id !== TOTAL_SCHEDULE_ID).value = value;
    assert.throws(() => buildScheduleData(invalid), /Invalid schedule value/);
  }
  const duplicate = structuredClone(source);
  duplicate.observations.push(duplicate.observations.find((r) => r.schedule_id !== TOTAL_SCHEDULE_ID));
  assert.throws(() => buildScheduleData(duplicate), /duplicate/);
  const missing = structuredClone(source);
  missing.observations.pop();
  assert.throws(() => buildScheduleData(missing), /Incomplete/);
  const unknown = structuredClone(source);
  unknown.observations.find((r) => r.schedule_id !== TOTAL_SCHEDULE_ID).measure_id = 999;
  assert.throws(() => buildScheduleData(unknown), /Unknown measure/);
});
