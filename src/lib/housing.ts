import type { ChartUnit, PlottedSeries } from "./annual-chart";

export const housingTopics = [
  { id: "panorama", tab: "Panorama", title: "¿Cómo está cambiando la vivienda?", panels: ["construction", "purchase-index", "rent-index", "tenure"],
    introduction: "Cuántas viviendas se construyen, cómo cambian los precios y cómo vivimos. Empieza por una vista general o entra en el tema que te interese.",
    context: "Las fuentes miden cosas distintas y no llegan todas al mismo año. Cada indicador conserva su unidad, cobertura y fecha. Los índices muestran cambios de precio, no importes en euros." },
  { id: "construccion", tab: "Construcción", title: "¿Cuántas viviendas se construyen?", panels: ["construction"],
    introduction: "Sigue las viviendas libres que se empiezan y las que se terminan. Compara tu comunidad con España sin confundir las dos fases.",
    context: "Usamos los resultados anuales publicados por el Ministerio. Una vivienda iniciada puede terminarse en otro año. La vivienda protegida tiene estadísticas administrativas diferentes, que encontrarás en su propia pestaña. No sumamos ambos indicadores como si midieran lo mismo." },
  { id: "vivienda-protegida", tab: "Vivienda protegida", title: "¿Cuánta vivienda protegida se promueve?", panels: ["qualifications", "protected-tenure", "protected-promoter", "protected-type"],
    introduction: "Explora las calificaciones de vivienda protegida, su uso previsto y quién la promueve. Son datos de nuevas promociones, no un inventario de todas las viviendas protegidas que existen.",
    context: "Una calificación provisional y una definitiva son actos administrativos diferentes. No contamos rehabilitación ni calculamos el parque público actual. En 2024 Canarias carece de datos anuales: también dejamos un hueco en España para evitar comparar su total incompleto. Conservamos los valores publicados en los archivos de preparación. El desglose definitivo por tipo de protección queda fuera porque algunos totales mensuales y anuales discrepan." },
  { id: "precios-compra", tab: "Precios de compra", title: "¿Cómo cambia el precio de comprar una vivienda?", panels: ["purchase-index", "appraisal"],
    introduction: "Compara la evolución de los precios de compra y consulta, por separado, el valor de las tasaciones por metro cuadrado.",
    context: "El IPV del INE recoge la evolución de precios de vivienda nueva y usada adquirida por los hogares. Su base 2025 = 100 no significa que las comunidades tengan los mismos precios. Las tasaciones son valoraciones, no precios de venta. Para estas mostramos el cuarto trimestre de cada año, sin calcular una media anual. Todos los importes son nominales, sin descontar inflación." },
  { id: "alquileres", tab: "Alquileres", title: "¿Cuánto cuesta alquilar y cómo cambia?", panels: ["rent-monthly", "rent-m2", "rent-index"],
    introduction: "Consulta las rentas declaradas en tu comunidad o sigue su evolución con el índice de alquiler. Son dos maneras distintas de mirar el mercado.",
    context: "La mediana divide los alquileres observados en dos mitades: la mitad paga menos y la mitad más. SERPAVI utiliza registros fiscales de los alquileres elegibles de arrendadores personas físicas; no cubre todo el mercado ni equivale a precios de anuncios. Sus exclusiones y mínimos de observaciones se detallan en la metodología. No calculamos una mediana de España promediando comunidades. El IPVA es otro indicador: su referencia nacional excluye Navarra y País Vasco." },
  { id: "propiedad-alquiler", tab: "Propiedad y alquiler", title: "¿Cuántos hogares viven en propiedad o de alquiler?", panels: ["tenure"],
    introduction: "¿Propiedad con hipoteca, sin hipoteca, alquiler o cesión? Mira cómo se reparte la vivienda habitual de los hogares y cómo cambia con los años.",
    context: "La Encuesta de Condiciones de Vida describe hogares y su vivienda principal. No cuenta cuántas propiedades tiene cada persona ni la concentración de grandes propietarios. Propiedad es el total de las dos categorías con y sin hipoteca. Las cifras regionales son estimaciones de encuesta: pequeñas diferencias no demuestran por sí solas un cambio significativo." },
  { id: "acceso-esfuerzo", tab: "Acceso y esfuerzo", title: "¿Qué dificultad supone pagar la vivienda?", panels: ["overburden"],
    introduction: "Una forma de medir la presión de la vivienda es observar cuántas personas viven en hogares que dedican más del 40 % de su renta disponible a sus costes.",
    context: "Eurostat llama a esto sobrecarga del coste de la vivienda. La definición descuenta las ayudas a la vivienda tanto de costes como de renta. Es una medida de personas, no del precio de una vivienda ni de la cuota de una hipoteca concreta. Esta tabla nacional permite comparar regímenes de tenencia; no permite cruces por comunidad, edad, sexo o nacionalidad. Es una estimación de encuesta y no explica por sí sola las causas del esfuerzo." },
  { id: "compraventas-hipotecas", tab: "Compraventas e hipotecas", title: "¿Cuántas viviendas se compran y cómo se financian?", panels: ["sales", "mortgages", "mortgage-amount"],
    introduction: "Explora las compraventas registradas, las hipotecas de vivienda y su importe medio. Cada operación tiene su propio calendario y significado.",
    context: "Son estadísticas de inscripciones registrales, que pueden producirse después de la operación. Nueva/usada y libre/protegida son dos desgloses separados de las compraventas, no filtros combinables entre sí. Las hipotecas incluyen solo viviendas. El importe medio se calcula con capital y número del mismo territorio y año; no es el precio de compra ni el pago mensual. No dividimos hipotecas entre compraventas como si fueran las mismas operaciones." },
  { id: "parque-uso", tab: "Parque y uso", title: "¿Cuántas viviendas hay y cómo se utilizan?", panels: ["stock", "vacancy"],
    introduction: "Consulta la estimación anual del parque de viviendas y, por separado, la foto del uso de las viviendas que ofrece el Censo de 2021.",
    context: "Las viviendas no principales no son necesariamente viviendas vacías. La estimación del parque ofrece Ceuta y Melilla juntas. El censo utiliza consumo eléctrico de 2020, año afectado por la pandemia: sus categorías no indican qué viviendas están a la venta o disponibles para alquilar. Usamos la tabla censal revisada en 2024; sus cifras pueden diferir de la nota de prensa original. No dibujamos una tendencia con una sola observación." },
] as const;
export type HousingTopic = typeof housingTopics[number];
export function housingHref(id: string) { return id === "panorama" ? "/vivienda" : `/vivienda/${id}`; }

