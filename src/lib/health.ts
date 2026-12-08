export const healthTopics = [
  {id:'atencion-primaria',tab:'Atención primaria',title:'¿Cuándo acudimos a atención primaria?',panels:['primary-region','primary-age','primary-birthplace'],intro:'Explora quién declara haber consultado a medicina de familia o pediatría en las últimas cuatro semanas. Esta fotografía de 2023 describe el uso, no la disponibilidad de citas ni una serie anual de actividad.'},
  {id:'listas-espera',tab:'Listas de espera',title:'¿Cuánto se espera para recibir atención?',panels:['surgical-wait','surgical-total','consultation-wait'],intro:'Compara la espera para una operación y, en otra vista, para una primera consulta especializada. Son personas aún en lista en la fecha de corte, no predicciones para una nueva cita.'},
  {id:'hospitales-actividad',tab:'Hospitales y actividad',title:'¿Qué actividad tienen nuestros hospitales?',panels:['discharges','consultations','emergencies','stay','regional-hospitals'],intro:'Altas, consultas, urgencias y duración de las estancias cuentan cosas distintas. Consulta su evolución nacional y una fotografía territorial de los hospitales.'},
  {id:'profesionales-recursos',tab:'Profesionales y recursos',title:'¿Con qué profesionales y recursos contamos?',panels:['doctors','nurses','staff','beds','bed-rate','regional-hospitals'],intro:'Sigue la dotación de personal y camas en atención especializada. Los datos no representan a todos los profesionales sanitarios del país ni describen por sí solos la accesibilidad.'},
  {id:'salud-poblacion',tab:'Salud de la población',title:'¿Cómo valoramos nuestra salud?',panels:['health-region','health-age','health-birthplace'],intro:'Cómo describe la población su estado de salud. Compara grupos y territorios en la Encuesta de Salud de España de 2023, manteniendo separados los cruces publicados.'},
  {id:'prevencion',tab:'Prevención',title:'¿Qué prácticas preventivas seguimos?',panels:['flu-region','flu-age','screening-colon','screening-breast'],intro:'Vacunación de gripe, pruebas de sangre oculta en heces y mamografías. Cada medida tiene una población de referencia distinta; no son porcentajes de toda la población.'},
  {id:'salud-mental',tab:'Salud mental',title:'¿Cómo se distribuyen los síntomas depresivos?',panels:['mental-region','mental-age','mental-birthplace'],intro:'La encuesta de 2023 pregunta por síntomas en las últimas dos semanas. Permite comparar su intensidad, pero no sustituye un diagnóstico ni describe todos los problemas de salud mental.'},
] as const;
export type HealthTopic = typeof healthTopics[number];
export const healthHref=(id:string)=>`/sanidad/${id}`;
export function healthFormat(value:number|null,unit:string){
 if(value===null)return 'Sin dato';
 return new Intl.NumberFormat('es-ES',{maximumFractionDigits:unit==='count'?0:2,useGrouping:'always'}).format(value)+(unit==='percent'?' %':unit==='days'?' días':unit==='rate'?' /1.000':'');
}
