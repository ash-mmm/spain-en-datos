import type { PlottedSeries } from "./annual-chart";

export type CrimeTopic = {
  id: string; tab: string; title: string; introduction: string; context: string;
  police: string[]; court: string[]; policeDefault: string; courtDefault: string;
};

export const crimeTopics: CrimeTopic[] = [
  {
    id: "panorama", tab: "Panorama", title: "¿Cómo ha cambiado la criminalidad registrada?",
    introduction: "Mira cómo cambian los delitos registrados desde 2017. Compara territorios, explora los grandes grupos y consulta qué cuenta cada fuente.",
    context: "El total incluye delitos muy distintos: no mide su gravedad. Los grandes grupos contienen subcategorías; cada línea se muestra por separado, sin sumarlas.",
    police: ["TOTAL", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"],
    court: ["A", "1", "3", "6", "7", "8", "12", "13", "17", "18", "19", "20", "22", "R"], policeDefault: "TOTAL", courtDefault: "A",
  },
  {
    id: "hurtos-robos", tab: "Hurtos y robos", title: "¿Cómo han evolucionado los hurtos y los robos?",
    introduction: "Explora los hurtos, los robos con fuerza o violencia y la sustracción de vehículos. Puedes comparar varios tipos y territorios.",
    context: "Hurto y robo son categorías distintas. El robo con fuerza y el robo con violencia o intimidación se muestran por separado. Las subcategorías de viviendas y establecimientos están dentro de los totales de robo. Algunas subcategorías de establecimientos y vía pública incorporan los datos de Mossos desde 2020; el cambio afecta también a España.",
    police: ["5.1", "5.2", "5.2.1", "5.2.2", "5.2.3", "5.3", "5.3.1", "5.3.2", "5.3.3", "5.4"],
    court: ["13.1", "13.2", "13.2.1", "13.2.2", "13.4"], policeDefault: "5.1", courtDefault: "13.1",
  },
  {
    id: "violencia-sexual", tab: "Violencia sexual", title: "¿Cómo han cambiado los delitos sexuales registrados?",
    introduction: "Consulta la evolución de los delitos sexuales registrados y los desgloses disponibles sobre victimización, investigaciones y condenas.",
    context: "Interior distingue agresiones con y sin penetración, además de otras categorías. Su serie histórica incorpora los anteriores abusos sexuales en las categorías correspondientes; conservamos esa clasificación publicada. Las reformas legales y la disposición a denunciar pueden afectar la comparación. Las tablas judiciales seleccionadas solo ofrecen el grupo conjunto de delitos sexuales: no permiten desglosar aquí violaciones ni la edad de la víctima. La edad del INE corresponde a la persona condenada adulta.",
    police: ["3", "3.1", "3.2", "3.3", "3.4", "3.5"], court: ["8"], policeDefault: "3", courtDefault: "8",
  },
  {
    id: "homicidios", tab: "Homicidios", title: "¿Cómo han evolucionado los homicidios y asesinatos?",
    introduction: "Empieza por los homicidios dolosos y asesinatos consumados. Consulta después las otras categorías, sin confundir sus alcances.",
    context: "La serie inicial cuenta hechos consumados. La categoría policial más amplia no se limita a ellos; ninguna de estas líneas equivale automáticamente a personas fallecidas. El INE diferencia homicidio, asesinato y homicidio por imprudencia, pero estas tablas no filtran el grado de comisión. Sus cifras judiciales no son equivalentes a la serie policial de hechos consumados.",
    police: ["1.1.1", "1.1"], court: ["1", "1.1", "1.2", "1.3"], policeDefault: "1.1.1", courtDefault: "1.1",
  },
  {
    id: "lesiones", tab: "Lesiones", title: "¿Cómo han cambiado las lesiones registradas?",
    introduction: "Compara los hechos registrados como lesiones y los desgloses de edad y sexo que ofrecen las fuentes.",
    context: "La categoría reúne diferentes delitos de lesiones. No equivale a todas las atenciones médicas por lesiones ni permite deducir por sí sola su gravedad. En victimización, la edad y el sexo describen a la víctima; en investigaciones y condenas describen a las personas investigadas o condenadas.",
    police: ["1.2"], court: ["3"], policeDefault: "1.2", courtDefault: "3",
  },
  {
    id: "estafas", tab: "Estafas", title: "¿Cómo han evolucionado las estafas?",
    introduction: "Sigue las estafas registradas y su componente informático. Elige territorios o cambia la fuente para explorar otros desgloses.",
    context: "Las estafas informáticas forman parte del total de estafas: no sumamos ambas líneas. Esta subcategoría tampoco representa toda la ciberdelincuencia. Las tablas judiciales seleccionadas muestran estafas en conjunto, sin identificar cuáles fueron informáticas. Las notas policiales señalan una cobertura específica de estafas informáticas desde 2015.",
    police: ["5.5", "5.5.1"], court: ["13.6.1"], policeDefault: "5.5", courtDefault: "13.6.1",
  },
  {
    id: "drogas", tab: "Drogas", title: "¿Cómo ha cambiado el tráfico de drogas registrado?",
    introduction: "Explora los hechos e investigaciones policiales relacionados con el tráfico de drogas y consulta por separado el contexto judicial disponible.",
    context: "Los registros de tráfico de drogas reflejan hechos conocidos y actividad policial, no cuántas personas consumen drogas. El INE ofrece aquí delitos contra la salud pública, una categoría más amplia que el tráfico de drogas. La mostramos con su propio nombre, sin equiparar ambos recuentos.",
    police: ["6.1"], court: ["17.3"], policeDefault: "6.1", courtDefault: "17.3",
  },
  {
    id: "otros-delitos", tab: "Otros delitos", title: "¿Qué ocurre con otros tipos de delito?",
    introduction: "Consulta delitos contra la seguridad vial, daños, orden público y otras categorías. Elige el tipo que te interese.",
    context: "La vista inicial muestra delitos contra la seguridad vial, no multas administrativas ni accidentes. Las clasificaciones policial y judicial son distintas: al cambiar de fuente verás las opciones que realmente publica cada una. Las categorías sobre violencia familiar no sustituyen un análisis específico de violencia de género.",
    police: ["6.2", "1.3", "1.4", "2", "2.1", "2.2", "4", "5.6", "5.7", "5.8", "5.9", "6.3", "7", "8", "9", "10", "11", "12"],
    court: ["17.4", "1.4", "6", "6.2", "6.9", "7", "7.1", "7.2", "7.3", "12", "12.3", "12.3.1", "12.3.2", "12.3.3", "12.99", "13.5", "13.6.2", "13.6.3", "13.9", "13.14", "13.99", "17.99", "18", "18.2", "18.2.1", "18.2.2", "18.2.3", "18.2.4", "18.99", "19", "19.3", "19.99", "20", "20.5", "20.5.1", "20.5.2", "20.8", "20.99", "22", "22.2", "22.2.1", "22.2.2", "22.99", "R"], policeDefault: "6.2", courtDefault: "17.4",
  },
];

export function crimeHref(id: string) {
  return id === "panorama" ? "/seguridad-crimen" : `/seguridad-crimen/${id}`;
}

export function offencePrefix(label: string) {
  return label.startsWith("TOTAL ") ? "TOTAL" : label.match(/^(\d+(?:\.\d+)*|A|R)/)?.[0] ?? "";
}

export type CrimeOption = { id: number; code: string | null; label: string };
export type CrimeAxis = { key: string; source_name: string; options: CrimeOption[]; defaultId?: number };
export type CrimeSource = { table_url: string; source_url: string; retrieved_at: string; sha256: string };
export type PreparedCrime = {
  schema_version: number; id: string; years: number[]; source: CrimeSource; axes: CrimeAxis[];
  series: { key: number[]; values: (number | null)[]; domestic_values?: (number | null)[] }[];
};
export type CrimePopulation = {
  years: number[]; source: CrimeSource;
  territories: { code: string | null; values: (number | null)[] }[];
};
export type CrimeDemographicPopulation = {
  schema_version: number; years: number[]; sources: Record<string, CrimeSource>;
  groups: Record<string, { id: number; code: string | null; label: string; values: (number | null)[] }[]>;
};
export type CrimePanel = {
  id: string; title: string; description: string; source: CrimeSource; years: number[];
  axes: (CrimeAxis & { defaultId: number })[];
  series: { id: string; key: number[]; values: (number | null)[]; rates?: (number | null)[] }[];
  hasRates: boolean; nationalReference: boolean; note: string;
  rateLabel: string; rateHelp: string;
};
export type CrimeSelection = { unit: "count" | "per100000"; filters: Record<string, number[]> };
export function initialCrimeSelection(): CrimeSelection { return { unit: "count", filters: {} }; }
export type CrimeAction = { type: "reset" } | { type: "unit"; unit: CrimeSelection["unit"] }
  | { type: "filter"; axis: string; values: number[] };
export function crimeReducer(state: CrimeSelection, action: CrimeAction): CrimeSelection {
  if (action.type === "reset") return initialCrimeSelection();
  if (action.type === "unit") return { ...state, unit: action.unit };
  return { ...state, filters: { ...state.filters, [action.axis]: action.values } };
}

const panels: Record<string, { title: string; description: string; note: string }> = {
  "interior-01001": {
    title: "Delitos registrados", description: "Hechos conocidos por la policía, por denuncia o por su propia actividad.",
    note: "España suma los hechos localizados en las 17 comunidades, Ceuta y Melilla. Excluimos los localizados en el extranjero y los de ubicación desconocida tanto en cantidades como en tasas. El total nacional publicado, que los incluye, se conserva en los datos de origen. No hay desgloses de edad, sexo o nacionalidad de autores en esta tabla.",
  },
  "interior-04001": {
    title: "Victimizaciones", description: "Hechos que afectan a víctimas: una persona puede aparecer varias veces. Edad y sexo se refieren a las víctimas.",
    note: "España suma las victimizaciones localizadas en las comunidades y ciudades autónomas. La incorporación de Ertzaintza en 2019 y Mossos en 2020 afecta a la comparación histórica y al total español; hay una excepción de cobertura para estafas informáticas. Un valor registrado como cero antes de la incorporación no demuestra ausencia de víctimas. No hay filtro de nacionalidad en esta tabla.",
  },
  "interior-03009": {
    title: "Detenciones e investigados", description: "Registros de detenciones e investigaciones policiales, no condenas ni personas únicas.",
    note: "España y País Vasco no se ofrecen en esta vista: las notas oficiales discrepan entre 2024 y 2025 sobre la incorporación de investigaciones de Ertzaintza. No hay referencia española mientras se aclara. Puedes explorar las demás regiones; por defecto se muestra Canarias. Mossos se incorpora en 2020, lo que afecta a Cataluña. No hay nacionalidad en esta tabla.",
  },
  "ine-25998": { title: "Delitos con condena firme · sexo", description: "Delitos asociados a condenas de adultos, por sexo de la persona condenada. Ámbito nacional.", note: "Esta vista permite elegir sexo, pero no combinarlo con edad, nacionalidad o territorio." },
  "ine-26013": { title: "Delitos con condena firme · edad", description: "Delitos asociados a condenas de adultos, por edad de la persona condenada. Ámbito nacional.", note: "Esta vista permite elegir edad, pero no combinarla con sexo, nacionalidad o territorio. No incluye condenas de menores." },
  "ine-26014": { title: "Delitos con condena firme · nacionalidad", description: "Delitos asociados a condenas de adultos, según el grupo de nacionalidad de la persona condenada. Ámbito nacional.", note: "Nacionalidad no significa lugar de nacimiento ni situación migratoria. Las categorías UE28 y UE27 se mantienen separadas. No se pueden combinar con edad, sexo o territorio. En tasas, falta 2020 para los grupos de la UE: las fuentes cambian de clasificación en fechas distintas. Asia y Europa fuera de la UE solo tienen recuentos mientras se verifica la clasificación de Turquía; al elegir tasas aparecen sin dato." },
};

function ensure(value: unknown, message: string): asserts value {
  if (!value) throw new Error(message);
}

export function buildCrimePanel(prepared: PreparedCrime, population: CrimePopulation, topic: CrimeTopic, demographics?: CrimeDemographicPopulation): CrimePanel {
  const info = panels[prepared.id];
  ensure(info && prepared.schema_version === 1, "Unsupported crime source");
  ensure(JSON.stringify(prepared.years) === JSON.stringify(population.years), "Crime/population year mismatch");
  const police = prepared.id.startsWith("interior");
  const investigations = prepared.id === "interior-03009";
  const demographicAxis = !police ? prepared.axes.find((a) => a.key !== "offence") : undefined;
  if (demographics) {
    ensure(demographics.schema_version === 1 && JSON.stringify(demographics.years) === JSON.stringify(prepared.years), "Demographic population year/schema mismatch");
  }
  const demographicGroups = demographicAxis && demographics ? demographics.groups[demographicAxis.key] : undefined;
  if (demographics && demographicAxis) {
    ensure(demographicGroups?.length === demographicAxis.options.length, "Missing demographic population groups");
    ensure(new Set(demographicGroups.map((g) => g.id)).size === demographicGroups.length, "Duplicate demographic population group");
    ensure(demographicAxis.options.every((o) => demographicGroups.some((g) => g.id === o.id && g.label === o.label && g.code === o.code)), "Demographic category mismatch");
  }
  const hasRates = prepared.id === "interior-01001" || !!demographicGroups;
  const wanted = police ? topic.police : topic.court;
  const defaultOffence = police ? topic.policeDefault : topic.courtDefault;
  const axes = prepared.axes.map((axis) => {
    const options = axis.options.filter((option) => {
      if (axis.key === "offence") return wanted.includes(offencePrefix(option.label));
      if (axis.key === "territory") return /^CA(0\d|1\d)$/.test(option.code ?? "") && (!investigations || !["CA00", "CA16"].includes(option.code!));
      return true;
    });
    const chosen = axis.key === "offence" ? options.find((o) => offencePrefix(o.label) === defaultOffence)
      : axis.key === "territory" ? options.find((o) => o.code === (investigations ? "CA05" : "CA00"))
      : options.find((o) => /^(Total|TOTAL|Ambos sexos)/.test(o.label));
    ensure(chosen, `Missing default for ${axis.key}`);
    return { ...axis, options, defaultId: chosen.id };
  });
  const offenceAxis = axes.find((a) => a.key === "offence")!;
  ensure(wanted.every((prefix) => offenceAxis.options.some((o) => offencePrefix(o.label) === prefix)), "Missing approved offence category");
  const territoryIndex = axes.findIndex((a) => a.key === "territory");
  const populationByCode = new Map(population.territories.map((r) => [r.code, r.values]));
  const ids = new Set<string>();
  const series = prepared.series.filter((row) => axes.every((axis, i) => axis.options.some((o) => o.id === row.key[i]))).map((row) => {
    ensure(row.key.length === axes.length && row.values.length === prepared.years.length, "Invalid observation grid");
    const id = `${prepared.id}/${row.key.join("/")}`;
    ensure(!ids.has(id), "Duplicate series"); ids.add(id);
    const territory = territoryIndex < 0 ? null : axes[territoryIndex].options.find((o) => o.id === row.key[territoryIndex])!;
    const values = territory?.code === "CA00" ? row.domestic_values : row.values;
    ensure(values && values.length === prepared.years.length && values.every((v) => v === null || (Number.isFinite(v) && v >= 0)), "Invalid/missing domestic observations");
    const denominators = demographicGroups && demographicAxis
      ? demographicGroups.find((g) => g.id === row.key[axes.findIndex((a) => a.key === demographicAxis.key)])?.values
      : hasRates ? populationByCode.get(territory!.code) : null;
    if (hasRates) ensure(denominators?.length === values.length, "Missing population series");
    const rates = denominators ? values.map((v, i) => {
      const denominator = denominators[i];
      ensure(denominator === null || (Number.isFinite(denominator) && denominator > 0), "Invalid population");
      return v === null || denominator === null ? null : v * 100000 / denominator;
    }) : undefined;
    return { id, key: row.key, values, ...(rates ? { rates } : {}) };
  });
  ensure(series.length === axes.reduce((size, a) => size * a.options.length, 1), "Incomplete filtered grid");
  return { id: prepared.id, ...info, source: prepared.source, years: prepared.years, axes, series,
    hasRates, nationalReference: police && !investigations,
    rateLabel: police ? "Por 100.000 habitantes" : "Por 100.000 residentes del grupo (18+)",
    rateHelp: police ? "La tasa usa la población residente a 1 de enero de cada año. Cambiar de unidad mantiene tus filtros."
      : "Dividimos los delitos asociados a condenas de adultos por los residentes del mismo grupo a 1 de enero de ese año y multiplicamos por 100.000. Usamos población de 18 años o más; al filtrar edad, solo ese intervalo. Son delitos, no personas únicas ni el porcentaje de personas que delinquen. El registro judicial no está limitado aquí a residentes, por lo que ambas poblaciones pueden diferir. Estas tasas no están ajustadas por edad o sexo: la composición de cada grupo influye en la comparación. Cambiar de unidad mantiene tus filtros." };
}

export function crimeValue(value: number | null, unit: CrimeSelection["unit"]) {
  return value === null ? "Sin dato" : new Intl.NumberFormat("es-ES", {
    maximumFractionDigits: unit === "count" ? 0 : 2, useGrouping: "always",
  }).format(value);
}

export function selectCrimeSeries(panel: CrimePanel, selection: CrimeSelection): { total: number; series: PlottedSeries[] } {
  ensure(selection.unit === "count" || (selection.unit === "per100000" && panel.hasRates), "Unavailable unit");
  ensure(Object.keys(selection.filters).every((key) => panel.axes.some((a) => a.key === key)), "Unavailable filter");
  const chosen = panel.axes.map((axis) => {
    const list = selection.filters[axis.key]?.length ? [...new Set(selection.filters[axis.key])] : [axis.defaultId];
    ensure(list.every((id) => axis.options.some((o) => o.id === id)), "Unavailable category");
    const national = axis.options.find((o) => o.code === "CA00");
    if (axis.key === "territory" && panel.nationalReference && national && !list.includes(national.id)) list.push(national.id);
    return new Set(list);
  });
  const selected = panel.series.filter((row) => row.key.every((id, i) => chosen[i].has(id)));
  // Never silently omit series or create thousands of SVG nodes.
  if (selected.length > 60) return { total: selected.length, series: [] };
  const series = selected.map((row) => {
    const categories = row.key.map((id, i) => panel.axes[i].options.find((o) => o.id === id)!);
    const isReference = panel.nationalReference && categories.some((o) => o.code === "CA00");
    let hash = 2166136261;
    for (const char of row.id) hash = Math.imul(hash ^ char.charCodeAt(0), 16777619) >>> 0;
    return { id: row.id, label: categories.map((o) => o.code === "CA00" ? "España (hechos localizados)" : o.label.trim()).join(" · "),
      isReference, values: selection.unit === "count" ? row.values : row.rates!,
      style: { color: `hsl(${hash % 360} 78% 33%)`, marker: hash % 3, dash: isReference ? "9 5" : hash % 2 ? "3 3" : undefined } };
  }).sort((a, b) => Number(b.isReference) - Number(a.isReference) || a.id.localeCompare(b.id));
  return { total: series.length, series };
}