export type HousingUnit = "count" | "percent" | "euros" | "euros_m2" | "index";
export type HousingAxis = { key: string; label: string; defaults: number[]; options: { id: number; key: string; label: string }[] };
export type HousingSource = { id: string; label: string; units: string; source_url: string; retrieved_at: string; sha256: string };
type PanelMetadata = {
  id: string; title: string; unit: HousingUnit; unit_label: string; note: string;
  years: number[]; snapshot: boolean; national_reference: boolean; axes: HousingAxis[]; sources: HousingSource[];
};
export type PreparedHousing = PanelMetadata & {
  schema_version: number;
  observations: { dimensions: Record<string, number>; year: number; value: number | null }[];
};
export type HousingPanel = PanelMetadata & {
  series: { id: string; dimensions: Record<string, number>; values: (number | null)[] }[];
};
export type HousingSelection = Record<string, number[]>;

export function buildHousingPanel(prepared: PreparedHousing): HousingPanel {
  if (prepared.schema_version !== 1 || !prepared.years.length || new Set(prepared.years).size !== prepared.years.length) throw new Error("Invalid housing schema/years");
  const { observations, schema_version: _version, ...metadata } = prepared;
  void _version;
  const groups = new Map<string, HousingPanel["series"][number]>();
  const seen = new Set<string>();
  for (const row of observations) {
    if (Object.keys(row.dimensions).length !== prepared.axes.length || prepared.axes.some((a) => !a.options.some((o) => o.id === row.dimensions[a.key]))) throw new Error("Unknown housing category");
    const id = prepared.axes.map((a) => row.dimensions[a.key]).join("/");
    const index = prepared.years.indexOf(row.year);
    if (index < 0 || seen.has(`${id}/${row.year}`)) throw new Error("Duplicate/unknown housing period");
    if (row.value !== null && (!Number.isFinite(row.value) || row.value < 0 || (prepared.unit === "percent" && row.value > 100))) throw new Error("Invalid housing value");
    seen.add(`${id}/${row.year}`);
    let series = groups.get(id);
    if (!series) { series = { id, dimensions: row.dimensions, values: Array(prepared.years.length).fill(null) }; groups.set(id, series); }
    series.values[index] = row.value;
  }
  const expected = prepared.axes.reduce((size, a) => size * a.options.length, prepared.years.length);
  if (seen.size !== expected) throw new Error("Incomplete housing grid");
  for (const axis of prepared.axes) {
    if (!axis.defaults.length || new Set(axis.options.map((o) => o.id)).size !== axis.options.length || axis.defaults.some((id) => !axis.options.some((o) => o.id === id))) throw new Error("Invalid housing defaults");
  }
  return { ...metadata, series: [...groups.values()] };
}

