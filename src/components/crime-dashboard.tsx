"use client";

import { useReducer, useState } from "react";
import { crimeReducer, crimeValue, initialCrimeSelection, selectCrimeSeries } from "@/lib/crime";
import type { CrimePanel } from "@/lib/crime";
import { FilterPicker } from "./filter-picker";
import { AnnualSeriesView } from "./annual-series-view";

const filterTitles: Record<string, string> = {
  territory: "Territorios", offence: "Tipo de delito", sex: "Sexo", age: "Edad", nationality: "Nacionalidad (grupos)",
};

function CrimePanelChart({ panel }: { panel: CrimePanel }) {
  const [selection, dispatch] = useReducer(crimeReducer, undefined, initialCrimeSelection);
  const [year, setYear] = useState(panel.years.at(-1)!);
  const [highlight, setHighlight] = useState<string | null>(null);
  const { series, total } = selectCrimeSeries(panel, selection);
  const active = series.some((s) => s.id === highlight) ? highlight : null;
  const rate = selection.unit === "per100000";
  const axisTitle = rate ? `Delitos · ${panel.rateLabel.toLowerCase()}` : panel.id === "interior-04001" ? "Victimizaciones" : panel.id === "interior-03009" ? "Detenciones e investigaciones" : "Delitos";
  const summary = `${total} ${total === 1 ? "serie" : "series"} · ${rate ? panel.rateLabel.toLowerCase() : "recuentos"}`;
  return (
    <>
      <div className="dashboard-heading">
        <div><h2 id="indicator-title">{panel.title}</h2><p>{panel.description}</p></div>
        <a className="data-badge" href={panel.source.table_url}>Ver tabla oficial ↗</a>
      </div>
      <div className="dashboard-filters" role="group" aria-label="Filtros del gráfico">
        <p className="filter-explanation">{panel.note}</p>
        {panel.hasRates && <div className="year-control">
          <label htmlFor="crime-unit">Cómo mostrar los datos</label>
          <select id="crime-unit" value={selection.unit} onChange={(event) => dispatch({ type: "unit", unit: event.target.value as "count" | "per100000" })}>
            <option value="count">Número de delitos</option><option value="per100000">{panel.rateLabel}</option>
          </select>
          <p>{panel.rateHelp}</p>
        </div>}
        <p className="filter-intro">Elige una o varias opciones. Cada combinación tiene su propia línea; no sumamos las selecciones.</p>
        <div className="comparison-filters">
          {panel.axes.map((axis) => <FilterPicker key={axis.key} title={filterTitles[axis.key]} options={axis.options.map((o) => ({ ...o, label: o.code === "CA00" ? "España" : o.label.trim() }))}
            selected={selection.filters[axis.key] ?? []}
            onChange={(values) => { dispatch({ type: "filter", axis: axis.key, values }); setHighlight(null); }}
            defaultLabel={`${axis.options.find((o) => o.id === axis.defaultId)!.label.trim()} (por defecto)`}
            help={axis.key === "offence" ? "Los totales incluyen subcategorías. Compararlos no significa que puedan sumarse. Sin selección se recupera la categoría inicial."
              : axis.key === "territory" && panel.nationalReference ? "España se mantiene para los mismos delitos y grupos que elijas. Sin selección se muestra España."
              : "Sin selección se recupera la opción por defecto. Los grupos desconocidos y las categorías históricas se conservan como los publica la fuente."} />)}
        </div>
        <div className="filter-actions">
          <button className="button-secondary" type="button" onClick={() => { dispatch({ type: "reset" }); setHighlight(null); setYear(panel.years.at(-1)!); }}>Empezar de nuevo</button>
          <p role="status" className="selection-summary">{summary}</p>
        </div>
      </div>
      {total > 60 ? <p className="no-script-note" role="status">Has elegido {total} combinaciones. Reduce las opciones hasta un máximo de 60 líneas para que el gráfico y la tabla sean manejables. Se mostrarán al reducir la selección.</p>
        : <AnnualSeriesView series={series} years={panel.years} year={year} activeHighlight={active}
          onYearChange={setYear} onHighlightChange={setHighlight} label={panel.title} chartTitle="La evolución, año a año"
          axisTitle={rate ? "Por 100.000" : panel.id === "interior-03009" ? "Registros policiales" : axisTitle} axisDescription={axisTitle.toLowerCase()} unit={selection.unit} tableTitle={`${panel.title} · ${axisTitle}`}
          selectionSummary={summary} referenceLabel="Referencia nacional"
          referenceHelp={panel.nationalReference ? "España mantiene los mismos filtros de delito, edad y sexo disponibles." : panel.id === "interior-03009" ? "Estas investigaciones se muestran sin referencia de España por la limitación de cobertura." : "Cada línea corresponde al grupo indicado; estas tablas nacionales no ofrecen comparación regional."}
          formatValue={(value) => crimeValue(value, selection.unit)} />}
      <p className="chart-method-note">Las líneas se interrumpen cuando falta un valor. Los cambios de cobertura se explican arriba y en <a href="#fuentes">las notas de la fuente</a>.</p>
    </>
  );
}

export function CrimeDashboard({ panels }: { panels: CrimePanel[] }) {
  const [panelId, setPanelId] = useState(panels[0].id);
  const panel = panels.find((p) => p.id === panelId)!;
  return (
    <section className="dashboard" aria-labelledby="indicator-title">
      <div className="crime-view-selector year-control">
        <label htmlFor="crime-view">¿Qué datos quieres explorar?</label>
        <select id="crime-view" value={panelId} aria-describedby="crime-view-help" onChange={(event) => setPanelId(event.target.value)}>
          {panels.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
        </select>
        <p id="crime-view-help">Son medidas distintas, no etapas enlazadas de los mismos casos. Al cambiar de vista se recuperan sus filtros iniciales. No todas las fuentes permiten los mismos desgloses.</p>
      </div>
      <CrimePanelChart key={panel.id} panel={panel} />
      <noscript><p className="no-script-note">Activa JavaScript para cambiar la fuente y los filtros. La serie inicial y su tabla se pueden consultar sin JavaScript.</p></noscript>
    </section>
  );
}
