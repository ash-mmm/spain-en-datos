import type {Metadata} from 'next';
import {notFound} from 'next/navigation';
import {EnergyPage} from '@/components/energy-page';
import {energyTopics} from '@/lib/energy';
export const dynamicParams=false;
export function generateStaticParams(){return energyTopics.map(t=>({topic:t.id}));}
async function getTopic(params:Promise<{topic:string}>){const {topic:id}=await params;const topic=energyTopics.find(t=>t.id===id);if(!topic)notFound();return topic;}
export async function generateMetadata({params}:{params:Promise<{topic:string}>}):Promise<Metadata>{const t=await getTopic(params);return {title:`Energía: ${t.tab} | España en Datos`,description:t.intro};}
export default async function EnergyTopicPage({params}:{params:Promise<{topic:string}>}){return <EnergyPage topic={await getTopic(params)}/>;}
