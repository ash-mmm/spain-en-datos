"use client";

import { useState } from "react";
import {
  rateLabel, selectSeries, SPAIN_ID, seriesStyle,
} from "@/lib/annual-rates";
import type { DashboardData, RatePresentation } from "@/lib/annual-rates";
import { FilterPicker } from "./filter-picker";
import { AnnualSeriesView } from "./annual-series-view";
import { EPA_ANNOTATION } from "@/lib/annual-chart";


export function RateDashboard({ data, indicator }: { data: DashboardData; indicator: RatePresentation }) {
  const [regions, setRegions] = useState<number[]>([]);
  const [sexIds, setSexIds] = useState<number[]>([]);
  const [ageIds, setAgeIds] = useState<number[]>([]);
  const [year, setYear] = useState(data.years.at(-1)!);
  const [highlightedId, setHighlightedId] = useState<string | null>(null);
  const series = selectSeries(data, regions, sexIds, ageIds);
  const comparisonCount = series.length - 1;
  const selectionSummary = comparisonCount === 0 ? "España · Ambos sexos · Todas las edades (16 y más años)" :
    `${comparisonCount} ${comparisonCount === 1 ? "comparación" : "comparaciones"} + referencia general de España`;
  const activeHighlight = series.some((item) => item.id === highlightedId) ? highlightedId : null;

  function resetFilters() {
    setRegions([]);
    setSexIds([]);
    setAgeIds([]);
    setYear(data.years.at(-1)!);
    setHighlightedId(null);
  }

  return (
    <section className="dashboard" aria-labelledby="indicator-title">
      <div className="dashboard-heading">
        <div>
          <p className="eyebrow">{data.years[0]}–{data.years.at(-1)} · Datos anuales · INE</p>
          <h2 id="indicator-title">{indicator.label}</h2>
          <p>{indicator.explanation}</p>
        </div>
        <span className="data-badge">EPA · Tabla {indicator.tableId}</span>
      </div>

      <div className="dashboard-filters" role="group" aria-label="Filtros del gráfico">
        <p className="filter-intro">¿Qué quieres comparar? Puedes marcar varias opciones en cada filtro.</p>
        <div className="comparison-filters">
          <FilterPicker title="Territorios" options={data.territories.filter((item) => item.id !== SPAIN_ID)}
            selected={regions} onChange={(values) => { setRegions(values); setHighlightedId(null); }}
            defaultLabel="España (por defecto)" help="Si no marcas ningún territorio, verás los grupos que elijas para el conjunto de España." />
          <FilterPicker title="Sexo" options={data.sexes} selected={sexIds}
            onChange={(values) => { setSexIds(values); setHighlightedId(null); }}
            defaultLabel="Ambos sexos (por defecto)" help="Si no marcas ninguna opción, se usa «Ambos sexos». Cada opción que marques tendrá su propia línea." />
          <FilterPicker title="Edad" options={data.ages} selected={ageIds}
            onChange={(values) => { setAgeIds(values); setHighlightedId(null); }}
            defaultLabel="Todas las edades (por defecto)" help="Si no marcas ninguna opción, se usa «Total» (16 y más años). Los grupos se solapan: no sumamos sus tasas." />
        </div>
        <div className="filter-actions">
          <button className="button-secondary" type="button" onClick={resetFilters}>Empezar de nuevo</button>
          <p role="status" className="selection-summary">{selectionSummary}</p>
        </div>
        <p className="filter-explanation"><strong>La referencia no cambia:</strong> España, ambos sexos y todas las edades (16 y más años). Cada combinación que elijas añade una línea, sin sumar ni promediar tasas.</p>
        {comparisonCount > 12 && <p className="chart-help">Hay muchas líneas. Prueba con menos opciones o pulsa una etiqueta de la leyenda para seguir una comparación.</p>}
      </div>

      <AnnualSeriesView series={series.map((item) => ({ ...item, style: seriesStyle(item, data) }))}
        years={data.years} year={year} activeHighlight={activeHighlight}
        onYearChange={setYear} onHighlightChange={setHighlightedId}
        label={indicator.label} chartTitle={indicator.chartTitle} axisTitle={`${indicator.label} (%)`}
        axisDescription={`porcentaje de ${indicator.denominator}`} unit="percent"
        tableTitle={`${indicator.label} (%)`} selectionSummary={selectionSummary}
        referenceLabel="Referencia fija" referenceHelp="La referencia general de España siempre queda visible."
        formatValue={rateLabel} annotation={EPA_ANNOTATION} />

      <noscript><p className="no-script-note">Activa JavaScript para cambiar los filtros. Puedes consultar el gráfico y la tabla iniciales de España sin filtros.</p></noscript>
    </section>
  );
}
