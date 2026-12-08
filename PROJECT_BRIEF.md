# España en Datos — Project Brief

> Code-only publication copy: the decisions below record the full local project.
> Referenced `data/` sources, catalogues, exports and audit documents are omitted
> here. The website and data-dependent checks require those local files.

## Purpose and audience

Build a professional, interactive, publicly accessible website exploring how Spain has evolved since 2017–2018, initially focusing on Pedro Sánchez’s time in government.

Serve the general public without assuming statistical expertise, while providing sources and methodological detail for deeper analysis.

The initial website will be in Spanish. English support may be considered later.

## Visitor experience

Visitors start with an overview and choose a topic. Each topic explains key indicators, presents historical trends and supports geographical or demographic comparisons where reliable data permits.

Present topic data as dashboards using predefined, loaded datasets, with a small set of filters and explanations of what is shown. Live data feeds and live queries are not required. For example, a crime dashboard could allow filtering by nationality, autonomous community (comunidad autónoma) and type of crime where the source data supports those combined breakdowns, with definitions identifying the measure and population represented.

Charts provide understandable labels, units, definitions, limitations and access to official sources.

Aim for a professional civic-data publication: readable typography, restrained colour, accessible charts and layouts suitable for mobile and desktop.

## Coverage

Organise primarily around stable policy areas, retaining relevant ministry and administrative responsibilities.

Progressively cover:

- Public budgets, actual expenditure and investment.
- Economic and employment indicators.
- Housing construction, prices and protected housing.
- Crime statistics and supported demographic breakdowns.
- Population, nationalities and immigration.
- Healthcare, education, transport, energy, culture, sport and social protection.
- Documented policies, infrastructure developments and legislative changes.
- Further relevant topics agreed during development.

## Evidence and interpretation

Use official sources, including INE, IGAE, Ministerio de Hacienda, Ministerio del Interior, BOE and relevant public institutions.

Make every published figure traceable. Document definitions, units, coverage, transformations and limitations.

Distinguish budgets from expenditure, government actions from outcomes, and the responsibilities of different administrations. Do not infer causation from coinciding trends.

Use neutral language and consistent comparisons. Explain missing data and changes in statistical definitions.

## Initial publishing requirements

- Reviewed releases: publish new official data only after validation and review.
- Curated comparisons: provide a selected set of indicators, historical charts and predefined filters where the source data supports them.
- Publishing through project files: manage content, methodology and data updates through our agreed project review workflow.

## Incremental delivery

1. Establish project guidance and agree on the initial architecture.
2. Build a polished landing page.
3. Deliver one complete section using real official data.
4. Add further sections progressively.
5. Introduce advanced comparisons and functionality.
6. Deploy publicly and improve the website.

The first data section is an annual unemployment dashboard under Trabajo & Empleo, using INE EPA table 66055 for 2017–2025. Prepare and inspect the data before building the interface. The default view shows Spain, both sexes and total age. Visitors can select multiple territories, sexes and age groups, with one line per combination. Spain's overall reference always stays unfiltered (both sexes, total age) and appears only once. Empty territory selections use Spain for demographic comparisons; empty sex or age selections use both sexes or total age respectively. Never combine rates across categories. Use INE's published annual rates, without calculating quarterly averages. Each section should connect data acquisition, validation and presentation in a working feature.

### Trabajo & Empleo expansion

Keep Paro as the default at `/trabajo-empleo`. Implement one additional question
per page, in this order:

| Tab | Page question | Child route | INE tables |
|---|---|---|---|
| Empleo | ¿Cuánta gente trabaja? | `empleo` | 66031, 66029 |
| Actividad | ¿Cuánta gente participa en el mercado laboral? | `actividad` | 66023 |
| Sectores | ¿En qué sectores trabajamos? | `sectores` | 66043 |
| Salarios | ¿Cuánto se cobra? | `salarios` | 28191 |
| Estabilidad | ¿Qué estabilidad tienen los empleos? | `estabilidad` | 66050 |
| Búsqueda de empleo | ¿Cuánto tiempo se lleva buscando trabajo? | `busqueda-empleo` | 66060 |
| Jornada | ¿Jornada completa o parcial? | `jornada` | 66041 |

