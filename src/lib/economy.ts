export const economyTopics = [
  {id:'pib-crecimiento',tab:'PIB y crecimiento',title:'¿Cuánto produce la economía y cómo crece?',panels:['gdp'],intro:'Compara el tamaño de la economía y su crecimiento real. El selector separa los euros corrientes de los cambios de producción descontando los precios.'},
  {id:'pib-habitante',tab:'PIB por habitante',title:'¿Cuánto se produce por habitante?',panels:['per-capita'],intro:'Una forma de comparar territorios de distinto tamaño. Esta media no describe cómo se reparte la renta ni cuánto cobra una persona.'},
  {id:'precios-inflacion',tab:'Precios e inflación',title:'¿Cómo cambian los precios?',panels:['prices'],intro:'Alimentos, vivienda, transporte… Explora la evolución del IPC y de sus grupos de consumo, con medias de cada año.'},
  {id:'renta-poder-adquisitivo',tab:'Renta y poder adquisitivo',title:'¿Qué ingresos tenemos y cuánto permiten comprar?',panels:['income-household','income-person'],intro:'Consulta la renta media por hogar o, en otra vista, por persona y unidad de consumo. Puedes comparar euros corrientes con euros de 2017 para tener en cuenta la inflación.'},
  {id:'pobreza-desigualdad',tab:'Pobreza y desigualdad',title:'¿Cómo se reparten los ingresos y quién tiene más dificultades?',panels:['arope','poverty','gini','s80','poverty-nationality'],intro:'Pobreza relativa, exclusión social y desigualdad responden a preguntas distintas. Elige una medida para conocer su evolución y su definición.'},
  {id:'sectores-economicos',tab:'Sectores económicos',title:'¿Qué actividades aportan valor a la economía?',panels:['sectors'],intro:'Compara el valor añadido de agricultura, industria, construcción y servicios. Aquí miramos producción; los puestos de trabajo están en Trabajo y Empleo.'},
  {id:'productividad',tab:'Productividad',title:'¿Cómo cambia la producción por hora trabajada?',panels:['productivity'],intro:'La productividad relaciona la producción con el trabajo utilizado. Puedes explorar la medida por hora o por persona ocupada, sin confundirlas con salarios.'},
  {id:'consumo-ahorro',tab:'Consumo y ahorro',title:'¿Cuánto consumen y ahorran los hogares?',panels:['household','saving-rate'],intro:'Sigue la renta disponible, el consumo y el ahorro anual de los hogares y las instituciones que les prestan servicios. Otra vista muestra la tasa de ahorro.'},
  {id:'inversion',tab:'Inversión',title:'¿En qué activos se invierte?',panels:['investment'],intro:'Viviendas, maquinaria, investigación y otros activos que se usan para producir. Explora la inversión del conjunto de la economía.'},
  {id:'empresas',tab:'Empresas',title:'¿Cuántas empresas hay y cuántas nacen o desaparecen?',panels:['business','births','deaths','survival'],intro:'Consulta empresas activas por territorio, actividad y tamaño. Los nacimientos y las muertes empresariales se presentan como fotografías separadas de 2023.'},
  {id:'comercio-exterior',tab:'Comercio exterior',title:'¿Qué compramos y vendemos al exterior?',panels:['trade-goods','trade-regions','trade-partners','trade-products','trade-accounts'],intro:'Explora exportaciones, importaciones y saldo. Separamos los bienes registrados en Aduanas de los bienes y servicios de la contabilidad nacional.'},
] as const;
export type EconomyTopic = typeof economyTopics[number];
export const economyHref = (id:string) => `/economia/${id}`;
export function economyFormat(value:number|null,unit:string) {
  if(value===null)return 'Sin dato';
  const suffix=unit==='million'?' M€':['euros','real'].includes(unit)?' €':['percent','growth','inflation'].includes(unit)?' %':'';
  return new Intl.NumberFormat('es-ES',{maximumFractionDigits:unit==='count'?0:2,useGrouping:'always'}).format(value)+suffix;
}
