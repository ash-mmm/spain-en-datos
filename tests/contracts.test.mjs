import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { buildContractData, selectContractSeries, contractStyle, initialContractSelection,
  contractSelectionReducer, CONTRACT_IDS, CONTRACT_MEASURES, TOTAL_CONTRACT_ID, SPAIN_ID } from "../src/lib/contracts.ts";
import { chartScale, countLabel, axisLabel, annotationIndex, EPA_ANNOTATION } from "../src/lib/annual-chart.ts";
import { rateLabel, lineSegments } from "../src/lib/annual-rates.ts";

const source = JSON.parse(readFileSync(new URL("../data/processed/epa-contracts-annual.json", import.meta.url), "utf8"));
const data = buildContractData(source);
const defaults = initialContractSelection();
const select = (overrides = {}, input = data) => selectContractSeries(input, { ...defaults, ...overrides });

test("contract projection preserves every published non-total observation, identifier and unit", () => {
  assert.equal(data.series.length, 240);
  assert.equal(source.observations.filter((row) => row.contract_id === TOTAL_CONTRACT_ID).length, 1080);
  assert.equal(data.territories.length, 20);
  assert.equal("ages" in data, false);
  assert.deepEqual(data.contracts.map((item) => item.id), CONTRACT_IDS);
  assert.deepEqual(data.years, [2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]);
  const rows = new Map(source.observations.map((row) => [`${row.series_id}/${row.year}`, row]));
  for (const series of data.series) {
    assert.equal(series.measureId, CONTRACT_MEASURES[series.unit]);
    for (const [index, year] of data.years.entries()) {
      const row = rows.get(`${series.id}/${year}`);
      assert.equal(series.values[index], row.value);
      assert.equal(series.territoryId, row.territory_id);
      assert.equal(series.sexId, row.sex_id);
      assert.equal(series.contractId, row.contract_id);
      assert.equal(series.measureId, row.measure_id);
    }
  }
  assert.equal(data.series.flatMap((item) => item.values).length, 2160);
});

test("defaults show two national percentage lines for both sexes and exclude the total", () => {
  const series = select();
  assert.deepEqual(series.map((item) => item.contractId), CONTRACT_IDS);
  assert.ok(series.every((item) => item.isReference && item.territoryId === SPAIN_ID && item.sexId === 454 && item.unit === "percent"));
  assert.ok(series.every((item) => item.values.every((value) => value >= 0 && value <= 100)));
  assert.ok(select({ unit: "thousands" }).every((item) => item.values.every((value) => value > 100)));
});

test("each region/sex/contract combination gets one matching Spain reference in either unit", () => {
  for (const unit of ["percent", "thousands"]) {
    const selected = select({ unit, regions: [9001, 9009], sexes: [452, 453], contracts: CONTRACT_IDS });
    assert.equal(selected.length, 12);
    assert.equal(selected.filter((item) => item.isReference).length, 4);
    assert.ok(selected.every((item) => item.unit === unit && [452, 453].includes(item.sexId)));
    for (const regional of selected.filter((item) => !item.isReference)) {
      assert.equal(selected.filter((item) => item.isReference && item.contractId === regional.contractId && item.sexId === regional.sexId).length, 1);
    }
  }
});

test("switching units preserves filters and replaces values without mixing units; reset restores defaults", () => {
  let state = initialContractSelection();
  for (const [type, values] of [["regions", [9001, 9015]], ["sexes", [453]], ["contracts", [10755]]]) {
    state = contractSelectionReducer(state, { type, values });
  }
  const percentages = selectContractSeries(data, state);
  const countState = contractSelectionReducer(state, { type: "unit", unit: "thousands" });
  assert.deepEqual(countState, { ...state, unit: "thousands" });
  const counts = selectContractSeries(data, countState);
  const categories = (items) => items.map((item) => [item.territoryId, item.sexId, item.contractId]);
  assert.deepEqual(categories(counts), categories(percentages));
  assert.ok(counts.every((item) => item.unit === "thousands" && item.measureId === 20258));
  assert.ok(percentages.every((item) => item.unit === "percent" && item.measureId === 284300));
  assert.notDeepEqual(counts.map((item) => item.values), percentages.map((item) => item.values));
  assert.deepEqual(contractSelectionReducer(countState, { type: "unit", unit: "percent" }), state);
  const reset = contractSelectionReducer(countState, { type: "reset" });
  assert.deepEqual(reset, defaults);
  assert.deepEqual(selectContractSeries(data, reset), select());
});