The first Empleo iteration covers the annual employment rate from table 66031
for 2017–2025, with the same multiple territory/sex/age selections and fixed,
unfiltered Spain reference as Paro. These dimensions are verified in that source.
Preserve missing rates and explain the denominator: the population of the selected
group (16+ for total age). Employed-person counts from 66029 remain a later task.

Actividad uses the annual activity rate from table 66023 for 2017–2025 at
`/trabajo-empleo/actividad`, following Empleo in navigation. Its verified dimensions
support the same multiple territory/sex/age filters and fixed Spain reference.
Explain participation as employed plus unemployed people according to the EPA,
relative to the selected group's population (16+ for total age). Use the saved
published rates, preserve missing values and retain the 2021 population-base notice.

Sectores uses INE table 66043 at `/trabajo-empleo/sectores` for 2017–2025,
measured in thousands of employed people. Default to four Spain lines, both sexes:
Agricultura, Industria, Construcción and Servicios. Allow multiple territories,
sexes and sectors, with empty selections restoring those defaults and no age filter.
Each selected sector/sex combination has one matching Spain reference, deduplicated
across regions. Keep the published total separately in the export, outside the
selector. Preserve missing values and explain units, economic-sector definitions,
population-size differences, survey limitations and the 2021 population-base change.

Salarios uses INE table 28191 at `/trabajo-empleo/salarios`, showing published mean
and median gross annual earnings in nominal euros for 2017–2024. Default to Spain,
both sexes and both measures. Allow multiple territories, sexes and measures;
each sex/measure combination retains one matching Spain reference. Empty selections
restore defaults. Coverage is Spain and the 17 autonomous communities, without age
or separate Ceuta/Melilla filters. Preserve precision and missing values; explain
gross versus net, mean versus median, survey coverage and nominal euros. Do not
apply the EPA's 2021 population-base annotation to these salary statistics.

Estabilidad uses INE table 66050 at `/trabajo-empleo/estabilidad` for 2017–2025,
showing employees with indefinite and temporary contracts. Default to percentages,
Spain, both sexes and both contract types. A unit switch selects published
percentages or thousands of employees while retaining multiple territory/sex/contract
selections. Keep one matching Spain reference per sex/contract combination; no age
filter. Empty selections restore category defaults; reset also restores percentages.
Keep INE's total in the export, outside the selector. Explain the percentage
denominator (employees of the same territory and sex), employee coverage, survey
limitations and the 2021 population-base change. Contract type alone does not
measure every aspect of job stability.

Búsqueda de empleo uses INE table 66060 at `/trabajo-empleo/busqueda-empleo` for
2017–2025, showing unemployed people by search-duration category in thousands.
Default to Spain, both sexes and the six duration bands in chronological order.
Allow multiple territories, sexes and search categories, with one matching Spain
reference per sex/category and no age filter. “Ya ha encontrado empleo” is a
separate selectable category, excluded by default; keep the total in the export,
outside the selector. Empty selections and reset restore defaults. Preserve missing
values and explain EPA coverage, population-size differences and the 2021 base
change. Search duration is not necessarily time unemployed or eventual time to
find work; do not calculate percentages or average durations in this iteration.

Jornada uses INE table 66041 at `/trabajo-empleo/jornada` for 2017–2025, covering
all employed people by full-time or part-time working-time category. Default to
percentages, Spain, both sexes and both categories. Allow multiple territory/sex/
working-time selections with matching, deduplicated Spain references and no age
filter. A switch to thousands retains filters; empty selections restore defaults,
and reset also restores percentages. Use published values directly and keep the
total in the export, outside the selector. Explain EPA working-time definitions,
the percentage denominator (employed people of the same territory and sex), survey
limitations, population-size differences and the 2021 population-base change.

Paro's full page question is “¿Cómo ha cambiado el paro?”. Add shared navigation
when Empleo is ready, initially with Paro and Empleo only. Use ordinary page links
styled as tabs, indicate the current page, support keyboard access and direct URLs,
and scroll navigation horizontally on mobile without overflowing the page. Add
later tabs only when their pages are complete. Each page loads only its required
prepared datasets and starts with its own defaults; cross-page filter persistence
is outside this iteration.

