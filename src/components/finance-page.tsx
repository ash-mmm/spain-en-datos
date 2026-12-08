import Link from 'next/link';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {SiteShell} from './site-shell';
import {FinanceDashboard} from './finance-dashboard';
import {buildFinancePanel,financeHref,financeTopics} from '@/lib/public-finance';
import type {FinanceTopic,PreparedFinance} from '@/lib/public-finance';

function sourceName(id:string) {
  if(id.startsWith('igae-cofog')) return 'IGAE · gasto por funciones COFOG';
  if(id.startsWith('igae-a_')) return 'IGAE · cuentas de las administraciones públicas';
  if(id.startsWith('regional-')) return 'Hacienda · liquidaciones autonómicas';
  if(id.startsWith('ss-')) return 'Seguridad Social · liquidación presupuestaria';
  if(id.startsWith('state-')) return 'IGAE · liquidación del presupuesto del Estado';
  return id==='bde-debt'?'Banco de España · deuda PDE':'AEAT · informe anual de recaudación';
}
export function FinancePage({topic}:{topic:FinanceTopic}) {
  const panels=topic.panels.map(id=>buildFinancePanel(JSON.parse(readFileSync(join(process.cwd(),'data','processed',`public-finance-${id}.json`),'utf8')) as PreparedFinance));
  const sources=[...new Map(panels.flatMap(p=>p.sources).map(s=>[s.id,s])).values()];
  const sourceTitle=(id:string)=>{
    const scopes:Record<string,string>={aapp:'todas las administraciones',aacc:'Administración central',ccaa:'comunidades autónomas',ccll:'administraciones locales',aass:'fondos de la Seguridad Social'};
    const scope=id.startsWith('igae-')?scopes[id.split('_').at(-1)!]:undefined;
    const year=id.match(/-(20\d{2})$/)?.[1];
    const territory=id.startsWith('regional-')?panels.flatMap(p=>p.axes).find(a=>a.key==='territory')?.options.find(o=>o.code===(id.endsWith('series')?'00':id.slice(-2)))?.label:undefined;
    const detail=scope??year??territory;
    return sourceName(id)+(detail?` · ${detail}`:'');
  };
  const date=(value:string)=>new Intl.DateTimeFormat('es-ES',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'}).format(new Date(value));
  return <SiteShell>
    <nav className="breadcrumb" aria-label="Ruta de navegación"><Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Gasto público</span></nav>
    <nav className="employment-navigation" aria-label="Gasto público">{financeTopics.map(t=><Link key={t.id} href={financeHref(t.id)} prefetch={false} aria-current={t.id===topic.id?'page':undefined}>{t.tab}</Link>)}</nav>
    <section className="dashboard-intro" aria-labelledby="page-title"><p className="eyebrow">Gasto público · desde 2017, según la fuente</p><h1 id="page-title">{topic.title}</h1><p className="introduction-copy">{topic.intro}</p><a className="text-link" href="#fuentes">De dónde salen los datos ↓</a></section>
    <FinanceDashboard key={topic.id} panels={panels}/>
    <section className="methodology" aria-labelledby="fuentes"><div>
      <p className="eyebrow">Para entender las cifras</p><h2 id="fuentes" tabIndex={-1}>Qué cuenta cada dato</h2>
      <p><strong>Presupuestar, reconocer y pagar no son lo mismo.</strong> Un presupuesto autoriza gasto; las obligaciones reconocidas y los pagos describen otras fases. La contabilidad nacional registra recursos y empleos con sus propias reglas. La deuda es un saldo pendiente en una fecha.</p>
      <p><strong>Cada administración tiene su ámbito.</strong> Estado, Administración central, comunidades, entidades locales y Seguridad Social no son nombres intercambiables. Hay transferencias entre ellas: sumar sus cifras puede contar el mismo dinero dos veces. Los totales también incluyen sus subcategorías.</p>
      <p><strong>Años y unidades visibles.</strong> No todas las fuentes llegan a 2025. Los datos provisionales y las revisiones se indican en cada vista. M€ son millones de euros nominales. Los porcentajes del PIB se toman de la misma publicación; no equivalen a euros por habitante ni se limitan al 100 %.</p>
      <p><strong>Compara con contexto.</strong> Gastar más no demuestra por sí solo prestar mejores servicios. La población, las competencias y los precios cambian. Estas tablas no tienen cruces por edad, sexo o nacionalidad: describen cuentas, no personas.</p>
      {topic.id==='destino-gasto'&&<p>El desglose COFOG llega a 2024 y procede de una publicación anterior a las cuentas generales. Por eso su total de 2024 puede diferir del de otras pestañas. Los porcentajes de esta vista usan su propio total, sin mezclar revisiones.</p>}
      {topic.id==='pensiones-seguridad-social'&&<p>La vista de pensiones recoge gasto en prestaciones contributivas. No describe todas las pensiones públicas, la pensión media ni el número de personas beneficiarias.</p>}
    </div><aside className="source-card"><h3>Consulta las fuentes</h3><p>La fecha de descarga indica cuándo se guardó el archivo, no el año de sus cifras. Cada página utiliza solo los datos de sus vistas.</p>
      <details open={sources.length<6}><summary>Archivos oficiales de esta página ({sources.length})</summary><ul>{sources.map(s=><li key={s.id}><a href={s.url}>{sourceTitle(s.id)}</a><br/><span className="source-date">Descarga: <time dateTime={s.retrieved_at}>{date(s.retrieved_at)}</time>.</span></li>)}</ul></details>
      <p><a href="https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadNacional/Publicaciones/Paginas/ianofinancierasTotal.aspx">IGAE: cuentas y notas</a></p>
      {topic.id==='destino-gasto'&&<p><a href="https://ec.europa.eu/eurostat/cache/metadata/en/gov_10a_exp_esms.htm">Eurostat: metodología COFOG</a></p>}
      {topic.id==='recaudacion-tributaria'&&<p><a href="https://sede.agenciatributaria.gob.es/Sede/estadisticas/recaudacion-tributaria/informe-anual/ejercicio-2025/notas-explicativas-fuentes.html">AEAT: definiciones y límites</a></p>}
      {topic.id==='comunidades-autonomas'&&<p><a href="https://serviciostelematicosext.hacienda.gob.es/SGCIEF/PublicacionLiquidaciones/aspx/menuInicio.aspx">Hacienda: consulta y descarga por comunidad</a></p>}
      {topic.id==='deuda-intereses'&&<p><a href="https://datos.bde.es/datos/es/datasets/000/033.html">Banco de España: series y definiciones de deuda</a></p>}
    </aside></section>
  </SiteShell>;
}
