import Link from "next/link";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { SiteShell } from "./site-shell";
import { CrimeDashboard } from "./crime-dashboard";
import { buildCrimePanel, crimeHref, crimeTopics } from "@/lib/crime";
import type { CrimeDemographicPopulation, CrimePopulation, CrimeTopic, PreparedCrime } from "@/lib/crime";

const sources = ["interior-01001", "interior-04001", "interior-03009", "ine-25998", "ine-26013", "ine-26014"];
function load(identifier: string) {
  return JSON.parse(readFileSync(join(process.cwd(), "data", "processed", `crime-${identifier}.json`), "utf8"));
}

export function CrimePage({ topic }: { topic: CrimeTopic }) {
  const population = load("ine-56940") as CrimePopulation;
  const demographics = load("demographic-population") as CrimeDemographicPopulation;
  const panels = sources.map((id) => buildCrimePanel(load(id) as PreparedCrime, population, topic, demographics));
  const date = (value: string) => new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(value));
  return (
    <SiteShell>
      <nav className="breadcrumb" aria-label="Ruta de navegación"><Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Seguridad y Crimen</span></nav>
      <nav className="employment-navigation" aria-label="Seguridad y Crimen">
        {crimeTopics.map((item) => <Link key={item.id} href={crimeHref(item.id)} prefetch={false} aria-current={item.id === topic.id ? "page" : undefined}>{item.tab}</Link>)}
      </nav>
      <section className="dashboard-intro" aria-labelledby="page-title">
        <p className="eyebrow">Seguridad y Crimen · 2017–2025</p><h1 id="page-title">{topic.title}</h1>
        <p className="introduction-copy">{topic.introduction}</p>
        <a className="text-link" href="#fuentes">De dónde salen los datos ↓</a>
      </section>
      <CrimeDashboard key={topic.id} panels={panels} />
      <section className="methodology" aria-labelledby="fuentes">
        <div>
          <p className="eyebrow">Un poco de contexto</p><h2 id="fuentes" tabIndex={-1}>Cómo leer estos datos</h2>
          <p>{topic.context}</p>
          <p><strong>Registrado no significa todo lo ocurrido.</strong> Los hechos conocidos llegan a la policía por denuncias o por su propia actividad. Influyen la disposición a denunciar, los cambios legales, la cobertura y el registro. Una subida o bajada no demuestra por sí sola el efecto de una política.</p>
          <p><strong>Cuatro medidas diferentes.</strong> Los delitos registrados, las victimizaciones, las detenciones e investigaciones y los delitos con condena firme no cuentan lo mismo. Una persona puede aparecer en varios registros. Una investigación no equivale a culpabilidad, y las victimizaciones no son personas únicas.</p>
          <p><strong>Cantidades y tasas territoriales.</strong> Las cantidades dependen del tamaño de la población. Para los delitos registrados, dividimos por la población residente a 1 de enero del mismo año y multiplicamos por 100.000. La tasa describe hechos respecto a residentes: incluye hechos relacionados con visitantes y no es la probabilidad de que una persona sufra un delito.</p>
          <p><strong>Qué significa España aquí.</strong> En las vistas de delitos registrados y victimizaciones sumamos las 19 comunidades y ciudades autónomas. El total publicado por Interior también incluye hechos localizados en el extranjero y de ubicación desconocida; esos registros se conservan en el archivo original, pero se excluyen de nuestras series territoriales. No cambiamos de definición al pasar de cantidades a tasas. Un dato ausente nunca se convierte en cero.</p>
          <p><strong>Cambios de cobertura policial.</strong> Las victimizaciones incorporan Ertzaintza en 2019 y Mossos en 2020, con las excepciones que indica la fuente. Las investigaciones incorporan Mossos en 2020. Algunas categorías de robos también cambian su cobertura en Cataluña en 2020. Estas incorporaciones afectan a las comparaciones históricas, aunque haya cifras numéricas antes del cambio.</p>
          <p><strong>Una limitación pendiente.</strong> Las notas de Interior discrepan sobre si las investigaciones de Ertzaintza se incorporan en 2024 o 2025. Por eso la vista de investigaciones permite las otras 18 comunidades y ciudades, sin España ni País Vasco y sin referencia nacional. Su selección inicial es Canarias. Esta restricción no afecta a la vista de delitos registrados.</p>
          <p><strong>Las condenas tienen otro calendario.</strong> El INE cuenta delitos asociados a condenas firmes de adultos registradas en cada año, aunque los hechos hayan ocurrido antes. No contamos personas únicas ni dividimos estas cifras por las denuncias del mismo año. Sus tablas nacionales permiten consultar sexo, edad o nacionalidad por separado, sin inventar cruces que no se publican.</p>
          <p><strong>Tasas por grupo.</strong> En las vistas de condenas dividimos los delitos por la población residente de 18 años o más del mismo sexo, nacionalidad o intervalo de edad, a 1 de enero del año mostrado, y multiplicamos por 100.000. No es un porcentaje de personas que delinquen: una persona puede tener varios delitos y el registro no se limita aquí a residentes. Son tasas calculadas por este proyecto, sin ajuste por edad o sexo; las diferencias de composición entre grupos siguen influyendo.</p>
          <p><strong>Cuando no hay un denominador comparable.</strong> Conservamos los recuentos, pero mostramos «Sin dato» en tasas. En los grupos de la UE ocurre en 2020, porque la población cambia de UE28 a UE27 en julio y las condenas lo hacen en enero. También dejamos sin tasa Asia y Europa fuera de la UE: la población reclasifica Turquía en 2021 y falta confirmar la correspondencia judicial. No rellenamos estos huecos con otro grupo o fecha.</p>
          <p><strong>Nacionalidad y grupos históricos.</strong> Nacionalidad no es lugar de nacimiento, etnia ni situación migratoria. Los recuentos de grupos de distinto tamaño no son tasas individuales. Desde 2020 cambia UE28 por UE27; mantenemos cada categoría y sus huecos, sin unirlas. En las vistas judiciales la edad y el sexo pertenecen a la persona condenada, no a la víctima.</p>
          <p>Mostramos una línea por combinación, sin sumar categorías superpuestas. Las etiquetas conservan las categorías oficiales; las fuentes policiales y judiciales pueden agrupar delitos de manera diferente. Las actualizaciones se preparan y revisan antes de incorporarlas al sitio.</p>
        </div>
        <aside className="source-card" aria-labelledby="source-title">
          <h3 id="source-title">Consulta las fuentes</h3>
          <ul>{panels.map((panel) => <li key={panel.id}>
            <a href={panel.source.table_url}>{panel.title} · {panel.id}</a><br />
            <span className="source-date">Descarga: <time dateTime={panel.source.retrieved_at}>{date(panel.source.retrieved_at)}</time>. <a href={panel.source.source_url}>Archivo original</a>.</span>
          </li>)}</ul>
          <p><a href={population.source.table_url}>INE 56940: población residente</a>. Población de todas las edades, ambos sexos, a 1 de enero. Descarga: <time dateTime={population.source.retrieved_at}>{date(population.source.retrieved_at)}</time>.</p>
          {Object.entries(demographics.sources).map(([id, source]) => <p key={id}><a href={source.table_url}>{id}: denominadores demográficos</a>. Población adulta a 1 de enero; categorías y edades compatibles con cada vista. Descarga: <time dateTime={source.retrieved_at}>{date(source.retrieved_at)}</time>. <a href={source.source_url}>Archivo original</a>.</p>)}
          <p><a href="https://www.ine.es/metodologia/t18/t1830466.pdf">INE: metodología de la población condenada adulta</a></p>
          <p><a href="https://estadisticasdecriminalidad.ses.mir.es/publico/portalestadistico/metodologia.html">Definiciones y metodología de Interior</a></p>
          <p><a href="https://www.ine.es/dyngs/Prensa/EPCAEPCM2025.htm">INE: qué miden las estadísticas de condenas</a></p>
          <p><a href="https://estadisticasdecriminalidad.ses.mir.es/sec/jaxiPx/Tabla.htm?L=0&file=03007.px&path=/Datos3/l0/">Nota de cobertura de investigaciones que difiere de 03009</a></p>
        </aside>
      </section>
    </SiteShell>
  );
}
