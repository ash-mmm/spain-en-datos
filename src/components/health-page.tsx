import Link from 'next/link';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {SiteShell} from './site-shell';
import {HealthDashboard} from './health-dashboard';
import {buildFinancePanel} from '@/lib/public-finance';
import type {PreparedFinance} from '@/lib/public-finance';
import {healthHref,healthTopics} from '@/lib/health';
import type {HealthTopic} from '@/lib/health';

export function HealthPage({topic}:{topic:HealthTopic}) {
  const panels=topic.panels.map(id=>buildFinancePanel(JSON.parse(readFileSync(join(process.cwd(),'data','processed',`health-${id}.json`),'utf8')) as PreparedFinance));
  const sources=[...new Map(panels.flatMap(p=>p.sources).map(s=>[s.id,s])).values()];
  const sourceName=(id:string)=>id.startsWith('ine-tpx-')?`INE · ESdE 2023 · tabla ${id.replace('ine-tpx-','')}`:id.startsWith('wait-')?`Sanidad · listas de espera · ${id}`:`Sanidad · SIAE · ${id}`;
  return <SiteShell>
    <nav className="breadcrumb" aria-label="Ruta de navegación"><Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Sanidad y salud</span></nav>
    <nav className="employment-navigation" aria-label="Sanidad y salud">{healthTopics.map(t=><Link key={t.id} href={healthHref(t.id)} prefetch={false} aria-current={t.id===topic.id?'page':undefined}>{t.tab}</Link>)}</nav>
    <section className="dashboard-intro" aria-labelledby="page-title"><p className="eyebrow">Sanidad y salud · años disponibles según la fuente</p><h1 id="page-title">{topic.title}</h1><p className="introduction-copy">{topic.intro}</p><a className="text-link" href="#fuentes">De dónde salen los datos ↓</a></section>
    <HealthDashboard key={topic.id} panels={panels}/>
    <section className="methodology" aria-labelledby="fuentes"><div>
      <p className="eyebrow">Para entender las cifras</p><h2 id="fuentes" tabIndex={-1}>Qué cuenta cada dato</h2>
      {panels.map(p=><div key={p.id}><h3>{p.title}</h3><p>{p.note}</p></div>)}
      <p><strong>Cada vista tiene su cobertura.</strong> Los filtros pertenecen a una misma tabla: no cruzamos edad, sexo o lugar de nacimiento con territorios si la fuente no publica ese cruce. Las selecciones múltiples crean series separadas. Los totales incluyen sus partes.</p>
      <p><strong>Los datos pueden revisarse.</strong> Conservamos la publicación descargada y sus límites. Un cambio de definición o una cifra ausente no se corrige inventando observaciones. Los datos de encuesta son fotografías de 2023: no se inventan años anteriores o posteriores.</p>
      <p><strong>Las cifras necesitan contexto.</strong> Una media no muestra toda la distribución, y dos tendencias que coinciden no demuestran una relación causal. Las encuestas tienen incertidumbre y los territorios difieren en población y estructura de edades y necesidades sanitarias.</p>
    </div><aside className="source-card"><h3>Consulta las fuentes</h3><p>La fecha de descarga es la del archivo guardado; el gráfico indica el año de cada observación.</p><ul>{sources.map(s=><li key={s.id}><a href={s.url}>{sourceName(s.id)}</a><br/><span className="source-date">Descarga: <time dateTime={s.retrieved_at}>{new Intl.DateTimeFormat('es-ES',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'}).format(new Date(s.retrieved_at))}</time>.</span></li>)}</ul>
      <p><a href="https://www.ine.es/dynt3/inebase/index.htm?capsel=12014&amp;padre=12531">INE: Encuesta de Salud de España 2023</a></p>
      <p><a href="https://www.sanidad.gob.es/estadEstudios/estadisticas/inforRecopilaciones/listaEspera.htm">Sanidad: listas de espera y notas metodológicas</a></p>
      <p><Link href="/gasto-publico/destino-gasto">Consulta el gasto sanitario en Gasto público →</Link></p>
    </aside></section>
  </SiteShell>;
}
