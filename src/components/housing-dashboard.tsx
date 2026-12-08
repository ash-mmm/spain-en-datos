"use client";

import { useReducer, useState } from "react";
import { AnnualSeriesView } from "./annual-series-view";
import { FilterPicker } from "./filter-picker";
import { housingChartUnit, housingReducer, housingSourceUrl, housingValue, selectHousingSeries } from "@/lib/housing";
import type { HousingPanel } from "@/lib/housing";

function HousingPanelChart({ panel }: { panel: HousingPanel }) {
  const [selection, dispatch] = useReducer(housingReducer, {});
  const [year, setYear] = useState(panel.years.at(-1)!);
  const [highlight, setHighlight] = useState<string | null>(null);
  const { series, total } = selectHousingSeries(panel, selection);
  const active = series.some((s) => s.id === highlight) ? highlight : null;
  const summary = `${total} ${total === 1 ? "serie" : "series"} · ${panel.unit_label}`;
  const maximum = Math.max(1, ...series.map((s) => s.values[0] ?? 0));
  return (
    <>
      <div className="dashboard-heading">
        <div><h2 id="indicator-title">{panel.title}</h2><p>{panel.snapshot ? "Foto del Censo de 2021" : `${panel.years[0]}–${panel.years.at(-1)}`} · {panel.unit_label}</p></div>
        <a className="data-badge" href={housingSourceUrl(panel.sources[0])}>Ver fuente oficial ↗</a>
      </div>
      <p className="housing-coverage">{panel.note}</p>
      <div className="dashboard-filters" role="group" aria-label="Filtros de vivienda">
        <p className="filter-intro">Elige una o varias opciones. Cada combinación se muestra por separado; no sumamos categorías ni promediamos territorios.</p>
        <div className="comparison-filters">
          {panel.axes.filter((a) => a.options.length > 1).map((axis) => <FilterPicker key={axis.key} title={axis.label}
            options={axis.options} selected={selection[axis.key] ?? []}
            onChange={(values) => { dispatch({ type: "filter", axis: axis.key, values }); setHighlight(null); }}
            defaultLabel={`${axis.defaults.map((id) => axis.options.find((o) => o.id === id)!.label).join(", ")} (por defecto)`}
            help={axis.key === "territory" && panel.national_reference ? "La referencia nacional conserva las mismas categorías que elijas. Sin selección se recupera España."
              : axis.key === "territory" ? "Sin selección se recupera Canarias. Esta fuente no ofrece una mediana nacional comparable."
              : "Sin selección se recuperan las opciones iniciales. Los totales incluyen sus subcategorías; no los sumes entre sí."} />)}
        </div>
        <div className="filter-actions">
          <button className="button-secondary" type="button" onClick={() => { dispatch({ type: "reset" }); setHighlight(null); setYear(panel.years.at(-1)!); }}>Empezar de nuevo</button>
          <p role="status" className="selection-summary">{summary}</p>
        </div>
      </div>
      {total > 60 ? <p className="no-script-note" role="status">Has elegido {total} combinaciones. Reduce la selección a un máximo de 60 para poder comparar el gráfico y la tabla. No se omiten líneas en silencio.</p>
        : panel.snapshot ? <section className="housing-snapshot" aria-labelledby="snapshot-title">
          <h3 id="snapshot-title">Una foto de 2021, no una evolución anual</h3>
          <p>Las barras y la tabla muestran las mismas observaciones. La clasificación utiliza el consumo eléctrico de 2020.</p>
          <ul className="housing-bars">{series.map((item) => <li key={item.id}>
            <div><span>{item.label}</span><strong>{housingValue(item.values[0], panel.unit)}</strong></div>
            <div className="housing-bar-track" aria-hidden="true"><span style={{ width: `${(item.values[0] ?? 0) / maximum * 100}%`, backgroundColor: item.style.color }} /></div>
          </li>)}</ul>
          <div className="data-table-scroll" role="region" tabIndex={0} aria-label="Datos del Censo 2021">
            <table><caption>{panel.title} · {panel.unit_label}. Sin dato indica un valor ausente.</caption>
              <thead><tr><th scope="col">Territorio y categoría</th><th scope="col">2021</th></tr></thead>
              <tbody>{series.map((item) => <tr key={item.id}><th scope="row">{item.label}</th><td>{housingValue(item.values[0], panel.unit)}</td></tr>)}</tbody>
            </table>
          </div>
        </section> : <AnnualSeriesView series={series} years={panel.years} year={year} activeHighlight={active}
          onYearChange={setYear} onHighlightChange={setHighlight} label={panel.title}
          chartTitle={panel.id === "appraisal" ? "El cuarto trimestre, año a año" : "La evolución, año a año"}
          axisTitle={panel.unit === "count" ? panel.id === "mortgages" ? "Hipotecas" : "Viviendas" : { percent: "%", euros: "€", euros_m2: "€/m²", index: "Índice" }[panel.unit]}
          axisDescription={panel.unit_label.toLowerCase()} unit={housingChartUnit(panel.unit)}
          tableTitle={`${panel.title} · ${panel.unit_label}`} selectionSummary={summary} referenceLabel="Referencia nacional"
          referenceHelp={panel.national_reference ? panel.id === "rent-index" ? "La referencia nacional excluye Navarra y País Vasco y mantiene el mismo tipo de vivienda." : "España mantiene las mismas categorías que elijas."
            : panel.id === "overburden" ? "Esta tabla solo ofrece España; cada línea corresponde a una tenencia." : "Las medianas regionales se comparan sin una referencia nacional inventada."}
          formatValue={(value) => housingValue(value, panel.unit)} />}
      {!panel.snapshot && <p className="chart-method-note">Las líneas se interrumpen donde no hay un valor comparable. «Sin dato» no significa cero. Consulta las limitaciones de esta vista y <a href="#fuentes">las fuentes</a>.</p>}
    </>
  );
}

export function HousingDashboard({ panels }: { panels: HousingPanel[] }) {
  const [panelId, setPanelId] = useState(panels[0].id);
  const panel = panels.find((p) => p.id === panelId)!;
  return <section className="dashboard housing-dashboard" aria-labelledby="indicator-title">
    {panels.length > 1 && <div className="crime-view-selector year-control">
      <label htmlFor="housing-view">¿Qué datos quieres explorar?</label>
      <select id="housing-view" value={panelId} aria-describedby="housing-view-help" onChange={(event) => setPanelId(event.target.value)}>
        {panels.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
      </select>
      <p id="housing-view-help">Cada vista tiene su propia unidad y cobertura. Al cambiar se recuperan sus filtros iniciales.</p>
    </div>}
    <HousingPanelChart key={panel.id} panel={panel} />
    <noscript><p className="no-script-note">La vista inicial y su tabla están disponibles sin JavaScript. Actívalo para cambiar de vista o usar los filtros.</p></noscript>
  </section>;
}
