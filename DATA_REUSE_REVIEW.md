# Data reuse review before public GitHub publication

> Historical review from the full local project. This code-only copy omits the
> datasets and per-file register described below. These inventory findings refer
> to the original local project, not to files distributed with this repository.

Reviewed 7–8 December 2026. This is an evidence-based source review, not a legal
opinion, a new licence or a declaration that every saved file is cleared.

**Result: substantial statistical reuse permissions were found, but the complete
current data collection is not yet cleared for unrestricted public redistribution.**
Keep the files locally. Resolve the issues below before uploading the complete
history publicly. No deletion, history rewrite, provider contact, new code licence
or website change is authorised by this review.

## Inventory and method

The accompanying `data/data-reuse-register.json` file register (omitted here) covers:

- 405 tracked original source files and their 405 provenance manifests;
- 23 provider groups, including separate services with different terms;
- 182 prepared JSON files, with provider references discovered from their saved
  provenance. This identifies dependencies; it is not a complete legal analysis of
  every transformation or a new licence for those outputs.

Every original file's size and SHA-256 was checked against its existing manifest.
All currently tracked raw files are accounted for. No historical raw **path** was
found that is absent from the current tree. Earlier versions at those paths still
require their own notice/vintage consideration; this review does not clear every
historical blob by inspecting only its latest version.

Official provider notices and selected exact dataset catalogue entries were
inspected. An offline text search across the 85 saved PDFs found an explicit reuse
notice in the mutua report; absence of a searchable notice in the other PDFs is
not evidence of permission. Spreadsheet contents, images and embedded assets were
not exhaustively inspected for rights notices. Several ministry pages were
inaccessible; these remain unresolved, without substituting unrelated providers'
terms or general legislation for a verified licence.

The review records links, checked dates, source hashes, conditions, uncertainties
and exact affected paths. No new copies of the data or downloaded legal pages were
created. Only this report, a small register and a README link are added.

## Provider findings

“Conditional” means an applicable general statistical-information grant was found,
subject to attribution, source scope and individual exceptions. It does **not**
mean that the existing website/repository already fulfils every condition.

