import type { Metadata } from "next";
import { HousingPage } from "@/components/housing-page";
import { housingTopics } from "@/lib/housing";

export const metadata: Metadata = { title: "Vivienda | España en Datos", description: housingTopics[0].introduction };
export default function HousingOverviewPage() { return <HousingPage topic={housingTopics[0]} />; }
