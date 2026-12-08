import Link from 'next/link';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {SiteShell} from './site-shell';
import {TransportDashboard} from './transport-dashboard';
import {buildFinancePanel} from '@/lib/public-finance';
import type {PreparedFinance} from '@/lib/public-finance';
import {transportHref,transportTopics} from '@/lib/transport';
import type {TransportTopic} from '@/lib/transport';

export function TransportPage({topic}:{topic:TransportTopic}) {
  const panels=topic.panels.map(id=>buildFinancePanel(JSON.parse(readFileSync(join(process.cwd(),'data','processed',`transport-${id}.json`),'utf8')) as PreparedFinance));
  const sources=[...new Map(panels.flatMap(p=>p.sources).map(s=>[s.id,s])).values()];
  const sourceName=(id:string)=>id.startsWith('eurostat-')?`Eurostat · ${id.replace('eurostat-','')}`:id.startsWith('ine-')?`INE · ${id.replace('ine-','')}`:id.startsWith('aena-')?`Aena · ${id.replace('aena-','')}`:id.startsWith('cnmc-')?'CNMC · ferrocarril':id.startsWith('ports-')?'Puertos del Estado · 2025':id.startsWith('dgt-')?`DGT · ${id.includes('2024')?'2024':'2025'}`:id;
  return <SiteShell>
    <nav className="breadcrumb" aria-label="Ruta de navegación"><Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Transportes</span></nav>
    <nav className="employment-navigation" aria-label="Transportes">{transportTopics.map(t=><Link key={t.id} href={transportHref(t.id)} prefetch={false} aria-current={t.id===topic.id?'page':undefined}>{t.tab}</Link>)}</nav>
    <section className="dashboard-intro" aria-labelledby="page-title"><p className="eyebrow">Transportes · años disponibles según la fuente</p><h1 id="page-title">{topic.title}</h1><p className="introduction-copy">{topic.intro}</p><a className="text-link" href="#fuentes">De dónde salen los datos ↓</a></section>
    <TransportDashboard key={topic.id} panels={panels}/>
    <section className="methodology" aria-labelledby="fuentes"><div>
      <p className="eyebrow">Para entender las cifras</p><h2 id="fuentes" tabIndex={-1}>Qué cuenta cada dato</h2>
      {panels.map(p=><div key={p.id}><h3>{p.title}</h3><p>{p.note}</p></div>)}
      <p>Solo aparecen filtros que la fuente permite combinar. El desglose por edad y sexo corresponde a seguridad vial en 2024; no describe a los usuarios de todos los medios de transporte. Estas fuentes no permiten un filtro por nacionalidad.</p>
      <p>Los viajes no son personas únicas. Toneladas, toneladas-km y kilómetros de red responden a preguntas diferentes. Los totales contienen sus componentes y no se suman con ellos.</p>
      <p>Los años ausentes permanecen ausentes. Las cifras mensuales solo se suman si están los doce meses; las trimestrales, si están los cuatro. Las fotografías de 2024 o 2025 no se presentan como series históricas.</p>
    </div><aside className="source-card"><h3>Consulta las fuentes</h3><p>La fecha de descarga es la del archivo guardado; el gráfico indica el año de cada observación.</p><ul>{sources.map(s=><li key={s.id}><a href={s.url}>{sourceName(s.id)}</a><br/><span className="source-date">Descarga: <time dateTime={s.retrieved_at}>{new Intl.DateTimeFormat('es-ES',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'}).format(new Date(s.retrieved_at))}</time>.</span></li>)}</ul>
      <p><Link href="/gasto-publico/tipo-gasto-inversion">Ver gasto e inversión públicos</Link></p>
    </aside></section>
  </SiteShell>;
}
