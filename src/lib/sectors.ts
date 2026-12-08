import type { Category } from "./annual-rates";
import type { SeriesStyle } from "./annual-chart";

export const SPAIN_ID = 16473;
export const BOTH_SEXES_ID = 454;
export const TOTAL_SECTOR_ID = 23092;
export const SECTOR_IDS = [17161, 17162, 17163, 17164];
type SourceCategory = Category & { code: string };
export type PreparedSectors = {
  indicator: { years: number[]; unit: string; total_sector_id: number };
  dimensions: { territory: SourceCategory[]; sex: SourceCategory[]; sector: SourceCategory[] };
  observations: {
    series_id: string; territory_id: number; sex_id: number; sector_id: number;
    year: number; employed_thousands: number | null;
  }[];
};
export type SectorSeries = {
  id: string; territoryId: number; sexId: number; sectorId: number; values: (number | null)[];
};
export type SectorData = {
  years: number[]; territories: Category[]; sexes: Category[]; sectors: Category[];
  series: SectorSeries[];
};
export type SelectedSectorSeries = SectorSeries & { label: string; isReference: boolean };

/** Project only the four sectors to the browser; the published total stays in the export. */
export function buildSectorData(source: PreparedSectors): SectorData {
  if (source.indicator.unit !== "miles de personas" || source.indicator.total_sector_id !== TOTAL_SECTOR_ID) {
    throw new Error("Unexpected sector unit or total identifier");
  }
  const years = [...source.indicator.years];
  const sectors = SECTOR_IDS.map((id) => {
    const category = source.dimensions.sector.find((item) => item.id === id);
    if (!category) throw new Error(`Missing sector category: ${id}`);
    return { id, label: category.label };
  });
  const groups = new Map<string, SectorSeries>();
  const seen = new Set<string>();
  for (const row of source.observations) {
    if (row.sector_id === TOTAL_SECTOR_ID) continue;
    const index = years.indexOf(row.year);
    const key = `${row.territory_id}/${row.sex_id}/${row.sector_id}`;
    if (!SECTOR_IDS.includes(row.sector_id) ||
        !source.dimensions.territory.some((item) => item.id === row.territory_id) ||
        !source.dimensions.sex.some((item) => item.id === row.sex_id)) throw new Error(`Unknown category: ${key}`);
    if (index < 0 || seen.has(`${key}/${row.year}`)) throw new Error(`Unexpected or duplicate observation: ${key}/${row.year}`);
    const value = row.employed_thousands;
    if (value !== null && (!Number.isFinite(value) || value < 0)) throw new Error(`Invalid count: ${key}`);
    seen.add(`${key}/${row.year}`);
    let series = groups.get(key);
    if (!series) {
      series = { id: row.series_id, territoryId: row.territory_id, sexId: row.sex_id,
        sectorId: row.sector_id, values: Array(years.length).fill(null) };
      groups.set(key, series);
    }
    if (series.id !== row.series_id) throw new Error(`Inconsistent series identifier: ${key}`);
    series.values[index] = value;
  }
  for (const territory of source.dimensions.territory) {
    for (const sex of source.dimensions.sex) {
      for (const sector of sectors) {
        if (years.some((year) => !seen.has(`${territory.id}/${sex.id}/${sector.id}/${year}`))) {
          throw new Error("Incomplete sector/year coverage");
        }
      }
    }
  }
  return { years, sectors,
    territories: [...source.dimensions.territory].sort((a, b) => a.code.localeCompare(b.code))
      .map(({ id, label }) => ({ id, label: id === SPAIN_ID ? "España" : label })),
    sexes: source.dimensions.sex.map(({ id, label }) => ({ id, label }))
      .sort((a, b) => Number(b.id === BOTH_SEXES_ID) - Number(a.id === BOTH_SEXES_ID)),
    series: [...groups.values()],
  };
}

export function selectSectorSeries(data: SectorData, regions: number[], sexes: number[], sectors: number[]): SelectedSectorSeries[] {
  const selectedRegions = new Set([SPAIN_ID, ...regions]);
  const selectedSexes = new Set(sexes.length ? sexes : [BOTH_SEXES_ID]);
  const selectedSectors = new Set(sectors.length ? sectors : SECTOR_IDS);
  if ([...selectedRegions].some((id) => !data.territories.some((item) => item.id === id)) ||
      [...selectedSexes].some((id) => !data.sexes.some((item) => item.id === id)) ||
      [...selectedSectors].some((id) => !SECTOR_IDS.includes(id))) throw new Error("Unknown sector filter selection");
  return data.series.filter((item) => selectedRegions.has(item.territoryId) &&
    selectedSexes.has(item.sexId) && selectedSectors.has(item.sectorId))
    .sort((a, b) => Number(b.territoryId === SPAIN_ID) - Number(a.territoryId === SPAIN_ID) ||
      a.sectorId - b.sectorId || a.sexId - b.sexId || a.territoryId - b.territoryId)
    .map((item) => ({ ...item, isReference: item.territoryId === SPAIN_ID,
      label: `${data.territories.find((c) => c.id === item.territoryId)!.label} · ${data.sexes.find((c) => c.id === item.sexId)!.label} · ${data.sectors.find((c) => c.id === item.sectorId)!.label}`,
    }));
}

export function sectorStyle(series: SelectedSectorSeries, data: SectorData): SeriesStyle {
  const territory = data.territories.findIndex((item) => item.id === series.territoryId);
  const sex = data.sexes.findIndex((item) => item.id === series.sexId);
  const sector = SECTOR_IDS.indexOf(series.sectorId);
  const index = (territory * data.sexes.length + sex) * SECTOR_IDS.length + sector;
  const hue = (index * 137.508 + 12) % 360;
  return { color: `hsl(${hue.toFixed(3)} 85% ${hue >= 40 && hue <= 200 ? 30 : 38}%)`,
    marker: sex % 3, dash: series.isReference ? "9 5" : [undefined, "3 4", "12 4", "12 4 3 4"][sector] };
}
