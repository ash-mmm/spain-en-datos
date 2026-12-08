import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { HousingPage } from "@/components/housing-page";
import { housingTopics } from "@/lib/housing";

export const dynamicParams = false;
export function generateStaticParams() { return housingTopics.slice(1).map((topic) => ({ topic: topic.id })); }
async function getTopic(params: Promise<{ topic: string }>) {
  const { topic: id } = await params;
  const topic = housingTopics.slice(1).find((item) => item.id === id);
  if (!topic) notFound();
  return topic;
}
export async function generateMetadata({ params }: { params: Promise<{ topic: string }> }): Promise<Metadata> {
  const topic = await getTopic(params);
  return { title: `Vivienda: ${topic.tab} | España en Datos`, description: topic.introduction };
}
export default async function HousingTopicPage({ params }: { params: Promise<{ topic: string }> }) {
  return <HousingPage topic={await getTopic(params)} />;
}
