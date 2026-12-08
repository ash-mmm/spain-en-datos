import type {Metadata} from 'next';
import {notFound} from 'next/navigation';
import {SocialProtectionPage} from '@/components/social-protection-page';
import {socialProtectionTopics} from '@/lib/social-protection';
export const dynamicParams=false;
export function generateStaticParams(){return socialProtectionTopics.map(t=>({topic:t.id}));}
async function getTopic(params:Promise<{topic:string}>){const {topic:id}=await params;const topic=socialProtectionTopics.find(t=>t.id===id);if(!topic)notFound();return topic;}
export async function generateMetadata({params}:{params:Promise<{topic:string}>}):Promise<Metadata>{const t=await getTopic(params);return {title:`Protección social: ${t.tab} | España en Datos`,description:t.intro};}
export default async function SocialProtectionTopicPage({params}:{params:Promise<{topic:string}>}){return <SocialProtectionPage topic={await getTopic(params)}/>;}