| Provider | Evidence inspected | Assessment / remaining action |
|---|---|---|
| INE | [Reuse notice](https://www.ine.es/ss/Satellite?L=es_ES&c=Page&cid=1254735849170&p=1254735849170&pagename=Ayuda%2FINELayout) | Conditional for INE-origin information; distinguish untouched sources from own processing and retain available update dates. Other originators require their own terms. |
| Eurostat | [Copyright/reuse policy](https://ec.europa.eu/eurostat/help/copyright-notice) | Conditional statistical reuse; preserve exceptions, acknowledge changes and include the required non-responsibility statement for modified data. Editorial CC BY is not a universal licence for everything supplied by Eurostat. |
| Banco de España | [Statistical terms](https://www.bde.es/wbe/es/estadisticas/recursos/terminos/terminos-de-uso.html) | Conditional; original data/metadata integrity, source and update information, processing credit and third-party exclusions matter. |
| AEAT | [Reuse conditions](https://sede.agenciatributaria.gob.es/Sede/en_gb/gobierno-abierto/reutilizacion-informacion/condiciones-reutilizacion.html) | Conditional general reuse. Preserve required source/update/reuse metadata. |
| IGAE | [Legal notice](https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Ayuda/Paginas/AvisoLegal.aspx) | Express permission to reproduce with origin credit. Check individual exceptions. |
| Hacienda / SGCIEF | [General notice](https://www.hacienda.gob.es/es-ES/Paginas/AvisoLegal.aspx) | Exact service-specific grant not verified. Do not extend IGAE's separate notice to the regional-liquidation responses. |
| MIVAU / legacy Fomento | [Construction dataset entry](https://datos.gob.es/es/catalogo/e05233601-numero-de-viviendas-iniciadas-y-terminadas-por-regimen-de-proteccion) | Exact CSV match identifies **CC BY 4.0**. Other housing datasets, including SERPAVI, remain unresolved; ministry/legacy licence links were inaccessible. |
| Transportes / OTLE | [Licence link in saved source](https://www.transportes.gob.es/el-ministerio/buen-gobierno/licencia_datos) | Notice inaccessible; obtain publication-specific confirmation for the saved methodology. |
| Interior | [General reuse notice](https://www.interior.gob.es/opencms/es/aviso-legal/), [downloadable-publication notice](https://www.interior.gob.es/opencms/es/archivos-y-documentacion/documentacion-y-publicaciones/publicaciones/publicaciones-descargables/index.html) | Statistical reuse grant exists, but publications have narrower commercial-use conditions. Separate crime tables from reports/methodology PDFs. |
| Inclusión / OPI | [Open-data page](https://sede.inclusion.gob.es/datos-abiertos), [linked predecessor plan](https://sede.inclusion.gob.es/documents/387478/1056342/Plan_RISP_Ministerio_Empleo_y_Seguridad_Social_Sede_Central.pdf/a3dad0c9-dac9-dc53-e968-a899c89411ca?t=1650876945371) | Conditional ministry reuse framework. Record that the linked notice has a historical ministry scope, and check dataset-specific exceptions. |
| Sanidad | [Legal/reuse notice](https://www.sanidad.gob.es/avisoLegal/home.htm) | Conditional information reuse across the ministry domain/subdomains, except contrary notices and protected third-party/design material. |
| MITES | [Open-data page](https://www.mites.gob.es/es/datosabiertos/index.htm), [reuse notice](https://www.mites.gob.es/ficheros/ministerio/datosabiertos/AVISO_LEGAL.pdf) | Conditional copying and transformation. The notice uses the former ministry name; identify the actual yearbook publisher. |
| Seguridad Social | [Accessible official reuse notice in Galician](https://www.seg-social.es/wps/portal/wss/internet/InformacionUtil/596?changeLanguage=gl) | Conditional redistribution and transformation. The saved mutua report independently permits reproduction with credit. |
| SEPE | [Legal/reuse notice](https://www.sepe.es/HomeSepe/mas-informacion-contacto/aviso-legal.html) | Express reusable-information/publication permissions, alongside restrictive general wording. The notice also requests permission for links to `www.sepe.es`; clarify this separately before declaring compliance. |
| Derechos Sociales | [Legal notice](https://www.dsca.gob.es/es/servicios-al-ciudadano/aviso-legal) | No express report redistribution grant found in the inspected notice. Confirm RMI report terms. |
| IMSERSO | Saved `pnc-index` response | This is a server-rejection HTML page, not a statistical dataset. No observations or reuse permission can be inferred from it. |
| CNMC | [Reuse policy](https://data.cnmc.es/recursos/licencias-y-reutilizacion), [railway dataset](https://data.cnmc.es/ferroviario/viajeros/indicadores-trimestrales-transporte-ferroviario-viajeros) | **Conflict:** policy says CC BY-SA 4.0; dataset licence field is blank and footer says CC BY 4.0. Resolve the precise applicable licence. Do not silently choose one. |
| Red Eléctrica | [General notice](https://www.ree.es/es/aviso-legal), [REData API](https://www.ree.es/es/datos/apidatos) | Some non-commercial informational uses are allowed, but archive/derived-output scope remains to confirm. Do not apply separate e·sios conditions automatically to REData. |
| Aena | [Legal notice](https://www.aena.es/es/aviso-legal.html) | Restrictive general protected-content notice; no exact statistical-download grant verified. Seek a specific grant/confirmation. |
| Puertos del Estado | [Main notice](https://www.puertos.es/aviso-legal), [exact yearbook catalogue](https://datos.gob.es/es/catalogo/ea0001277-anuario-estadistico-de-puertos-del-estado), [linked sede notice](https://puertos.sede.gob.es/Aviso-legal) | No unrestricted grant verified. The linked sede text is restrictive and names another institution, so its applicability needs clarification. |
| MITECO | [Legal notice](https://www.miteco.gob.es/es/atencion-al-ciudadano/aviso-legal.html) | Conditional information reuse with credit and preserved metadata; third-party material and protected design remain separate. |
| Comercio | [Legal notice linked by saved sources](https://comercio.gob.es/es-es/Paginas/Aviso_Legal.aspx) | Notice inaccessible; confirm terms for trade publications rather than applying AEAT's terms. |
| DGT | [General notice](https://www.dgt.es/contenido/aviso-legal/), [2024 road-safety catalogue](https://datos.gob.es/es/catalogo/e00130502-las-principales-cifras-de-la-siniestralidad-vial-2024), [2025 fleet catalogue](https://datos.gob.es/es/catalogo/e00130502-parque-de-vehiculos-tablas-estadisticas-2025) | Catalogue entries identify open-data terms, but filenames differ from our saved final report and **auxiliary** fleet workbook. Verify exact version coverage; the broad website notice alone is insufficient. |

## Exact file findings and downstream effects

- `data/raw/housing/mivau-VDP005_01/source.csv`: the source URL matches the
  construction catalogue's `VDP005_01.csv` distribution. The register identifies
  that one file as CC BY 4.0. Retain attribution, licence link and change disclosure.
  Check the register for the actual saved path if a future refresh reorganises it.
- `data/raw/social-protection/mutuas-accounts-2024/source.pdf`, PDF page 2:
  explicit reproduction permission with source credit. This does not resolve
  unrelated providers or a whole-report third-party-illustration licence.
- CNMC's two API snapshots need the conflict resolved. The affected website export
  is `data/processed/transport-rail-services.json`.
- REE's website/API documentation and original JSON are not interchangeable
  permissions. The affected prepared view is
  `data/processed/energy-capacity-regions.json`.
- Aena airport data, Puertos passenger/cargo extracts and DGT safety/fleet extracts
  need file-specific scope checks. This is not a conclusion that numeric facts are
  all prohibited from use; it is a finding that archive redistribution has not
  been established by the notices inspected.

All **92 ordinary archived HTML pages** are flagged separately for content-scope
review, even when the provider's statistics are reusable. They contain website
code, styling, branding and sometimes third-party integrations. A statistical data
licence should not be treated as permission for every embedded website asset.
The additional IMSERSO rejection page has its own non-data status.

## Attribution to prepare before publication

For each original table/publication, retain:

- publisher and dataset/report title or table identifier;
- original source URL and original publication/update date when supplied;
- retrieval date, original checksum and any required rights/reuse notices;
- applicable licence/terms link, with exceptions and version where established.

For prepared outputs, identify España en Datos as the processor, describe the
transformations and link back to original sources and conditions. Preserve source
metadata without implying that the publisher approves the analysis. Retrieval and
publication dates are different; an existing “Descarga” label does not fulfil an
original-update-date condition by itself.

Practical citation forms include “Fuente: INE” for unprocessed data and
“Elaboración propia con datos del INE” for transformed outputs. Apply each
provider's exact recommended form from its linked notice. Add licence and
share-alike notices only where established; do not apply one future code licence
to third-party data. If CNMC share-alike applies, assess the relevant data
adaptations separately from the application's code.

No blanket repository data licence has been assigned. A free/public GitHub
repository does not automatically settle commercial-use or derivative-work scope.

## Remaining public-release decisions

1. Resolve the CNMC conflict and obtain exact grants/coverage for Aena, Puertos,
   REE, remaining MIVAU sources (especially SERPAVI), SGCIEF, Comercio and RMI.
2. Match the DGT versions and review Interior publication restrictions and SEPE's
   linking condition. General permissions do not override an explicit exception.
3. Review archived HTML and original-publication artwork/third-party notices,
   including any older versions that would be uploaded through Git history.
4. Add the required attribution/change/licence notices in the places recipients
   receive the files and where visitors see the charts. This review has not edited
   those files or the website and is not a completed compliance remediation.

If a grant cannot be established, the next choice is provider confirmation,
replacement with an appropriately licensed source, or a reviewed publication
scope that excludes the affected material. Removing only a current file does not
remove its earlier copies from a Git push. Any such change needs a separate plan;
this review does not delete data or rewrite history.

## Verification

The smallest check is that a stated dataset permission matches the saved file's
**exact source URL**, not merely a similar title or the parent ministry. The
construction exception passes that check; the DGT cases are deliberately left
unresolved because of their different download URLs.

Verified inventory completeness, source/manifest sizes and hashes, existing paths,
provider mapping, JSON validity and Markdown links. Documentation-only review:
no dependency changes, application builds, notebook execution or new data copies.
