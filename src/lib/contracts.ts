import type { Category } from "./annual-rates";
import type { SeriesStyle } from "./annual-chart";

export const SPAIN_ID = 16473;
export const BOTH_SEXES_ID = 454;
export const TOTAL_CONTRACT_ID = 10739;
export const CONTRACT_IDS = [10746, 10755];
export type ContractUnit = "percent" | "thousands";
export const CONTRACT_MEASURES = { percent: 284300, thousands: 20258 } as const;
export type ContractSelection = { unit: ContractUnit; regions: number[]; sexes: number[]; contracts: number[] };
export function initialContractSelection(): ContractSelection {
  return { unit: "percent", regions: [], sexes: [], contracts: [] };
}
type SelectionAction = { type: "unit"; unit: ContractUnit }
  | { type: "regions" | "sexes" | "contracts"; values: number[] }
  | { type: "reset" };
export function contractSelectionReducer(state: ContractSelection, action: SelectionAction): ContractSelection {
  if (action.type === "reset") return initialContractSelection();
  if (action.type === "unit") return { ...state, unit: action.unit };
  return { ...state, [action.type]: action.values };
}
type SourceCategory = Category & { code: string };
export type PreparedContracts = {
  indicator: { years: number[]; total_contract_id: number };
  dimensions: { territory: SourceCategory[]; sex: SourceCategory[]; contract: SourceCategory[];
    measure: (SourceCategory & { unit: string; source_unit: string; source_scale: string })[] };
  observations: {
    series_id: string; territory_id: number; sex_id: number; contract_id: number; measure_id: number;
    year: number; value: number | null;
  }[];
};
export type ContractSeries = {
  id: string; territoryId: number; sexId: number; contractId: number; measureId: number; unit: ContractUnit; values: (number | null)[];
};
export type ContractData = {
  years: number[]; territories: Category[]; sexes: Category[]; contracts: Category[];
  series: ContractSeries[];
};
export type SelectedContractSeries = ContractSeries & { label: string; isReference: boolean };

/** Project both contract types and units to the browser; the published total stays in the export. */
export function buildContractData(source: PreparedContracts): ContractData {
  if (source.indicator.total_contract_id !== TOTAL_CONTRACT_ID) throw new Error("Unexpected contract total identifier");
  for (const [unit, id] of Object.entries(CONTRACT_MEASURES)) {
    const measure = source.dimensions.measure.find((item) => item.id === id);
    if (!measure || measure.unit !== unit ||
        measure.source_unit !== (unit === "percent" ? "Porcentaje" : "Personas") ||
        measure.source_scale !== (unit === "percent" ? " " : "Miles")) {
      throw new Error("Unexpected contract measure units");
    }
  }
  const years = [...source.indicator.years];
  const contracts = CONTRACT_IDS.map((id) => {
    const category = source.dimensions.contract.find((item) => item.id === id);
    if (!category) throw new Error(`Missing contract category: ${id}`);
    return { id, label: id === 10746 ? "Indefinido" : "Temporal" };
  });
  const groups = new Map<string, ContractSeries>();
  const seen = new Set<string>();
  for (const row of source.observations) {
    if (row.contract_id === TOTAL_CONTRACT_ID) continue;
    const unit = (Object.keys(CONTRACT_MEASURES) as ContractUnit[]).find((key) => CONTRACT_MEASURES[key] === row.measure_id);
    if (!unit) throw new Error("Unknown measure");
    const index = years.indexOf(row.year);
    const key = `${row.territory_id}/${row.sex_id}/${row.contract_id}/${row.measure_id}`;
    if (!CONTRACT_IDS.includes(row.contract_id) ||
        !source.dimensions.territory.some((item) => item.id === row.territory_id) ||
        !source.dimensions.sex.some((item) => item.id === row.sex_id)) throw new Error(`Unknown category: ${key}`);
    if (index < 0 || seen.has(`${key}/${row.year}`)) throw new Error(`Unexpected or duplicate observation: ${key}/${row.year}`);
    const value = row.value;
    if (value !== null && (!Number.isFinite(value) || value < 0 || (unit === "percent" && value > 100))) throw new Error(`Invalid contract value: ${key}`);
    seen.add(`${key}/${row.year}`);
    let series = groups.get(key);
    if (!series) {
      series = { id: row.series_id, territoryId: row.territory_id, sexId: row.sex_id,
        contractId: row.contract_id, measureId: row.measure_id, unit, values: Array(years.length).fill(null) };
      groups.set(key, series);
    }
    if (series.id !== row.series_id) throw new Error(`Inconsistent series identifier: ${key}`);
    series.values[index] = value;
  }
  for (const territory of source.dimensions.territory) {
    for (const sex of source.dimensions.sex) {
      for (const contract of contracts) {
        for (const measure of Object.values(CONTRACT_MEASURES)) {
          if (years.some((year) => !seen.has(`${territory.id}/${sex.id}/${contract.id}/${measure}/${year}`))) {
            throw new Error("Incomplete contract/measure/year coverage");
          }
        }
      }
    }
  }
  return { years, contracts,
    territories: [...source.dimensions.territory].sort((a, b) => a.code.localeCompare(b.code))
      .map(({ id, label }) => ({ id, label: id === SPAIN_ID ? "España" : label })),
    sexes: source.dimensions.sex.map(({ id, label }) => ({ id, label }))
      .sort((a, b) => Number(b.id === BOTH_SEXES_ID) - Number(a.id === BOTH_SEXES_ID)),
    series: [...groups.values()],
  };
}

