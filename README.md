# España en Datos

A Spanish-language public-data website exploring Spain since 2017–2018.
The project combines topic dashboards, interactive charts, supported demographic
and territorial comparisons, source references and methodology notes.

**This repository contains the code only. The entire `data/` folder is omitted.**
The source project keeps its official snapshots, prepared JSON datasets, catalogues,
provenance manifests and detailed source audits locally. Those files are required
to run or build the complete website and to execute data-dependent tests. A fresh
clone of this repository alone is therefore not a runnable installation.

## Technology and implementation

- Next.js App Router, React and TypeScript.
- Basic CSS, responsive layouts and accessible navigation.
- React/SVG charts with multiple selections, comparison references, year inspection,
  reset controls and accessible data tables.
- Python scripts for acquisition, validation, deterministic preparation and source
  auditing. Jupyter notebooks support local inspection.
- Reviewed file snapshots and browser-side filtering; no live data queries or database.

The code covers Economía, Trabajo y Empleo, Gasto público, Vivienda, Población e
inmigración, Seguridad y Crimen, Sanidad y salud, Energía, Transportes y movilidad,
and Protección social. Sources retain their actual periods and supported filters.

## Repository structure

- `src/app/`: routes, pages, shared layout and CSS.
- `src/components/`: charts, filters, dashboard pages and accessible tables.
- `src/lib/`: dataset adapters, selections, formatting and chart calculations.
- `scripts/`: explicit source acquisition, offline preparation and validation.
- `tests/`: application and data-pipeline tests.
- `notebooks/`: inspection code, with saved outputs and attachments removed.
- `PROJECT_BRIEF.md`: product direction and recorded project decisions.
- `AGENTS.md`: collaboration and verification instructions.
- `DATA_REUSE_REVIEW.md`: source-reuse review from the full local project.

The brief and review contain references to local `data/` documents. These are
intentional references to material omitted from this code-only repository.

## Local setup when the existing datasets are available

Requires Node.js 24 or newer and npm. The versions of project dependencies are
pinned in `package.json` and `package-lock.json`.

1. Supply the existing local `data/` folder at the repository root, preserving its
   original structure, catalogues, snapshots and prepared exports. No download or
   archive service is provided by this repository. Do not substitute newer source
   responses silently or manufacture demonstration values.
2. Install the application dependencies:

   ```sh
   npm ci
   ```

3. Start development:

   ```sh
   npm run dev
   ```

Python is used for analysis and preparation, not to serve the website. For those
tasks, the local environment was tested with Python 3.14.5 on macOS:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-data.txt
```

Many scripts require the omitted catalogues and source snapshots; PDF extraction
also requires Poppler. Read the relevant script and the original local source
audit before running preparation or a fetch command. The scripts do not provide a
single command that reconstructs every exact reviewed snapshot from the internet.

## Verification

With dependencies and the required local datasets in place:

```sh
npm run lint
npm run typecheck
npm test
npm run build
```

Python checks are grouped by feature in `tests/test_*.py`; they also require the
corresponding snapshots and exports. Notebook files are inspection tools and are
not executed automatically by these application commands.

`data/`, installed dependencies, virtual environments, generated build output and
local environment files are ignored. Restoring data locally does not add it to
Git automatically. Do not force-add datasets or notebook outputs to this copy.

## Publication and reuse

This code-only copy starts without the original Git history or Git LFS objects.
A new first commit will contain only this folder's code and documentation.
No remote, hosting provider, deployment or automatic data upload is configured.

A code licence has not been selected. Third-party datasets retain their own terms;
omitting the downloads here does not resolve conditions on their use elsewhere.
See [the data reuse review](DATA_REUSE_REVIEW.md) for the outstanding findings.
