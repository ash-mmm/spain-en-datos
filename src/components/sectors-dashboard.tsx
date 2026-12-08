"use client";

import { useState } from "react";
import { BOTH_SEXES_ID, SPAIN_ID, selectSectorSeries, sectorStyle } from "@/lib/sectors";
import type { SectorData } from "@/lib/sectors";
import { countLabel, EPA_ANNOTATION } from "@/lib/annual-chart";
import { FilterPicker } from "./filter-picker";
import { AnnualSeriesView } from "./annual-series-view";

export function SectorsDashboard({ data }: { data: SectorData }) {
  const [regions, setRegions] = useState<number[]>([]);
  const [sexes, setSexes] = useState<number[]>([]);
  const [sectors, setSectors] = useState<number[]>([]);
  const [year, setYear] = useState(data.years.at(-1)!);
  const [highlightedId, setHighlightedId] = useState<string | null>(null);
  const series = selectSectorSeries(data, regions, sexes, sectors);
  const activeHighlight = series.some((item) => item.id === highlightedId) ? highlightedId : null;
  const references = series.filter((item) => item.isReference).length;
  const comparisons = series.length - references;
  const selectionSummary = `${comparisons ? `${comparisons} comparaciones regionales · ` : ""}${references} ${references === 1 ? "serie de España" : "series de España"}`;

  function reset() {
    setRegions([]); setSexes([]); setSectors([]); setHighlightedId(null); setYear(data.years.at(-1)!);
  }

  return (
    <section className="dashboard" aria-labelledby="indicator-title">
      <div className="dashboard-heading">
        <div>
          <p className="eyebrow">2017–2025 · Datos anuales · INE</p>
          <h2 id="indicator-title">Personas ocupadas por sector</h2>
          <p>Cuántas personas trabajan en cada sector, en miles. Por ejemplo, 500 significa 500.000 personas.</p>
        </div>
        <span className="data-badge">EPA · Tabla 66043</span>
      </div>
      <div className="dashboard-filters" role="group" aria-label="Filtros del gráfico">
        <p className="filter-intro">¿Qué quieres comparar? Puedes marcar varias opciones en cada filtro.</p>
        <div className="comparison-filters">
          <FilterPicker title="Territorios" options={data.territories.filter((item) => item.id !== SPAIN_ID)}
            selected={regions} onChange={(values) => { setRegions(values); setHighlightedId(null); }}
            defaultLabel="España (por defecto)" help="Sin territorios marcados, verás España. Al añadir comunidades, se mantiene España para cada sector y sexo que elijas." />
          <FilterPicker title="Sexo" options={data.sexes} selected={sexes}
            onChange={(values) => { setSexes(values); setHighlightedId(null); }}
            defaultLabel={`${data.sexes.find((item) => item.id === BOTH_SEXES_ID)!.label} (por defecto)`}
            help="Sin selección se usa «Ambos sexos». Cada opción tiene su propia línea; no sumamos hombres, mujeres y ambos sexos." />
          <FilterPicker title="Sectores" options={data.sectors} selected={sectors}
            onChange={(values) => { setSectors(values); setHighlightedId(null); }}
            defaultLabel="Los cuatro sectores (por defecto)" help="Sin selección se muestran Agricultura, Industria, Construcción y Servicios. Cada sector conserva su propia línea." />
        </div>
        <div className="filter-actions">
          <button className="button-secondary" type="button" onClick={reset}>Empezar de nuevo</button>
          <p role="status" className="selection-summary">{selectionSummary}</p>
        </div>
        <p className="filter-explanation"><strong>España se compara con el mismo grupo:</strong> cada referencia nacional usa el sector y el sexo de la línea regional. Estas referencias cambian con esos filtros.</p>
        {series.length > 12 && <p className="chart-help">Hay muchas líneas. Prueba con menos opciones o pulsa una etiqueta de la leyenda para seguir una comparación.</p>}
      </div>
      <AnnualSeriesView series={series.map((item) => ({ ...item, style: sectorStyle(item, data) }))}
        years={data.years} year={year} activeHighlight={activeHighlight}
        onYearChange={setYear} onHighlightChange={setHighlightedId}
        label="Personas ocupadas por sector" chartTitle="El empleo por sector, año a año"
        axisTitle="Personas ocupadas (miles)" axisDescription="miles de personas ocupadas" unit="thousands"
        tableTitle="Personas ocupadas (miles)" selectionSummary={selectionSummary}
        referenceLabel="Referencia de España" referenceHelp="Las referencias de España para los grupos elegidos siempre quedan visibles."
        formatValue={countLabel} annotation={EPA_ANNOTATION} />
      <noscript><p className="no-script-note">Activa JavaScript para cambiar los filtros. Puedes consultar las cuatro series iniciales de España y su tabla sin filtros.</p></noscript>
    </section>
  );
}
