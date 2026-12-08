import type {Metadata} from 'next';
import {notFound} from 'next/navigation';
import {HealthPage} from '@/components/health-page';
import {healthTopics} from '@/lib/health';
export const dynamicParams=false;
export function generateStaticParams(){return healthTopics.map(t=>({topic:t.id}));}
async function getTopic(params:Promise<{topic:string}>){const {topic:id}=await params;const topic=healthTopics.find(t=>t.id===id);if(!topic)notFound();return topic;}
export async function generateMetadata({params}:{params:Promise<{topic:string}>}):Promise<Metadata>{const t=await getTopic(params);return {title:`Sanidad y salud: ${t.tab} | España en Datos`,description:t.intro};}
export default async function HealthTopicPage({params}:{params:Promise<{topic:string}>}){return <HealthPage topic={await getTopic(params)}/>;}