First save and audit all nine source tables and inspect them in
`notebooks/01_EDA_trabajo_y_empleo.ipynb`, using a catalogue of raw snapshots and
available website exports. This notebook only shows columns and sample values;
execution is offline and does not regenerate data. Preserve the existing
unemployment notebook and plot. Record actual source coverage, with 2017–2025 as
the initial target for later pages, without inventing unavailable years.

Before each content page, agree charts, supported filters, units and comparison
behaviour after inspecting its source dimensions. Do not automatically reuse the
unemployment filters. Each page follows its own plan → implement → test → review
→ authorised commit cycle. Empleo's rate page follows the data-only task; employed-person
counts and later pages remain separate iterations.

### Seguridad y criminalidad

Organise the next section by crime family, with Panorama as its default page.
The user subsequently authorised implementing all eight pages together, in the
order below, while retaining user visual review and commit authorisation.
Target annual 2017–2025 data while
retaining actual coverage, missing values and methodological breaks.

| Tab | Main question | Content |
|---|---|---|
| Panorama | ¿Cómo ha cambiado la criminalidad registrada? | Total offences, broad groups, trends and territorial comparisons |
| Hurtos y robos | ¿Cómo han evolucionado los hurtos y los robos? | Theft, robbery with force or violence/intimidation, dwelling subcategories and vehicle theft |
| Violencia sexual | ¿Cómo han cambiado los delitos sexuales registrados? | Overall sexual offences, assaults with/without penetration and published subcategories involving minors |
| Homicidios | ¿Cómo han evolucionado los homicidios y asesinatos? | Completed intentional homicides/murders, clearly distinguished from broader categories and judicial classifications |
| Lesiones | ¿Cómo han cambiado las lesiones registradas? | Recorded injuries, victimisations and available demographic breakdowns |
| Estafas | ¿Cómo han evolucionado las estafas? | Overall fraud and its computer-related subset |
| Drogas | ¿Cómo ha cambiado el tráfico de drogas registrado? | Recorded trafficking offences and investigations, not drug consumption |
| Otros delitos | ¿Qué ocurre con otros tipos de delito? | Remaining published categories, including criminal road safety, damage, public order and public administration |

Domestic/gender violence and hate crime need a separate source review.

Keep recorded offences, victimisations, police detentions/investigations and
offences associated with final convictions in separately labelled panels.
Use Interior's recorded-offence table 01001, investigation table 03009 and
victimisation table 04001; INE tables 25998, 26013 and 26014 provide separate
national conviction-offence breakdowns by sex, age and nationality group.
Only offer combinations supported by each table. Nationality is not birthplace
or immigration status; do not infer individual characteristics from marginal
tables or merge police events and convictions into a case-to-outcome pipeline.

Recorded-offence comparisons will offer counts and territorial rates per 100,000
residents, using an audited INE population denominator. National conviction views
also offer offences per 100,000 adult residents of the selected sex, age or
nationality group, using 1 January population from INE 56940 and 56938. These are
project-calculated crude rates, not unique-person rates or age/sex-standardised
comparisons. The conviction records are not filtered to residents, a limitation
shown alongside the chart. Preserve unsupported denominators as missing: EU
groupings in 2020, and Asia/non-EU Europe pending reconciliation of Turkey’s
classification. Police victimisation and investigation views remain counts only.
Preserve the EU28/EU27 break and source-specific category hierarchies; never add a total to its
subcategories. Use Spain defaults and matching national territorial references.

The first bounded task saved and audited sources without changing the website.
The source catalogue and audit are in `data/crime-catalogue.json` and
`data/CRIME_SOURCE_AUDIT.md`. The audit validates 1 January population from INE
56940 for all target years, and identifies foreign-location events in Interior's
published national total. The dashboards use the domestic national total (sum of
the 19 communities/cities, excluding abroad and unknown locations) consistently
for counts and rates in recorded offences, and domestic counts in victimisations.
Rates use population at 1 January of the same year. Preserve original published
national totals and the derivation in the preparation files.

