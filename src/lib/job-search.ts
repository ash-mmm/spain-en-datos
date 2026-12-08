import type { Category } from "./annual-rates";
import type { SeriesStyle } from "./annual-chart";

export const SPAIN_ID = 16473;
export const BOTH_SEXES_ID = 454;
export const TOTAL_SEARCH_ID = 10772;
export const FOUND_JOB_ID = 10777;
export const DEFAULT_SEARCH_IDS = [10778, 10779, 10780, 10774, 10775, 10776];
export const SEARCH_IDS = [...DEFAULT_SEARCH_IDS, FOUND_JOB_ID];
type SourceCategory = Category & { code: string };
export type PreparedSearch = {
  indicator: { years: number[]; unit: string; total_search_id: number };
  dimensions: { territory: SourceCategory[]; sex: SourceCategory[]; search: SourceCategory[] };
  observations: {
    series_id: string; territory_id: number; sex_id: number; search_id: number;
    year: number; unemployed_thousands: number | null;
  }[];
};
export type SearchSeries = {
  id: string; territoryId: number; sexId: number; searchId: number; values: (number | null)[];
};
export type SearchData = {
  years: number[]; territories: Category[]; sexes: Category[]; searches: Category[];
  series: SearchSeries[];
};
export type SelectedSearchSeries = SearchSeries & { label: string; isReference: boolean };

/** Project the six duration bands and the separate found-job category to the browser; the published total stays in the export. */
export function buildSearchData(source: PreparedSearch): SearchData {
  if (source.indicator.unit !== "miles de personas" || source.indicator.total_search_id !== TOTAL_SEARCH_ID) {
    throw new Error("Unexpected search unit or total identifier");
  }
  const years = [...source.indicator.years];
  const searches = SEARCH_IDS.map((id) => {
    const category = source.dimensions.search.find((item) => item.id === id);
    if (!category) throw new Error(`Missing search category: ${id}`);
    return { id, label: id === FOUND_JOB_ID ? `${category.label} (categoría aparte)` : category.label };
  });
  const groups = new Map<string, SearchSeries>();
  const seen = new Set<string>();
  for (const row of source.observations) {
    if (row.search_id === TOTAL_SEARCH_ID) continue;
    const index = years.indexOf(row.year);
    const key = `${row.territory_id}/${row.sex_id}/${row.search_id}`;
    if (!SEARCH_IDS.includes(row.search_id) ||
        !source.dimensions.territory.some((item) => item.id === row.territory_id) ||
        !source.dimensions.sex.some((item) => item.id === row.sex_id)) throw new Error(`Unknown category: ${key}`);
    if (index < 0 || seen.has(`${key}/${row.year}`)) throw new Error(`Unexpected or duplicate observation: ${key}/${row.year}`);
    const value = row.unemployed_thousands;
    if (value !== null && (!Number.isFinite(value) || value < 0)) throw new Error(`Invalid count: ${key}`);
    seen.add(`${key}/${row.year}`);
    let series = groups.get(key);
    if (!series) {
      series = { id: row.series_id, territoryId: row.territory_id, sexId: row.sex_id,
        searchId: row.search_id, values: Array(years.length).fill(null) };
      groups.set(key, series);
    }
    if (series.id !== row.series_id) throw new Error(`Inconsistent series identifier: ${key}`);
    series.values[index] = value;
  }
  for (const territory of source.dimensions.territory) {
    for (const sex of source.dimensions.sex) {
      for (const search of searches) {
        if (years.some((year) => !seen.has(`${territory.id}/${sex.id}/${search.id}/${year}`))) {
          throw new Error("Incomplete search/year coverage");
        }
      }
    }
  }
  return { years, searches,
    territories: [...source.dimensions.territory].sort((a, b) => a.code.localeCompare(b.code))
      .map(({ id, label }) => ({ id, label: id === SPAIN_ID ? "España" : label })),
    sexes: source.dimensions.sex.map(({ id, label }) => ({ id, label }))
      .sort((a, b) => Number(b.id === BOTH_SEXES_ID) - Number(a.id === BOTH_SEXES_ID)),
    series: [...groups.values()],
  };
}

export function selectSearchSeries(data: SearchData, regions: number[], sexes: number[], searches: number[]): SelectedSearchSeries[] {
  const selectedRegions = new Set([SPAIN_ID, ...regions]);
  const selectedSexes = new Set(sexes.length ? sexes : [BOTH_SEXES_ID]);
  const selectedSearch = new Set(searches.length ? searches : DEFAULT_SEARCH_IDS);
  if ([...selectedRegions].some((id) => !data.territories.some((item) => item.id === id)) ||
      [...selectedSexes].some((id) => !data.sexes.some((item) => item.id === id)) ||
      [...selectedSearch].some((id) => !SEARCH_IDS.includes(id))) throw new Error("Unknown search filter selection");
  return data.series.filter((item) => selectedRegions.has(item.territoryId) &&
    selectedSexes.has(item.sexId) && selectedSearch.has(item.searchId))
    .sort((a, b) => Number(b.territoryId === SPAIN_ID) - Number(a.territoryId === SPAIN_ID) ||
      SEARCH_IDS.indexOf(a.searchId) - SEARCH_IDS.indexOf(b.searchId) || a.sexId - b.sexId || a.territoryId - b.territoryId)
    .map((item) => ({ ...item, isReference: item.territoryId === SPAIN_ID,
      label: `${data.territories.find((c) => c.id === item.territoryId)!.label} · ${data.sexes.find((c) => c.id === item.sexId)!.label} · ${data.searches.find((c) => c.id === item.searchId)!.label}`,
    }));
}

export function searchStyle(series: SelectedSearchSeries, data: SearchData): SeriesStyle {
  const territory = data.territories.findIndex((item) => item.id === series.territoryId);
  const sex = data.sexes.findIndex((item) => item.id === series.sexId);
  const search = SEARCH_IDS.indexOf(series.searchId);
  const index = (territory * data.sexes.length + sex) * SEARCH_IDS.length + search;
  const hue = (index * 137.508 + 12) % 360;
  return { color: `hsl(${hue.toFixed(3)} 85% ${hue >= 40 && hue <= 200 ? 30 : 38}%)`,
    marker: sex % 3, dash: series.isReference ? "9 5" : [undefined, "3 4", "12 4", "12 4 3 4", "6 3", "2 3 8 3", "8 3 2 3 2 3"][search] };
}
