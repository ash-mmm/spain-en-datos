import type { Metadata } from "next";
import Link from "next/link";
import prepared from "../../../../data/processed/epa-employment-annual.json";
import { SiteShell } from "@/components/site-shell";
import { EmploymentNavigation } from "@/components/employment-navigation";
import { RateDashboard } from "@/components/rate-dashboard";
import { buildDashboardData } from "@/lib/annual-rates";

export const metadata: Metadata = {
  title: "Trabajo & Empleo: tasa de empleo anual | España en Datos",
  description: "Explora qué porcentaje de la población trabaja, de 2017 a 2025. Compara territorios, sexos y edades con las tasas anuales de empleo de la EPA del INE.",
};

export default function EmploymentPage() {
  const data = buildDashboardData(prepared);
  const retrieved = new Intl.DateTimeFormat("es-ES", {
    day: "numeric", month: "long", year: "numeric", timeZone: "UTC",
  }).format(new Date(prepared.source.retrieved_at));

  return (
    <SiteShell>
      <nav className="breadcrumb" aria-label="Ruta de navegación">
        <Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Trabajo &amp; Empleo</span>
      </nav>
      <EmploymentNavigation current="empleo" />
      <section className="dashboard-intro" aria-labelledby="page-title">
        <p className="eyebrow">Trabajo &amp; Empleo · Encuesta de Población Activa</p>
        <h1 id="page-title">¿Cuánta gente trabaja?</h1>
        <p className="introduction-copy">
          De cada 100 personas, ¿cuántas tienen empleo? Compara lugares, edades y sexos,
          de 2017 a 2025. La línea general de España se queda siempre como referencia.
        </p>
        <a className="text-link" href="#fuentes">De dónde salen los datos <span aria-hidden="true">↓</span></a>
      </section>

      <RateDashboard key={prepared.indicator.id} data={data} indicator={{
        label: prepared.indicator.label,
        explanation: "De cada 100 personas del grupo que elijas, cuántas tienen empleo. El total de edades incluye a las personas de 16 años en adelante.",
        chartTitle: "El empleo, año a año",
        denominator: "la población del grupo seleccionado (total: 16 y más años)",
        tableId: prepared.source.table_id,
      }} />

      <section className="methodology" aria-labelledby="fuentes">
        <div>
          <p className="eyebrow">Un poco de contexto</p>
          <h2 id="fuentes" tabIndex={-1}>Cómo leer el gráfico</h2>
          <p>
            La <strong>tasa de empleo</strong> es el porcentaje de personas ocupadas
            dentro de la población del grupo elegido. En «Total», se cuentan las personas
            de 16 años en adelante, también quienes no trabajan ni buscan empleo.
            Al elegir una edad, un sexo o un territorio, la tasa se refiere a esa población.
          </p>
          <p>
            Aquí mostramos porcentajes, no el número de personas que trabajan.
            La tasa de empleo no se obtiene restando la tasa de paro a 100: el paro se
            calcula sobre la población activa, y el empleo sobre la población del grupo.
            Si una tasa pasa del 50 % al 52 %, sube 2 puntos porcentuales.
          </p>
          <p>
            <strong>La referencia de España no cambia con los filtros.</strong> Incluye
            ambos sexos y el total de edades, de 16 años en adelante. Comparas cada grupo
            con ese total, no con su equivalente nacional.
          </p>
          <p>
            Algunas edades se solapan: «Menores de 25 años» incluye a quienes tienen
            entre 20 y 24. Cada grupo tiene su propia línea. No sumamos ni promediamos
            tasas; usamos las cifras anuales publicadas por el INE.
          </p>
          <p>
            <strong>En 2021 cambia la base poblacional.</strong> Son las cifras de población
            que se usan para elaborar las estimaciones. Los datos de 2017–2020 usan la base
            2011; desde 2021, la base 2021. La línea vertical de puntos recuerda este cambio.
            No hacemos ajustes propios ni medias de tasas trimestrales.
          </p>
          <p>
            La EPA es una encuesta: las estimaciones de grupos pequeños pueden ser menos
            precisas. No mostramos márgenes de error ni comprobamos si las diferencias
            son estadísticamente significativas. Si falta un valor, la línea se interrumpe
            y verás «Sin dato», nunca un cero inventado. El gráfico por sí solo no permite
            atribuir los cambios a una política concreta.
          </p>
        </div>
        <aside className="source-card" aria-labelledby="source-title">
          <h3 id="source-title">Consulta las fuentes</h3>
          <p>INE · Encuesta de Población Activa (EPA). Resultados anuales.</p>
          <ul>
            <li><a href={prepared.source.table_url}>Tabla 66031: tasas de empleo por edad, sexo y comunidad autónoma</a></li>
            <li><a href={prepared.indicator.definition_url}>Definición de la tasa de empleo</a></li>
            <li><a href="https://ine.es/DEFIne/es/concepto.htm?c=4634">Definición de la tasa por grupo de edad</a></li>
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