test("empty filters default, repeated choices deduplicate, and unavailable filters fail", () => {
  assert.deepEqual(select({ regions: [SPAIN_ID, SPAIN_ID], sexes: [454, 454], contracts: [...CONTRACT_IDS, 10755] }), select());
  assert.equal(select({ regions: [9001, 9001] }).length, 4);
  assert.equal(select({ sexes: [452, 453] }).length, 4);
  for (const unit of ["percent", "thousands"]) {
    const all = select({ unit, regions: data.territories.map((item) => item.id), sexes: [454, 452, 453] });
    assert.equal(all.length, 120);
    assert.equal(new Set(all.map((item) => item.id)).size, 120);
    assert.equal(all.filter((item) => item.isReference).length, 6);
  }
  for (const invalid of [{ contracts: [TOTAL_CONTRACT_ID] }, { sexes: [451] }, { regions: [999] }, { unit: "euros" }]) {
    assert.throws(() => select(invalid), /Unknown/);
  }
});

test("contract colours and markers are stable across filters and unit changes", () => {
  const selection = { regions: data.territories.map((item) => item.id), sexes: [454, 452, 453] };
  const percentages = select(selection);
  const counts = select({ ...selection, unit: "thousands" });
  assert.equal(new Set(percentages.map((item) => contractStyle(item, data).color)).size, 120);
  for (const [i, item] of percentages.entries()) {
    assert.deepEqual(contractStyle(item, data), contractStyle(counts[i], data));
  }
  for (const item of select({ regions: [9001], sexes: [452] })) {
    assert.deepEqual(contractStyle(item, data), contractStyle(percentages.find((candidate) => candidate.id === item.id), data));
  }
});

test("existing scales, formatting and EPA annotation work with both contract measures", () => {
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
    const row = changed.observations.find((r) => r.measure_id === CONTRACT_MEASURES[unit] && r.contract_id !== TOTAL_CONTRACT_ID && r.year === 2020);
    row.value = null;
    const selected = select({ unit, regions: [row.territory_id], sexes: [row.sex_id], contracts: [row.contract_id] }, buildContractData(changed));
    const item = selected.find((item) => item.id === row.series_id);
    assert.equal(item.values[3], null);
    assert.equal(lineSegments(item.values).length, 2);
    assert.equal(lineSegments(item.values).flat().length, 8);
  }
});

test("adapter rejects mismatched units, invalid percentages, duplicates and incomplete grids", () => {
  const wrongUnits = structuredClone(source);
  wrongUnits.dimensions.measure[0].unit = "euros";
  assert.throws(() => buildContractData(wrongUnits), /units/);
  for (const value of [100.1, -1, NaN, Infinity]) {
    const invalid = structuredClone(source);
    invalid.observations.find((r) => r.measure_id === 284300 && r.contract_id !== TOTAL_CONTRACT_ID).value = value;
    assert.throws(() => buildContractData(invalid), /Invalid contract value/);
  }
  const duplicate = structuredClone(source);
  duplicate.observations.push(duplicate.observations.find((r) => r.contract_id !== TOTAL_CONTRACT_ID));
  assert.throws(() => buildContractData(duplicate), /duplicate/);
  const missing = structuredClone(source);
  missing.observations.pop();
  assert.throws(() => buildContractData(missing), /Incomplete/);
  const unknown = structuredClone(source);
  unknown.observations.find((r) => r.contract_id !== TOTAL_CONTRACT_ID).measure_id = 999;
  assert.throws(() => buildContractData(unknown), /Unknown measure/);
});
