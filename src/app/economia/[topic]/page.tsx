import type {Metadata} from 'next';
import {notFound} from 'next/navigation';
import {EconomyPage} from '@/components/economy-page';
import {economyTopics} from '@/lib/economy';
export const dynamicParams=false;
export function generateStaticParams(){return economyTopics.map(t=>({topic:t.id}));}
async function getTopic(params:Promise<{topic:string}>){const {topic:id}=await params;const topic=economyTopics.find(t=>t.id===id);if(!topic)notFound();return topic;}
export async function generateMetadata({params}:{params:Promise<{topic:string}>}):Promise<Metadata>{const t=await getTopic(params);return {title:`Economía: ${t.tab} | España en Datos`,description:t.intro};}
export default async function EconomyTopicPage({params}:{params:Promise<{topic:string}>}){return <EconomyPage topic={await getTopic(params)}/>;}
