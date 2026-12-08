import type { Metadata } from "next";
import Link from "next/link";
import prepared from "../../../../data/processed/population-residents-annual.json";
import { PopulationNavigation } from "@/components/population-navigation";
import { SiteShell } from "@/components/site-shell";
import { PopulationDashboard } from "@/components/population-dashboard";
import { buildPopulationData } from "@/lib/population";

export const metadata: Metadata = {
  title: "Habitantes: población de España y sus comunidades | España en Datos",
  description: "Explora cuántas personas viven en España y cómo cambia la población entre 2017 y 2025, por comunidad, sexo y edad. Datos del INE a 1 de enero.",
};

export default function ResidentsPage() {
  const data = buildPopulationData(prepared);
  const retrieved = new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(prepared.source.retrieved_at));
  return <SiteShell>
    <nav className="breadcrumb" aria-label="Ruta de navegación"><Link href="/#temas">Temas</Link><span aria-hidden="true">/</span><span>Población e inmigración</span></nav>
    <PopulationNavigation current="habitantes" />
    <section className="dashboard-intro" aria-labelledby="page-title">
      <p className="eyebrow">Población e inmigración · INE</p>
      <h1 id="page-title">¿Cuántas personas viven en España?</h1>
      <p className="introduction-copy">Mira cómo cambia la población de tu comunidad, compara edades y sexos, o explora qué lugares crecen y cuáles pierden habitantes. Cada año es una foto del 1 de enero.</p>
      <a className="text-link" href="#fuentes">De dónde salen los datos ↓</a>
    </section>
    <PopulationDashboard data={data} />
    <section className="methodology" aria-labelledby="fuentes">
      <div>
        <p className="eyebrow">Un poco de contexto</p><h2 id="fuentes" tabIndex={-1}>Cómo leer estos datos</h2>
        <p><strong>Personas que residen aquí.</strong> Contamos la población residente, no solo a quienes tienen nacionalidad española. Las cifras corresponden al 1 de enero, no a una media de todo el año. Esta tabla permite comparar territorio, sexo y edad, pero no nacionalidades.</p>
        <p><strong>Dos maneras de ver el cambio.</strong> El cambio en personas resta la población del enero anterior. El cambio en % divide esa diferencia entre la población del enero anterior y la multiplica por 100. Por ejemplo, pasar de 100 a 105 habitantes supone +5 personas y +5 %. Para 2017 usamos también el dato de enero de 2016 como base. Si falta alguna cifra, o la base es cero al calcular el porcentaje, mostramos «Sin dato».</p>
        <p><strong>Compara el mismo grupo.</strong> La referencia nacional mantiene el sexo y la edad elegidos. Los recuentos dependen del tamaño de cada comunidad; el cambio porcentual ayuda a comparar ritmos, aunque grupos pequeños pueden variar mucho con pocos habitantes.</p>
        <p><strong>Edades sin duplicar personas.</strong> Los tramos 0–15, 16–64 y 65+ se calculan sumando edades simples del INE. No se solapan entre sí; «Todas las edades» los incluye. Estos tramos describen edades, no si una persona trabaja o está jubilada. El cambio de un tramo también refleja personas que cumplen años y pasan al siguiente.</p>
        <p><strong>Una población que cambia por varias razones.</strong> Nacimientos, defunciones, movimientos migratorios y revisiones estadísticas pueden influir en las cifras. Este gráfico no mide cuántas personas inmigran ni permite atribuir los cambios a una política concreta.</p>
        <p>Usamos la serie histórica guardada de la Estadística Continua de Población, con sus revisiones y definiciones. No es la encuesta de empleo EPA. Conservamos las cifras de la fuente y revisamos los datos antes de actualizarlos aquí.</p>
      </div>
      <aside className="source-card" aria-labelledby="source-title">
        <h3 id="source-title">Consulta las fuentes</h3>
        <p>INE · Estadística Continua de Población (ECP).</p>
        <ul>
          <li><a href={prepared.source.table_url}>Tabla 56940: población por edad, comunidad autónoma y sexo</a></li>
          <li><a href={prepared.source.source_url}>Descarga oficial en formato PC-Axis</a></li>
        </ul>
        <p className="source-date">Descargamos estos datos el <time dateTime={prepared.source.retrieved_at}>{retrieved}</time>.</p>
        <p className="source-date">Enero de 2017–2025. Enero de 2016 se usa solo como base de cálculo. Las cifras no se actualizan en directo.</p>
      </aside>
    </section>
  </SiteShell>;
}
