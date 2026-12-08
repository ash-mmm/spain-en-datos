import Link from "next/link";
import type { ReactNode } from "react";

export function SiteShell({ children, home = false }: { children: ReactNode; home?: boolean }) {
  return (
    <>
      <a className="skip-link" href="#contenido">Saltar al contenido</a>
      <div className="page" id="inicio">
        <header className="site-header">
          <Link className="brand brand-link" href="/" aria-label="España en Datos — inicio">
            <svg className="brand-mark" viewBox="0 0 32 32" aria-hidden="true">
              <rect width="32" height="32" rx="5" fill="currentColor" />
              <path d="M8 24V16M16 24V8M24 24V12" stroke="#f7f6f2" strokeWidth="3" />
            </svg>
            España en Datos
          </Link>
          <nav aria-label="Navegación principal">
            <Link href={home ? "#temas" : "/#temas"}>Temas</Link>
          </nav>
        </header>
        <main id="contenido" tabIndex={-1}>{children}</main>
        <footer className="site-footer">
          <div>
            <span className="brand">España en Datos</span>
            <p>Los datos, con sus fuentes y explicaciones.</p>
          </div>
          <a href="#inicio">Volver arriba <span aria-hidden="true">↑</span></a>
        </footer>
      </div>
    </>
  );
}
