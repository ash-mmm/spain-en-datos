import type {Metadata} from 'next';
import {notFound} from 'next/navigation';
import {TransportPage} from '@/components/transport-page';
import {transportTopics} from '@/lib/transport';
export const dynamicParams=false;
export function generateStaticParams(){return transportTopics.map(t=>({topic:t.id}));}
async function getTopic(params:Promise<{topic:string}>){const {topic:id}=await params;const topic=transportTopics.find(t=>t.id===id);if(!topic)notFound();return topic;}
export async function generateMetadata({params}:{params:Promise<{topic:string}>}):Promise<Metadata>{const t=await getTopic(params);return {title:`Transportes: ${t.tab} | España en Datos`,description:t.intro};}
export default async function TransportTopicPage({params}:{params:Promise<{topic:string}>}){return <TransportPage topic={await getTopic(params)}/>;}
