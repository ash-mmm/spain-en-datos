import type { Metadata } from "next";
import { CrimePage } from "@/components/crime-page";
import { crimeTopics } from "@/lib/crime";

export const metadata: Metadata = {
  title: "Seguridad y Crimen: panorama | España en Datos",
  description: "Explora la criminalidad registrada de 2017 a 2025 por territorio y tipo de delito, con fuentes de Interior e INE, tasas y explicaciones.",
};
export default function CrimeOverview() { return <CrimePage topic={crimeTopics[0]} />; }
