import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import {
  buildDashboardData, DEFAULT_AGE_ID, DEFAULT_SEX_ID, lineSegments,
  rateLabel, selectSeries, SPAIN_ID, seriesStyle,
} from "../src/lib/annual-rates.ts";

const cases = [
  { indicator: "unemployment", missing: 0, reference: [17.22, 15.25, 14.1, 15.53, 14.91, 13.03, 12.18, 11.34, 10.5] },
  { indicator: "employment", missing: 17, reference: [48.7, 49.7, 50.37, 48.52, 49.68, 50.9, 51.69, 52.1, 52.77] },
  { indicator: "activity", missing: 0, reference: [58.83, 58.65, 58.64, 57.44, 58.38, 58.53, 58.85, 58.76, 58.96] },
];

for (const { indicator, missing, reference } of cases) {
  const source = JSON.parse(readFileSync(new URL(`../data/processed/epa-${indicator}-annual.json`, import.meta.url), "utf8"));
  const data = buildDashboardData(source);

  test(`${indicator}: browser payload preserves every published value and series identifier`, () => {
    assert.equal(data.series.length, 420);
    assert.deepEqual(data.years, [2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]);
    const original = new Map(source.observations.map((row) => [`${row.series_id}/${row.year}`, row]));
    let compared = 0;
    for (const series of data.series) {
      data.years.forEach((year, index) => {
        const row = original.get(`${series.id}/${year}`);
        assert.ok(row);
        assert.equal(series.values[index], row.rate);
        assert.equal(series.territoryId, row.territory_id);
        assert.equal(series.sexId, row.sex_id);
        assert.equal(series.ageId, row.age_id);
        compared++;
      });
    }
    assert.equal(compared, 3780);
    assert.equal(data.series.flatMap((series) => series.values).filter((value) => value === null).length, missing);
    for (const series of data.series) {
      const points = lineSegments(series.values).flat();
      assert.equal(points.length, series.values.filter((value) => value !== null).length);
      for (const point of points) assert.equal(point.value, series.values[point.index]);
    }
    assert.ok(Buffer.byteLength(JSON.stringify(data)) < 100_000, "Only compact chart data reaches the browser");
  });

  test(`${indicator}: default view contains only the unfiltered Spain reference`, () => {
    const selected = selectSeries(data, [], [], []);
    assert.equal(selected.length, 1);
    assert.equal(selected[0].territoryId, SPAIN_ID);
    assert.equal(selected[0].sexId, DEFAULT_SEX_ID);
    assert.equal(selected[0].ageId, DEFAULT_AGE_ID);
    assert.equal(selected[0].isReference, true);
    assert.equal(selected[0].label, "España · Ambos sexos · Total");
    assert.deepEqual(selected[0].values, reference);
  });

  test(`${indicator}: two regions, two sexes and two ages produce eight comparisons plus the fixed reference`, () => {
    const selected = selectSeries(data, [9001, 9009], [452, 453], [10561, 10560]);
    assert.equal(selected.length, 9);
    assert.deepEqual(selected[0], selectSeries(data, [], [], [])[0]);
    const combinations = new Set(selected.slice(1).map((item) => `${item.territoryId}/${item.sexId}/${item.ageId}`));
    for (const region of [9001, 9009]) {
      for (const sex of [452, 453]) {
        for (const age of [10561, 10560]) assert.ok(combinations.has(`${region}/${sex}/${age}`));
      }
    }
    for (const item of selected) {
      assert.ok(item.label.includes(data.territories.find((category) => category.id === item.territoryId).label));
      assert.ok(item.label.includes(data.sexes.find((category) => category.id === item.sexId).label));
      assert.ok(item.label.includes(data.ages.find((category) => category.id === item.ageId).label));
      for (const [index, year] of data.years.entries()) {
        const row = source.observations.find((row) => row.series_id === item.id && row.year === year);
        assert.equal(item.values[index], row.rate);
      }
    }
  });

  test(`${indicator}: changing every sex and age selection never changes the reference`, () => {
    const reference = selectSeries(data, [], [], [])[0];
    for (const sex of data.sexes) {
      for (const age of data.ages) {
        const selected = selectSeries(data, [9001, 9009, 8997], [sex.id], [age.id]);
        assert.equal(selected.length, 4);
        assert.deepEqual(selected[0], reference);
        assert.ok(selected.slice(1).every((item) => item.sexId === sex.id && item.ageId === age.id && !item.isReference));
      }
    }
  });

  test(`${indicator}: without regions, demographic comparisons use Spain and keep only one overall reference`, () => {
    const selected = selectSeries(data, [], [452, 453], [10561, 10560]);
    assert.equal(selected.length, 5);
    assert.ok(selected.every((item) => item.territoryId === SPAIN_ID));
    assert.equal(selected.filter((item) => item.isReference).length, 1);
    assert.equal(new Set(selected.map((item) => item.id)).size, 5);
    const overlaps = selectSeries(data, [], [DEFAULT_SEX_ID, 452], [DEFAULT_AGE_ID, 10561]);
    assert.equal(overlaps.length, 4, "The chosen overall series is not duplicated");
  });

  test(`${indicator}: empty filters fall back to totals, repeated choices deduplicate, and clearing restores defaults`, () => {
    const selected = selectSeries(data, [9001, 9001], [], []);
    assert.equal(selected.length, 2);
    assert.ok(selected.every((item) => item.sexId === DEFAULT_SEX_ID && item.ageId === DEFAULT_AGE_ID));
    const repeated = selectSeries(data, [9001, 9001], [452, 452], [10561, 10561]);
    assert.equal(repeated.length, 2);
    const original = selectSeries(data, [], [], []);
    selectSeries(data, [9001, 9009], [452, 453], [10561, 10560]);
    assert.deepEqual(selectSeries(data, [], [], []), original);
  });

  test(`${indicator}: all categories keep all 420 published series separate, including overlapping ages`, () => {
    const selected = selectSeries(data, data.territories.map((item) => item.id),
      data.sexes.map((item) => item.id), data.ages.map((item) => item.id));
    assert.equal(selected.length, 420);
    assert.equal(new Set(selected.map((item) => item.id)).size, 420);
    assert.equal(new Set(selected.map((item) => item.label)).size, 420);
    assert.equal(selected.filter((item) => item.isReference).length, 1);
  });

  test(`${indicator}: missing observations break line segments and remain distinct from zero`, () => {
    assert.deepEqual(lineSegments([null, 0, 12.5, null, 7, null]), [
      [{ index: 1, value: 0 }, { index: 2, value: 12.5 }], [{ index: 4, value: 7 }],
    ]);
    assert.deepEqual(lineSegments([null, null]), []);
    const withMissing = structuredClone(source);
    withMissing.observations[0].rate = null;
    const adapted = buildDashboardData(withMissing);
    const row = withMissing.observations[0];
    assert.equal(adapted.series.find((item) => item.id === row.series_id).values[data.years.indexOf(row.year)], null);
    assert.equal(rateLabel(null), "Sin dato");
    assert.equal(rateLabel(0), "0,00 %");
    assert.equal(rateLabel(10.5), "10,50 %");
  });

  test(`${indicator}: styles identify individual combinations and remain stable as filters change`, () => {
    const selected = selectSeries(data, [9001, 9009], [452, 453], [10561, 10560]);
    const styles = selected.map((item) => seriesStyle(item, data));
    assert.equal(new Set(styles.map((style) => style.color)).size, 9);
    assert.deepEqual(styles[0], { color: "#172a24", dash: "9 5", marker: 0 });
    const all = selectSeries(data, data.territories.map((item) => item.id),
      data.sexes.map((item) => item.id), data.ages.map((item) => item.id));
    for (const [index, item] of selected.entries()) {
      assert.deepEqual(seriesStyle(all.find((line) => line.id === item.id), data), styles[index]);
    }
    const national = selectSeries(data, [], [452], [10561]);
    assert.notDeepEqual(seriesStyle(national[0], data), seriesStyle(national[1], data));
  });

  test(`${indicator}: adapter fails on duplicate, incomplete or invalid source values`, () => {
    const duplicate = structuredClone(source);
    duplicate.observations.push(duplicate.observations[0]);
    assert.throws(() => buildDashboardData(duplicate), /duplicate/);
    const incomplete = structuredClone(source);
    incomplete.observations.pop();
    assert.throws(() => buildDashboardData(incomplete), /Incomplete/);
    const invalid = structuredClone(source);
    invalid.observations[0].rate = -1;
    assert.throws(() => buildDashboardData(invalid), /Invalid rate/);
  });

  test(`${indicator}: comparison colours maintain at least 3:1 contrast against the chart background`, () => {
    const luminance = (rgb) => rgb.map((value) => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4)
      .reduce((sum, value, index) => sum + value * [0.2126, 0.7152, 0.0722][index], 0);
    const background = luminance([253 / 255, 252 / 255, 249 / 255]);
    const all = selectSeries(data, data.territories.map((item) => item.id),
      data.sexes.map((item) => item.id), data.ages.map((item) => item.id));
    for (const item of all.filter((item) => !item.isReference)) {
      const color = seriesStyle(item, data).color;
      const [hue, saturation, lightness] = color.match(/[\d.]+/g).map(Number);
      const light = lightness / 100;
      const amplitude = saturation / 100 * Math.min(light, 1 - light);
      const channel = (n) => {
        const k = (n + hue / 30) % 12;
        return light - amplitude * Math.max(-1, Math.min(k - 3, 9 - k, 1));
      };
      const contrast = (background + 0.05) / (luminance([channel(0), channel(8), channel(4)]) + 0.05);
      assert.ok(contrast >= 3, `${item.label}: ${contrast.toFixed(2)}:1`);
    }
  });
}