The section lives at `/seguridad-crimen`, with child pages `hurtos-robos`,
`violencia-sexual`, `homicidios`, `lesiones`, `estafas`, `drogas`, `otros-delitos`.
Each page offers a source-view selector: recorded offences, victimisations,
investigations and separate national conviction views by sex, age or nationality.
Only the active view's chart is mounted. Each view/page starts with its own
defaults, and multiple selections create separate lines. Recorded offences
default to counts and offer per-100,000 rates; unit switches retain filters.
Reset restores defaults. Above 60 combinations, request fewer selections rather
than silently drop lines. Keep the chart, year inspector and accessible table.

Conflicting Ertzaintza investigation coverage notes remain unresolved: investigation
views exclude Spain and País Vasco, default to Canarias, and have no national
reference. Other police views default to Spain and retain matching references.
National conviction views do not invent regional or combined demographic filters.
INE's broad sexual-offence and public-health categories remain explicitly distinct
from narrower police categories. No new dependencies, live queries or notebooks
are introduced. Visual inspection and commits remain with the user.

### Vivienda

Organise Vivienda around how much housing exists and gets built, what it costs,
and who can access it. Start with Spain and autonomous communities, targeting
2017–2025 while retaining each source's actual coverage and methodological gaps.

Planned pages: Panorama, Construcción, Vivienda protegida, Precios de compra,
Alquileres, Propiedad y alquiler, Acceso y esfuerzo, Compraventas e hipotecas,
and Parque y uso. Save and audit sources first, without website changes. Review
the audit before implementing Construcción, then the other pages incrementally;
assemble Panorama from completed indicators. The catalogue and findings are in
`data/housing-catalogue.json` and `data/HOUSING_SOURCE_AUDIT.md`.

After the source audit, the user authorised implementing all nine pages together,
with visual approval and Git commits retained by the user. Vivienda now uses
`/vivienda` for Panorama and child routes `construccion`, `vivienda-protegida`,
`precios-compra`, `alquileres`, `propiedad-alquiler`, `acceso-esfuerzo`,
`compraventas-hipotecas` and `parque-uso`. The earlier incremental approval sequence
is superseded for this implementation.

Use the saved sources and 17 deterministic exports, with multiple selections,
matching national references where valid, reset, year inspection and accessible
tables. Views start with their own defaults. No audited table supports demographic
filters; show territory, housing type, tenure, promoter and plan where supported.
Above 60 combinations ask for fewer selections rather than omit lines silently.

Construction shows published annual free-market starts/completions. Protected
housing keeps provisional and definitive qualifications separate, with provisional
promoter, intended-use and protection-type views. Hold out Canarias and Spain in
2024 from protected comparisons because of incomplete/conflicting coverage; preserve
published values in provenance. Defer definitive protection-type breakdowns with
unresolved discrepancies. Purchase prices use the annual IPV and a separate
fourth-quarter appraisal view (not an annual average). Collapse only identical
appraisal duplicates, retaining all source references.

Rental amounts show SERPAVI medians through 2024, defaulting to Canarias without
an invented national median. The separate IPVA reference explicitly excludes
Navarra and País Vasco. Tenure measures households; overburden measures people
and is national-only. Mortgage amounts derive from matching housing capital and
counts. Housing stock keeps combined Ceuta–Melilla; census use is a separate 2021
bar/table snapshot. Panorama reuses detailed indicators with their years and units.

Keep starts, completions and protected-housing qualifications distinct. Separate
transaction-price indices, appraised values and tax-record rents. Tenure describes
households, not landlord concentration. Present census vacancy as a dated snapshot,
not an annual series. Only offer demographic or territorial combinations supported
by the selected source. Use published annual results where available; never average
regional medians, sum indices or fill missing years. Resolve source conflicts and
coverage differences before publishing affected comparisons.

Reuse the reviewed-snapshot workflow, browser filtering and accessible charts and
tables. Prefer Spain defaults where a comparable national series exists. Tourist
housing, emancipation and landlord concentration require later source reviews.
The user approved pinned openpyxl and xlrd readers for offline Excel acquisition
and analysis. The implementation and coverage rules are documented in
`data/HOUSING_DASHBOARDS.md`. Visual review, publication and commits remain with
the user; unresolved comparisons remain excluded rather than silently repaired.

