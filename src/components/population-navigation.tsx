import Link from 'next/link';
import { populationTopics } from '@/lib/population-topics';
export function PopulationNavigation({current}:{current:string}) {
  return <nav className="employment-navigation" aria-label="Población e inmigración">
    {populationTopics.map(t => <Link key={t.slug} href={`/poblacion-inmigracion/${t.slug}`} prefetch={false} aria-current={current===t.slug?'page':undefined}>{t.label}</Link>)}
  </nav>;
}
