"use client";

import { useReducer, useState } from "react";
import { BOTH_SEXES_ID, SPAIN_ID, selectScheduleSeries, scheduleStyle, initialScheduleSelection, scheduleSelectionReducer } from "@/lib/working-time";
import type { ScheduleData, ScheduleUnit } from "@/lib/working-time";
import { rateLabel } from "@/lib/annual-rates";
import { countLabel, EPA_ANNOTATION } from "@/lib/annual-chart";
import { FilterPicker } from "./filter-picker";
import { AnnualSeriesView } from "./annual-series-view";

export function WorkingTimeDashboard({ data }: { data: ScheduleData }) {
  const [selection, dispatch] = useReducer(scheduleSelectionReducer, undefined, initialScheduleSelection);
  const { regions, sexes, schedules, unit } = selection;
  const percentage = unit === "percent";
  const axisTitle = percentage ? "Personas ocupadas (%)" : "Personas ocupadas (miles)";
  const [year, setYear] = useState(data.years.at(-1)!);
  const [highlightedId, setHighlightedId] = useState<string | null>(null);
  const series = selectScheduleSeries(data, selection);
  const activeHighlight = series.some((item) => item.id === highlightedId) ? highlightedId : null;
  const references = series.filter((item) => item.isReference).length;
  const comparisons = series.length - references;
  const selectionSummary = `${comparisons ? `${comparisons} comparaciones regionales · ` : ""}${references} ${references === 1 ? "serie de España" : "series de España"}`;

  function reset() {
    dispatch({ type: "reset" }); setHighlightedId(null); setYear(data.years.at(-1)!);
  }

  return (
    <section className="dashboard" aria-labelledby="indicator-title">
      <div className="dashboard-heading">
        <div>
          <p className="eyebrow">2017–2025 · Datos anuales · INE</p>
          <h2 id="indicator-title">Personas ocupadas por tipo de jornada</h2>
          <p>Compara el empleo a jornada completa y parcial como porcentaje o en miles de personas ocupadas.</p>
        </div>
        <span className="data-badge">EPA · Tabla 66041</span>
      </div>
      <div className="dashboard-filters" role="group" aria-label="Filtros del gráfico">
        <div className="year-control">
          <label htmlFor="schedule-unit">Cómo mostrar los datos</label>
          <select id="schedule-unit" value={unit} aria-describedby="schedule-unit-help"
            onChange={(event) => { dispatch({ type: "unit", unit: event.target.value as ScheduleUnit }); setHighlightedId(null); }}>
            <option value="percent">Porcentaje (%)</option>
            <option value="thousands">Personas ocupadas (miles)</option>
          </select>
          <p id="schedule-unit-help">{percentage
            ? "De cada 100 personas ocupadas del territorio y sexo elegidos, cuántas tienen cada tipo de jornada."
            : "Un valor de 500 representa 500.000 personas ocupadas. Las cantidades dependen del tamaño de la población."}</p>
        </div>
        <p className="filter-intro">¿Qué quieres comparar? Puedes marcar varias opciones en cada filtro.</p>
        <div className="comparison-filters">
          <FilterPicker title="Territorios" options={data.territories.filter((item) => item.id !== SPAIN_ID)}
            selected={regions} onChange={(values) => { dispatch({ type: "regions", values }); setHighlightedId(null); }}
            defaultLabel="España (por defecto)" help="Sin territorios marcados, verás España. Al añadir comunidades, se mantiene España para cada tipo de jornada y sexo que elijas." />
          <FilterPicker title="Sexo" options={data.sexes} selected={sexes}
            onChange={(values) => { dispatch({ type: "sexes", values }); setHighlightedId(null); }}
            defaultLabel={`${data.sexes.find((item) => item.id === BOTH_SEXES_ID)!.label} (por defecto)`}
            help="Sin selección se usa «Ambos sexos». Cada opción tiene su propia línea; no sumamos hombres, mujeres y ambos sexos." />
          <FilterPicker title="Tipo de jornada" options={data.schedules} selected={schedules}
            onChange={(values) => { dispatch({ type: "schedules", values }); setHighlightedId(null); }}
            defaultLabel="Completa y parcial (por defecto)" help="Sin selección se muestran Completa y Parcial. Cada tipo conserva su propia línea." />
        </div>
        <div className="filter-actions">
          <button className="button-secondary" type="button" onClick={reset}>Empezar de nuevo</button>
          <p role="status" className="selection-summary">{selectionSummary}</p>
        </div>
        <p className="filter-explanation"><strong>España se compara con el mismo grupo:</strong> cada referencia nacional usa el tipo de jornada y el sexo de la línea regional. Estas referencias cambian con esos filtros.</p>
        {series.length > 12 && <p className="chart-help">Hay muchas líneas. Prueba con menos opciones o pulsa una etiqueta de la leyenda para seguir una comparación.</p>}
      </div>
      <AnnualSeriesView series={series.map((item) => ({ ...item, style: scheduleStyle(item, data) }))}
        years={data.years} year={year} activeHighlight={activeHighlight}
        onYearChange={setYear} onHighlightChange={setHighlightedId}
        label="Personas ocupadas por tipo de jornada" chartTitle="El tipo de jornada, año a año"
        axisTitle={axisTitle} axisDescription={percentage ? "porcentaje de personas ocupadas del territorio y sexo elegidos" : "miles de personas ocupadas"} unit={unit}
        tableTitle={axisTitle} selectionSummary={selectionSummary}
        referenceLabel="Referencia de España" referenceHelp="Las referencias de España para los grupos elegidos siempre quedan visibles."
        formatValue={percentage ? rateLabel : countLabel} annotation={EPA_ANNOTATION} />
      <noscript><p className="no-script-note">Activa JavaScript para cambiar los filtros. Puedes consultar las dos series iniciales de España y su tabla sin filtros.</p></noscript>
    </section>
  );
}