### Población e Inmigración

Organise this section around residents, population composition, migration and
demographic change. Start with Spain, the 17 autonomous communities, Ceuta and
Melilla. Target annual 2017–2025 observations while retaining each source's
actual years, dates, missing values and classification changes.

Agreed pages: Panorama, Habitantes, Nacionalidades, Lugar de nacimiento, Edad y
envejecimiento, Nacimientos y defunciones, Migración exterior, Movimientos dentro
de España and Nacionalizaciones. First save and audit sources without website
changes. The catalogue and findings are in `data/population-catalogue.json` and
`data/POPULATION_SOURCE_AUDIT.md`. Review the audit and the bounded Habitantes
proposal before implementation. Then deliver the detailed pages incrementally
and assemble Panorama from their reviewed indicators as the section default.

Use 1 January population stocks separately from calendar-year events. Nationality,
birthplace and previous residence are distinct. Offer multiple demographic and
territorial selections only where one source supports their combination. Shares
need matching population denominators; preserve published rates where available.
Keep the former migration statistics and EMCR as separate historical segments
at the 2021 transition. Do not force population changes to reconcile across
different sources or revisions. Nationality acquisitions do not add residents.

Later, separately audit residence documentation, asylum/protection and registered
irregular arrivals. These do not measure the same population; never estimate
irregular residence by subtracting residence-document stocks from foreign residents.
Use the existing offline snapshot workflow and stack. The initial source audit
included no website implementation. The user subsequently approved Habitantes
at `/poblacion-inmigracion/habitantes`, linked from the home topic. Default to
Spain, both sexes and all ages, with multiple territories, sexes and disjoint
age bands 0–15, 16–64 and 65+ available. Each sex/age combination retains one
matching Spain reference. Empty filters restore their defaults.

Use January 2017–2025 resident counts from saved INE 56940, retaining January
2016 only as the first change baseline. Offer counts, absolute annual change
and percentage annual change using the previous January's same-group population.
Unit changes preserve filters; reset restores counts and the initial selections.
Never sum the overlapping 85+ subtotal with single ages. Missing inputs or a zero
percentage denominator produce a missing result. Keep signed changes, year
inspection, accessible tables and source explanations.

The user subsequently authorised all ten remaining detailed pages: Nacionalidades,
Lugar de nacimiento, Edad y envejecimiento, Nacimientos y defunciones, Migración
exterior, Movimientos dentro de España, Nacionalizaciones, Documentación de
residencia, Asilo y protección and Llegadas irregulares registradas. Use the reviewed
INE sources plus separately audited OPI, Eurostat and Interior publications.
Support demographic combinations only where published. Use a population pyramid
and selected-year origin–destination/arrival-area bars where appropriate, alongside
annual lines and accessible tables. Keep actual coverage, classification changes,
source status and partial reporting cut-offs visible. Document transcribed evidence
explicitly when original downloads are unavailable. Habitantes remains the entry;
Panorama is deferred. Visual approval and commits remain with the user.

### Gasto público and Economía

Keep PIB and PIB per cápita in a separate future **Economía** section, to follow
Gasto público. Fiscal ratios expressed as a percentage of PIB can still appear
in Gasto público when their denominator and publication vintage are clear.

The agreed Gasto público pages are Panorama, Destino del gasto, Tipo de gasto e
inversión, Ingresos públicos, Recaudación tributaria, Presupuesto y ejecución,
Déficit y superávit, Deuda e intereses, Comunidades autónomas, and Pensiones y
Seguridad Social. EU funds, public contracts and subsidies need separate later
source audits.

The initial bounded task saved and audited official sources only, targeting
2017–2025 while preserving actual coverage and provisional status. The catalogue
and findings are in `data/public-finance-catalogue.json` and
`data/PUBLIC_FINANCE_SOURCE_AUDIT.md`. That source task did not authorise website
implementation or a commit.

The user subsequently authorised all nine detailed pages together, with visual
approval and commits retained by the user. Gasto público now enters through
`/gasto-publico`, redirecting to `destino-gasto`; the other child routes are
`tipo-gasto-inversion`, `ingresos-publicos`, `recaudacion-tributaria`,
`presupuesto-ejecucion`, `deficit-superavit`, `deuda-intereses`,
`comunidades-autonomas` and `pensiones-seguridad-social`. Panorama remains deferred.

