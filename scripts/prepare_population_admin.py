"""Offline OPI, Eurostat and explicitly transcribed Interior dashboard exports."""
import argparse
import json
import math
from itertools import product
from scripts.prepare_demography import ROOT, OUTPUT, source, axis, px_panel, demographic_axes, encode, require
from scripts.fetch_crime_sources import read_resource

CATALOGUE = ROOT/'data/population-administrative-catalogue.json'


def residence():
    result=[]
    for key,table,title in [
        ('residence-documents','opi-td_ca_sx_ndad_tipo','Documentación en vigor'),
        ('residence-authorisations','opi-at_ca_sx_ge_ndad_nto','Autorizaciones · edad y nacionalidad'),
        ('residence-certificates','opi-crar_ca_sx_ge_ndad_nto','Certificados y TIE · edad y nacionalidad')]:
        r,_=source(table)
        axes=demographic_axes(r,category=('nationality','Principales países de nacionalidad','Nacionalidad'))
        if key=='residence-documents': axes.append(axis(r,'document','Tipo de documentación','Documento'))
        result.append(px_panel(key,table,title,axes,date='december',note=
            'Personas extranjeras con documentación de residencia en vigor a 31 de diciembre; no documentos concedidos durante el año ni un recuento idéntico a la población residente del INE. '
            'El total nacional incluye territorio no determinado. En 2020 hubo prórrogas de vigencia; la TIE del Acuerdo de Retirada aparece tras el Brexit. '
            'Las vistas detalladas mantienen todas las clases de documento y lugares de nacimiento. No restes estas cifras de la población extranjera para estimar residencia irregular.'))
    return result


TRANSLATIONS={'T':'Ambos sexos','M':'Hombres','F':'Mujeres','UNK':'No consta',
 'TOTAL':'Total','Y_LT14':'Menores de 14 años','Y14-17':'De 14 a 17 años','Y_LT18':'Menores de 18 años',
 'Y18-34':'De 18 a 34 años','Y35-64':'De 35 a 64 años','Y_GE65':'65 y más años',
 'FRST':'Primera solicitud','SSEQ':'Solicitud posterior','POS':'Decisiones positivas (total)',
 'POS_RFG':'Estatuto de refugiado','POS_HUM':'Razones humanitarias','POS_SPROT':'Protección subsidiaria','NEG':'Decisión negativa',
 'EXT_EU27_2020':'Países fuera de la UE27 (2020)','EU27_2020':'UE27 (2020)','STLS':'Apátridas',
 'EXT_EU28':'Países fuera de la UE28','EU28':'UE28'}


def eurostat(key,code,title):
    resource=next(r for r in json.loads(CATALOGUE.read_text())['resources'] if r['id']=='eurostat-'+code)
    raw,manifest=read_resource(resource); data=json.loads(raw)
    dims=data['id']; sizes=data['size']
    cats={d: sorted(data['dimension'][d]['category']['index'],key=data['dimension'][d]['category']['index'].get) for d in dims}
    offsets={d:{v:i for i,v in enumerate(cats[d])} for d in dims}
    strides={d:math.prod(sizes[i+1:]) for i,d in enumerate(dims)}
    def point(coords,field='value'):
        index=sum(offsets[d][coords[d]]*strides[d] for d in dims); values=data.get(field,{})
        return values[index] if isinstance(values,list) else values.get(str(index))
    axes=[]
    for dim,label in [('sex','Sexo'),('age','Edad'),('citizen','Nacionalidad'),('applicant','Solicitud'),('decision','Decisión')]:
        if dim not in dims: continue
        categories=cats[dim]
        preferred='T' if dim=='sex' else 'TOTAL'
        require(preferred in categories, f'No default {dim}')
        opts=[{'id':i,'label':TRANSLATIONS.get(c,data['dimension'][dim]['category']['label'][c]),'members':[{'code':c,'label':data['dimension'][dim]['category']['label'][c]}]} for i,c in enumerate(categories)]
        defaults=[categories.index(preferred)]
        if dim=='decision': defaults=[categories.index(c) for c in ['POS_RFG','POS_SPROT','POS_HUM','NEG']]
        axes.append({'key':'nationality' if dim=='citizen' else dim,'label':label,'source_dimension':dim,'defaults':defaults,'options':opts})
    monthly=code=='migr_asytpfm'
    years=sorted({int(t[:4]) for t in cats['time']})
    periods={y:[t for t in cats['time'] if int(t[:4])==y] for y in years}
    if monthly:
        for y,ps in periods.items(): require(ps==[f'{y}-{m:02}' for m in range(3 if y==2022 else 1,13)],f'Incomplete months {y}')
    base={d:cats[d][0] for d in dims}; require(base['geo']=='ES' and base['unit']=='PER','Unexpected scope')
    series=[]
    for choice in product(*(a['options'] for a in axes)):
        coordinates={**base,**{a['source_dimension']:o['members'][0]['code'] for a,o in zip(axes,choice,strict=True)}}
        values=[]; statuses=[]
        for y in years:
            parts=[point({**coordinates,'time':t}) for t in periods[y]]
            values.append(None if any(v is None for v in parts) else sum(parts))
            statuses.append(' '.join(sorted({s for t in periods[y] if (s:=point({**coordinates,'time':t},'status'))})))
        series.append({'dimensions':[o['id'] for o in choice],'values':values,'statuses':statuses})
    # Do not present countries/categories with no observations in any selected year as available filters.
    for i,a in enumerate(axes):
        used={s['dimensions'][i] for s in series if any(v is not None for v in s['values'])}
        a['options']=[o for o in a['options'] if o['id'] in used]
    allowed=[{o['id'] for o in a['options']} for a in axes]
    series=[s for s in series if all(v in allowed[i] for i,v in enumerate(s['dimensions']))]
    return {'schema_version':1,'id':key,'title':title,'unit':'count','unit_label':'Personas','date_basis':'year','years':years,
        'national_reference':False,'chart':'line','share_axis':None,'axes':axes,'series':series,'breaks':[],
        'source_selection':base,'source_periods':periods,
        'sources':[{'id':resource['id'],**manifest,'label':'Eurostat · '+code,'table_url':f'https://ec.europa.eu/eurostat/databrowser/view/{code}/default/table?lang=en'}],
        'note':('España. Personas con solicitudes de asilo, no expedientes. Primera solicitud y solicitudes posteriores son categorías distintas. ' if key=='asylum-applicants' else
                'España. Decisiones de primera instancia relativas a personas; no incluyen decisiones finales en recurso. No corresponden necesariamente a solicitudes del mismo año: no dividas decisiones por solicitudes para calcular una tasa de aceptación. ' if key=='asylum-decisions' else
                'España. Personas cubiertas por decisiones de concesión de protección temporal, distinta del asilo. Sumamos meses completos de 2023–2025 y marzo–diciembre de 2022 (inicio del mecanismo). No es el número de beneficiarios en vigor al cierre del año. Si falta un mes, el año queda sin dato. ')
              +'Eurostat redondea a múltiplos de cinco; un cero puede representar menos de tres personas. Los tramos menores de 14 y de 18 se solapan y no se suman. Se conservan las marcas de estado de la fuente.'}


