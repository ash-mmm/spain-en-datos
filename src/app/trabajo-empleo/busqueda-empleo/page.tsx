import type { Metadata } from "next";
import Link from "next/link";
import prepared from "../../../../data/processed/epa-job-search-annual.json";
import { SiteShell } from "@/components/site-shell";
import { EmploymentNavigation } from "@/components/employment-navigation";
import { JobSearchDashboard } from "@/components/job-search-dashboard";
import { buildSearchData } from "@/lib/job-search";

export const metadata: Metadata = {
  title: "Trabajo & Empleo: búsqueda de empleo | España en Datos",
  description: "Explora las personas paradas por tiempo de búsqueda de empleo, en miles, de 2017 a 2025. Compara territorios, sexos y categorías con datos oficiales del INE.",
};

export default function JobSearchPage() {
  const data = buildSearchData(prepared);
  const retrieved = new Intl.DateTimeFormat("es-ES", {
    day: "numeric", month: "long", year: "numeric", timeZone: "UTC",
  }).format(new Date(prepared.source.retrieved_at));

  return (
    <SiteShell>
      <nav className="breadcrumb" aria-label="Ruta de navegación">
        <Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Trabajo &amp; Empleo</span>
      </nav>
      <EmploymentNavigation current="busqueda-empleo" />
      <section className="dashboard-intro" aria-labelledby="page-title">
        <p className="eyebrow">Trabajo &amp; Empleo · Encuesta de Población Activa</p>
        <h1 id="page-title">¿Cuánto tiempo se lleva buscando trabajo?</h1>
        <p className="introduction-copy">
          Buscar durante unas semanas no es lo mismo que llevar varios años.
          Explora cuántas personas paradas hay en cada intervalo de búsqueda,
          de 2017 a 2025, y compara territorios con España para el mismo grupo.
        </p>
        <a className="text-link" href="#fuentes">De dónde salen los datos <span aria-hidden="true">↓</span></a>
      </section>

      <JobSearchDashboard data={data} />

      <section className="methodology" aria-labelledby="fuentes">
        <div>
          <p className="eyebrow">Un poco de contexto</p>
          <h2 id="fuentes" tabIndex={-1}>Cómo leer el gráfico</h2>
          <p>
            Mostramos <strong>personas paradas según la EPA, en miles</strong>, con los
            resultados anuales publicados por el INE. Un valor de 500 representa
            500.000 personas. No son porcentajes ni un recuento de inscripciones en
            las oficinas de empleo.
          </p>
          <p>
            La EPA considera paradas a personas de 16 años o más sin empleo,
            disponibles para trabajar en las dos semanas siguientes y que han buscado
            activamente durante el mes anterior. La búsqueda activa no se exige si ya
            han encontrado un empleo al que se incorporarán en los tres meses siguientes.
            La metodología enlazada recoge estos criterios.
          </p>
          <p>
            Los seis intervalos van de <strong>menos de un mes</strong> a
            <strong> dos años o más</strong>. Sus límites no se solapan: por ejemplo,
            «De 1 mes a menos de 3 meses» incluye un mes, pero no tres. El último
            intervalo no tiene un límite superior.
          </p>
          <p>
            <strong>«Ya ha encontrado empleo» es una categoría aparte del INE</strong>,
            no un intervalo de tiempo. Puedes seleccionarla, pero no aparece en la
            vista inicial. No significa que esas personas ya estén trabajando.
            Esta tabla no ofrece un desglose por edad.
          </p>
          <p>
            El tiempo buscando empleo <strong>no equivale necesariamente al tiempo
            en paro</strong>. Tampoco nos dice cuánto tardará finalmente una persona
            en encontrar trabajo. No calculamos una duración media ni seguimos a las
            mismas personas a lo largo de los años.
          </p>
          <p>
            Cada referencia de <strong>España usa el mismo sexo y categoría de búsqueda</strong>
            que la línea regional, y aparece una sola vez. Los recuentos dependen del
            tamaño de la población: las cifras nacionales pueden hacer menos visibles
            las diferencias entre regiones. No medimos aquí qué proporción del paro
            representa cada intervalo.
          </p>
          <p>
            Conservamos el total publicado por el INE en el archivo de datos, fuera
            del selector. No sumamos ese total a las categorías ni combinamos
            territorios, sexos o duraciones. Usamos las cifras anuales publicadas,
            sin calcular medias de datos trimestrales.
          </p>
          <p>
            <strong>En 2021 cambia la base poblacional.</strong> Las estimaciones de
            2017–2020 usan la base 2011; desde 2021, la base 2021. La línea vertical
            recuerda este cambio de las cifras de población usadas en la estimación.
          </p>
          <p>
            La EPA es una encuesta: los grupos pequeños pueden tener estimaciones
            menos precisas. No mostramos márgenes de error ni comprobamos si las
            diferencias son estadísticamente significativas. Si falta un valor, verás
            «Sin dato» y una interrupción en la línea, nunca un cero inventado. El
            gráfico por sí solo no permite atribuir cambios a una política concreta.
          </p>
        </div>
        <aside className="source-card" aria-labelledby="source-title">
          <h3 id="source-title">Consulta las fuentes</h3>
          <p>INE · Encuesta de Población Activa (EPA). Resultados anuales.</p>
          <ul>
            <li><a href={prepared.source.table_url}>Tabla 66060: parados por tiempo de búsqueda, sexo y comunidad autónoma</a></li>
            <li><a href={prepared.indicator.definition_url}>Definiciones de paro y búsqueda de empleo en la EPA</a></li>
            <li><a href={prepared.indicator.methodology_url}>Aviso del INE sobre la base poblacional</a></li>
            <li><a href={prepared.source.source_url}>Consulta JSON oficial</a></li>
          </ul>
          <p className="source-date">Descargamos estos datos el <time dateTime={prepared.source.retrieved_at}>{retrieved}</time>.</p>
          <p className="source-date">Cubrimos 2017–2025. Revisamos los datos antes de actualizarlos aquí; no cambian en directo.</p>
        </aside>
      </section>
    </SiteShell>
  );
}
