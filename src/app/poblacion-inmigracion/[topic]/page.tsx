import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import { DemographyPage } from '@/components/demography-page';
import { populationTopics } from '@/lib/population-topics';
export const dynamicParams=false;
export function generateStaticParams() {return populationTopics.filter(t=>t.slug!=='habitantes').map(t=>({topic:t.slug}));}
export async function generateMetadata({params}:{params:Promise<{topic:string}>}):Promise<Metadata> {
  const {topic}=await params;const item=populationTopics.find(t=>t.slug===topic);
  return {title:`${item?.label??'Población'} | España en Datos`,description:item?.intro};
}
export default async function Page({params}:{params:Promise<{topic:string}>}) {
  const {topic}=await params;const item=populationTopics.find(t=>t.slug===topic);
  if(!item||!item.panels.length) notFound();
  return <DemographyPage topic={item}/>;
}
