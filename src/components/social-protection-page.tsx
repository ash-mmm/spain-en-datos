import Link from 'next/link';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {SiteShell} from './site-shell';
import {SocialProtectionDashboard} from './social-protection-dashboard';
import {buildFinancePanel} from '@/lib/public-finance';
import type {PreparedFinance} from '@/lib/public-finance';
import {socialProtectionHref,socialProtectionTopics} from '@/lib/social-protection';
import type {SocialProtectionTopic} from '@/lib/social-protection';

function sourceName(id:string){
  if(id.startsWith('mites-')){
    const [,section,year]=id.split('-');
    const names:Record<string,string>={pen:'Pensiones contributivas',pnc:'Pensiones no contributivas',css:'Cuentas de la Seguridad Social',pnm:'Nacimiento y cuidado',prf:'Prestaciones familiares'};
    return `MITES · ${names[section]??section} · anuario ${year}`;
  }
  return ({'imv-202509':'Seguridad Social · IMV · septiembre de 2025','sepe-202512':'SEPE · prestaciones · diciembre de 2025','rmi-2025':'Derechos Sociales · rentas mínimas · informe 2025'} as Record<string,string>)[id]??id;
}

export function SocialProtectionPage({topic}:{topic:SocialProtectionTopic}){
  const panels=topic.panels.map(id=>buildFinancePanel(JSON.parse(readFileSync(join(process.cwd(),'data','processed',`social-protection-${id}.json`),'utf8')) as PreparedFinance));
  const sources=[...new Map(panels.flatMap(p=>p.sources).map(s=>[s.id,s])).values()];
  return <SiteShell>
    <nav className="breadcrumb" aria-label="Ruta de navegación"><Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Protección social</span></nav>
    <nav className="employment-navigation" aria-label="Protección social">{socialProtectionTopics.map(t=><Link key={t.id} href={socialProtectionHref(t.id)} prefetch={false} aria-current={t.id===topic.id?'page':undefined}>{t.tab}</Link>)}</nav>
    <section className="dashboard-intro" aria-labelledby="page-title"><p className="eyebrow">Protección social · cada dato, con su fecha</p><h1 id="page-title">{topic.title}</h1><p className="introduction-copy">{topic.intro}</p><a className="text-link" href="#fuentes">De dónde salen los datos ↓</a></section>
    <SocialProtectionDashboard key={topic.id} panels={panels}/>
    <section className="methodology" aria-labelledby="fuentes"><div>
      <p className="eyebrow">Para entender las cifras</p><h2 id="fuentes" tabIndex={-1}>Qué cuenta cada dato</h2>
      {panels.map(p=><div key={p.id}><h3>{p.title}</h3><p>{p.note}</p></div>)}
      <p>Una persona puede recibir más de una prestación. No sumes los beneficiarios de diferentes programas para contar personas únicas, ni el gasto de una prestación repetida en varias páginas.</p>
      <p>Solo aparecen filtros que la tabla permite combinar. La nacionalidad no es el lugar de nacimiento: en el IMV describe al titular, no a todos los miembros del hogar. Los desgloses separados por edad, sexo y nacionalidad no se cruzan entre sí.</p>
      <p>Los importes están en euros nominales, sin ajuste por inflación. Las medias anuales pueden tener decimales. Las fotografías de un mes o un año no se convierten en una historia con datos inventados; «No consta» y «Sin dato» conservan su significado.</p>
    </div><aside className="source-card"><h3>Consulta las fuentes</h3><p>La fecha de descarga corresponde al archivo guardado. La fecha de la observación aparece en cada vista.</p><ul>{sources.map(s=><li key={s.id}><a href={s.url}>{sourceName(s.id)}</a><br/><span className="source-date">Descarga: <time dateTime={s.retrieved_at}>{new Intl.DateTimeFormat('es-ES',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'}).format(new Date(s.retrieved_at))}</time>.</span></li>)}</ul>
      <p><Link href="/gasto-publico/pensiones-seguridad-social">Consultar el presupuesto de la Seguridad Social</Link></p>
      <p>Los importes de publicaciones y partidas diferentes no se empalman automáticamente.</p>
    </aside></section>
  </SiteShell>;
}
