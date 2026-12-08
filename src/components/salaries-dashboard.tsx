"use client";

import { useState } from "react";
import { BOTH_SEXES_ID, SPAIN_ID, selectSalarySeries, salaryStyle } from "@/lib/salaries";
import type { SalaryData } from "@/lib/salaries";
import { euroLabel } from "@/lib/annual-chart";
import { FilterPicker } from "./filter-picker";
import { AnnualSeriesView } from "./annual-series-view";

export function SalariesDashboard({ data, factors }: { data: SalaryData; factors: Record<string, number[]> }) {
  const [constant,setConstant] = useState(false);
  const unitLabel=constant?"Euros de 2017":"Euros nominales";
  const [regions, setRegions] = useState<number[]>([]);
  const [sexes, setSexes] = useState<number[]>([]);
  const [measures, setMeasures] = useState<number[]>([]);
  const [year, setYear] = useState(data.years.at(-1)!);
  const [highlightedId, setHighlightedId] = useState<string | null>(null);
  const series = selectSalarySeries(data, regions, sexes, measures);
  const activeHighlight = series.some((item) => item.id === highlightedId) ? highlightedId : null;
  const references = series.filter((item) => item.isReference).length;
  const comparisons = series.length - references;
  const selectionSummary = `${comparisons ? `${comparisons} comparaciones regionales · ` : ""}${references} ${references === 1 ? "serie de España" : "series de España"}`;

  function reset() {
    setConstant(false); setRegions([]); setSexes([]); setMeasures([]); setHighlightedId(null); setYear(data.years.at(-1)!);
  }

  return (
    <section className="dashboard" aria-labelledby="indicator-title">
      <div className="dashboard-heading">
        <div>
          <p className="eyebrow">2017–2024 · Datos anuales · INE</p>
          <h2 id="indicator-title">Salario bruto anual</h2>
          <p>Media y mediana del salario bruto anual · {unitLabel}.</p>
        </div>
        <span className="data-badge">INE · Tabla 28191</span>
      </div>
      <label>Unidad <select value={constant?"real":"nominal"} onChange={e=>setConstant(e.target.value==="real")}><option value="nominal">Euros nominales</option><option value="real">Euros de 2017 (ajustados por inflación)</option></select></label>
      <div className="dashboard-filters" role="group" aria-label="Filtros del gráfico">
        <p className="filter-intro">¿Qué quieres comparar? Puedes marcar varias opciones en cada filtro.</p>
        <div className="comparison-filters">
          <FilterPicker title="Territorios" options={data.territories.filter((item) => item.id !== SPAIN_ID)}
            selected={regions} onChange={(values) => { setRegions(values); setHighlightedId(null); }}
            defaultLabel="España (por defecto)" help="Sin territorios marcados, verás España. Al añadir comunidades, se mantiene España para cada medida y sexo que elijas." />
          <FilterPicker title="Sexo" options={data.sexes} selected={sexes}
            onChange={(values) => { setSexes(values); setHighlightedId(null); }}
            defaultLabel={`${data.sexes.find((item) => item.id === BOTH_SEXES_ID)!.label} (por defecto)`}
            help="Sin selección se usa «Ambos sexos». Cada opción tiene su propia línea; no sumamos hombres, mujeres y ambos sexos." />
          <FilterPicker title="Medidas" options={data.measures} selected={measures}
            onChange={(values) => { setMeasures(values); setHighlightedId(null); }}
            defaultLabel="Media y mediana (por defecto)" help="Sin selección se muestran la media y la mediana. Cada medida conserva su propia línea; no las sumamos ni promediamos." />
        </div>
        <div className="filter-actions">
          <button className="button-secondary" type="button" onClick={reset}>Empezar de nuevo</button>
          <p role="status" className="selection-summary">{selectionSummary}</p>
        </div>
        <p className="filter-explanation"><strong>España se compara con el mismo grupo:</strong> cada referencia nacional usa la medida y el sexo de la línea regional. Estas referencias cambian con esos filtros.</p>
        {series.length > 12 && <p className="chart-help">Hay muchas líneas. Prueba con menos opciones o pulsa una etiqueta de la leyenda para seguir una comparación.</p>}
      </div>
      <AnnualSeriesView series={series.map((item) => ({ ...item, values: item.values.map((v,i)=>v===null?null:constant?v*factors[String(item.territoryId)][i]:v), style: salaryStyle(item, data) }))}
        years={data.years} year={year} activeHighlight={activeHighlight}
        onYearChange={setYear} onHighlightChange={setHighlightedId}
        label="Salario bruto anual" chartTitle="Los salarios, año a año"
        axisTitle={unitLabel} axisDescription={unitLabel} unit="euros"
        tableTitle={`Salario bruto anual · ${unitLabel}`} selectionSummary={selectionSummary}
        referenceLabel="Referencia de España" referenceHelp="Las referencias de España para los grupos elegidos siempre quedan visibles."
        formatValue={euroLabel} />
      <noscript><p className="no-script-note">Activa JavaScript para cambiar los filtros. Puedes consultar las dos series iniciales de España y su tabla sin filtros.</p></noscript>
    </section>
  );
}
