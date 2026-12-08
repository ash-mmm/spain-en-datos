import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { CrimePage } from "@/components/crime-page";
import { crimeTopics } from "@/lib/crime";

export const dynamicParams = false;
export function generateStaticParams() { return crimeTopics.slice(1).map((topic) => ({ topic: topic.id })); }
async function getTopic(params: Promise<{ topic: string }>) {
  const { topic: id } = await params;
  const topic = crimeTopics.slice(1).find((item) => item.id === id);
  if (!topic) notFound();
  return topic;
}
export async function generateMetadata({ params }: { params: Promise<{ topic: string }> }): Promise<Metadata> {
  const topic = await getTopic(params);
  return { title: `Seguridad y Crimen: ${topic.tab} | España en Datos`, description: topic.introduction };
}
export default async function CrimeFamilyPage({ params }: { params: Promise<{ topic: string }> }) {
  return <CrimePage topic={await getTopic(params)} />;
}
