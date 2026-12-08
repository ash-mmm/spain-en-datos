import Link from 'next/link';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {SiteShell} from './site-shell';
import {EconomyDashboard} from './economy-dashboard';
import {buildFinancePanel} from '@/lib/public-finance';
import type {PreparedFinance} from '@/lib/public-finance';
import {economyHref,economyTopics} from '@/lib/economy';
import type {EconomyTopic} from '@/lib/economy';

export function EconomyPage({topic}:{topic:EconomyTopic}) {
  const panels=topic.panels.map(id=>buildFinancePanel(JSON.parse(readFileSync(join(process.cwd(),'data','processed',`economy-${id}.json`),'utf8')) as PreparedFinance));
  const sources=[...new Map(panels.flatMap(p=>p.sources).map(s=>[s.id,s])).values()];
  const sourceName=(id:string)=>id.startsWith('ine-')?`INE · tabla ${id.replace('ine-','').replace('tpx-','')}`:({'cna-pib':'INE · contabilidad nacional anual','cna-inversion':'INE · inversión por activos','cuentas-hogares':'INE · cuentas de los hogares e ISFLSH','aeat-comercio':'AEAT · comercio exterior','eurostat-productividad':'Eurostat · productividad'}[id]??id);
  return <SiteShell>
    <nav className="breadcrumb" aria-label="Ruta de navegación"><Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Economía</span></nav>
    <nav className="employment-navigation" aria-label="Economía">{economyTopics.map(t=><Link key={t.id} href={economyHref(t.id)} prefetch={false} aria-current={t.id===topic.id?'page':undefined}>{t.tab}</Link>)}</nav>
    <section className="dashboard-intro" aria-labelledby="page-title"><p className="eyebrow">Economía · años disponibles según la fuente</p><h1 id="page-title">{topic.title}</h1><p className="introduction-copy">{topic.intro}</p><a className="text-link" href="#fuentes">De dónde salen los datos ↓</a></section>
    <EconomyDashboard key={topic.id} panels={panels}/>
    <section className="methodology" aria-labelledby="fuentes"><div>
      <p className="eyebrow">Para entender las cifras</p><h2 id="fuentes" tabIndex={-1}>Qué cuenta cada dato</h2>
      {panels.map(p=><div key={p.id}><h3>{p.title}</h3><p>{p.note}</p></div>)}
      <p><strong>Cada vista tiene su cobertura.</strong> Los filtros pertenecen a una misma tabla: no cruzamos edad, sexo o nacionalidad con territorios si la fuente no publica ese cruce. Las selecciones múltiples crean series separadas. Los totales incluyen sus partes.</p>
      <p><strong>Los datos pueden revisarse.</strong> Conservamos la publicación descargada y sus límites. Un cambio de definición o una cifra ausente no se corrige inventando observaciones. M€ significa millones de euros.</p>
      <p><strong>Las cifras necesitan contexto.</strong> Una media no muestra toda la distribución, y dos tendencias que coinciden no demuestran una relación causal. Las encuestas tienen incertidumbre y los territorios difieren en población y estructura económica.</p>
    </div><aside className="source-card"><h3>Consulta las fuentes</h3><p>La fecha de descarga es la del archivo guardado; el gráfico indica el año de cada observación.</p><ul>{sources.map(s=><li key={s.id}><a href={s.url}>{sourceName(s.id)}</a><br/><span className="source-date">Descarga: <time dateTime={s.retrieved_at}>{new Intl.DateTimeFormat('es-ES',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'}).format(new Date(s.retrieved_at))}</time>.</span></li>)}</ul>
      {['renta-poder-adquisitivo','pobreza-desigualdad'].includes(topic.id)&&<p><a href="https://www.ine.es/dyngs/Prensa/es/ECV2025.htm">INE: definiciones y resultados de la ECV</a></p>}
      {topic.id==='empresas'&&<p><a href="https://www.ine.es/dyngs/Prensa/DIRCE2025.htm">INE: cambios metodológicos del DIRCE</a></p>}
      {['pib-crecimiento','pib-habitante','sectores-economicos','inversion'].includes(topic.id)&&<p><a href="https://www.ine.es/dyngs/Prensa/CNA2025.htm">INE: contabilidad nacional y revisiones</a></p>}
      {topic.id==='comercio-exterior'&&<p><a href="https://comercio.gob.es/ImportacionExportacion/Informes_Estadisticas/Historico_Informes/Mensuales/2025/2025-12_Informe_Mensual_Comercio_Exterior.pdf">Comercio: informe y metodología</a></p>}
    </aside></section>
  </SiteShell>;
}
