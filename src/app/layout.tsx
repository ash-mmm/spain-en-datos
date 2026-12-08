import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "España en Datos",
  description:
    "Un proyecto para explorar la evolución de España desde 2017–2018 con datos oficiales, contexto y fuentes trazables.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