def arrivals():
    path=ROOT/'data/raw/population-administrative/arrivals-transcription/source.json'
    resource=next(r for r in json.loads(CATALOGUE.read_text())['resources'] if r['id']=='arrivals-transcription')
    raw,manifest=read_resource(resource); data=json.loads(raw)
    years=sorted(int(y) for y in data['values'])
    for y in years:
        total,sea,land,pen,can,cs,ms,cl,ml=data['values'][str(y)]
        require(total==sea+land and sea==pen+can+cs+ms and land==cl+ml,f'Arrivals do not reconcile: {y}')
    results=[]
    for key,title,indices,chart in [('arrivals-routes','Llegadas registradas · vías',[0,1,2],'line'),('arrivals-areas','Llegadas registradas · zonas',[3,4,5,6,7,8],'bar')]:
        opts=[{'id':i,'label':data['categories'][i],'members':[{'code':str(i),'label':data['categories'][i]}]} for i in indices]
        results.append({'schema_version':1,'id':key,'title':title,'unit':'count','unit_label':'Llegadas registradas','years':years,'date_basis':'report',
            'axes':[{'key':'route','label':'Vía / zona de entrada','options':opts,'defaults':indices[:2]}],
            'series':[{'dimensions':[i],'values':[data['values'][str(y)][i] for y in years]} for i in indices],
            'national_reference':False,'chart':chart,'share_axis':None,'breaks':[],
            'sources':[{'id':'arrivals-transcription',**manifest,'label':'Interior · informes de cierre (transcripción revisada)','table_url':resource['url']}],
            'note':'Llegadas registradas por vía marítima y terrestre; no miden toda la inmigración ni la población en situación irregular. No hay filtros de edad, sexo o nacionalidad en estos informes. '
                   'Cifras provisionales transcritas de los informes oficiales, con página y columna documentadas. El dato terrestre de 2018 cierra el 27 de diciembre y el de 2020 el 28; no son cierres completos de esos años. '
                   '2024 usa la revisión publicada en el informe de 2025. Los totales incluyen las vías y zonas: no los sumes entre sí.',
            'transcription_provenance':data['reports']})
    return results


def prepare():
    return [*residence(),eurostat('asylum-applicants','migr_asyappctza','Solicitudes de asilo'),
      eurostat('asylum-decisions','migr_asydcfsta','Decisiones de primera instancia'),
      eurostat('temporary-protection','migr_asytpfm','Protección temporal concedida'),*arrivals()]


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','check']);args=parser.parse_args()
    for panel in prepare():
        path=OUTPUT/f"{panel['id']}.json";content=encode(panel)
        if args.command=='prepare': path.write_text(content)
        else: require(path.read_text()==content,f'Stale {path}')
        print(panel['id'],len(panel['series']),panel['years'],flush=True)

if __name__=='__main__':main()