Use 11 deterministic exports from the saved workbooks, with cell-level provenance,
original codes, missing values and publication periods retained. Multiple filters
create separate series, not aggregates. Unit switches retain selections; reset
restores each view's defaults. Use annual lines and selected-year category bars,
with a shared zero for signed values, year inspection and accessible tables.
Only offer supported administration/category/stage filters; these sources do not
support demographic filters. More than 60 combinations requires a smaller selection.

Keep COFOG at 2017–2024 with shares based on its own total, and national accounts,
AEAT and year-end debt at 2017–2025. Published % PIB is separate from calculated
spending shares and can exceed 100. State and regional liquidation views stop at
2024. Regional references mean the combined 17 communities, not all government
spending in Spain; exclude Ceuta/Melilla from the target-period view. Social Security
budgets and contributory pensions initially use the prepared 2020–2024 spreadsheets;
2017–2019 PDF extraction remains pending. Preserve State credit stages rather than
forcing their reconciliation. Do not add per-resident comparisons, live queries,
dependencies or new source downloads. See `data/PUBLIC_FINANCE_DASHBOARDS.md`.

Distinguish national accounts, budget appropriations, recognised obligations,
cash payments, tax collection and debt stocks. Preserve consolidation rules,
administrative perimeters, units and revisions; never add intergovernmental
transfers twice or interpret an administration's spending as all spending within
its territory. Only offer dimensions actually present in each source.

### Economía source preparation

The agreed Economía pages are Panorama, PIB y crecimiento, PIB por habitante,
Precios e inflación, Renta y poder adquisitivo, Pobreza y desigualdad, Sectores
económicos, Productividad, Consumo y ahorro, Inversión, Empresas and Comercio
exterior. Keep economic activity and household conditions separate from the
administration-focused Gasto público section and employment-count dashboards.

The current approval covers saving and auditing core sources only, targeting
2017–2025 while retaining actual coverage. See `data/economy-catalogue.json` and
`data/ECONOMY_SOURCE_AUDIT.md`. No Economía website implementation or commit is
included. Review the audit before agreeing PIB y crecimiento as the first bounded
feature; assemble Panorama from completed indicators later.

Use published real growth separately from nominal values, annual-average population
for PIB per capita, and the correct income reference year for ECV. Preserve
classification changes, source status, missing values and overlapping categories.
Only expose filters supported by each source. Source conflicts and shorter business
or regional-trade coverage remain explicit publication limits, not invented data.

The user subsequently authorised all eleven detailed Economía pages together,
with visual approval and commits retained by the user. `/economia` enters through
`pib-crecimiento`; the other routes follow the eleven agreed topics. Panorama
remains deferred. See `data/ECONOMY_DASHBOARDS.md` for coverage and transformations.

Use 24 saved-source exports, existing browser filtering and accessible charts/tables.
Multiple selections produce separate series and matching Spain references where
supported; unit changes retain selections and each page/view starts afresh. Use
bars for snapshots and category comparisons. Keep national demographic income and
nationality poverty views separate from regional views. No live queries or new
dependencies are introduced.

PIB per capita stops at 2024 pending the conflicting 2025 publications. Income
uses calendar income years (ECV year minus one); calculated euros of 2017 use the
same territory/year CPI. Split the changing foreign-EU poverty category at 2020.
DIRCE uses the post-break 2022–2025 segment; births/deaths are 2023 snapshots and
survival follows the 2018 cohort. The inconsistent AEAT 2023 balance stays missing,
with its original value retained in provenance. Trade partner/product/region views
keep their actual years and separate supported dimensions.

### Remaining sections roadmap

After Economía, prioritise Sanidad y salud, Educación y formación, Energía,
Transporte y movilidad, Protección social y cuidados, and Medio ambiente, clima
y agua. Follow with Ciencia e innovación, Digitalización y conectividad,
Agricultura, pesca y alimentación, Turismo, Cultura y deporte, and Justicia y
administración pública. Education, research and digitalisation remain distinct
sections. See `data/REMAINING_SECTIONS_ROADMAP.md` for their content and sources.

