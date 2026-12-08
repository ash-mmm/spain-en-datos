import type { Metadata } from "next";
import Link from "next/link";
import prepared from "../../../data/processed/epa-unemployment-annual.json";
import { SiteShell } from "@/components/site-shell";
import { RateDashboard } from "@/components/rate-dashboard";
import { EmploymentNavigation } from "@/components/employment-navigation";
import { buildDashboardData } from "@/lib/annual-rates";

export const metadata: Metadata = {
  title: "Trabajo & Empleo: tasa de paro anual | España en Datos",
  description: "Explora la tasa de paro anual de 2017 a 2025 por territorio, sexo y edad. Compara comunidades autónomas con España usando datos oficiales de la EPA del INE.",
};

export default function UnemploymentPage() {
  const data = buildDashboardData(prepared);
  const retrieved = new Intl.DateTimeFormat("es-ES", {
    day: "numeric", month: "long", year: "numeric", timeZone: "UTC",
  }).format(new Date(prepared.source.retrieved_at));

  return (
    <SiteShell>
      <nav className="breadcrumb" aria-label="Ruta de navegación">
        <Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Trabajo &amp; Empleo</span>
      </nav>
      <EmploymentNavigation current="paro" />
      <section className="dashboard-intro" aria-labelledby="page-title">
        <p className="eyebrow">Trabajo &amp; Empleo · Encuesta de Población Activa</p>
        <h1 id="page-title">¿Cómo ha cambiado el paro?</h1>
        <p className="introduction-copy">
          Elige los lugares, las edades y los sexos que quieres comparar, de 2017 a 2025.
          La línea general de España se queda siempre para que tengas una referencia.
        </p>
        <a className="text-link" href="#fuentes">De dónde salen los datos <span aria-hidden="true">↓</span></a>
      </section>

      <RateDashboard key={prepared.indicator.id} data={data} indicator={{
        label: prepared.indicator.label,
        explanation: "De cada 100 personas que trabajan o buscan trabajo, cuántas están en paro.",
        chartTitle: "El paro, año a año",
        denominator: "la población activa",
        tableId: prepared.source.table_id,
      }} />

      <section className="methodology" aria-labelledby="fuentes">
        <div>
          <p className="eyebrow">Un poco de contexto</p>
          <h2 id="fuentes" tabIndex={-1}>Cómo leer el gráfico</h2>
          <p>
            La <strong>tasa de paro</strong> nos dice qué porcentaje de la población activa
            está en paro. La población activa incluye a las personas ocupadas y a las
            personas en paro, no a todos los habitantes. Si una tasa pasa del 10 % al 12 %,
            sube 2 puntos porcentuales.
          </p>
          <p>
            <strong>La referencia de España no cambia con los filtros.</strong> Incluye
            ambos sexos y el total de edades, de 16 años en adelante. Tenlo en cuenta:
            estás comparando tus grupos con ese total, no con su equivalente nacional.
          </p>
          <p>
            Algunas edades se solapan: por ejemplo, «Menores de 25 años» incluye a las
            personas de 20 a 24. Cada grupo tiene su propia línea. No sumamos ni
            promediamos tasas; usamos las cifras anuales que publica el INE.
          </p>
          <p>
            <strong>En 2021 cambia la base poblacional.</strong> Son las cifras de población
            que se usan para elaborar las estimaciones. Los datos de 2017–2020 usan la base
            2011; desde 2021, la base 2021. La línea vertical de puntos te recuerda este
            cambio al comparar años. No hacemos ajustes propios ni medias de tasas trimestrales.
          </p>
          <p>
            La EPA es una encuesta, y las estimaciones de grupos pequeños pueden ser menos
            precisas. Aquí no mostramos márgenes de error ni comprobamos si una diferencia
            es estadísticamente significativa. Tampoco podemos atribuir los cambios a una
            política solo por este gráfico. Si falta un valor, verás «Sin dato», nunca un cero inventado.
          </p>
        </div>
        <aside className="source-card" aria-labelledby="source-title">
          <h3 id="source-title">Consulta las fuentes</h3>
          <p>INE · Encuesta de Población Activa (EPA). Resultados anuales.</p>
          <ul>
            <li><a href={prepared.source.table_url}>Tabla 66055: tasas de paro por edad, sexo y comunidad autónoma</a></li>
            <li><a href={prepared.indicator.definition_url}>Definición de la tasa de paro</a></li>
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
