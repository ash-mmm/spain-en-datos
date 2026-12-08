import type { Metadata } from "next";
import Link from "next/link";
import prepared from "../../../../data/processed/epa-contracts-annual.json";
import { SiteShell } from "@/components/site-shell";
import { EmploymentNavigation } from "@/components/employment-navigation";
import { ContractsDashboard } from "@/components/contracts-dashboard";
import { buildContractData } from "@/lib/contracts";

export const metadata: Metadata = {
  title: "Trabajo & Empleo: tipos de contrato | España en Datos",
  description: "Compara el empleo indefinido y temporal de 2017 a 2025 por territorio y sexo, en porcentajes o miles de personas asalariadas, con datos del INE.",
};

export default function ContractsPage() {
  const data = buildContractData(prepared);
  const retrieved = new Intl.DateTimeFormat("es-ES", {
    day: "numeric", month: "long", year: "numeric", timeZone: "UTC",
  }).format(new Date(prepared.source.retrieved_at));

  return (
    <SiteShell>
      <nav className="breadcrumb" aria-label="Ruta de navegación">
        <Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Trabajo &amp; Empleo</span>
      </nav>
      <EmploymentNavigation current="estabilidad" />
      <section className="dashboard-intro" aria-labelledby="page-title">
        <p className="eyebrow">Trabajo &amp; Empleo · Encuesta de Población Activa</p>
        <h1 id="page-title">¿Qué estabilidad tienen los empleos?</h1>
        <p className="introduction-copy">
          ¿Cómo han cambiado el empleo indefinido y el temporal? Explora las cifras
          de 2017 a 2025, en porcentaje o en miles de personas. Compara cada territorio
          con España para el mismo sexo y tipo de contrato.
        </p>
        <a className="text-link" href="#fuentes">De dónde salen los datos <span aria-hidden="true">↓</span></a>
      </section>

      <ContractsDashboard data={data} />

      <section className="methodology" aria-labelledby="fuentes">
        <div>
          <p className="eyebrow">Un poco de contexto</p>
          <h2 id="fuentes" tabIndex={-1}>Cómo leer el gráfico</h2>
          <p>
            Mostramos <strong>personas asalariadas</strong>: quienes trabajan por cuenta
            ajena a cambio de una remuneración. Son estimaciones anuales de la EPA,
            no el número de contratos firmados durante el año ni el conjunto de las
            personas ocupadas; por ejemplo, los autónomos quedan fuera de este indicador.
          </p>
          <ul>
            <li><strong>Indefinido:</strong> no hay una condición fijada para terminar la relación laboral. Incluye el empleo fijo discontinuo.</li>
            <li><strong>Temporal:</strong> la finalización depende de una condición, como una fecha, una tarea o una sustitución.</li>
          </ul>
          <p>
            El tipo de contrato es una parte de la estabilidad, pero no cuenta toda la
            historia: estas cifras no miden cuánto dura cada empleo, la continuidad
            de los ingresos ni las horas trabajadas. Esta tabla no separa los fijos
            discontinuos ni ofrece filtros por edad.
          </p>
          <p>
            <strong>En porcentaje</strong>, el denominador es el total de personas
            asalariadas del mismo territorio y sexo. Por ejemplo, el porcentaje temporal
            de las mujeres en Canarias se refiere a todas las asalariadas de Canarias.
            Usamos los porcentajes publicados por el INE, sin recalcularlos a partir
            de cantidades redondeadas. Una diferencia de 20 % a 25 % son 5 puntos porcentuales.
          </p>
          <p>
            <strong>En miles</strong>, un valor de 500 representa 500.000 personas.
            Los recuentos dependen del tamaño de la población: España reúne a todos los
            territorios y sus cifras pueden hacer menos visibles las diferencias regionales.
            Cambiar de unidad mantiene tus filtros; nunca mezclamos porcentajes y
            cantidades en el mismo eje.
          </p>
          <p>
            Cada referencia de <strong>España usa el mismo sexo y tipo de contrato</strong>
            que la línea regional y aparece una sola vez. Conservamos el total del INE
            en el archivo de datos, pero no lo añadimos a las dos categorías del gráfico.
            Tampoco sumamos territorios ni las selecciones de sexo.
          </p>
          <p>
            <strong>En 2021 cambia la base poblacional.</strong> Las estimaciones de
            2017–2020 usan la base 2011; desde 2021, la base 2021. La línea vertical
            recuerda este cambio. Usamos los resultados anuales publicados, sin hacer
            ajustes propios ni calcular medias trimestrales.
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
            <li><a href={prepared.source.table_url}>Tabla 66050: asalariados por tipo de contrato, sexo y comunidad autónoma</a></li>
            <li><a href={prepared.indicator.definition_url}>Definiciones de empleo asalariado, indefinido y temporal en la EPA</a></li>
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
