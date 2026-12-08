import type { Metadata } from "next";
import Link from "next/link";
import cpi from "../../../../data/processed/salary-cpi-factors.json";
import prepared from "../../../../data/processed/salary-annual.json";
import { SiteShell } from "@/components/site-shell";
import { EmploymentNavigation } from "@/components/employment-navigation";
import { SalariesDashboard } from "@/components/salaries-dashboard";
import { buildSalaryData } from "@/lib/salaries";

export const metadata: Metadata = {
  title: "Trabajo & Empleo: salarios brutos anuales | España en Datos",
  description: "Compara la media y la mediana del salario bruto anual por territorio y sexo, de 2017 a 2024, con datos oficiales del INE.",
};

export default function SalariesPage() {
  const data = buildSalaryData(prepared);
  const retrieved = new Intl.DateTimeFormat("es-ES", {
    day: "numeric", month: "long", year: "numeric", timeZone: "UTC",
  }).format(new Date(prepared.source.retrieved_at));

  return (
    <SiteShell>
      <nav className="breadcrumb" aria-label="Ruta de navegación">
        <Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Trabajo &amp; Empleo</span>
      </nav>
      <EmploymentNavigation current="salarios" />
      <section className="dashboard-intro" aria-labelledby="page-title">
        <p className="eyebrow">Trabajo &amp; Empleo · Encuestas de estructura salarial</p>
        <h1 id="page-title">¿Cuánto se cobra?</h1>
        <p className="introduction-copy">
          La media y la mediana cuentan dos partes de la historia. Explora los salarios
          brutos anuales de 2017 a 2024 y compara cada territorio con España para el
          mismo sexo y la misma medida.
        </p>
        <a className="text-link" href="#fuentes">De dónde salen los datos <span aria-hidden="true">↓</span></a>
      </section>

      <p><a href="https://www.ine.es/jaxiT3/Tabla.htm?t=76150">IPC medio anual del INE · base del ajuste</a> · Descarga: {cpi.source.retrieved_at.slice(0,10)}.</p>
      <SalariesDashboard data={data} factors={cpi.factors} />

      <section className="methodology" aria-labelledby="fuentes">
        <div>
          <p className="eyebrow">Un poco de contexto</p>
          <h2 id="fuentes" tabIndex={-1}>Cómo leer el gráfico</h2>
          <p>
            Mostramos la <strong>ganancia bruta anual por persona asalariada</strong>, en
            euros. Incluye la remuneración del año antes de descontar impuestos y
            cotizaciones de la persona trabajadora, con pagas extraordinarias y pagos en
            especie. No es el sueldo neto que llega a la cuenta ni un salario mensual o por hora.
          </p>
          <ul>
            <li><strong>Media:</strong> el promedio de los salarios del grupo. Los salarios más altos pueden elevarla.</li>
            <li><strong>Mediana:</strong> el valor que divide la distribución salarial en dos mitades. Ayuda a entender dónde está su centro.</li>
          </ul>
          <p>
            Usamos las dos cifras que publica el INE, sin calcular promedios entre
            comunidades o sexos. La vista inicial muestra <strong>euros nominales</strong>: una subida puede reflejar
            inflación. Puedes elegir euros de 2017: salario × IPC medio de 2017 / IPC medio del año, para el mismo territorio. Esto no compara niveles absolutos de precios entre regiones.
          </p>
          <p>
            <strong>España usa el mismo sexo y medida que cada comparación.</strong>
            Por ejemplo, la mediana de las mujeres en Canarias se compara con la mediana
            de las mujeres en España. Cada referencia nacional aparece una sola vez.
          </p>
          <p>
            La encuesta estudia personas asalariadas dentro de su ámbito de cobertura,
            principalmente actividades industriales, construcción y servicios de las
            secciones B–S de la CNAE-09. No representa a todos los trabajadores: quedan
            fuera, por ejemplo, los autónomos, la agricultura y el empleo de los hogares.
            La metodología enlazada detalla los requisitos de inclusión.
          </p>
          <p>
            Estas comparaciones mezclan distintas jornadas, ocupaciones y otras
            características del empleo. Una diferencia entre grupos no mide por sí sola
            la diferencia salarial por realizar el mismo trabajo. Son estimaciones de
            encuesta; aquí no calculamos márgenes de error ni efectos causales.
          </p>
          <p>
            El INE integra resultados de la encuesta anual y la cuatrienal de estructura
            salarial; en este periodo, 2018 y 2022 proceden de la cuatrienal. La tabla
            guardada llega hasta <strong>2024</strong>, por lo que no mostramos 2025.
            Ofrece España y las 17 comunidades autónomas, sin series separadas de Ceuta
            y Melilla ni un filtro de edad. Si falta un valor, verás «Sin dato» y la línea
            se interrumpirá.
          </p>
        </div>
        <aside className="source-card" aria-labelledby="source-title">
          <h3 id="source-title">Consulta las fuentes</h3>
          <p>INE · Encuestas de estructura salarial. Resultados anuales.</p>
          <ul>
            <li><a href={prepared.source.table_url}>Tabla 28191: medias y percentiles por sexo y comunidad autónoma</a></li>
            <li><a href={prepared.indicator.methodology_url}>Definiciones, cobertura y metodología de la encuesta salarial</a></li>
            <li><a href={prepared.source.source_url}>Consulta JSON oficial</a></li>
          </ul>
          <p className="source-date">Descargamos estos datos el <time dateTime={prepared.source.retrieved_at}>{retrieved}</time>.</p>
          <p className="source-date">Cubrimos 2017–2024. Revisamos los datos antes de actualizarlos aquí; no cambian en directo.</p>
        </aside>
      </section>
    </SiteShell>
  );
}
