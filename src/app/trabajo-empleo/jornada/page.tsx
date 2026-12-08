import type { Metadata } from "next";
import Link from "next/link";
import prepared from "../../../../data/processed/epa-working-time-annual.json";
import { SiteShell } from "@/components/site-shell";
import { EmploymentNavigation } from "@/components/employment-navigation";
import { WorkingTimeDashboard } from "@/components/working-time-dashboard";
import { buildScheduleData } from "@/lib/working-time";

export const metadata: Metadata = {
  title: "Trabajo & Empleo: tipos de jornada | España en Datos",
  description: "Compara el empleo a jornada completa y parcial de 2017 a 2025 por territorio y sexo, en porcentajes o miles de personas ocupadas, con datos del INE.",
};

export default function WorkingTimePage() {
  const data = buildScheduleData(prepared);
  const retrieved = new Intl.DateTimeFormat("es-ES", {
    day: "numeric", month: "long", year: "numeric", timeZone: "UTC",
  }).format(new Date(prepared.source.retrieved_at));

  return (
    <SiteShell>
      <nav className="breadcrumb" aria-label="Ruta de navegación">
        <Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Trabajo &amp; Empleo</span>
      </nav>
      <EmploymentNavigation current="jornada" />
      <section className="dashboard-intro" aria-labelledby="page-title">
        <p className="eyebrow">Trabajo &amp; Empleo · Encuesta de Población Activa</p>
        <h1 id="page-title">¿Jornada completa o parcial?</h1>
        <p className="introduction-copy">
          ¿Cómo ha cambiado el empleo a jornada completa y parcial? Explora los
          datos de 2017 a 2025, en porcentaje o en miles de personas, y compara cada
          territorio con España para el mismo sexo y tipo de jornada.
        </p>
        <a className="text-link" href="#fuentes">De dónde salen los datos <span aria-hidden="true">↓</span></a>
      </section>

      <WorkingTimeDashboard data={data} />

      <section className="methodology" aria-labelledby="fuentes">
        <div>
          <p className="eyebrow">Un poco de contexto</p>
          <h2 id="fuentes" tabIndex={-1}>Cómo leer el gráfico</h2>
          <p>
            Mostramos <strong>personas ocupadas según la EPA</strong>, tanto por cuenta
            ajena como por cuenta propia. Se incluye a quienes trabajan y a quienes
            están temporalmente ausentes manteniendo un vínculo con su empleo,
            según los criterios de la encuesta. No contamos solo personas asalariadas
            ni contratos firmados.
          </p>
          <p>
            La EPA clasifica la <strong>jornada habitual como completa o parcial</strong>
            teniendo en cuenta la declaración de la persona entrevistada. La jornada
            parcial no supera 35 horas habituales semanales y la completa no baja de
            30; por eso no usamos un único corte de horas para reclasificar estos datos.
            Conservamos las categorías que publica el INE.
          </p>
          <p>
            Jornada y duración del contrato son cosas distintas: un empleo parcial
            puede ser indefinido o temporal. Esta tabla no indica si la jornada parcial
            es voluntaria ni permite medir las horas efectivamente trabajadas. Tampoco
            ofrece un desglose por edad.
          </p>
          <p>
            <strong>En porcentaje</strong>, el denominador es el total de personas
            ocupadas del mismo territorio y sexo. Por ejemplo, el porcentaje de jornada
            parcial entre las mujeres de Canarias se refiere a todas las ocupadas de
            Canarias. Usamos los porcentajes publicados, sin recalcularlos a partir de
            cantidades redondeadas. Pasar del 20 % al 25 % supone 5 puntos porcentuales.
          </p>
          <p>
            <strong>En miles</strong>, un valor de 500 representa 500.000 personas.
            Los recuentos dependen del tamaño de la población: las cifras de España
            pueden hacer menos visibles las diferencias entre regiones. Cambiar de unidad
            mantiene tus filtros; no mezclamos porcentajes y cantidades en un mismo eje.
          </p>
          <p>
            Cada referencia de <strong>España usa el mismo sexo y tipo de jornada</strong>
            que la línea regional, y aparece una sola vez. El total del INE se conserva
            en el archivo de datos, fuera del selector. No lo añadimos a las categorías
            ni sumamos territorios o selecciones de sexo.
          </p>
          <p>
            <strong>En 2021 cambia la base poblacional.</strong> Las estimaciones de
            2017–2020 usan la base 2011; desde 2021, la base 2021. La línea vertical
            recuerda este cambio. Usamos las cifras anuales publicadas por el INE,
            sin ajustes propios ni medias de datos trimestrales.
          </p>
          <p>
            La EPA es una encuesta: los grupos pequeños pueden tener estimaciones menos
            precisas. No mostramos márgenes de error ni comprobamos si las diferencias
            son estadísticamente significativas. Si falta un valor, verás «Sin dato» y
            una interrupción en la línea. Estos gráficos no permiten atribuir por sí
            solos los cambios a una política concreta.
          </p>
        </div>
        <aside className="source-card" aria-labelledby="source-title">
          <h3 id="source-title">Consulta las fuentes</h3>
          <p>INE · Encuesta de Población Activa (EPA). Resultados anuales.</p>
          <ul>
            <li><a href={prepared.source.table_url}>Tabla 66041: ocupados por tipo de jornada, sexo y comunidad autónoma</a></li>
            <li><a href={prepared.indicator.definition_url}>Definiciones de ocupación y tipo de jornada en la EPA</a></li>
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
