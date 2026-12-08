import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import Link from 'next/link';
import { SiteShell } from './site-shell';
import { PopulationNavigation } from './population-navigation';
import { DemographyDashboard } from './demography-dashboard';
import type { DemographicPanel } from '@/lib/demography';

type Source={id:string;label:string;table_url:string;source_url:string;retrieved_at:string};
type Prepared=DemographicPanel & {sources:Source[];transcription_provenance?:{source_url:string;report_year:number}[]};
const countries=new Intl.DisplayNames('es',{type:'region'});
function clientPanel(p:Prepared):DemographicPanel {
  // Keep provenance on the server. Each page only receives its own prepared series.
  return {id:p.id,title:p.title,note:p.note,unit:p.unit,unit_label:p.unit_label,years:p.years,chart:p.chart,date_basis:p.date_basis,
    national_reference:p.national_reference,share_axis:p.share_axis,breaks:p.breaks,series:p.series,
    axes:p.axes.map(a=>({...a,options:a.options.map(o=>{
      const code=o.members?.[0]?.code;
      const label=a.key==='nationality'&&(p.id.startsWith('asylum')||p.id==='temporary-protection') ?
        code&&/^[A-Z]{2}$/.test(code)?countries.of(code==='UK'?'GB':code==='EL'?'GR':code)??o.label:o.label : o.label;
      return {id:o.id,label};
    })}))};
}
export function DemographyPage({topic}:{topic:{slug:string;label:string;title:string;intro:string;panels:string[]}}) {
  const panels=topic.panels.map(id=>JSON.parse(readFileSync(join(process.cwd(),'data/processed/demography',id+'.json'),'utf8')) as Prepared);
  const sources=[...new Map(panels.flatMap(p=>p.sources).map(s=>[s.id,s])).values()];
  return <SiteShell>
    <nav className="breadcrumb" aria-label="Ruta de navegación"><Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Población e inmigración</span></nav>
    <PopulationNavigation current={topic.slug}/>
    <section className="dashboard-intro" aria-labelledby="page-title"><p className="eyebrow">Población e inmigración</p><h1 id="page-title">{topic.title}</h1><p className="introduction-copy">{topic.intro}</p><a className="text-link" href="#fuentes">De dónde salen los datos ↓</a></section>
    <DemographyDashboard panels={panels.map(clientPanel)}/>
    <section className="methodology" aria-labelledby="fuentes"><div><p className="eyebrow">Un poco de contexto</p><h2 id="fuentes" tabIndex={-1}>Cómo leer estos datos</h2>
      {panels.map(p=><div key={p.id}><h3>{p.title}</h3><p>{p.note}</p></div>)}
      <p>Un dato ausente es «Sin dato», nunca cero. Las categorías se muestran por separado: un total y sus subgrupos no deben sumarse. Los recuentos dependen del tamaño de la población; las cifras no explican por sí solas las causas del cambio.</p>
      <p>Los filtros disponibles corresponden a cruces publicados en cada fuente. No combinamos dimensiones de tablas distintas. Nacionalidad, lugar de nacimiento y país de residencia anterior son conceptos diferentes.</p>
      <p>Los porcentajes de población, cuando están disponibles, dividen cada categoría entre el total del mismo territorio y las mismas opciones restantes. Una base ausente o cero produce «Sin dato».</p>
      <p>Trabajamos con archivos guardados y revisados. La fecha de descarga no es la fecha de la observación; no hay actualizaciones en directo.</p>
    </div><aside className="source-card"><h3>Consulta las fuentes</h3><ul>{sources.map(s=><li key={s.id}><a href={s.table_url}>{s.label}</a><br/><span className="source-date">Guardado el <time dateTime={s.retrieved_at}>{s.retrieved_at.slice(0,10)}</time>. <a href={s.source_url}>Fuente descargable / publicación</a>.</span></li>)}</ul>
      {panels[0].transcription_provenance&&<ul>{panels[0].transcription_provenance.map(r=><li key={r.report_year}><a href={r.source_url}>Interior · informe de cierre {r.report_year}</a></li>)}</ul>}
      {topic.slug==='asilo-proteccion'&&<p><a href="https://ec.europa.eu/eurostat/cache/metadata/en/migr_asyapp_esms.htm">Definición de solicitantes</a> · <a href="https://ec.europa.eu/eurostat/cache/metadata/en/migr_asydec_esms.htm">Decisiones de asilo</a> · <a href="https://ec.europa.eu/eurostat/cache/metadata/en/migr_asytp_esms.htm">Protección temporal</a></p>}
    </aside></section>
  </SiteShell>;
}
