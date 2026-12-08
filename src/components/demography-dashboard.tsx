"use client";
import { useMemo, useState } from 'react';
import { FilterPicker } from './filter-picker';
import { AnnualSeriesView } from './annual-series-view';
import { demographicDefaults, demographicSeries, demographicFormat as fmt, pyramidRows } from '@/lib/demography';
import type { DemographicPanel, DemographicSelection } from '@/lib/demography';
import type { PlottedSeries } from '@/lib/annual-chart';

function SnapshotBars({series,years,year,onYearChange}:{series:PlottedSeries[];years:number[];year:number;onYearChange:(y:number)=>void}) {
  const index=years.indexOf(year);
  const maximum=Math.max(1,...series.map(s=>Math.abs(s.values[index]??0)));
  return <figure className="chart-figure">
    <figcaption><strong>Comparación en {year}</strong><span>Cada barra representa una combinación; no se suman totales y subgrupos.</span></figcaption>
    <label htmlFor="bar-year">Año </label><select id="bar-year" value={year} onChange={e=>onYearChange(Number(e.target.value))}>{years.map(y=><option key={y}>{y}</option>)}</select>
    <div className="demography-bars">{series.map(s=><div key={s.id}>
      <span>{s.label}</span><div className="demography-bar-track" aria-hidden="true"><span style={{width:`${Math.abs(s.values[index]??0)/maximum*100}%`,background:s.style.color}} /></div><strong>{fmt(s.values[index])}</strong>
    </div>)}</div>
    <DataTable series={series} years={years}/>
  </figure>;
}
function DataTable({series,years}:{series:PlottedSeries[];years:number[]}) {
  return <details className="data-table-details"><summary>Ver los datos en una tabla</summary><div className="data-table-scroll" role="region" aria-label="Datos; desplazamiento horizontal disponible" tabIndex={0}><table>
    <caption>Valores de las combinaciones seleccionadas en todos los años disponibles.</caption>
    <thead><tr><th scope="col">Año</th>{series.map(s=><th scope="col" key={s.id}>{s.label}</th>)}</tr></thead>
    <tbody>{years.map((y,i)=><tr key={y}><th scope="row">{y}</th>{series.map(s=><td key={s.id}>{fmt(s.values[i])}</td>)}</tr>)}</tbody>
  </table></div></details>;
}
function Pyramid({panel}:{panel:DemographicPanel}) {
  const [territory,setTerritory]=useState(0);
  const [year,setYear]=useState(panel.years.at(-1)!);
  const rows=pyramidRows(panel,territory,year);
  const maximum=Math.max(1,...rows.flatMap(r=>[r.male??0,r.female??0]));
  const territories=panel.axes.find(a=>a.key==='territory')!.options;
  return <>
    <div className="dashboard-filters"><label>Territorio <select value={territory} onChange={e=>setTerritory(Number(e.target.value))}>{territories.map(o=><option key={o.id} value={o.id}>{o.label}</option>)}</select></label>
    <label>Año <select value={year} onChange={e=>setYear(Number(e.target.value))}>{panel.years.map(y=><option key={y}>{y}</option>)}</select></label>
    <button type="button" className="text-button" onClick={()=>{setTerritory(0);setYear(panel.years.at(-1)!);}}>Restablecer</button></div>
    <figure className="chart-figure"><figcaption><strong>{territories.find(o=>o.id===territory)!.label} · {year}</strong><span>Personas a 1 de enero. Misma escala en ambos lados; los valores son recuentos positivos.</span></figcaption>
    <div className="demography-pyramid" role="img" aria-label={`Pirámide de población de ${territories.find(o=>o.id===territory)!.label}, ${year}. Hombres a la izquierda y mujeres a la derecha. Valores en la tabla siguiente.`}>
      <div className="pyramid-labels"><span>Hombres</span><span>Edad</span><span>Mujeres</span></div>
      {rows.map(r=><div className="pyramid-row" key={r.label}><div><span className="pyramid-male" style={{width:`${(r.male??0)/maximum*100}%`}} /></div><span>{r.label}</span><div><span className="pyramid-female" style={{width:`${(r.female??0)/maximum*100}%`}} /></div></div>)}
      <div className="pyramid-labels"><span>{fmt(maximum)} ← 0</span><span/><span>0 → {fmt(maximum)}</span></div>
    </div></figure>
    <details className="data-table-details"><summary>Ver los datos de la pirámide</summary><div className="data-table-scroll" tabIndex={0} role="region" aria-label="Población por edad y sexo"><table><caption>{year} · Personas por edad y sexo</caption><thead><tr><th scope="col">Edad</th><th scope="col">Hombres</th><th scope="col">Mujeres</th></tr></thead><tbody>{rows.map(r=><tr key={r.label}><th scope="row">{r.label}</th><td>{fmt(r.male)}</td><td>{fmt(r.female)}</td></tr>)}</tbody></table></div></details>
  </>;
}
function Lines({panel}:{panel:DemographicPanel}) {
  const [selection,setSelection]=useState<DemographicSelection>(()=>demographicDefaults(panel));
  const [share,setShare]=useState(false);
  const [year,setYear]=useState(panel.years.at(-1)!);
  const [highlight,setHighlight]=useState<string|null>(null);
  const selected=useMemo(()=>demographicSeries(panel,selection,share),[panel,selection,share]);
  function reset() {setSelection(demographicDefaults(panel));setShare(false);setYear(panel.years.at(-1)!);setHighlight(null);}
  return <>
    {panel.share_axis && <label className="demography-unit">Mostrar <select value={share?'share':'count'} onChange={e=>setShare(e.target.value==='share')}><option value="count">Personas</option><option value="share">% del total con las demás opciones elegidas</option></select></label>}
    <div className="dashboard-filters comparison-filters">{panel.axes.map(a=><FilterPicker key={a.key} title={a.label} options={a.options} selected={selection[a.key]} onChange={values=>{setSelection(s=>({...s,[a.key]:values}));setHighlight(null);}} defaultLabel={a.defaults.map(id=>a.options.find(o=>o.id===id)!.label).join(', ')} help="Puedes elegir varias opciones. Sin selección se recuperan las opciones iniciales; cada combinación se muestra por separado." />)}</div>
    <button type="button" className="text-button" onClick={reset}>Restablecer filtros</button>
    {selected.tooMany ? <p role="status">Hay más de 60 combinaciones. Reduce la selección para poder distinguirlas; no se ha sumado ni ocultado ninguna línea.</p> : panel.chart==='bar' ? <SnapshotBars series={selected.series} years={panel.years} year={year} onYearChange={setYear}/> : <AnnualSeriesView series={selected.series} years={panel.years} year={year} activeHighlight={highlight} onYearChange={setYear} onHighlightChange={setHighlight}
      label={panel.title} chartTitle={panel.title} axisTitle={share?'Porcentaje (%)':panel.unit_label} axisDescription={share?'Porcentaje sobre el total del mismo grupo':panel.unit_label} unit={share?'percent':panel.unit} tableTitle={panel.title}
      selectionSummary={`${panel.years[0]}–${panel.years.at(-1)} · ${share?'%':panel.unit_label}`} referenceLabel="Referencia España" referenceHelp={panel.national_reference?'La referencia de España mantiene las demás opciones elegidas.':''} formatValue={v=>fmt(v,share)}/>}
    {selected.flagged && <p className="chart-method-note">La selección incluye marcas de estado de Eurostat (por ejemplo, valores provisionales o estimados). Se conservan en la descarga preparada y en la fuente; las rupturas marcadas se separan en el gráfico.</p>}
  </>;
}
export function DemographyDashboard({panels}:{panels:DemographicPanel[]}) {
  const [panelId,setPanelId]=useState(panels[0].id);
  const panel=panels.find(p=>p.id===panelId)!;
  return <section className="dashboard housing-dashboard" aria-label="Explora los datos">
    <div className="crime-view-selector year-control"><label htmlFor="demography-view">¿Qué datos quieres explorar?</label><select id="demography-view" value={panelId} onChange={e=>setPanelId(e.target.value)}>{panels.map(p=><option key={p.id} value={p.id}>{p.title} · {p.years[0]}–{p.years.at(-1)}</option>)}</select>
    <p>Cada vista tiene su propia cobertura y filtros. Al cambiar, recuperas sus opciones iniciales.</p></div>
    <p className="housing-coverage">{panel.note}</p>
    {panel.chart==='pyramid'?<Pyramid key={panel.id} panel={panel}/>:<Lines key={panel.id} panel={panel}/>}
    <noscript><p className="no-script-note">La vista inicial y su tabla están disponibles sin JavaScript. Actívalo para cambiar de vista o usar los filtros.</p></noscript>
  </section>;
}
