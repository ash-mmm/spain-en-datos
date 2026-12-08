import Link from 'next/link';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {SiteShell} from './site-shell';
import {EnergyDashboard} from './energy-dashboard';
import {buildFinancePanel} from '@/lib/public-finance';
import type {PreparedFinance} from '@/lib/public-finance';
import {energyHref,energyTopics} from '@/lib/energy';
import type {EnergyTopic} from '@/lib/energy';

export function EnergyPage({topic}:{topic:EnergyTopic}) {
  const panels=topic.panels.map(id=>buildFinancePanel(JSON.parse(readFileSync(join(process.cwd(),'data','processed',`energy-${id}.json`),'utf8')) as PreparedFinance));
  const sources=[...new Map(panels.flatMap(p=>p.sources).map(s=>[s.id,s])).values()];
  const sourceName=(id:string)=>id.startsWith('eurostat-')?`Eurostat · ${id.replace('eurostat-','')}`:'Red Eléctrica · potencia instalada';
  return <SiteShell>
    <nav className="breadcrumb" aria-label="Ruta de navegación"><Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Energía</span></nav>
    <nav className="employment-navigation" aria-label="Energía">{energyTopics.map(t=><Link key={t.id} href={energyHref(t.id)} prefetch={false} aria-current={t.id===topic.id?'page':undefined}>{t.tab}</Link>)}</nav>
    <section className="dashboard-intro" aria-labelledby="page-title"><p className="eyebrow">Energía · años disponibles según la fuente</p><h1 id="page-title">{topic.title}</h1><p className="introduction-copy">{topic.intro}</p><a className="text-link" href="#fuentes">De dónde salen los datos ↓</a></section>
    <EnergyDashboard key={topic.id} panels={panels}/>
    <section className="methodology" aria-labelledby="fuentes"><div>
      <p className="eyebrow">Para entender las cifras</p><h2 id="fuentes" tabIndex={-1}>Qué cuenta cada dato</h2>
      {panels.map(p=><div key={p.id}><h3>{p.title}</h3><p>{p.note}</p></div>)}
      <p>Los filtros describen energía, tecnologías y consumidores; no hay cruces por edad, sexo o nacionalidad en estas fuentes. Las comparaciones regionales están disponibles en la fotografía de potencia instalada.</p>
      <p>MW mide capacidad y GWh energía. Los totales contienen sus componentes. No sumamos grupos solapados ni convertimos huecos en ceros. Las series provisionales pueden revisarse.</p>
      <p>Los precios son nominales por kWh, no facturas. Primer y segundo semestre mantienen líneas distintas; no se calcula un promedio anual.</p>
    </div><aside className="source-card"><h3>Consulta las fuentes</h3><p>La fecha de descarga es la del archivo guardado; el gráfico indica el año de cada observación.</p><ul>{sources.map(s=><li key={s.id}><a href={s.url}>{sourceName(s.id)}</a><br/><span className="source-date">Descarga: <time dateTime={s.retrieved_at}>{new Intl.DateTimeFormat('es-ES',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'}).format(new Date(s.retrieved_at))}</time>.</span></li>)}</ul>
      <p><a href="https://ec.europa.eu/eurostat/en/web/energy/information-data">Eurostat: definiciones y cobertura energética</a></p>
      <p><a href="https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Electricity_price_statistics">Metodología de precios de electricidad</a></p>
      <p><a href="https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Natural_gas_price_statistics">Metodología de precios de gas</a></p>
    </aside></section>
  </SiteShell>;
}
