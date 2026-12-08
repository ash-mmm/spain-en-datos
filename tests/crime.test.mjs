import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { buildCrimePanel, crimeTopics, crimeHref, initialCrimeSelection, selectCrimeSeries, crimeReducer, crimeValue } from "../src/lib/crime.ts";
import { chartScale, axisLabel } from "../src/lib/annual-chart.ts";
import { lineSegments } from "../src/lib/annual-rates.ts";

const load = (id) => JSON.parse(readFileSync(new URL(`../data/processed/crime-${id}.json`, import.meta.url), "utf8"));
const population = load("ine-56940");
const demographics = load("demographic-population");
const ids = ["interior-01001", "interior-04001", "interior-03009", "ine-25998", "ine-26013", "ine-26014"];
const sources = Object.fromEntries(ids.map((id) => [id,load(id)]));
const pages = Object.fromEntries(crimeTopics.map((topic) => [topic.id,ids.map((id) => buildCrimePanel(sources[id],population,topic,demographics))]));
const defaultSelection = initialCrimeSelection();
const axis = (panel,key) => panel.axes.find((a) => a.key === key);
const category = (panel,key,label) => axis(panel,key).options.find((o) => o.label.includes(label)).id;

test("all eight pages have six usable source views with topic-specific defaults", () => {
  assert.equal(crimeTopics.length,8);
  assert.equal(new Set(crimeTopics.map((t) => crimeHref(t.id))).size,8);
  for (const topic of crimeTopics) {
    const panels = pages[topic.id];
    assert.equal(panels.length,6);
    for (const panel of panels) {
      const result = selectCrimeSeries(panel,defaultSelection);
      assert.equal(result.total,1);
      assert.equal(result.series[0].values.length,9);
      assert.ok(result.series[0].values.some((v) => v !== null));
    }
  }
});

test("count/rate switch preserves domestic numerator, population date and category selections", () => {
  const panel = pages.panorama[0];
  const national = selectCrimeSeries(panel,defaultSelection).series[0];
  assert.equal(national.values[0],2024240);
  assert.equal(national.values.at(-1),2464723);
  let state = crimeReducer(defaultSelection,{type:"filter",axis:"territory",values:[category(panel,"territory","CANARIAS")]});
  const counts = selectCrimeSeries(panel,state).series;
  state = crimeReducer(state,{type:"unit",unit:"per100000"});
  const rates = selectCrimeSeries(panel,state).series;
  assert.deepEqual(counts.map((s) => s.id),rates.map((s) => s.id));
  const canarias = rates.find((s) => !s.isReference);
  assert.equal(canarias.values.at(-1),110152 * 100000 / 2258866);
  assert.equal(rates.find((s) => s.isReference).values[0],2024240 * 100000 / 46497393);
  assert.deepEqual(crimeReducer(state,{type:"reset"}),defaultSelection);
});

test("victimisation supports multiple territories, ages and sexes with deduplicated matching Spain references", () => {
  const panel = pages.lesiones[1];
  const filters = {territory:[category(panel,"territory","CANARIAS"),category(panel,"territory","MADRID")],
    sex:[category(panel,"sex","Masculino"),category(panel,"sex","Femenino")],
    age:[category(panel,"age","18-30"),category(panel,"age","31-40")]};
  const {series} = selectCrimeSeries(panel,{unit:"count",filters});
  assert.equal(series.length,12);
  assert.equal(series.filter((s) => s.isReference).length,4);
  assert.equal(new Set(series.map((s) => s.id)).size,12);
  for (const line of series.filter((s) => !s.isReference)) {
    const suffix = line.id.split("/").slice(2).join("/");
    assert.equal(series.filter((s) => s.isReference && s.id.split("/").slice(2).join("/") === suffix).length,1);
  }
});

test("investigation release gate excludes Spain and País Vasco without inventing a reference", () => {
  for (const panels of Object.values(pages)) {
    const panel = panels[2];
    assert.equal(axis(panel,"territory").options.length,18);
    assert.ok(axis(panel,"territory").options.every((o) => !["CA00","CA16"].includes(o.code)));
    const selected = selectCrimeSeries(panel,defaultSelection).series;
    assert.ok(selected[0].label.includes("CANARIAS"));
    assert.equal(selected[0].isReference,false);
    assert.throws(() => selectCrimeSeries(panel,{unit:"count",filters:{territory:[0]}}),/Unavailable/);
  }
});

test("national conviction dimensions stay separate and historical nationality gaps remain visible", () => {
  const panels = pages.panorama;
  for (const [index,key] of [[3,"sex"],[4,"age"],[5,"nationality"]]) {
    assert.deepEqual(panels[index].axes.map((a) => a.key),["offence",key]);
    assert.equal(selectCrimeSeries(panels[index],{unit:"per100000",filters:{}}).series.length,1);
  }
  const panel = panels[5];
  const oldId = category(panel,"nationality","UE28 sin");
  const newId = category(panel,"nationality","UE27_2020 sin");
  const series = selectCrimeSeries(panel,{unit:"count",filters:{nationality:[oldId,newId]}}).series;
  const old = series.find((s) => s.label.includes("UE28 sin"));
  const newer = series.find((s) => s.label.includes("UE27_2020 sin"));
  assert.deepEqual(old.values.slice(3),Array(6).fill(null));
  assert.deepEqual(newer.values.slice(0,3),Array(3).fill(null));
  assert.equal(old.values[0],30470);
  assert.equal(lineSegments(old.values)[0].length,3);
  assert.throws(() => selectCrimeSeries(panel,{unit:"count",filters:{sex:[0]}}),/Unavailable/);
  assert.equal(crimeValue(null,"count"),"Sin dato");
});

