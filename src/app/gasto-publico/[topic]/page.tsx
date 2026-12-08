import type {Metadata} from 'next';
import {notFound} from 'next/navigation';
import {FinancePage} from '@/components/finance-page';
import {financeTopics} from '@/lib/public-finance';
export const dynamicParams=false;
export function generateStaticParams(){return financeTopics.map(t=>({topic:t.id}));}
async function getTopic(params:Promise<{topic:string}>){const {topic:id}=await params;const topic=financeTopics.find(t=>t.id===id);if(!topic)notFound();return topic;}
export async function generateMetadata({params}:{params:Promise<{topic:string}>}):Promise<Metadata>{const t=await getTopic(params);return {title:`Gasto público: ${t.tab} | España en Datos`,description:t.intro};}
export default async function PublicFinanceTopic({params}:{params:Promise<{topic:string}>}){return <FinancePage topic={await getTopic(params)}/>;}
