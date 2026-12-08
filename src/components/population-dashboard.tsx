"use client";

import { useReducer, useState } from "react";
import { AnnualSeriesView } from "./annual-series-view";
import { FilterPicker } from "./filter-picker";
import { populationChartUnit, populationDefaults, populationReducer, populationUnits, populationValue, selectPopulationSeries } from "@/lib/population";
import type { PopulationData, PopulationUnit } from "@/lib/population";

export function PopulationDashboard({ data }: { data: PopulationData }) {
  const [selection, dispatch] = useReducer(populationReducer, populationDefaults);
  const [year, setYear] = useState(data.years.at(-1)!);
  const [highlight, setHighlight] = useState<string | null>(null);
  const { series, total } = selectPopulationSeries(data, selection);
  const unit = populationUnits.find((u) => u.id === selection.unit)!;
  const summary = `${total} ${total === 1 ? "serie" : "series"} · ${unit.label} · a 1 de enero`;
  return <section className="dashboard" aria-labelledby="indicator-title">
    <div className="dashboard-heading">
      <div><h2 id="indicator-title">Habitantes y cambio anual</h2><p>2017–2025 · población residente a 1 de enero</p></div>
      <a className="data-badge" href="https://www.ine.es/jaxiT3/Tabla.htm?t=56940">Ver fuente oficial ↗</a>
    </div>
    <div className="year-control crime-view-selector">
      <label htmlFor="population-unit">¿Qué quieres comparar?</label>
      <select id="population-unit" value={selection.unit} aria-describedby="population-unit-help"
        onChange={(e) => dispatch({ type: "unit", unit: e.target.value as PopulationUnit })}>
        {populationUnits.map((u) => <option key={u.id} value={u.id}>{u.label}</option>)}
      </select>
      <p id="population-unit-help">{selection.unit === "residents" ? "Cuántas personas viven en cada territorio. Para comparar cómo crecen lugares de distinto tamaño, prueba el cambio anual en %."
        : "El cambio compara el 1 de enero de cada año con el 1 de enero anterior, para el mismo grupo. Un valor negativo indica que ese grupo tiene menos residentes. Conservamos tus filtros al cambiar de medida."}</p>
    </div>
    <div className="dashboard-filters" role="group" aria-label="Filtros de población">
      <p className="filter-intro">Elige una o varias opciones. Cada combinación tiene su propia línea, junto a su equivalente en España.</p>
      <div className="comparison-filters">
        {(["territory", "sex", "age"] as const).map((axis) => <FilterPicker key={axis}
          title={{ territory: "Territorio", sex: "Sexo", age: "Edad" }[axis]} options={data.dimensions[axis]}
          selected={selection[axis]} onChange={(values) => { dispatch({ type: "filter", axis, values }); setHighlight(null); }}
          defaultLabel={`${data.dimensions[axis].find((c) => c.id === 0)!.label} (por defecto)`}
          help={axis === "territory" ? "Sin selección se muestra España. Al elegir comunidades, España mantiene el mismo sexo y edad para comparar."
            : axis === "sex" ? "Sin selección se muestran ambos sexos. Cada opción se dibuja por separado."
              : "Sin selección se muestran todas las edades. Los tres tramos no se solapan; el total los incluye. No sumes el total a los tramos."} />)}
      </div>
      <div className="filter-actions">
        <button className="button-secondary" type="button" onClick={() => { dispatch({ type: "reset" }); setYear(data.years.at(-1)!); setHighlight(null); }}>Empezar de nuevo</button>
        <p role="status" className="selection-summary">{summary}</p>
      </div>
    </div>
    {total > 60 ? <p className="no-script-note" role="status">Has elegido {total} combinaciones. Reduce la selección a un máximo de 60 para ver el gráfico y la tabla.</p>
      : <AnnualSeriesView series={series} years={data.years} year={year}
        activeHighlight={series.some((s) => s.id === highlight) ? highlight : null} onYearChange={setYear} onHighlightChange={setHighlight}
        label={unit.label} chartTitle={selection.unit === "residents" ? "La población, año a año" : "Cuánto cambia desde el enero anterior"}
        axisTitle={unit.axis} axisDescription={unit.label.toLowerCase()} unit={populationChartUnit(selection.unit)}
        tableTitle={unit.label} selectionSummary={summary} referenceLabel="Referencia nacional"
        referenceHelp="España conserva el mismo sexo y grupo de edad que cada comparación."
        formatValue={(v) => populationValue(v, selection.unit)} />}
    <p className="chart-method-note">«Sin dato» no significa cero: las líneas se interrumpen cuando falta un valor. <a href="#fuentes">Consulta las definiciones y los cálculos</a>.</p>
    <noscript><p className="no-script-note">La vista inicial y su tabla están disponibles sin JavaScript. Actívalo para usar los filtros o cambiar de medida.</p></noscript>
  </section>;
}
