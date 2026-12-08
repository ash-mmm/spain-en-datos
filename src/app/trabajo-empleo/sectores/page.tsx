import type { Metadata } from "next";
import Link from "next/link";
import prepared from "../../../../data/processed/epa-sectors-annual.json";
import { SiteShell } from "@/components/site-shell";
import { EmploymentNavigation } from "@/components/employment-navigation";
import { SectorsDashboard } from "@/components/sectors-dashboard";
import { buildSectorData } from "@/lib/sectors";

export const metadata: Metadata = {
  title: "Trabajo & Empleo: empleo por sectores | España en Datos",
  description: "Explora cuántas personas trabajan en Agricultura, Industria, Construcción y Servicios de 2017 a 2025. Compara territorios y sexos con los datos anuales de la EPA del INE.",
};

export default function SectorsPage() {
  const data = buildSectorData(prepared);
  const retrieved = new Intl.DateTimeFormat("es-ES", {
    day: "numeric", month: "long", year: "numeric", timeZone: "UTC",
  }).format(new Date(prepared.source.retrieved_at));

  return (
    <SiteShell>
      <nav className="breadcrumb" aria-label="Ruta de navegación">
        <Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Trabajo &amp; Empleo</span>
      </nav>
      <EmploymentNavigation current="sectores" />
      <section className="dashboard-intro" aria-labelledby="page-title">
        <p className="eyebrow">Trabajo &amp; Empleo · Encuesta de Población Activa</p>
        <h1 id="page-title">¿En qué sectores trabajamos?</h1>
        <p className="introduction-copy">
          Agricultura, Industria, Construcción y Servicios: descubre cómo ha cambiado
          el empleo en cada sector, de 2017 a 2025. Compara territorios y sexos con
          España para el mismo grupo.
        </p>
        <a className="text-link" href="#fuentes">De dónde salen los datos <span aria-hidden="true">↓</span></a>
      </section>

      <SectorsDashboard data={data} />

      <section className="methodology" aria-labelledby="fuentes">
        <div>
          <p className="eyebrow">Un poco de contexto</p>
          <h2 id="fuentes" tabIndex={-1}>Cómo leer el gráfico</h2>
          <p>
            Contamos <strong>personas ocupadas, en miles</strong>, con las cifras anuales
            que publica el INE. Un valor de 500 representa 500.000 personas. No son
            porcentajes ni el número de puestos de trabajo. El sector corresponde a la
            actividad del establecimiento donde la persona tiene su empleo principal.
          </p>
          <ul>
            <li><strong>Agricultura:</strong> incluye agricultura, ganadería, silvicultura y pesca.</li>
            <li><strong>Industria:</strong> incluye actividades extractivas, fabricación, energía, agua y residuos.</li>
            <li><strong>Construcción:</strong> actividades de construcción.</li>
            <li><strong>Servicios:</strong> incluye, entre otras, comercio, transporte, hostelería, educación y sanidad.</li>
          </ul>
          <p>
            <strong>España usa el mismo sector y sexo que cada comparación.</strong> Por
            ejemplo, Canarias · Mujeres · Servicios se compara con España · Mujeres · Servicios.
            Una referencia nacional aparece una sola vez aunque elijas varias comunidades.
          </p>
          <p>
            Los recuentos dependen del tamaño de la población: España reúne todas las
            comunidades y tendrá cifras mayores. Este gráfico ayuda a comparar cantidades
            y su evolución; no muestra qué porcentaje del empleo representa cada sector.
            Las diferencias pequeñas pueden resultar menos visibles al compartir escala.
          </p>
          <p>
            Conservamos el total publicado por el INE en el archivo de datos, pero no lo
            añadimos a las líneas de los cuatro sectores. Tampoco sumamos territorios ni
            las selecciones de sexo. Esta tabla no tiene un desglose por edad.
          </p>
          <p>
            <strong>En 2021 cambia la base poblacional.</strong> Son las cifras de población
            que se usan para elaborar las estimaciones. Los datos de 2017–2020 usan la base
            2011; desde 2021, la base 2021. La línea vertical de puntos recuerda este cambio.
            No hacemos ajustes propios ni medias de datos trimestrales.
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
            <li><a href={prepared.source.table_url}>Tabla 66043: ocupados por sector, sexo y comunidad autónoma</a></li>
            <li><a href={prepared.indicator.definition_url}>Definiciones de ocupación y actividad económica en la EPA</a></li>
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