Replace the Servicios y políticas públicas placeholder only as completed sections
become available. Keep fiscal totals, employment and macroeconomic indicators in
their existing sections, linking to them where useful. Policies and legislation
provide topic-specific context. Demographic filters must be supported by the same
source; academic years, survey waves and dated stocks keep their original periods.

The next approved bounded task saves and audits core Sanidad sources for resources,
activity, access and waiting lists. See `data/health-catalogue.json` and
`data/HEALTH_SOURCE_AUDIT.md`. It proposes the precise pages and first dashboard
for review; it does not authorise website implementation or commits. Target 2017
onward, preserving shorter coverage and revisions. Compare eventual exports with
saved values, dates, territories, categories and units before publication.

### Sanidad implementation

The subsequent approval authorises all seven Sanidad pages: Atención primaria,
Listas de espera, Hospitales y actividad, Profesionales y recursos, Salud de la
población, Prevención and Salud mental. `/sanidad` opens Atención primaria.
Use reviewed SIAE and waiting-list snapshots, supplemented by ESdE 2023 tables.
Annual trends retain actual coverage; survey comparisons use dated bars, with
separate supported demographic views. Birthplace is not nationality. No live
queries or new dependencies. Source exceptions and reproduction commands are in
`data/HEALTH_SOURCE_AUDIT.md`. Visual approval and commits remain with the user.

## Learning and collaboration

The primary learning objective is professional agentic coding.

Use ChatGPT Work for collaborative planning and mentoring, and Codex in VS Code as the primary coding agent. Follow:

**Plan → implement → test → review → commit**

Introduce planning mode, AGENTS.md, skills, MCP servers, subagents, hooks, permissions, approvals, tests, reviews, Git branches, pull requests and CI/CD progressively as they become useful.

## Agreed technology

Use Next.js with React and TypeScript.

The original local project uses Git LFS for the SERPAVI workbook and keeps other
data in its original Git history. This code-only publication copy excludes all
of `data/`, the original history and LFS objects. No LFS setup is required here.
A hosting service and automatic data upload remain unselected.

The initial project setup uses npm, the Next.js App Router and basic CSS. Styling can be revisited when developing the polished landing page.

Use Python for offline data preparation and analysis, with a project-local virtual environment and pinned dependencies. For the first dataset, preserve an official source snapshot and export validated annual JSON through a reusable script. A Jupyter notebook inspects the saved data without refreshing it; source refreshes require an explicit command and review.

For the first dashboard, prepare the page from the saved JSON and pass compact annual series to a React client component. Filtering happens in the browser. Use React and SVG for the interactive chart, with an accessible data table and no charting dependency.

## Open decisions

PostgreSQL and DuckDB remain candidates, not commitments.

Static export remains undecided.

The remaining architecture, detailed visual design, hosting provider and data-update schedule remain open. Choose tools against concrete requirements and document agreed decisions.

The first dashboard uses Next.js page prerendering and browser-side filtering of the reviewed snapshot. Static export and the publication approach remain open; no database or live-query architecture has been selected.

### Approved monetary comparisons

Salarios offers nominal gross annual euros and constant 2017 euros, using each
territory's general annual-average CPI. Recaudación tributaria offers total AEAT
revenue and euros per resident using Spain's population on 1 January of the same
year. Preserve filters when changing units; resets restore original units.
Net salary and taxpayer/active-population denominators remain outside this task.

### Energía and Transporte y movilidad

The next requested sections are Energía, then Transporte y movilidad. Energía's
proposed pages are Panorama, Consumo energético, Generación eléctrica, Renovables,
Potencia instalada, Demanda eléctrica, Dependencia e intercambios, and Precios de
electricidad y gas. The approved current step saves and audits core sources only.
See `data/ENERGY_SOURCE_AUDIT.md` and `data/energy-catalogue.json` for coverage,
publication gates and the first Generación eléctrica proposal. Retain source
periods, provisional flags and energy/electricity distinctions; no live feeds.
Website implementation, visual approval and commits remain separate review steps.

