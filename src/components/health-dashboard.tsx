'use client';
import {useState} from 'react';
import {AnnualSeriesView} from './annual-series-view';
import {FilterPicker} from './filter-picker';
import {financeDefaults,financeSeries,financeBars} from '@/lib/public-finance';
import {healthFormat} from '@/lib/health';
import type {FinancePanel,FinanceSelection} from '@/lib/public-finance';

function HealthChart({panel}:{panel:FinancePanel}) {
  const [selection,setSelection]=useState<FinanceSelection>(()=>financeDefaults(panel));
  const [unit,setUnit]=useState(panel.default_unit);
  const [view,setView]=useState(panel.bars?'bars':'lines');
  const [year,setYear]=useState(panel.years.at(-1)!);
  const [highlight,setHighlight]=useState<string|null>(null);
  const {series,total}=financeSeries(panel,selection,unit);
  const unitInfo=panel.units.find(u=>u.key===unit)!;
  const summary=`${panel.years.length===1?panel.years[0]:`${panel.years[0]}–${panel.years.at(-1)}`} · ${unitInfo.label} · ${total} series`;
  const index=panel.years.indexOf(year);
  const bars=financeBars(series.map(s=>s.values[index]));
  function reset(){setSelection(financeDefaults(panel));setUnit(panel.default_unit);setView(panel.bars?'bars':'lines');setYear(panel.years.at(-1)!);setHighlight(null);}
  return <>
    <div className="dashboard-heading"><div><h2>{panel.title}</h2><p>{summary}</p></div><a className="data-badge" href={panel.sources[0].url}>Fuente oficial ↗</a></div>
    <p className="housing-coverage">{panel.note}</p>
    <div className="finance-controls year-control">
      {panel.units.length>1&&<label>Unidad <select value={unit} onChange={e=>setUnit(e.target.value)}>{panel.units.map(u=><option key={u.key} value={u.key}>{u.label}</option>)}</select></label>}
      {panel.bars&&panel.years.length>1&&<label>Vista <select value={view} onChange={e=>setView(e.target.value)}><option value="bars">Comparar un año</option><option value="lines">Evolución anual</option></select></label>}
    </div>
    <div className="dashboard-filters"><p className="filter-intro">Puedes elegir varias opciones. Cada combinación se muestra por separado; no sumamos totales ni subcategorías.</p>
      <div className="comparison-filters">{panel.axes.filter(a=>a.options.length>1).map(a=><FilterPicker key={a.key} title={a.label} options={a.options} selected={selection[a.key]??[]} onChange={values=>{setSelection(s=>({...s,[a.key]:values}));setHighlight(null);}}
        defaultLabel={a.defaults.map(id=>a.options.find(o=>o.id===id)!.label).join(', ')} help="Sin selección se recuperan las opciones iniciales."/>)}</div>
      <div className="filter-actions"><button type="button" className="button-secondary" onClick={reset}>Empezar de nuevo</button><p role="status" className="selection-summary">{summary}</p></div>
    </div>
    {total>60?<p role="status">Has elegido {total} combinaciones. Reduce la selección a un máximo de 60. No se ocultan series en silencio.</p>:view==='bars'?<>
      <figure className="chart-figure"><figcaption><strong>{panel.title} · {year}</strong><span>{unitInfo.label}. Las barras comparten escala y parten de cero; un hueco no es cero.</span></figcaption>
        <label>Año <select value={year} onChange={e=>setYear(Number(e.target.value))}>{panel.years.map(y=><option key={y}>{y}</option>)}</select></label>
        <ul className="finance-bars">{series.map((s,i)=>{const value=s.values[index];const position=bars.positions[i];return <li key={s.id}>
          <div><span>{s.label}{s.isReference&&` · ${panel.reference!.label}`}</span><strong>{healthFormat(value,unit)}</strong></div>
          <div className="finance-bar-track" aria-hidden="true"><span style={{left:`${position.left}%`,width:`${position.width}%`,background:s.style.color}}/><i className="finance-bar-zero" style={{left:`${bars.zero}%`}}/></div>
        </li>;})}</ul>
      </figure>
      <details className="data-table-details"><summary>Ver los datos en una tabla</summary><div className="data-table-scroll" role="region" tabIndex={0} aria-label="Datos de sanidad; desplazamiento horizontal disponible"><table>
        <caption>{panel.title} · {unitInfo.label}. «Sin dato» indica un valor ausente.</caption><thead><tr><th scope="col">Año</th>{series.map(s=><th scope="col" key={s.id}>{s.label}</th>)}</tr></thead>
        <tbody>{panel.years.map((y,i)=><tr key={y}><th scope="row">{y}</th>{series.map(s=><td key={s.id}>{healthFormat(s.values[i],unit)}</td>)}</tr>)}</tbody>
      </table></div></details>
    </>:<AnnualSeriesView series={series} years={panel.years} year={year} activeHighlight={series.some(s=>s.id===highlight)?highlight:null} onYearChange={setYear} onHighlightChange={setHighlight}
       label={panel.title} chartTitle="La evolución, año a año" axisTitle={unitInfo.label} axisDescription={unitInfo.label} unit={unitInfo.chart_unit}
       tableTitle={panel.title} selectionSummary={summary} referenceLabel={panel.reference?.label??''}
       referenceHelp={panel.reference?'España conserva las mismas categorías seleccionadas. Se añade una sola referencia nacional por combinación.':''}
       annotation={panel.id==='surgical-wait'?{year:2018,text:'Cambio de cómputo en Andalucía; también afecta a España.'}:undefined}
       formatValue={v=>healthFormat(v,unit)}/>}
    <p className="chart-method-note">Las unidades y la definición se indican arriba. «Sin dato» no significa cero: las líneas dejan un hueco donde falta una observación. Cambiar de unidad mantiene tus filtros; cambiar de vista de datos recupera sus opciones iniciales.</p>
  </>;
}
export function HealthDashboard({panels}:{panels:FinancePanel[]}) {
  const [id,setId]=useState(panels[0].id);const panel=panels.find(p=>p.id===id)!;
  return <section className="dashboard housing-dashboard" aria-label="Explora la sanidad">
    {panels.length>1&&<div className="crime-view-selector year-control"><label htmlFor="health-panel">¿Qué datos quieres explorar?</label><select id="health-panel" value={id} onChange={e=>setId(e.target.value)}>{panels.map(p=><option key={p.id} value={p.id}>{p.title} · {p.years.length===1?p.years[0]:`${p.years[0]}–${p.years.at(-1)}`}</option>)}</select><p>Son medidas distintas: cada vista tiene su propia cobertura y definición.</p></div>}
    <HealthChart key={panel.id} panel={panel}/><noscript><p>La vista inicial y la tabla están disponibles sin JavaScript. Actívalo para cambiar filtros o vistas.</p></noscript>
  </section>;
}
