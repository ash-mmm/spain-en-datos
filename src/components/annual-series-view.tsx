"use client";

import { AnnualChart, LineMarker } from "./annual-chart";
import type { PlottedSeries, ChartUnit, MethodologyAnnotation } from "@/lib/annual-chart";

type Props = {
  series: PlottedSeries[]; years: number[]; year: number;
  activeHighlight: string | null;
  onYearChange: (year: number) => void; onHighlightChange: (id: string | null) => void;
  label: string; chartTitle: string; axisTitle: string; axisDescription: string;
  unit: ChartUnit; tableTitle: string; selectionSummary: string;
  referenceLabel: string; referenceHelp: string;
  formatValue: (value: number | null) => string;
  annotation?: MethodologyAnnotation;
};

export function AnnualSeriesView({ series, years, year, activeHighlight, onYearChange,
  onHighlightChange, label, chartTitle, axisTitle, axisDescription, unit, tableTitle,
  selectionSummary, referenceLabel, referenceHelp, formatValue, annotation }: Props) {
  const yearIndex = years.indexOf(year);
  return (
    <>
      <figure className="chart-figure" aria-labelledby="chart-caption">
        <figcaption id="chart-caption">
          <strong>{chartTitle}</strong>
          <span>{selectionSummary}</span>
        </figcaption>
        <div className="chart-legend" role="group" aria-label="Destacar una línea del gráfico">
          {series.map((item) => {
            const style = item.style;
            return (
              <button key={item.id} type="button" aria-pressed={activeHighlight === item.id}
                aria-label={`Destacar ${item.label}`}
                onClick={() => onHighlightChange(activeHighlight === item.id ? null : item.id)}>
                <svg viewBox="0 0 36 14" aria-hidden="true">
                  <line x1={1} x2={35} y1={7} y2={7} stroke={style.color} strokeWidth={3.2} strokeDasharray={style.dash} />
                  <g fill={style.color}><LineMarker x={18} y={7} size={3} shape={style.marker} /></g>
                </svg>
                {item.label}{item.isReference && <span className="legend-reference"> · {referenceLabel}</span>}
              </button>
            );
          })}
        </div>
        <p className="chart-help">Pulsa una etiqueta para seguir esa línea; vuelve a pulsarla para ver todas por igual. {referenceHelp}</p>
        <AnnualChart series={series} years={years} title={label} axisTitle={axisTitle} axisDescription={axisDescription} unit={unit} annotation={annotation}
          year={year} onYearChange={onYearChange} highlightedId={activeHighlight} description={selectionSummary} />
        {annotation && <p className="chart-method-note"><span aria-hidden="true">┆</span> {annotation.text} <a href="#fuentes">Qué significa</a>.</p>}
        <div className="year-inspector">
          <div className="year-control">
            <label htmlFor="inspection-year">Elige un año</label>
            <select id="inspection-year" value={year} onChange={(event) => onYearChange(Number(event.target.value))} aria-controls="annual-values">
              {years.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
            <p>También puedes mover el cursor o tocar el gráfico.</p>
          </div>
          <div id="annual-values" className="annual-values" aria-live="polite" aria-atomic="true">
            <p className="value-year">{year} · {selectionSummary}</p>
            <dl>
              {series.map((item) => <div key={item.id} style={{ borderLeftColor: item.style.color }}>
                <dt>{item.label}{item.isReference && ` · ${referenceLabel}`}</dt><dd>{formatValue(item.values[yearIndex])}</dd>
              </div>)}
            </dl>
          </div>
        </div>
      </figure>

      <details className="data-table-details">
        <summary>Ver los datos en una tabla</summary>
        <div className="data-table-scroll" role="region" aria-label={`${tableTitle}; desplazamiento horizontal disponible`} tabIndex={0}>
          <table>
            <caption>{tableTitle} · {selectionSummary}. Son los mismos datos del gráfico. «Sin dato» indica que falta ese valor.</caption>
            <thead><tr><th scope="col">Año</th>{series.map((item) => <th key={item.id} scope="col">{item.label}{item.isReference && ` · ${referenceLabel}`}</th>)}</tr></thead>
            <tbody>{years.map((item, index) => <tr key={item}>
              <th scope="row">{item}</th>
              {series.map((line) => <td key={line.id}>{formatValue(line.values[index])}</td>)}
            </tr>)}</tbody>
          </table>
        </div>
      </details>
    </>
  );
}