export function selectContractSeries(data: ContractData, selection: ContractSelection): SelectedContractSeries[] {
  const { regions, sexes, contracts, unit } = selection;
  if (!(unit in CONTRACT_MEASURES)) throw new Error("Unknown contract unit");
  const selectedRegions = new Set([SPAIN_ID, ...regions]);
  const selectedSexes = new Set(sexes.length ? sexes : [BOTH_SEXES_ID]);
  const selectedContracts = new Set(contracts.length ? contracts : CONTRACT_IDS);
  if ([...selectedRegions].some((id) => !data.territories.some((item) => item.id === id)) ||
      [...selectedSexes].some((id) => !data.sexes.some((item) => item.id === id)) ||
      [...selectedContracts].some((id) => !CONTRACT_IDS.includes(id))) throw new Error("Unknown contract filter selection");
  return data.series.filter((item) => item.unit === unit && selectedRegions.has(item.territoryId) &&
    selectedSexes.has(item.sexId) && selectedContracts.has(item.contractId))
    .sort((a, b) => Number(b.territoryId === SPAIN_ID) - Number(a.territoryId === SPAIN_ID) ||
      a.contractId - b.contractId || a.sexId - b.sexId || a.territoryId - b.territoryId)
    .map((item) => ({ ...item, isReference: item.territoryId === SPAIN_ID,
      label: `${data.territories.find((c) => c.id === item.territoryId)!.label} · ${data.sexes.find((c) => c.id === item.sexId)!.label} · ${data.contracts.find((c) => c.id === item.contractId)!.label}`,
    }));
}

export function contractStyle(series: SelectedContractSeries, data: ContractData): SeriesStyle {
  const territory = data.territories.findIndex((item) => item.id === series.territoryId);
  const sex = data.sexes.findIndex((item) => item.id === series.sexId);
  const contract = CONTRACT_IDS.indexOf(series.contractId);
  const index = (territory * data.sexes.length + sex) * CONTRACT_IDS.length + contract;
  const hue = (index * 137.508 + 12) % 360;
  return { color: `hsl(${hue.toFixed(3)} 85% ${hue >= 40 && hue <= 200 ? 30 : 38}%)`,
    marker: sex % 3, dash: series.isReference ? "9 5" : [undefined, "3 4"][contract] };
}
