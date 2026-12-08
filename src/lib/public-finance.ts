import type { ChartUnit, PlottedSeries } from './annual-chart';

export const financeTopics = [
  {id:'destino-gasto',tab:'Destino del gasto',title:'¿En qué se gasta el dinero público?',panels:['destination'],intro:'Sanidad, educación, protección social… Elige una finalidad y mira cómo cambia el gasto con los años.'},
  {id:'tipo-gasto-inversion',tab:'Tipo de gasto e inversión',title:'¿Qué se paga y cuánto se invierte?',panels:['economic'],intro:'Personal, prestaciones, compras e inversión. Son distintas maneras de describir el gasto, además del servicio al que se destina.'},
  {id:'ingresos-publicos',tab:'Ingresos públicos',title:'¿De dónde viene el dinero público?',panels:['revenue'],intro:'Explora los impuestos, las cotizaciones y los demás ingresos de las administraciones. Aquí se registran cuando se generan, no necesariamente cuando se cobran.'},
  {id:'recaudacion-tributaria',tab:'Recaudación tributaria',title:'¿Cuánto se recauda en impuestos?',panels:['tax'],intro:'Compara la recaudación de IRPF, IVA, Sociedades y otros impuestos gestionados por la Agencia Tributaria.'},
  {id:'presupuesto-ejecucion',tab:'Presupuesto y ejecución',title:'¿Cuánto se autoriza a gastar y cuánto se ejecuta?',panels:['budget'],intro:'Sigue el presupuesto del Estado desde los créditos iniciales hasta las obligaciones reconocidas y los pagos. Cada fase cuenta algo diferente.'},
  {id:'deficit-superavit',tab:'Déficit y superávit',title:'¿Los ingresos cubren el gasto público?',panels:['balance'],intro:'Un saldo negativo es déficit; uno positivo, superávit. Mira también el saldo primario, que excluye los intereses pagados.'},
  {id:'deuda-intereses',tab:'Deuda e intereses',title:'¿Cuánta deuda hay y cuánto cuestan sus intereses?',panels:['debt','interest'],intro:'Consulta por separado la deuda pendiente al cerrar cada año y los intereses que se reconocen durante ese año.'},
  {id:'comunidades-autonomas',tab:'Comunidades autónomas',title:'¿Cómo cambian las cuentas de las comunidades?',panels:['regions'],intro:'Explora los ingresos y gastos de cada administración autonómica. Su población, competencias y financiación importan al comparar importes.'},
  {id:'pensiones-seguridad-social',tab:'Pensiones y Seguridad Social',title:'¿Cuánto se destina a las pensiones y la Seguridad Social?',panels:['pensions','social-budget'],intro:'Consulta el gasto reconocido en pensiones contributivas y, en otra vista, el presupuesto no financiero del sistema de la Seguridad Social.'},
] as const;
export type FinanceTopic = typeof financeTopics[number];
export const financeHref = (id: string) => `/gasto-publico/${id}`;
export type FinanceUnit = {key:string;label:string;chart_unit:ChartUnit};
export type FinanceAxis = {key:string;label:string;defaults:number[];options:{id:number;code:string;label:string}[]};
export type FinanceSource = {id:string;url:string;retrieved_at:string;sha256:string};
export type FinancePanel = {
  id:string; title:string; note:string; years:number[]; axes:FinanceAxis[]; units:FinanceUnit[];
  default_unit:string; bars:boolean; reference:{axis:string;id:number;label:string}|null;
  sources:FinanceSource[];
  series:{dimensions:number[];values:Record<string,(number|null)[]>}[];
};
export type PreparedFinance = FinancePanel & {schema_version:number};
export type FinanceSelection = Record<string,number[]>;
export function buildFinancePanel(data:PreparedFinance):FinancePanel {
  if(data.schema_version!==1 || !data.years.length || new Set(data.years).size!==data.years.length || data.years.some((y,i)=>i>0 && y<=data.years[i-1])) throw new Error('Invalid finance schema/years');
  if(!data.units.some(u=>u.key===data.default_unit) || new Set(data.units.map(u=>u.key)).size!==data.units.length) throw new Error('Invalid finance units');
  for(const a of data.axes) if(!a.defaults.length || new Set(a.options.map(o=>o.id)).size!==a.options.length || a.defaults.some(id=>!a.options.some(o=>o.id===id))) throw new Error('Invalid finance defaults');
  const seen=new Set<string>();
  const series=data.series.map(s=>{
    const id=s.dimensions.join('/');
    if(seen.has(id) || s.dimensions.length!==data.axes.length || s.dimensions.some((id,i)=>!data.axes[i].options.some(o=>o.id===id))) throw new Error('Duplicate/invalid finance combination');
    seen.add(id);
    for(const u of data.units) if(!s.values[u.key] || s.values[u.key].length!==data.years.length || s.values[u.key].some(v=>v!==null&&!Number.isFinite(v))) throw new Error('Invalid finance observations');
    return {dimensions:s.dimensions,values:s.values};
  });
  if(seen.size!==data.axes.reduce((n,a)=>n*a.options.length,1)) throw new Error('Incomplete finance grid');
  if(data.reference && !data.axes.find(a=>a.key===data.reference!.axis)?.options.some(o=>o.id===data.reference!.id)) throw new Error('Invalid finance reference');
  // Do not send cell-level provenance and original workbook metadata to the browser.
  return {id:data.id,title:data.title,note:data.note,years:data.years,axes:data.axes,units:data.units,
    default_unit:data.default_unit,bars:data.bars,reference:data.reference,
    sources:data.sources.map(s=>({id:s.id,url:s.url,retrieved_at:s.retrieved_at,sha256:s.sha256})),series};
}
export function financeDefaults(panel:FinancePanel):FinanceSelection {
  return Object.fromEntries(panel.axes.map(a=>[a.key,[...a.defaults]]));
}
export function financeSeries(panel:FinancePanel,selection:FinanceSelection,unit:string):{series:PlottedSeries[];total:number} {
  if(!panel.units.some(u=>u.key===unit)) throw new Error('Unsupported finance unit');
  if(Object.keys(selection).some(k=>!panel.axes.some(a=>a.key===k))) throw new Error('Unsupported finance filter');
  const choices=panel.axes.map(a=>{
    const values=new Set(selection[a.key]?.length?selection[a.key]:a.defaults);
    if([...values].some(id=>!a.options.some(o=>o.id===id))) throw new Error('Unknown finance selection');
    if(panel.reference?.axis===a.key) values.add(panel.reference.id);
    return values;
  });
  const total=choices.reduce((n,c)=>n*c.size,1);
  if(total>60) return {series:[],total};
  const refAxis=panel.axes.findIndex(a=>a.key===panel.reference?.axis);
  const colors=['#006b64','#b3293c','#235bc4','#a54600','#813bb2','#067892','#986000','#b12580','#386d15','#343f88','#9a3b30','#006052'];
  const series=panel.series.flatMap((s,index)=>{
    if(!s.dimensions.every((id,i)=>choices[i].has(id))) return [];
    const isReference=refAxis>=0&&s.dimensions[refAxis]===panel.reference!.id;
    return [{id:s.dimensions.join('/'),label:s.dimensions.map((id,i)=>panel.axes[i].options.find(o=>o.id===id)!.label).join(' · '),
      values:s.values[unit],isReference,style:{color:colors[index%colors.length],marker:Math.floor(index/colors.length)%3,
      dash:isReference?'9 5':[undefined,'3 4','12 4','12 4 3 4'][Math.floor(index/36)%4]}}];
  });
  return {series,total};
}
export function financeFormat(value:number|null,unit:string) {
  return value===null?'Sin dato':new Intl.NumberFormat('es-ES',{maximumFractionDigits:unit==='million'?6:2,useGrouping:'always'}).format(value)+(unit==='million'?' M€':unit==='per-resident'?' €/residente':' %');
}

/** A shared zero for signed categorical bars; missing observations have no bar. */
export function financeBars(values:(number|null)[]) {
  const floor=Math.min(0,...values.filter(v=>v!==null));
  const ceiling=Math.max(0,...values.filter(v=>v!==null));
  const span=ceiling-floor||1;
  return {zero:floor===0?0:-floor/span*100,positions:values.map(v=>({
    left:(Math.min(v??0,0)-floor)/span*100,width:Math.abs(v??0)/span*100,
  }))};
}
