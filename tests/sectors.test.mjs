import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { buildSectorData, selectSectorSeries, sectorStyle, SECTOR_IDS, SPAIN_ID, TOTAL_SECTOR_ID } from "../src/lib/sectors.ts";
import { chartScale, countLabel, axisLabel } from "../src/lib/annual-chart.ts";
import { lineSegments } from "../src/lib/annual-rates.ts";

const source = JSON.parse(readFileSync(new URL("../data/processed/epa-sectors-annual.json", import.meta.url), "utf8"));
const data = buildSectorData(source);

test("sector browser data preserves every non-total value and category identifier", () => {
  assert.equal(data.series.length, 240);
  assert.equal(source.observations.filter((row) => row.sector_id === TOTAL_SECTOR_ID).length, 540);
  assert.deepEqual(data.sectors.map((item) => item.id), SECTOR_IDS);
  assert.equal("ages" in data, false);
  const rows = new Map(source.observations.map((row) => [`${row.series_id}/${row.year}`, row]));
  for (const series of data.series) {
    assert.equal("ageId" in series, false);
    for (const [index, year] of data.years.entries()) {
      const original = rows.get(`${series.id}/${year}`);
      assert.equal(series.values[index], original.employed_thousands);
      assert.equal(series.territoryId, original.territory_id);
      assert.equal(series.sexId, original.sex_id);
      assert.equal(series.sectorId, original.sector_id);
    }
  }
  assert.equal(data.series.flatMap((item) => item.values).filter((value) => value === null).length, 40);
  assert.ok(Buffer.byteLength(JSON.stringify(data)) < 100_000);
});

test("sector defaults show four separate national series for both sexes", () => {
  const selected = selectSectorSeries(data, [], [], []);
  assert.equal(selected.length, 4);
  assert.deepEqual(selected.map((item) => item.sectorId), SECTOR_IDS);
  assert.ok(selected.every((item) => item.isReference && item.territoryId === SPAIN_ID && item.sexId === 454));
  assert.ok(selected.every((item) => item.label.includes("España · Ambos sexos")));
  assert.equal(selected.some((item) => item.sectorId === TOTAL_SECTOR_ID), false);
});

test("each selected sector and sex gets one matching Spain reference across multiple regions", () => {
  const selected = selectSectorSeries(data, [9001, 9009], [452, 453], [17161, 17164]);
  assert.equal(selected.length, 12);
  assert.equal(selected.filter((item) => item.isReference).length, 4);
  for (const regional of selected.filter((item) => !item.isReference)) {
    const matches = selected.filter((item) => item.isReference && item.sectorId === regional.sectorId && item.sexId === regional.sexId);
    assert.equal(matches.length, 1);
  }
  assert.ok(selected.every((item) => [452, 453].includes(item.sexId)));
  assert.ok(selected.every((item) => [17161, 17164].includes(item.sectorId)));
});

test("empty filters restore defaults and repeated/national choices do not duplicate lines", () => {
  const initial = selectSectorSeries(data, [], [], []);
  assert.deepEqual(selectSectorSeries(data, [SPAIN_ID, SPAIN_ID], [454, 454], [...SECTOR_IDS, 17161]), initial);
  assert.equal(selectSectorSeries(data, [9001, 9001], [], []).length, 8);
  assert.equal(selectSectorSeries(data, [], [452, 453], []).length, 8);
  selectSectorSeries(data, [9001], [452], [17161]);
  assert.deepEqual(selectSectorSeries(data, [], [], []), initial);
  assert.throws(() => selectSectorSeries(data, [], [], [TOTAL_SECTOR_ID]), /Unknown/);
  const all = selectSectorSeries(data, data.territories.map((item) => item.id), data.sexes.map((item) => item.id), SECTOR_IDS);
  assert.equal(all.length, 240);
  assert.equal(new Set(all.map((item) => item.id)).size, 240);
  assert.equal(all.filter((item) => item.isReference).length, 12);
});

