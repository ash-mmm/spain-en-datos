export type SeriesStyle = { color: string; dash?: string; marker: number };
export type PlottedSeries = {
  id: string; label: string; values: (number | null)[];
  isReference: boolean; style: SeriesStyle; breakBefore?: number[];
};
export type ChartUnit = "percent" | "thousands" | "euros" | "count" | "per100000" | "change" | "percent-change";
export type MethodologyAnnotation = { year: number; text: string };
export const EPA_ANNOTATION: MethodologyAnnotation = {
  year: 2021, text: "En 2021 cambia la base poblacional.",
};

export function annotationIndex(years: number[], annotation?: MethodologyAnnotation) {
  return annotation ? years.indexOf(annotation.year) : -1;
}

/** Preserve rate axes; counts use a zero-based nice scale with no 100 ceiling. */
export function chartScale(values: (number | null)[], unit: ChartUnit): { ceiling: number; ticks: number[]; floor?: number } {
  const maximum = Math.max(0, ...values.filter((value) => value !== null));
  if (unit === "change" || unit === "percent-change") {
    const minimum = Math.min(0, ...values.filter((value) => value !== null));
    const span = maximum - minimum || 1;
    const rawStep = span * 1.1 / 5;
    const magnitude = 10 ** Math.floor(Math.log10(rawStep));
    const step = [1, 2, 5, 10].find((value) => value >= rawStep / magnitude)! * magnitude;
    const lower = Math.floor((minimum < 0 ? minimum - span * 0.05 : 0) / step);
    const upper = Math.ceil((maximum > 0 ? maximum + span * 0.05 : minimum < 0 ? 0 : 1) / step);
    const rounded = (value: number) => Number(value.toPrecision(12));
    return { floor: rounded(lower * step), ceiling: rounded(upper * step),
      ticks: Array.from({ length: upper - lower + 1 }, (_, i) => rounded((lower + i) * step)) };
  }
  if (unit === "percent") {
    const bound = Math.max(5, maximum);
    const step = bound <= 25 ? 5 : bound <= 50 ? 10 : 20;
    const ceiling = Math.min(100, Math.ceil((bound + 1) / step) * step);
    return { ceiling, ticks: Array.from({ length: Math.ceil(ceiling / step) + 1 },
      (_, index) => Math.min(index * step, ceiling)) };
  }
  const target = Math.max(1, maximum * 1.05);
  const rawStep = target / 5;
  const magnitude = 10 ** Math.floor(Math.log10(rawStep));
  const step = [1, 2, 5, 10].find((value) => value >= rawStep / magnitude)! * magnitude;
  const intervals = Math.ceil(target / step);
  return { ceiling: Number((intervals * step).toPrecision(12)),
    ticks: Array.from({ length: intervals + 1 }, (_, index) => Number((index * step).toPrecision(12))) };
}

export function countLabel(value: number | null) {
  return value === null ? "Sin dato" : new Intl.NumberFormat("es-ES", {
    minimumFractionDigits: 1, maximumFractionDigits: 10, useGrouping: "always",
  }).format(value);
}

export function axisLabel(value: number, unit: ChartUnit) {
  if (unit === "percent-change") return new Intl.NumberFormat("es-ES", { maximumFractionDigits: 10 }).format(value) + " %";
  return unit === "percent" ? `${value} %` : new Intl.NumberFormat("es-ES", {
    maximumFractionDigits: 10, useGrouping: "always",
  }).format(value) + (unit === "euros" ? " €" : "");
}

export function euroLabel(value: number | null) {
  return value === null ? "Sin dato" : new Intl.NumberFormat("es-ES", {
    style: "currency", currency: "EUR", minimumFractionDigits: 2,
    maximumFractionDigits: 2, useGrouping: "always",
  }).format(value);
}
