# EcoPack integration contract

React sends JSON to FastAPI. Strict Pydantic models validate inputs. The packaged adapter resolves catalog IDs and translates the REST vocabulary into the engine vocabulary. The engine screens candidates, computes scenario impacts and ranks eligible configurations. SQLAlchemy commits inputs, results, sources and assumptions to SQLite before the assessment is returned.

The versioned schema is [contracts/openapi.json](contracts/openapi.json). Regenerate with `python -m backend.export_contract`. Interactive docs are at /docs when running locally. The historical mock examples exercise the earlier subset of this contract.

| Method and route | Behavior |
|---|---|
| GET /api/health | Mode, engine readiness, database readiness and contract version |
| GET /api/foods or /api/materials | Mode and items with stable IDs, names, metadata and source records |
| GET /api/demo/biscuits | Editable hypothetical input for the normal recommendation endpoint |
| POST /api/recommend | Screen, rank and persist one assessment atomically |
| POST /api/impact | Re-screen the complete modified assessment, return ranking, selected impacts and available sensitivity results. Include the original assessment_id to persist the simulation. |
| GET /api/history | Paginated items with request, response, timestamp and latest simulation. Default limit 20, maximum 100. |
| POST /api/reuse | Expected steady-state material purchases, package costs and cleaning water at the entered reuse and return assumptions |
| POST /api/scan | Multipart file or manual_text. PNG, JPEG and WebP up to 5 MiB, with a decoded pixel cap. Candidate codes require confirmation. |
| GET /api/weather?city=… | Optional outdoor conditions, source and timestamp, or an unavailable state |

## Inputs and outputs

quantity_units is monthly production. Food and package masses are grams per packet. Costs and unit budgets are INR per packet. Storage temperature is °C, relative humidity is %, transport duration is hours and target shelf life is days. Scientific fields can be null. In the public API the chilled mode is refrigerated. The bundled engine supports ambient, refrigerated/chilled and frozen workflows. The legacy other and controlled_atmosphere values return an input error from the bundled engine.

Public priority keys are environment, preservation, cost and recyclability. The API accepts the engine aliases for older clients. Local acceptance is a map keyed by catalog material ID with available, unavailable or unknown values. The engine's Boolean/null representation is also accepted. scenario_assumptions groups common food inputs, baseline inputs, alternative materials and material_evidence. See [the biscuit example](engine/examples/biscuit_assessment.json) for exact fields and scope. Never copy fictional references into a production attestation.

POST /api/impact accepts assessment, candidate_material_ids and optional assessment_id. The engine screens all candidates again. A rejected candidate has a null impact and an explanation. Each eligible alternative has a nested impact. Monthly mass, discarded packaging and food loss have separate fields. Annual values assume twelve equal months. Positive reductions mean a saving. Emission comparisons require matching boundaries, the same food emission factor and explicit non-overlap. Fixed input food and delivered food are distinct denominators. Sensitivity varies one candidate's spoilage through its supplied low, entered and high values while preserving the remaining inputs.

Every real ranking uses deterministic min–max normalization across the eligible set, with a neutral 50 for equal raw values. Environmental intensity and cost are minimized. Preservation evidence margin and verified-by-user local acceptance are maximized. Criteria missing for any eligible candidate are omitted for everyone. Available positive weights are renormalized. The Pareto calculation uses cost, preservation and comparable emissions. Equal scores use material ID as a deterministic tie-breaker.

Failures use an error envelope with code, message and details. Invalid fields or unknown catalog IDs produce HTTP 422. Service or database unavailability produces 503. A successful assessment with insufficient evidence contains no recommendations and gives the screening reasons. Simulations with synthetic evidence remain visibly illustrative.
