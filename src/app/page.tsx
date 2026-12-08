import Link from "next/link";
import { SiteShell } from "@/components/site-shell";

const topics = [
  {
    title: "Economía",
    description: "Producción, precios, ingresos y empresas. Explora cómo cambia la economía y lo que significa para los hogares.",
    href: "/economia",
  },
  {
    title: "Trabajo & Empleo",
    description:
      "¿Cómo ha cambiado el paro? Compara lugares, edades y sexos, año a año.",
    href: "/trabajo-empleo",
  },
  {
    title: "Gasto público",
    description:
      "¿A dónde va el dinero público? Lo que se presupuesta y lo que se acaba gastando.",
    href: "/gasto-publico",
  },
  {
    title: "Vivienda",
    description:
      "Cuánto cuesta una vivienda, cuántas se construyen y qué pasa con la vivienda protegida.",
    href: "/vivienda",
  },
  {
    title: "Población e inmigración",
    description:
      "Cuántas personas vivimos en España y cómo cambia la población, por comunidad, edad y sexo.",
    href: "/poblacion-inmigracion/habitantes",
  },
  {
    title: "Seguridad y Crimen",
    description:
      "Qué delitos se registran, cómo cambian con los años y qué diferencias hay entre lugares.",
    href: "/seguridad-crimen",
  },
  {
    title: "Sanidad y salud",
    description: "Atención primaria, listas de espera, hospitales y salud. Explora las diferencias entre territorios y grupos de población.",
    href: "/sanidad",
  },
  {
    title: "Energía",
    description: "Consumo, generación, renovables y precios. De dónde viene la energía y cómo cambia su uso.",
    href: "/energia",
  },
  {
    title: "Transportes y movilidad",
    description: "Viajes, mercancías, redes y seguridad vial. Explora cómo nos movemos y qué conecta el territorio.",
    href: "/transportes",
  },
  {
    title: "Protección social",
    description: "Pensiones, Ingreso Mínimo Vital y otras prestaciones. Cuánto se gasta, a cuántas personas llegan y qué sabemos de ellas.",
    href: "/proteccion-social",
  },
];

export default function HomePage() {
  return (
    <SiteShell home>
      <section className="introduction" aria-labelledby="page-title">
        <div>
          <p className="eyebrow">España en cifras, con sus fuentes</p>
          <h1 id="page-title">¿Cómo está cambiando España?</h1>
          <p className="introduction-copy">
            Explora el empleo, la vivienda, el gasto público y otros temas desde
            2017–2018. Elige lo que te interesa, compara los datos y consulta
            de dónde salen.
          </p>
          <a className="text-link" href="#temas">
            Elige un tema <span aria-hidden="true">↓</span>
          </a>
        </div>
        <aside className="project-note" aria-labelledby="project-status">
          <p className="eyebrow">Ya puedes empezar</p>
          <h2 id="project-status">Echa un vistazo al empleo.</h2>
          <p>
            ¿Cómo ha cambiado el paro en tu comunidad? Elige edades y sexos
            para ver las diferencias. Los datos vienen del INE.
          </p>
          <p className="availability-note">
            <Link href="/trabajo-empleo">Ver el gráfico de paro <span aria-hidden="true">→</span></Link>
          </p>
        </aside>
      </section>

      <section className="topics-section" aria-labelledby="temas">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Por dónde empezar</p>
            <h2 id="temas" tabIndex={-1}>¿Qué te interesa?</h2>
          </div>
          <p>
            Ya puedes explorar la economía, el empleo, el gasto público, la vivienda, la población y la criminalidad. Añadiremos más temas a medida
            que revisemos sus datos y preparemos las explicaciones.
          </p>
        </div>
        <ul className="topic-grid">
          {topics.map((topic, index) => (
            <li key={topic.title} className={`topic-card${topic.href ? " topic-card-available" : ""}`}>
              <div className="topic-meta">
                <span className="topic-number" aria-hidden="true">
                  {String(index + 1).padStart(2, "0")}
                </span>
                <span className={`status${topic.href ? " status-available" : ""}`}>{topic.href ? "Disponible" : "Próximamente"}</span>
              </div>
              <h3>{topic.href ? <Link href={topic.href}>{topic.title} <span aria-hidden="true">↗</span></Link> : topic.title}</h3>
              <p>{topic.description}</p>
            </li>
          ))}
        </ul>
      </section>
    </SiteShell>
  );
}
