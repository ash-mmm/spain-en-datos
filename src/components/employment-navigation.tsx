import Link from "next/link";

const pages = [
  { id: "paro", label: "Paro", href: "/trabajo-empleo" },
  { id: "empleo", label: "Empleo", href: "/trabajo-empleo/empleo" },
  { id: "actividad", label: "Actividad", href: "/trabajo-empleo/actividad" },
  { id: "sectores", label: "Sectores", href: "/trabajo-empleo/sectores" },
  { id: "salarios", label: "Salarios", href: "/trabajo-empleo/salarios" },
  { id: "estabilidad", label: "Estabilidad", href: "/trabajo-empleo/estabilidad" },
  { id: "busqueda-empleo", label: "Búsqueda de empleo", href: "/trabajo-empleo/busqueda-empleo" },
  { id: "jornada", label: "Jornada", href: "/trabajo-empleo/jornada" },
] as const;

export function EmploymentNavigation({ current }: { current: typeof pages[number]["id"] }) {
  return (
    <nav className="employment-navigation" aria-label="Trabajo y empleo">
      {pages.map((page) => (
        <Link key={page.id} href={page.href} prefetch={false}
          aria-current={current === page.id ? "page" : undefined}>
          {page.label}
        </Link>
      ))}
    </nav>
  );
}
