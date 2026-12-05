# EcoPack AI delivery report

The integrated application uses the original React/Vite interface, FastAPI service, SQLAlchemy database and Python decision engine. One local process serves both the built dashboard and API. The final desktop check on port 8011 returned HTTP 200 for /assessment and reported real mode with the engine and database ready. Port 8000 was already in use on this machine.

## Architecture and repairs

The three original modules each worked against their own assumptions. The browser expected different catalog envelopes, scores, recycling values, history records and simulator inputs. The API defaulted to mock mode, its real catalog loader rejected native engine records, and its impact route called a two-argument function with a single object. Existing backend test doubles concealed these integration failures. The initial Python run produced 56 passes and one failure caused by an incorrect contract path.

The installed adapter translates field names, units, sources, statuses, score components and Pareto results at the service boundary. Catalog entries originate in data/. Compatibility screening precedes ranking, including during simulation. The API persists original inputs, immutable assessment results, provenance and subsequent simulation runs. Restarts add tables and refresh known catalog rows. The original mock database was inspected read-only. Test assessments used disposable databases.

## Working features

| Area | Delivered behavior |
|---|---|
| Assessment and evidence | Four-step wizard with per-material local collection, unknown scientific values, finished-pack evidence input and a separately labeled biscuit preset. Missing documents, incompatible conditions and impossible budgets produce explicit exclusions. |
| Ranking | Four configurable criteria, normalized scores, effective weights, favorable and unfavorable factors, confidence, material specifications, validation steps and Pareto choices. |
| Dual waste | Monthly and annual packaging mass, discarded packaging, potential food loss, food-loss value, packaging expenditure and projected savings. Comparable partial emissions and fixed-input break-even use kg CO₂e. |
| Simulation | Changed quantity, cost, weight, budget, storage, priorities or spoilage goes back through the engine. Low, entered and high spoilage values show ranking sensitivity when a range is available. |
| Reporting and storage | SQLite history with pagination, saved assessments, latest simulation recovery, CSV download and browser print/PDF. Existing local bookmarks and draft storage remain available. |
| Tools | Searchable material library, methodology and sources, redesign candidates, manual scanner confirmation, optional image OCR and outdoor weather. The separate reuse simulator calculates expected fills, replacement purchases, cleaning water and return costs. |
| Interface | Original navigation, visual theme, wizard, charts and comparison preserved. Mobile menu, explicit failures, evidence links, projection summaries and print rendering verified through the built interface. |

## Files and scope

The initial inventory included all application source directories, Python and npm manifests, Vite/Tailwind/TypeScript configuration, catalog and source JSON, example requests and responses, OpenAPI, original handoff documents, tests and supplied test logs. Generated dependencies and caches were excluded. The directory-level findings and original working features are in [the audit](AUDIT.md).

| Area | Files created or missing at intake | Files updated |
|---|---|---|
| Root | AUDIT.md, DELIVERY.md, .env.example, .gitignore, requirements.txt, start.py | README.md, INTEGRATION.md |
| Backend and engine | backend/services/packaging.py, engine/reuse.py, engine/examples/biscuit_assessment.json | backend/config.py, database.py, schemas.py, main.py, errors.py, api/routes.py, services/engine.py, requirements.txt, requirements-ocr.txt, .env.example and README.md. engine/core.py and README.md |
| Data and contracts | — | data/README.md, contracts/openapi.json and contracts/README.md. Original catalog values and scientific source records retained. |
| Browser | frontend/package-lock.json, src/components/Evidence.tsx, src/lib/scenario.ts, src/pages/Library.tsx and Reuse.tsx | package.json, vite.config.ts, .env.example, README.md, INTEGRATION.md, main.tsx, styles.css, components/Layout.tsx and ui.tsx, lib/api.ts, types.ts, storage.ts, mock.ts, validation.ts and validation.test.ts, pages/Overview.tsx, Assessment.tsx, Dashboard.tsx, Impact.tsx, Results.tsx and Tools.tsx |
| Verification | tests/test_packaged_application.py, frontend/playwright.config.mjs, frontend/e2e/run.mjs, server.py and workflow.spec.mjs | tests/test_integration.py |

## Verification on Windows

| Command or check | Observed result |
|---|---|
| npm install in frontend, then install @playwright/test | Completed and generated package-lock.json |
| Python 3.12 environment, pip install -r requirements.txt, pip check | Required packages installed or present. No dependency conflicts reported. |
| python -m backend.export_contract | Generated the public schema. Automated contract comparison passed. |
| python -m pytest -q | **60 passed**. Covered engine arithmetic, projection reversal, ingestion, schema boundaries, persistence across restart, multiple commodities, missing factors, limits, scanner handling, optional weather and reuse. One Starlette/AnyIO deprecation warning. |
| npm --prefix frontend test | **10 passed** across validation and transport-boundary tests. |
| npm --prefix frontend run build | Strict TypeScript and Vite production build succeeded. The chart dependency chunk exceeded Vite's 500 kB advisory threshold before compression. |
| npm --prefix frontend run test:e2e | **3 passed** in Chrome. Exercised the production build with real HTTP and temporary SQLite. Verified wizard → comparison → changed ranking → fresh-browser history → CSV and print PDF, manual scanner → unverified dairy assessment, reuse, mobile library at 390 px, weather fallback and failed API requests. |
| Local startup | Desktop launcher served /assessment and reported engine_ready and database_ready on port 8011. |
| Credential and dependency checks | A source search for common private-key and token signatures found no matches. The npm runtime advisory query failed with a registry socket hang-up after network access was granted. Dependency vulnerability status remains unverified. |

## Demonstration and limits

Use the [startup commands and five-minute demo](README.md) and [API endpoint reference](INTEGRATION.md). At equal assumed spoilage, PP uses 60 kg less packaging per month for the same 10,000 packets. Raising PP spoilage to 8% changes the preferred configuration to LDPE. Judges can inspect the arithmetic, both sets of assumptions, the rejection reasons and the stored report.

The tests verify calculation behavior under supplied assumptions. Actual finished-pack performance, certificate authenticity, spoilage rates, regional collection facilities and full life-cycle impacts need independent validation. Live credentialed weather and OCR accuracy on real packaging photographs were untested. Weather-provider fixtures, OCR failure and manual entry were exercised. The reusable comparison excludes measured cleaning emissions and microbiological validation. Cross-browser and assistive-technology certification, authenticated multi-user hosting and regional facility verification are deferred. The packaged service is intended for a local hackathon demonstration.
