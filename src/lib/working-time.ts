import type { Category } from "./annual-rates";
import type { SeriesStyle } from "./annual-chart";

export const SPAIN_ID = 16473;
export const BOTH_SEXES_ID = 454;
export const TOTAL_SCHEDULE_ID = 10757;
export const SCHEDULE_IDS = [10758, 10759];
export type ScheduleUnit = "percent" | "thousands";
export const SCHEDULE_MEASURES = { percent: 284300, thousands: 20258 } as const;
export type ScheduleSelection = { unit: ScheduleUnit; regions: number[]; sexes: number[]; schedules: number[] };
export function initialScheduleSelection(): ScheduleSelection {
  return { unit: "percent", regions: [], sexes: [], schedules: [] };
}
type SelectionAction = { type: "unit"; unit: ScheduleUnit }
  | { type: "regions" | "sexes" | "schedules"; values: number[] }
  | { type: "reset" };
export function scheduleSelectionReducer(state: ScheduleSelection, action: SelectionAction): ScheduleSelection {
  if (action.type === "reset") return initialScheduleSelection();
  if (action.type === "unit") return { ...state, unit: action.unit };
  return { ...state, [action.type]: action.values };
}
type SourceCategory = Category & { code: string };
export type PreparedSchedules = {
  indicator: { years: number[]; total_schedule_id: number };
  dimensions: { territory: SourceCategory[]; sex: SourceCategory[]; schedule: SourceCategory[];
    measure: (SourceCategory & { unit: string; source_unit: string; source_scale: string })[] };
  observations: {
    series_id: string; territory_id: number; sex_id: number; schedule_id: number; measure_id: number;
    year: number; value: number | null;
  }[];
};
export type ScheduleSeries = {
  id: string; territoryId: number; sexId: number; scheduleId: number; measureId: number; unit: ScheduleUnit; values: (number | null)[];
};
export type ScheduleData = {
  years: number[]; territories: Category[]; sexes: Category[]; schedules: Category[];
  series: ScheduleSeries[];
};
export type SelectedScheduleSeries = ScheduleSeries & { label: string; isReference: boolean };

/** Project both working-time categories and units to the browser; the published total stays in the export. */
export function buildScheduleData(source: PreparedSchedules): ScheduleData {
  if (source.indicator.total_schedule_id !== TOTAL_SCHEDULE_ID) throw new Error("Unexpected schedule total identifier");
  for (const [unit, id] of Object.entries(SCHEDULE_MEASURES)) {
    const measure = source.dimensions.measure.find((item) => item.id === id);
    if (!measure || measure.unit !== unit ||
        measure.source_unit !== (unit === "percent" ? "Porcentaje" : "Personas") ||
        measure.source_scale !== (unit === "percent" ? " " : "Miles")) {
      throw new Error("Unexpected schedule measure units");
    }
  }
  const years = [...source.indicator.years];
  const schedules = SCHEDULE_IDS.map((id) => {
    const category = source.dimensions.schedule.find((item) => item.id === id);
    if (!category) throw new Error(`Missing schedule category: ${id}`);
    return { id, label: id === 10758 ? "Completa" : "Parcial" };
  });
  const groups = new Map<string, ScheduleSeries>();
  const seen = new Set<string>();
  for (const row of source.observations) {
    if (row.schedule_id === TOTAL_SCHEDULE_ID) continue;
    const unit = (Object.keys(SCHEDULE_MEASURES) as ScheduleUnit[]).find((key) => SCHEDULE_MEASURES[key] === row.measure_id);
    if (!unit) throw new Error("Unknown measure");
    const index = years.indexOf(row.year);
    const key = `${row.territory_id}/${row.sex_id}/${row.schedule_id}/${row.measure_id}`;
    if (!SCHEDULE_IDS.includes(row.schedule_id) ||
        !source.dimensions.territory.some((item) => item.id === row.territory_id) ||
        !source.dimensions.sex.some((item) => item.id === row.sex_id)) throw new Error(`Unknown category: ${key}`);
    if (index < 0 || seen.has(`${key}/${row.year}`)) throw new Error(`Unexpected or duplicate observation: ${key}/${row.year}`);
    const value = row.value;
    if (value !== null && (!Number.isFinite(value) || value < 0 || (unit === "percent" && value > 100))) throw new Error(`Invalid schedule value: ${key}`);
    seen.add(`${key}/${row.year}`);
    let series = groups.get(key);
    if (!series) {
      series = { id: row.series_id, territoryId: row.territory_id, sexId: row.sex_id,
        scheduleId: row.schedule_id, measureId: row.measure_id, unit, values: Array(years.length).fill(null) };
      groups.set(key, series);
    }
    if (series.id !== row.series_id) throw new Error(`Inconsistent series identifier: ${key}`);
    series.values[index] = value;
  }
  for (const territory of source.dimensions.territory) {
    for (const sex of source.dimensions.sex) {
      for (const schedule of schedules) {
        for (const measure of Object.values(SCHEDULE_MEASURES)) {
          if (years.some((year) => !seen.has(`${territory.id}/${sex.id}/${schedule.id}/${measure}/${year}`))) {
            throw new Error("Incomplete schedule/measure/year coverage");
          }
        }
      }
    }
  }
  return { years, schedules,
    territories: [...source.dimensions.territory].sort((a, b) => a.code.localeCompare(b.code))
      .map(({ id, label }) => ({ id, label: id === SPAIN_ID ? "España" : label })),
    sexes: source.dimensions.sex.map(({ id, label }) => ({ id, label }))
      .sort((a, b) => Number(b.id === BOTH_SEXES_ID) - Number(a.id === BOTH_SEXES_ID)),
    series: [...groups.values()],
  };
}