test("sector colours and markers stay stable and distinguish national and regional lines", () => {
  const chosen = selectSectorSeries(data, [9001, 9009], [452, 453], [17161, 17164]);
  const all = selectSectorSeries(data, data.territories.map((item) => item.id), data.sexes.map((item) => item.id), SECTOR_IDS);
  assert.equal(new Set(all.map((item) => sectorStyle(item, data).color)).size, 240);
  for (const item of chosen) {
    assert.deepEqual(sectorStyle(item, data), sectorStyle(all.find((candidate) => candidate.id === item.id), data));
    if (item.isReference) assert.equal(sectorStyle(item, data).dash, "9 5");
  }
});

test("count scale accommodates every published value above 100 and handles empty/small selections", () => {
  for (const values of [data.series.flatMap((item) => item.values), [null, null], [0], [0.1, 0.5], [500], [22000]]) {
    const { ceiling, ticks } = chartScale(values, "thousands");
    assert.ok(ceiling > Math.max(0, ...values.filter((value) => value !== null)));
    assert.equal(ticks[0], 0);
    assert.equal(ticks.at(-1), ceiling);
    assert.ok(ticks.length >= 3 && ticks.length <= 7);
    assert.ok(ticks.every(Number.isFinite));
    assert.equal(new Set(ticks).size, ticks.length);
  }
  assert.equal(countLabel(null), "Sin dato");
  assert.equal(countLabel(0), "0,0");
  assert.equal(countLabel(1234.5), "1.234,5");
  assert.equal(countLabel(12.34), "12,34");
  assert.equal(axisLabel(5000, "thousands"), "5.000");
  assert.equal(axisLabel(20, "percent"), "20 %");
});

test("shared chart retains previous percentage scaling exactly", () => {
  for (const maximum of [0, 0.5, 5, 10, 25, 26, 50, 51, 99, 100]) {
    const bound = Math.max(5, maximum);
    const step = bound <= 25 ? 5 : bound <= 50 ? 10 : 20;
    const ceiling = Math.min(100, Math.ceil((bound + 1) / step) * step);
    assert.deepEqual(chartScale([null, maximum], "percent"), { ceiling,
      ticks: Array.from({ length: Math.ceil(ceiling / step) + 1 }, (_, index) => Math.min(index * step, ceiling)) });
  }
});

test("actual missing counts break lines and remain missing in selected series", () => {
  for (const series of data.series.filter((item) => item.values.includes(null))) {
    const selected = selectSectorSeries(data, [series.territoryId], [series.sexId], [series.sectorId]).find((item) => item.id === series.id);
    assert.deepEqual(selected.values, series.values);
    const points = lineSegments(selected.values).flat();
    assert.equal(points.length, series.values.filter((value) => value !== null).length);
    for (const segment of lineSegments(selected.values)) {
      segment.forEach((point, index) => {
        assert.notEqual(series.values[point.index], null);
        if (index) assert.equal(point.index, segment[index - 1].index + 1);
      });
    }
  }
});

test("sector adapter rejects invalid counts, duplicates, unknown categories and incomplete grids", () => {
  for (const value of [-1, Infinity, NaN]) {
    const invalid = structuredClone(source);
    invalid.observations.find((row) => row.sector_id !== TOTAL_SECTOR_ID).employed_thousands = value;
    assert.throws(() => buildSectorData(invalid), /Invalid count/);
  }
  const duplicate = structuredClone(source);
  duplicate.observations.push(duplicate.observations.find((row) => row.sector_id !== TOTAL_SECTOR_ID));
  assert.throws(() => buildSectorData(duplicate), /duplicate/);
  const missing = structuredClone(source);
  const removed = missing.observations.find((row) => row.sector_id !== TOTAL_SECTOR_ID).series_id;
  missing.observations = missing.observations.filter((row) => row.series_id !== removed);
  assert.throws(() => buildSectorData(missing), /Incomplete/);
  const unknown = structuredClone(source);
  unknown.observations[0].sector_id = 999;
  assert.throws(() => buildSectorData(unknown), /Unknown category/);
});
