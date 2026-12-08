import type { Category } from "./annual-rates";
import type { SeriesStyle } from "./annual-chart";

export const SPAIN_ID = 16473;
export const BOTH_SEXES_ID = 451;
export const MEASURE_IDS = [298419, 298185];
type SourceCategory = Category & { code: string };
export type PreparedSalaries = {
  indicator: { years: number[]; unit: string };
  dimensions: { territory: SourceCategory[]; sex: SourceCategory[]; measure: SourceCategory[] };
  observations: {
    series_id: string; territory_id: number; sex_id: number; measure_id: number;
    year: number; gross_annual_euros: number | null;
  }[];
};
export type SalarySeries = {
  id: string; territoryId: number; sexId: number; measureId: number; values: (number | null)[];
};
export type SalaryData = {
  years: number[]; territories: Category[]; sexes: Category[]; measures: Category[];
  series: SalarySeries[];
};
export type SelectedSalarySeries = SalarySeries & { label: string; isReference: boolean };

/** Project the two published salary measures without aggregating groups. */
export function buildSalaryData(source: PreparedSalaries): SalaryData {
  if (source.indicator.unit !== "EUR") {
    throw new Error("Unexpected salary unit");
  }
  const years = [...source.indicator.years];
  const measures = MEASURE_IDS.map((id) => {
    const category = source.dimensions.measure.find((item) => item.id === id);
    if (!category) throw new Error(`Missing measure category: ${id}`);
    return { id, label: category.label };
  });
  const groups = new Map<string, SalarySeries>();
  const seen = new Set<string>();
  for (const row of source.observations) {
    const index = years.indexOf(row.year);
    const key = `${row.territory_id}/${row.sex_id}/${row.measure_id}`;
    if (!MEASURE_IDS.includes(row.measure_id) ||
        !source.dimensions.territory.some((item) => item.id === row.territory_id) ||
        !source.dimensions.sex.some((item) => item.id === row.sex_id)) throw new Error(`Unknown category: ${key}`);
    if (index < 0 || seen.has(`${key}/${row.year}`)) throw new Error(`Unexpected or duplicate observation: ${key}/${row.year}`);
    const value = row.gross_annual_euros;
    if (value !== null && (!Number.isFinite(value) || value < 0)) throw new Error(`Invalid salary: ${key}`);
    seen.add(`${key}/${row.year}`);
    let series = groups.get(key);
    if (!series) {
      series = { id: row.series_id, territoryId: row.territory_id, sexId: row.sex_id,
        measureId: row.measure_id, values: Array(years.length).fill(null) };
      groups.set(key, series);
    }
    if (series.id !== row.series_id) throw new Error(`Inconsistent series identifier: ${key}`);
    series.values[index] = value;
  }
  for (const territory of source.dimensions.territory) {
    for (const sex of source.dimensions.sex) {
      for (const measure of measures) {
        if (years.some((year) => !seen.has(`${territory.id}/${sex.id}/${measure.id}/${year}`))) {
          throw new Error("Incomplete measure/year coverage");
        }
      }
    }
  }
  return { years, measures,
    territories: [...source.dimensions.territory].sort((a, b) => a.code.localeCompare(b.code))
      .map(({ id, label }) => ({ id, label: id === SPAIN_ID ? "España" : label })),
    sexes: source.dimensions.sex.map(({ id, label }) => ({ id, label }))
      .sort((a, b) => Number(b.id === BOTH_SEXES_ID) - Number(a.id === BOTH_SEXES_ID)),
    series: [...groups.values()],
  };
}

export function selectSalarySeries(data: SalaryData, regions: number[], sexes: number[], measures: number[]): SelectedSalarySeries[] {
  const selectedRegions = new Set([SPAIN_ID, ...regions]);
  const selectedSexes = new Set(sexes.length ? sexes : [BOTH_SEXES_ID]);
  const selectedMeasures = new Set(measures.length ? measures : MEASURE_IDS);
  if ([...selectedRegions].some((id) => !data.territories.some((item) => item.id === id)) ||
      [...selectedSexes].some((id) => !data.sexes.some((item) => item.id === id)) ||
      [...selectedMeasures].some((id) => !MEASURE_IDS.includes(id))) throw new Error("Unknown measure filter selection");
  return data.series.filter((item) => selectedRegions.has(item.territoryId) &&
    selectedSexes.has(item.sexId) && selectedMeasures.has(item.measureId))
    .sort((a, b) => Number(b.territoryId === SPAIN_ID) - Number(a.territoryId === SPAIN_ID) ||
      MEASURE_IDS.indexOf(a.measureId) - MEASURE_IDS.indexOf(b.measureId) || a.sexId - b.sexId || a.territoryId - b.territoryId)
    .map((item) => ({ ...item, isReference: item.territoryId === SPAIN_ID,
      label: `${data.territories.find((c) => c.id === item.territoryId)!.label} · ${data.sexes.find((c) => c.id === item.sexId)!.label} · ${data.measures.find((c) => c.id === item.measureId)!.label}`,
    }));
}

export function salaryStyle(series: SelectedSalarySeries, data: SalaryData): SeriesStyle {
  const territory = data.territories.findIndex((item) => item.id === series.territoryId);
  const sex = data.sexes.findIndex((item) => item.id === series.sexId);
  const measure = MEASURE_IDS.indexOf(series.measureId);
  const index = (territory * data.sexes.length + sex) * MEASURE_IDS.length + measure;
  const hue = (index * 137.508 + 12) % 360;
  return { color: `hsl(${hue.toFixed(3)} 85% ${hue >= 40 && hue <= 200 ? 30 : 38}%)`,
    marker: sex % 3, dash: series.isReference ? "9 5" : [undefined, "3 4"][measure] };
}