export function selectScheduleSeries(data: ScheduleData, selection: ScheduleSelection): SelectedScheduleSeries[] {
  const { regions, sexes, schedules, unit } = selection;
  if (!(unit in SCHEDULE_MEASURES)) throw new Error("Unknown schedule unit");
  const selectedRegions = new Set([SPAIN_ID, ...regions]);
  const selectedSexes = new Set(sexes.length ? sexes : [BOTH_SEXES_ID]);
  const selectedSchedules = new Set(schedules.length ? schedules : SCHEDULE_IDS);
  if ([...selectedRegions].some((id) => !data.territories.some((item) => item.id === id)) ||
      [...selectedSexes].some((id) => !data.sexes.some((item) => item.id === id)) ||
      [...selectedSchedules].some((id) => !SCHEDULE_IDS.includes(id))) throw new Error("Unknown schedule filter selection");
  return data.series.filter((item) => item.unit === unit && selectedRegions.has(item.territoryId) &&
    selectedSexes.has(item.sexId) && selectedSchedules.has(item.scheduleId))
    .sort((a, b) => Number(b.territoryId === SPAIN_ID) - Number(a.territoryId === SPAIN_ID) ||
      a.scheduleId - b.scheduleId || a.sexId - b.sexId || a.territoryId - b.territoryId)
    .map((item) => ({ ...item, isReference: item.territoryId === SPAIN_ID,
      label: `${data.territories.find((c) => c.id === item.territoryId)!.label} · ${data.sexes.find((c) => c.id === item.sexId)!.label} · ${data.schedules.find((c) => c.id === item.scheduleId)!.label}`,
    }));
}

export function scheduleStyle(series: SelectedScheduleSeries, data: ScheduleData): SeriesStyle {
  const territory = data.territories.findIndex((item) => item.id === series.territoryId);
  const sex = data.sexes.findIndex((item) => item.id === series.sexId);
  const schedule = SCHEDULE_IDS.indexOf(series.scheduleId);
  const index = (territory * data.sexes.length + sex) * SCHEDULE_IDS.length + schedule;
  const hue = (index * 137.508 + 12) % 360;
  return { color: `hsl(${hue.toFixed(3)} 85% ${hue >= 40 && hue <= 200 ? 30 : 38}%)`,
    marker: sex % 3, dash: series.isReference ? "9 5" : [undefined, "3 4"][schedule] };
}
