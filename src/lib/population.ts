import type { ChartUnit, PlottedSeries } from "./annual-chart";

export type PopulationUnit = "residents" | "change" | "percent-change";
type Category = { id: number; label: string };
export type PreparedPopulation = {
  schema_version: number;
  indicator: { unit: string; years: number[]; baseline_year: number };
  dimensions: { territory: Category[]; sex: Category[]; age: Category[] };
  observations: { territory_id: number; sex_id: number; age_id: number; year: number; date: string; value: number | null }[];
};
export type PopulationData = {
  years: number[]; dimensions: PreparedPopulation["dimensions"];
  series: { id: string; territory: number; sex: number; age: number; values: Record<PopulationUnit, (number | null)[]> }[];
};
export type PopulationSelection = { territory: number[]; sex: number[]; age: number[]; unit: PopulationUnit };
export const populationDefaults: PopulationSelection = { territory: [], sex: [], age: [], unit: "residents" };
export const populationUnits: { id: PopulationUnit; label: string; axis: string }[] = [
  { id: "residents", label: "Habitantes", axis: "Personas" },
  { id: "change", label: "Cambio anual · personas", axis: "Cambio · personas" },
  { id: "percent-change", label: "Cambio anual · %", axis: "Cambio · %" },
];

export function populationChange(current: number | null, previous: number | null) {
  const change = current === null || previous === null ? null : current - previous;
  return { change, percent: change === null || previous === 0 ? null : change / previous! * 100 };
}

/** Only the annual browser arrays are sent to the client; provenance stays on the server. */
export function buildPopulationData(prepared: PreparedPopulation): PopulationData {
  const years = prepared.indicator.years;
  if (prepared.schema_version !== 1 || prepared.indicator.unit !== "persons" || !years.length ||
      prepared.indicator.baseline_year !== years[0] - 1 || years.some((y, i) => !Number.isInteger(y) || (i > 0 && y !== years[i - 1] + 1))) throw new Error("Invalid population schema/years");
  const dimensions = Object.fromEntries(Object.entries(prepared.dimensions).map(([axis, categories]) => {
    if (!categories.some((c) => c.id === 0) || new Set(categories.map((c) => c.id)).size !== categories.length) throw new Error("Invalid population categories");
    return [axis, categories.map(({ id, label }) => ({ id, label }))];
  })) as PopulationData["dimensions"];
  if (Object.keys(dimensions).sort().join() !== "age,sex,territory") throw new Error("Unsupported population dimensions");
  const periods = [prepared.indicator.baseline_year, ...years];
  const rows = new Map<string, number | null>();
  for (const r of prepared.observations) {
    const key = `${r.territory_id}/${r.sex_id}/${r.age_id}/${r.year}`;
    if (!periods.includes(r.year) || r.date !== `${r.year}-01-01` || rows.has(key)) throw new Error("Duplicate/invalid population date");
    if (r.value !== null && (!Number.isSafeInteger(r.value) || r.value < 0)) throw new Error("Invalid resident count");
    if (!dimensions.territory.some((c) => c.id === r.territory_id) || !dimensions.sex.some((c) => c.id === r.sex_id) || !dimensions.age.some((c) => c.id === r.age_id)) throw new Error("Unknown population category");
    rows.set(key, r.value);
  }
  const series: PopulationData["series"] = [];
  for (const t of dimensions.territory) for (const s of dimensions.sex) for (const a of dimensions.age) {
    const id = `${t.id}/${s.id}/${a.id}`;
    if (periods.some((y) => !rows.has(`${id}/${y}`))) throw new Error("Incomplete population series/baseline");
    const residents = years.map((y) => rows.get(`${id}/${y}`)!);
    const changes = years.map((y) => populationChange(rows.get(`${id}/${y}`)!, rows.get(`${id}/${y - 1}`)!));
    series.push({ id, territory: t.id, sex: s.id, age: a.id,
      values: { residents, change: changes.map((v) => v.change), "percent-change": changes.map((v) => v.percent) } });
  }
  return { years: [...years], dimensions, series };
}

export function populationReducer(state: PopulationSelection, action:
  { type: "reset" } | { type: "unit"; unit: PopulationUnit } |
  { type: "filter"; axis: "territory" | "sex" | "age"; values: number[] }): PopulationSelection {
  if (action.type === "reset") return { ...populationDefaults };
  if (action.type === "unit") return { ...state, unit: action.unit };
  return { ...state, [action.axis]: [...new Set(action.values)] };
}

export function selectPopulationSeries(data: PopulationData, selection: PopulationSelection) {
  if (Object.keys(selection).some((k) => !["territory", "sex", "age", "unit"].includes(k)) ||
      !populationUnits.some((u) => u.id === selection.unit)) throw new Error("Unsupported population selection");
  const selected = Object.fromEntries((["territory", "sex", "age"] as const).map((axis) => {
    const values = selection[axis].length ? selection[axis] : [0];
    if (values.some((id) => !data.dimensions[axis].some((c) => c.id === id))) throw new Error("Unknown population filter");
    return [axis, new Set(axis === "territory" ? [0, ...values] : values)];
  }));
  const chosen = data.series.filter((s) => selected.territory.has(s.territory) && selected.sex.has(s.sex) && selected.age.has(s.age));
  if (chosen.length > 60) return { total: chosen.length, series: [] as PlottedSeries[] };
  const series = chosen.map((s): PlottedSeries => {
    const index = data.series.indexOf(s);
    const hue = (index * 137.508 + 12) % 360;
    return { id: s.id, values: s.values[selection.unit], isReference: s.territory === 0,
      label: (["territory", "sex", "age"] as const).map((axis) => data.dimensions[axis].find((c) => c.id === s[axis])!.label).join(" · "),
      style: { color: `hsl(${hue.toFixed(3)} 85% ${hue >= 40 && hue <= 200 ? 30 : 38}%)`, marker: index % 3,
        dash: s.territory === 0 ? "9 5" : [undefined, "3 4", "12 4", "12 4 3 4"][Math.floor(index / 3) % 4] } };
  }).sort((a, b) => Number(b.isReference) - Number(a.isReference));
  return { total: series.length, series };
}

export function populationChartUnit(unit: PopulationUnit): ChartUnit { return unit === "residents" ? "count" : unit; }
export function populationValue(value: number | null, unit: PopulationUnit) {
  if (value === null) return "Sin dato";
  return new Intl.NumberFormat("es-ES", { useGrouping: "always", maximumFractionDigits: unit === "percent-change" ? 2 : 0,
    signDisplay: unit === "residents" ? "auto" : "exceptZero" }).format(value) + (unit === "percent-change" ? " %" : "");
}
