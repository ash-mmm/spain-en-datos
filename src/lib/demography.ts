import type { ChartUnit, PlottedSeries } from './annual-chart';

export type DemographicAxis = { key: string; label: string; defaults: number[]; options: { id: number; label: string; members?: {code: string | null; label: string}[] }[] };
export type DemographicPanel = {
  id: string; title: string; note: string; unit: ChartUnit; unit_label: string; years: number[];
  chart: string; date_basis: string; national_reference: boolean; share_axis: string | null;
  axes: DemographicAxis[];
  series: {dimensions: number[]; values: (number | null)[]; statuses?: string[]}[];
  breaks: {axis: string; category: number; year: number}[];
};
export type DemographicSelection = Record<string, number[]>;
export function demographicDefaults(panel: DemographicPanel): DemographicSelection {
  return Object.fromEntries(panel.axes.map(a => [a.key, [...a.defaults]]));
}
export function resolvedChoices(panel: DemographicPanel, selection: DemographicSelection) {
  return panel.axes.map(a => {
    const valid = [...new Set(selection[a.key] ?? [])].filter(id => a.options.some(o => o.id === id));
    return valid.length ? valid : a.defaults;
  });
}
const colors = ['#006b64','#b3293c','#235bc4','#a54600','#813bb2','#067892','#986000','#b12580','#386d15','#343f88','#9a3b30','#006052'];
export function demographicStyle(index: number) {
  return { color: colors[index % colors.length], marker: Math.floor(index / colors.length) % 5,
    dash: Math.floor(index / (colors.length * 5)) % 2 ? '8 4' : undefined };
}
export function demographicSeries(panel: DemographicPanel, selection: DemographicSelection, share = false): {series: PlottedSeries[]; tooMany: boolean; flagged: boolean} {
  const choices = resolvedChoices(panel, selection);
  const territory = panel.axes.findIndex(a => a.key === 'territory');
  if (panel.national_reference && territory >= 0) choices[territory] = [...new Set([0, ...choices[territory]])];
  if (choices.reduce((n, ids) => n * ids.length, 1) > 60) return {series: [], tooMany: true, flagged: false};
  const lookup = new Map(panel.series.map(s => [s.dimensions.join('/'), s]));
  const shareAxis = panel.axes.findIndex(a => a.key === panel.share_axis);
  let flagged = false;
  const usedStyles = new Set<number>();
  const series = panel.series.flatMap((s, index) => {
    if (!s.dimensions.every((id, i) => choices[i].includes(id))) return [];
    flagged ||= Boolean(s.statuses?.some(Boolean));
    const denominatorDimensions = [...s.dimensions];
    if (shareAxis >= 0) denominatorDimensions[shareAxis] = 0;
    const denominator = lookup.get(denominatorDimensions.join('/'));
    const values = share && shareAxis >= 0 ? s.values.map((v, i) => {
      const base = denominator?.values[i];
      return v === null || base == null || base <= 0 ? null : v / base * 100;
    }) : s.values;
    const breakBefore = panel.breaks.filter(b => s.dimensions[panel.axes.findIndex(a => a.key === b.axis)] === b.category)
      .map(b => panel.years.indexOf(b.year)).filter(i => i > 0);
    s.statuses?.forEach((status, i) => { if (status.includes('b') && i > 0) breakBefore.push(i); });
    let styleIndex = index % 60;
    while (usedStyles.has(styleIndex)) styleIndex = (styleIndex + 1) % 60;
    usedStyles.add(styleIndex);
    return [{id:s.dimensions.join('/'),label:s.dimensions.map((id,i) => panel.axes[i].options.find(o => o.id === id)!.label).join(' · '),
      values,breakBefore,isReference:panel.national_reference && territory >= 0 && s.dimensions[territory] === 0,style:demographicStyle(styleIndex)}];
  });
  return {series, tooMany:false, flagged};
}
export function demographicFormat(value: number | null, share = false) {
  return value === null ? 'Sin dato' : new Intl.NumberFormat('es-ES',{maximumFractionDigits:2,useGrouping:'always'}).format(value) + (share ? ' %' : '');
}

/** Both sides are positive counts; only their drawing positions are mirrored. */
export function pyramidRows(panel: DemographicPanel, territory: number, year: number) {
  const geo = panel.axes.findIndex(a => a.key === 'territory');
  const sex = panel.axes.findIndex(a => a.key === 'sex');
  const age = panel.axes.findIndex(a => a.key === 'age');
  const male = panel.axes[sex].options.find(o => o.label === 'Hombres')!.id;
  const female = panel.axes[sex].options.find(o => o.label === 'Mujeres')!.id;
  const yearIndex = panel.years.indexOf(year);
  return panel.axes[age].options.map(o => {
    const value = (s:number) => panel.series.find(row => row.dimensions[geo] === territory && row.dimensions[sex] === s && row.dimensions[age] === o.id)?.values[yearIndex] ?? null;
    return {label:o.label,male:value(male),female:value(female)};
  }).reverse();
}