export function housingReducer(state: HousingSelection, action: { type: "reset" } | { type: "filter"; axis: string; values: number[] }): HousingSelection {
  return action.type === "reset" ? {} : { ...state, [action.axis]: [...new Set(action.values)] };
}

export function selectHousingSeries(panel: HousingPanel, selection: HousingSelection): { total: number; series: PlottedSeries[] } {
  if (Object.keys(selection).some((key) => !panel.axes.some((a) => a.key === key))) throw new Error("Unsupported housing filter");
  const filters = Object.fromEntries(panel.axes.map((axis) => {
    const selected = selection[axis.key]?.length ? selection[axis.key] : axis.defaults;
    if (selected.some((id) => !axis.options.some((o) => o.id === id))) throw new Error("Unknown housing selection");
    const values = new Set(selected);
    if (axis.key === "territory" && panel.national_reference) values.add(axis.options.find((o) => o.key === "00")!.id);
    return [axis.key, values];
  }));
  const chosen = panel.series.filter((s) => panel.axes.every((a) => filters[a.key].has(s.dimensions[a.key])));
  if (chosen.length > 60) return { total: chosen.length, series: [] };
  const series = chosen.map((s) => {
    const index = panel.series.indexOf(s);
    const hue = (index * 137.508 + 12) % 360;
    const territory = panel.axes.find((a) => a.key === "territory")!;
    const isReference = panel.national_reference && territory.options.find((o) => o.id === s.dimensions.territory)!.key === "00";
    return { id: s.id, values: s.values, isReference,
      label: panel.axes.map((a) => a.options.find((o) => o.id === s.dimensions[a.key])!.label).join(" · "),
      style: { color: `hsl(${hue.toFixed(3)} 85% ${hue >= 40 && hue <= 200 ? 30 : 38}%)`, marker: index % 3,
        dash: isReference ? "9 5" : [undefined, "3 4", "12 4", "12 4 3 4"][Math.floor(index / 3) % 4] },
    };
  }).sort((a,b) => Number(b.isReference)-Number(a.isReference));
  return { total: series.length, series };
}

export function housingChartUnit(unit: HousingUnit): ChartUnit {
  return unit === "index" || unit === "euros_m2" ? "count" : unit;
}
export function housingValue(value: number | null, unit: HousingUnit) {
  if (value === null) return "Sin dato";
  const number = new Intl.NumberFormat("es-ES", { useGrouping: "always", maximumFractionDigits: unit === "count" ? 0 : 2,
    minimumFractionDigits: unit === "euros" || unit === "euros_m2" ? 2 : 0 }).format(value);
  return number + ({ count: "", percent: " %", euros: " €", euros_m2: " €/m²", index: "" }[unit]);
}

export function housingSourceUrl(source: HousingSource) {
  return source.id === "ine-census-59531" ? "https://www.ine.es/jaxi/Tabla.htm?tpx=59531" : source.id.startsWith("ine-") ? `https://www.ine.es/jaxiT3/Tabla.htm?t=${source.id.slice(4)}` : source.source_url;
}

/** Overview cards use the same published observations as the detailed charts. */
export function housingHighlights(panels: HousingPanel[]) {
  const specifications = [
    { id: "construction", key: "Terminadas", title: "Viviendas libres terminadas", topic: "construccion", detail: "Viviendas · España" },
    { id: "purchase-index", key: "General", title: "Precio de compra", topic: "precios-compra", detail: "Índice · España · base 2025 = 100" },
    { id: "rent-index", key: "Total", title: "Evolución del alquiler", topic: "alquileres", detail: "Índice · España sin Navarra ni País Vasco · base 2015 = 100" },
    { id: "tenure", key: "Propiedad", title: "Hogares en propiedad", topic: "propiedad-alquiler", detail: "% de hogares · España" },
  ];
  return specifications.map((spec) => {
    const panel = panels.find((p) => p.id === spec.id)!;
    const territory = panel.axes.find((a) => a.key === "territory")!.options.find((o) => o.key === "00")!.id;
    const category = panel.axes.find((a) => a.key === "category")!.options.find((o) => o.key === spec.key)!.id;
    const series = panel.series.find((s) => s.dimensions.territory === territory && s.dimensions.category === category)!;
    return { ...spec, value: series.values.at(-1)!, firstValue: series.values[0], year: panel.years.at(-1)!, firstYear: panel.years[0], unit: panel.unit, source: panel.sources[0] };
  });
}