test("styles are stable through selection changes and units; large selections are explicit", () => {
  const panel = pages.panorama[0];
  const first = selectCrimeSeries(panel,defaultSelection).series[0];
  const changed = selectCrimeSeries(panel,{unit:"per100000",filters:{territory:[5,13]}}).series.find((s) => s.id === first.id);
  assert.deepEqual(first.style,changed.style);
  const all = Object.fromEntries(panel.axes.map((a) => [a.key,a.options.map((o) => o.id)]));
  const limited = selectCrimeSeries(panel,{unit:"count",filters:all});
  assert.equal(limited.total,260);
  assert.deepEqual(limited.series,[]);
  assert.equal(selectCrimeSeries(panel,{unit:"count",filters:{territory:[5,5,0]}}).total,2);
});

test("crime counts/rates scale beyond 100 without euro/percentage/thousands formatting", () => {
  assert.ok(chartScale([2464723],"count").ceiling > 2464723);
  assert.ok(chartScale([4876.43],"per100000").ceiling > 4876.43);
  assert.equal(crimeValue(110152,"count"),"110.152");
  assert.equal(crimeValue(4876.429146306,"per100000"),"4.876,43");
  assert.equal(axisLabel(5000,"per100000"),"5.000");
});

test("subtypes are never added to totals and broader court categories are retained explicitly", () => {
  assert.equal(axis(pages.drogas[3],"offence").options[0].label,"17.3 Contra la salud pública");
  assert.equal(axis(pages["violencia-sexual"][5],"offence").options.length,1);
  const panel = pages.estafas[0];
  const selected = selectCrimeSeries(panel,{unit:"count",filters:{offence:axis(panel,"offence").options.map((o) => o.id)}}).series;
  assert.equal(selected.length,2);
  assert.ok(selected[0].values.every((v) => v > 0));
});

test("missing contributors/denominators propagate, invalid data and incomplete grids fail", () => {
  const input = structuredClone(sources["interior-01001"]);
  const row = input.series.find((s) => s.key[0] === 0 && s.key[1] === 43);
  row.domestic_values[3] = null;
  const altered = structuredClone(population);
  altered.territories.find((t) => t.code === "CA00").values[4] = null;
  const panel = buildCrimePanel(input,altered,crimeTopics[0]);
  const values = selectCrimeSeries(panel,{unit:"per100000",filters:{}}).series[0].values;
  assert.equal(values[3],null); assert.equal(values[4],null);
  altered.territories[0].values[0] = 0;
  assert.throws(() => buildCrimePanel(input,altered,crimeTopics[0]),/Invalid population/);
  const duplicate = structuredClone(sources["ine-25998"]);
  duplicate.series.push(duplicate.series[0]);
  assert.throws(() => buildCrimePanel(duplicate,population,crimeTopics[0]),/Duplicate/);
  duplicate.series.splice(0,2); duplicate.series.pop();
  assert.throws(() => buildCrimePanel(duplicate,population,crimeTopics[0]),/Incomplete/);
});

test("demographic rates match each selected group's denominator across every topic", () => {
  for (const panels of Object.values(pages)) {
    for (const [index,key] of [[3,"sex"],[4,"age"],[5,"nationality"]]) {
      const panel = panels[index];
      assert.equal(panel.hasRates,true);
      assert.equal(panel.nationalReference,false);
      for (const option of axis(panel,key).options) {
        const filters = {[key]:[option.id]};
        const counts = selectCrimeSeries(panel,{unit:"count",filters}).series[0];
        const rates = selectCrimeSeries(panel,{unit:"per100000",filters}).series[0];
        const denominators = demographics.groups[key].find((r) => r.id === option.id).values;
        assert.deepEqual(rates.values,counts.values.map((v,i) => v === null || denominators[i] === null ? null : v*100000/denominators[i]));
        assert.deepEqual(counts.style,rates.style);
      }
    }
    assert.equal(panels[1].hasRates,false);
    assert.equal(panels[2].hasRates,false);
  }
});

test("Spanish and African nationality comparison retains filters and distinct adult denominators", () => {
  const panel = pages["violencia-sexual"][5];
  const selected = [category(panel,"nationality","Española"),category(panel,"nationality","De Africa")];
  let state = crimeReducer(defaultSelection,{type:"filter",axis:"nationality",values:selected});
  state = crimeReducer(state,{type:"unit",unit:"per100000"});
  assert.deepEqual(state.filters.nationality,selected);
  const lines = selectCrimeSeries(panel,state).series;
  assert.equal(lines.length,2);
  assert.ok(lines.every((s) => s.values.every((v) => v !== null)));
  assert.notDeepEqual(demographics.groups.nationality[1].values,demographics.groups.nationality[6].values);
  assert.deepEqual(crimeReducer(state,{type:"reset"}),defaultSelection);
});

test("demographic nulls propagate and mismatched categories, years, duplicates and zero denominators fail", () => {
  const source = structuredClone(sources["ine-25998"]);
  source.series.find((r) => r.key[0] === 0 && r.key[1] === 0).values[0] = null;
  const pop = structuredClone(demographics);
  pop.groups.sex[0].values[1] = null;
  const panel = buildCrimePanel(source,population,crimeTopics[0],pop);
  assert.deepEqual(selectCrimeSeries(panel,{unit:"per100000",filters:{}}).series[0].values.slice(0,2),[null,null]);
  for (const corrupt of [
    (p) => p.groups.sex[0].values[2] = 0,
    (p) => p.groups.sex[0].label = "Wrong group",
    (p) => p.groups.sex[0].id = p.groups.sex[1].id,
    (p) => p.years[0] = 2000,
    (p) => p.groups.sex.pop(),
  ]) {
    const invalid = structuredClone(demographics); corrupt(invalid);
    assert.throws(() => buildCrimePanel(source,population,crimeTopics[0],invalid));
  }
});
