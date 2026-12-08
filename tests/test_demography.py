"""Source-coordinate checks, aggregation identities and saved-file integrity."""
import json
import math
import unittest
from itertools import product
from pathlib import Path
from scripts.prepare_demography import ROOT, OUTPUT, source
from scripts.fetch_crime_sources import read_resource


def panel(key):return json.loads((OUTPUT/f'{key}.json').read_text())


class DemographyTests(unittest.TestCase):
    def test_catalogue_checksums(self):
        for c in ['population-catalogue.json','population-administrative-catalogue.json']:
            for r in json.loads((ROOT/'data'/c).read_text())['resources']: read_resource(r)

    def test_direct_px_samples_and_category_members(self):
        # Deterministic samples cover non-default demographic and territorial selections.
        ids=['nationality-groups','nationality-countries','birthplace-groups','birthplace-countries','age-pyramid','age-bands',
             'fertility','external-nationality-in','external-nationality-out','external-origin','external-destination',
             'internal-matrix','internal-matrix-history','acquisitions-nationality','acquisitions-age','acquisitions-mode',
             'residence-documents','residence-authorisations','residence-certificates']
        for key in ids:
            p=panel(key);reader,_=source(p['sources'][0]['id']);period='Fecha' if 'Fecha' in reader.names else 'Periodo'
            for index in [0,len(p['series'])//3,len(p['series'])-1]:
                row=p['series'][index]
                for year in [p['years'][0],p['years'][-1]]:
                    coords={**p['source_selection'],period:p['source_periods'][str(year)]}
                    selected=[next(o for o in a['options'] if o['id']==v) for a,v in zip(p['axes'],row['dimensions'],strict=True)]
                    values=[]
                    for members in product(*(o['members'] for o in selected)):
                        for a,m in zip(p['axes'],members,strict=True):
                            self.assertIn(m,reader.cube.dimensions[a['source_dimension']]);coords[a['source_dimension']]=m['label']
                        values.append(reader.at(coords))
                    expected=None if any(v is None for v in values) else float(sum(values))
                    self.assertEqual(row['values'][p['years'].index(year)],expected,(key,index,year))

    def test_migration_and_natural_balances(self):
        for key in ['external-current','external-history','internal-age','internal-nationality','natural-change']:
            p=panel(key);lookup={tuple(s['dimensions']):s['values'] for s in p['series']}
            for coords,vs in lookup.items():
                if coords[-1]!=2:continue
                incoming=lookup[(*coords[:-1],0)];outgoing=lookup[(*coords[:-1],1)]
                for a,b,v in zip(incoming,outgoing,vs,strict=True):self.assertEqual(v,None if a is None or b is None else a-b,(key,coords))
        for key in ['internal-age','internal-nationality']:
            p=panel(key)
            self.assertTrue(all(v==0 for s in p['series'] if s['dimensions'][0]==0 and s['dimensions'][-1]==2 for v in s['values']))

    def test_merged_sources_and_national_life_expectancy(self):
        for key in ['external-current','external-history','internal-age','internal-nationality','natural-change']:
            p=panel(key)
            for mi,m in enumerate(p['measure_sources']):
                if key.startswith('internal') and mi==2:continue
                reader,_=source(m['source_ids'][0]);period='Periodo'
                row=next(s for s in p['series'] if s['dimensions'][0]==5 and s['dimensions'][-1]==mi)
                coords={k:v for k,v in m['selection'].items() if k in reader.names};coords[period]=str(p['years'][-1])
                for a,v in zip(m['axes'],row['dimensions'][:-1],strict=True): coords[a['source_dimension']]=next(o for o in a['options'] if o['id']==v)['members'][0]['label']
                self.assertEqual(row['values'][-1],float(reader.at(coords)),(key,mi))
        p=panel('life-expectancy');r,_=source('ine-1414')
        for s in p['series']:
            if s['dimensions'][0]!=0:continue
            sex=next(o for o in p['axes'][1]['options'] if o['id']==s['dimensions'][1])['members'][0]['label']
            self.assertEqual(s['values'][-1],float(r.at({'Totales Territoriales':'Total Nacional','Sexo':sex,'Periodo':str(p['years'][-1])})))

    def test_eurostat_exact_coordinates_statuses_and_complete_months(self):
        for key in ['asylum-applicants','asylum-decisions','temporary-protection']:
            p=panel(key);sid=p['sources'][0]['id'];c=json.loads((ROOT/'data/population-administrative-catalogue.json').read_text());r=next(r for r in c['resources'] if r['id']==sid);raw,_=read_resource(r);d=json.loads(raw)
            strides={a:math.prod(d['size'][i+1:]) for i,a in enumerate(d['id'])}
            for row in [p['series'][0],p['series'][len(p['series'])//2],p['series'][-1]]:
                coords=p['source_selection'].copy()
                for a,v in zip(p['axes'],row['dimensions'],strict=True):coords[a['source_dimension']]=next(o for o in a['options'] if o['id']==v)['members'][0]['code']
                for yi,year in enumerate(p['years']):
                    parts=[];flags=set()
                    for t in p['source_periods'][str(year)]:
                        coords['time']=t;offset=sum(d['dimension'][a]['category']['index'][coords[a]]*strides[a] for a in d['id'])
                        parts.append(d['value'].get(str(offset)));flag=d.get('status',{}).get(str(offset))
                        if flag:flags.add(flag)
                    self.assertEqual(row['values'][yi],None if any(v is None for v in parts) else sum(parts))
                    self.assertEqual(row['statuses'][yi],' '.join(sorted(flags)))
            if key=='temporary-protection':self.assertEqual([len(p['source_periods'][str(y)]) for y in p['years']],[10,12,12,12])

    def test_arrivals_provenance_reconciliation_and_partial_closures(self):
        d=json.loads((ROOT/'data/raw/population-administrative/arrivals-transcription/source.json').read_text())
        for year,values in d['values'].items():
            total,sea,land,pen,can,cs,ms,cl,ml=values
            self.assertEqual(total,sea+land);self.assertEqual(sea,pen+can+cs+ms);self.assertEqual(land,cl+ml)
            self.assertEqual(sum(int(year) in r['observation_years'] for r in d['reports']),1)
        self.assertIn('2018-12-27',[r['land_cutoff'] for r in d['reports']]);self.assertIn('2020-12-28',[r['land_cutoff'] for r in d['reports']])
        self.assertEqual(d['values']['2025'][0],36775)
        self.assertEqual(d['values']['2024'][0],64019)
        for key in ['arrivals-routes','arrivals-areas']:
            p=panel(key)
            for s in p['series']:self.assertEqual(s['values'],[d['values'][str(y)][s['dimensions'][0]] for y in p['years']])

if __name__=='__main__':unittest.main()