The subsequent approval authorises all eight Energía pages at `/energia`, with
Panorama as the default. Use national Eurostat trends with their actual coverage
and a separately dated REE regional capacity snapshot. Prices preserve semesters;
generation shares use the same source's published national total. No live queries,
new dependencies or automatic commits. Visual approval remains with the user.

### Transporte y movilidad source preparation

The approved next bounded step saves and audits core transport sources, without
website changes. Proposed pages are Panorama, Transporte público, Ferrocarril,
Aeropuertos, Puertos y transporte marítimo, Mercancías, Infraestructuras, Vehículos
and Seguridad vial. See `data/transport-catalogue.json` and
`data/TRANSPORT_SOURCE_AUDIT.md` for actual coverage and publication gates.

Target 2017–2025 while preserving monthly, quarterly and snapshot periods. Sum
flows only across complete periods; do not sum rates, stocks or overlapping totals.
Distinguish journeys from people, tonnes from tonne-kilometres, network length from
investment, and consolidated 30-day road deaths from provisional counts. Only
expose demographic filters supported by a published joint table.

Review the proposed regional urban-bus dashboard before website implementation.
Visual approval and commits remain with the user. Protección social y cuidados
is the next requested section after Transportes, with a separate source audit.

### Transporte y movilidad implementation

The subsequent approval authorises all nine transport pages at `/transportes`,
with Panorama as the default. Reuse saved snapshots and the existing browser-side
chart/filter/table components; no live queries, dependencies or automatic commits.
Visual approval remains with the user.

Use complete-year urban bus and city bus/metro sums, annual railway and road-freight
statistics, selected CNMC service totals, Spanish Aena airport traffic, port snapshots,
network lengths, vehicle stocks and consolidated road mortality. Preserve actual
coverage: infrastructure and mortality stop at 2024; port passenger and fleet
breakdowns are 2025 snapshots. Safety supports age × sex in a separate 2024 view.
No invented nationality filter or demographic cross-source join is permitted.

Málaga's 2017 city values remain withheld because of the publication-note conflict.
Airport aliases retain original labels in provenance; foreign Aena airports are
excluded and Murcia-San Javier remains separate from Región de Murcia. See
`data/TRANSPORT_DASHBOARDS.md` for transformations, checks and remaining coverage.

### Protección social y cuidados source preparation

The approved next bounded task saves and audits core benefit sources, without
website changes. Proposed pages are Panorama, Pensiones contributivas, Clases
Pasivas, Pensiones no contributivas, Ingreso Mínimo Vital, Desempleo y subsidios,
Discapacidad, Dependencia y cuidados, Familias y nacimiento, Incapacidad temporal,
Rentas autonómicas y emergencia social, and Cese de actividad.

Target 2017–2025, retaining actual source periods. Distinguish annual expenditure,
monthly payroll, pensions, pensioners, households, household members and benefit
processes. Demographic margins cannot be joined into invented combined filters;
unknown classifications and overlapping programmes remain explicit.

See `data/social-protection-catalogue.json` and
`data/SOCIAL_PROTECTION_SOURCE_AUDIT.md` for verified coverage, acquisition gaps and
the proposed first Pensiones contributivas dashboard. Website implementation,
visual approval and commits remain separate review steps.

### Protección social implementation using available sources

The subsequent approval authorises the supported section using saved, complete
views only. Publish Panorama, Pensiones contributivas, Pensiones no contributivas,
Ingreso Mínimo Vital, Desempleo y subsidios, Discapacidad, Familias y nacimiento,
Incapacidad temporal and Rentas autonómicas at `/proteccion-social`.

Omit Clases Pasivas, Dependencia y cuidados, Cese de actividad and unsupported
subviews. Use explicit dated snapshots for recipient profiles and line charts for
complete annual series. IT currently shows spending only; regional RMI demographic
profiles and emergency assistance remain omitted. Nationality views describe IMV
holders or the published foreign-unemployment-beneficiary groups, not an invented
combined demographic population.

Keep CSS 2021–2025 spending separate from the existing liquidation grouping;
retain provisional flags and documented comparison differences. No new sources,
dependencies, live queries or automatic commits. See
`data/SOCIAL_PROTECTION_DASHBOARDS.md` for coverage and checks. Visual approval and
commits remain with the user.
