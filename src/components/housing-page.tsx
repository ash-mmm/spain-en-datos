import Link from "next/link";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { SiteShell } from "./site-shell";
import { HousingDashboard } from "./housing-dashboard";
import { buildHousingPanel, housingHighlights, housingHref, housingSourceUrl, housingTopics, housingValue } from "@/lib/housing";
import type { HousingTopic, PreparedHousing } from "@/lib/housing";

export function HousingPage({ topic }: { topic: HousingTopic }) {
  const panels = topic.panels.map((id) => buildHousingPanel(JSON.parse(readFileSync(join(process.cwd(), "data", "processed", `housing-${id}.json`), "utf8")) as PreparedHousing));
  const sources = [...new Map(panels.flatMap((p) => p.sources).map((s) => [s.id,s])).values()];
  const date = (value: string) => new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(value));
  return <SiteShell>
    <nav className="breadcrumb" aria-label="Ruta de navegación"><Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Vivienda</span></nav>
    <nav className="employment-navigation" aria-label="Vivienda">{housingTopics.map((item) => <Link key={item.id} href={housingHref(item.id)} prefetch={false} aria-current={topic.id === item.id ? "page" : undefined}>{item.tab}</Link>)}</nav>
    <section className="dashboard-intro" aria-labelledby="page-title">
      <p className="eyebrow">Vivienda · desde 2017, según la fuente</p><h1 id="page-title">{topic.title}</h1>
      <p className="introduction-copy">{topic.introduction}</p>
      <a className="text-link" href="#fuentes">De dónde salen los datos ↓</a>
    </section>
    {topic.id === "panorama" && <>
      <section className="housing-highlights" aria-label="Cuatro indicadores para empezar">
        {housingHighlights(panels).map((item) => <article key={item.id} className="source-card">
          <h2><Link href={housingHref(item.topic)}>{item.title} ↗</Link></h2>
          <p className="housing-headline">{housingValue(item.value, item.unit)} <span>{item.year}</span></p>
          <p>{item.detail}</p><p>En {item.firstYear}: {housingValue(item.firstValue, item.unit)}.</p>
          <a href={housingSourceUrl(item.source)}>Fuente: {item.source.label}</a>
        </article>)}
      </section>
      <p className="housing-coverage">Los índices tienen bases distintas y no indican euros. El índice de alquiler llega a 2024 y excluye Navarra y País Vasco. Para consultar rentas mensuales, entra en Alquileres y elige una comunidad.</p>
    </>}
    <HousingDashboard key={topic.id} panels={panels} />
    <section className="methodology" aria-labelledby="fuentes">
      <div>
        <p className="eyebrow">Un poco de contexto</p><h2 id="fuentes" tabIndex={-1}>Cómo leer estos datos</h2>
        <p>{topic.context}</p>
        <p><strong>Compara la misma medida.</strong> Cada línea representa una combinación, sin sumar categorías que se solapan. Los recuentos dependen del tamaño de cada territorio. Un dato ausente se conserva como hueco, y los totales nacionales se toman de la fuente salvo las restricciones explicadas en cada vista.</p>
        <p><strong>Los filtros dependen de la fuente.</strong> Estas tablas describen viviendas, operaciones o tenencia del hogar. No publican los cruces de edad, sexo o nacionalidad necesarios para ofrecer esos filtros. Tampoco permiten saber cuántas viviendas posee cada arrendador.</p>
        <p><strong>Fechas y límites.</strong> Mostramos el periodo disponible, sin crear datos para años que faltan. Los importes son nominales. Las definiciones, cobertura fiscal, revisiones y límites de las encuestas influyen en las comparaciones. Una tendencia no demuestra por sí sola el efecto de una política.</p>
        <p>Las fuentes se guardan, comprueban y revisan antes de actualizar la web. La fecha de descarga indica cuándo se obtuvo el archivo, no el año que describe cada cifra.</p>
      </div>
      <aside className="source-card" aria-labelledby="source-title">
        <h3 id="source-title">Consulta las fuentes</h3>
        <ul>{sources.map((source) => <li key={source.id}>
          <a href={housingSourceUrl(source)}>{source.label} · {source.id}</a><br />
          <span className="source-date">Descarga: <time dateTime={source.retrieved_at}>{date(source.retrieved_at)}</time>. <a href={source.source_url}>Archivo original</a>.</span>
        </li>)}</ul>
        {topic.id === "alquileres" && <p><a href="https://cdn.mivau.gob.es/portal-web-mivau/vivienda/serpavi/2026-03-18_Metodologia_SERPAVI.pdf">SERPAVI: cobertura y metodología</a></p>}
        {topic.id === "vivienda-protegida" && <p><a href="https://apps.fomento.gob.es/BoletinOnline2/?nivel=2&orden=31000000">MIVAU: tablas y notas de vivienda protegida</a></p>}
        {topic.id === "acceso-esfuerzo" && <p><a href="https://ec.europa.eu/eurostat/statistics-explained/index.php?title=Glossary:Housing_cost_overburden_rate">Eurostat: definición de sobrecarga del coste de vivienda</a></p>}
        {topic.id === "parque-uso" && <p><a href="https://www.ine.es/prensa/censo_2021_jun.pdf">INE: metodología de uso de viviendas</a>. Los valores proceden de la tabla revisada, no de esta nota de prensa anterior.</p>}
      </aside>
    </section>
  </SiteShell>;
}
