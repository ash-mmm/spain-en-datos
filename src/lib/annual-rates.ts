export const SPAIN_ID = 16473;
export const DEFAULT_SEX_ID = 454;
export const DEFAULT_AGE_ID = 15668;

export type Category = { id: number; label: string };
export type RatePresentation = {
  label: string;
  explanation: string;
  chartTitle: string;
  denominator: string;
  tableId: string;
};
type SourceCategory = Category & { code: string };
export type PreparedData = {
  indicator: { years: number[] };
  dimensions: { territory: SourceCategory[]; sex: SourceCategory[]; age: SourceCategory[] };
  observations: {
    series_id: string;
    territory_id: number;
    sex_id: number;
    age_id: number;
    year: number;
    rate: number | null;
  }[];
};
export type AnnualSeries = {
  id: string;
  territoryId: number;
  sexId: number;
  ageId: number;
  values: (number | null)[];
};
export type DashboardData = {
  years: number[];
  territories: Category[];
  sexes: Category[];
  ages: Category[];
  series: AnnualSeries[];
};
export type ChartSeries = AnnualSeries & { label: string; isReference: boolean };

/** Project the reviewed snapshot into a small, serializable browser payload. */
export function buildDashboardData(source: PreparedData): DashboardData {
  const years = [...source.indicator.years];
  const groups = new Map<string, AnnualSeries>();
  const seen = new Set<string>();
  for (const row of source.observations) {
    const index = years.indexOf(row.year);
    const key = `${row.territory_id}/${row.sex_id}/${row.age_id}`;
    const observationKey = `${key}/${row.year}`;
    if (index < 0 || seen.has(observationKey)) {
      throw new Error(`Unexpected or duplicate annual observation: ${observationKey}`);
    }
    if (row.rate !== null && (!Number.isFinite(row.rate) || row.rate < 0 || row.rate > 100)) {
      throw new Error(`Invalid rate: ${observationKey}`);
    }
    seen.add(observationKey);
    let series = groups.get(key);
    if (!series) {
      series = {
        id: row.series_id, territoryId: row.territory_id, sexId: row.sex_id,
        ageId: row.age_id, values: Array(years.length).fill(null),
      };
      groups.set(key, series);
    }
    if (series.id !== row.series_id) throw new Error(`Inconsistent series ID: ${key}`);
    series.values[index] = row.rate;
  }
  for (const key of groups.keys()) {
    if (years.some((year) => !seen.has(`${key}/${year}`))) {
      throw new Error(`Incomplete annual series: ${key}`);
    }
  }
  const category = ({ id, label }: Category): Category => ({ id, label });
  const totalFirst = (id: number) => (a: Category, b: Category) =>
    Number(b.id === id) - Number(a.id === id);
  return {
    years,
    territories: [...source.dimensions.territory]
      .sort((a, b) => a.code.localeCompare(b.code))
      .map((item) => ({ id: item.id, label: item.id === SPAIN_ID ? "España" : item.label })),
    sexes: source.dimensions.sex.map(category).sort(totalFirst(DEFAULT_SEX_ID)),
    ages: source.dimensions.age.map(category).sort(totalFirst(DEFAULT_AGE_ID)),
    series: [...groups.values()],
  };
}

/** One published series per combination, plus the unchanged national reference. */
export function selectSeries(
  data: DashboardData, regionIds: number[], sexIds: number[], ageIds: number[],
): ChartSeries[] {
  const regions = new Set(regionIds.length ? regionIds : [SPAIN_ID]);
  const sexes = new Set(sexIds.length ? sexIds : [DEFAULT_SEX_ID]);
  const ages = new Set(ageIds.length ? ageIds : [DEFAULT_AGE_ID]);
  const reference = data.series.find((item) => item.territoryId === SPAIN_ID &&
    item.sexId === DEFAULT_SEX_ID && item.ageId === DEFAULT_AGE_ID);
  if (!reference) throw new Error("Missing national reference series");
  const selections = data.series.filter((item) => item.id !== reference.id &&
    regions.has(item.territoryId) && sexes.has(item.sexId) && ages.has(item.ageId));
  // Source IDs determine order and identity; selecting additional lines cannot rename a line.
  selections.sort((a, b) => a.territoryId - b.territoryId || a.sexId - b.sexId || a.ageId - b.ageId);
  return [reference, ...selections].map((item) => {
    const territory = data.territories.find((category) => category.id === item.territoryId)!;
    const sex = data.sexes.find((category) => category.id === item.sexId)!;
    const age = data.ages.find((category) => category.id === item.ageId)!;
    return {
      ...item, isReference: item.id === reference.id,
      label: `${territory.label} · ${sex.label} · ${age.label}`,
    };
  });
}

/** Stable, saturated colours per full combination; shape and dash add non-colour cues. */
export function seriesStyle(series: ChartSeries, data: DashboardData) {
  if (series.isReference) return { color: "#172a24", dash: "9 5", marker: 0 };
  const territoryIndex = data.territories.findIndex((item) => item.id === series.territoryId);
  const sexIndex = data.sexes.findIndex((item) => item.id === series.sexId);
  const ageIndex = data.ages.findIndex((item) => item.id === series.ageId);
  const index = (territoryIndex * data.sexes.length + sexIndex) * data.ages.length + ageIndex;
  const hue = ((index * 137.508 + 12) % 360).toFixed(3);
  // Yellow/green/cyan need a darker lightness to stay clear against the pale plot.
  const lightness = Number(hue) >= 40 && Number(hue) <= 200 ? 30 : 38;
  return {
    color: `hsl(${hue} 85% ${lightness}%)`,
    dash: [undefined, "3 4", "12 4", "12 4 3 4", "2 5", "16 4 2 4", "6 3 2 3"][ageIndex],
    marker: sexIndex % 3,
  };
}

/** Nulls break the line; they must never become zero or be bridged. */
export function lineSegments(values: (number | null)[], breakBefore: number[] = []): { index: number; value: number }[][] {
  const segments: { index: number; value: number }[][] = [];
  let segment: { index: number; value: number }[] = [];
  values.forEach((value, index) => {
    if (breakBefore.includes(index) && segment.length) { segments.push(segment); segment = []; }
    if (value === null) {
      if (segment.length) segments.push(segment);
      segment = [];
    } else {
      segment.push({ index, value });
    }
  });
  if (segment.length) segments.push(segment);
  return segments;
}

export function rateLabel(value: number | null) {
  return value === null ? "Sin dato" :
    `${new Intl.NumberFormat("es-ES", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(value)} %`;
}
