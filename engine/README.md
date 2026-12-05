# EcoPack AI packaging engine

For the integrated application, use the [root setup and demo guide](../README.md). The standalone Python interface and its original engineering notes follow.

Offline, deterministic, evidence-gated packaging recommendation and scenario-impact engine. Decision support only; no validated shelf-life model, food-safety certification, real supplier prices, or trained ML model.

## Setup (from repository root)

Python 3.10+; tested on Python 3.13.5, NumPy 2.3.5, pandas 2.2.3, pytest 9.0.2.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r engine/requirements.txt
python -m pytest -q engine/tests
python -m engine.examples.make_demo
```

After installing dependencies, all core functions run without internet. The demo regenerates `engine/examples/demo_request.json` and `demo_response.json`. Copy only `engine/` and `data/` to the shared repo root. No frontend, server, database, or contracts folder is included.

## File map

- `engine/__init__.py`: three public entry points, plus EngineError.
- `engine/core.py`: catalog, safety gates, climate checks, weighted scoring, Pareto front, redesign and explanations.
- `engine/impact.py`: comparable dual-waste scenario calculations, uncertainty ranges and break-even.
- `engine/validation.py`: numeric, mapping and structured error checks.
- `data/materials.json`: 14 representative configurations, including a named cellulose film supplier example.
- `data/foods.json`: nine representative food profiles, with explicit scope limitations.
- `data/sources.json`: provenance register. `data/README.md` explains evidence and units.
- `engine/examples/`: explicit synthetic demonstration and generated JSON.
- `engine/tests/`: unit and end-to-end tests for all nine categories, safety, ranking and impacts.
- `engine/test_results.txt`: captured pytest results.

## Python interface and HTTP adapter

The public REST schema is in [contracts/openapi.json](../contracts/openapi.json). The adapter in backend/services/packaging.py translates the engine's native objects into this schema. Direct callers can continue using the native interface.

```python
from engine import recommend, calculate_impact, get_material_catalog
result = recommend(validated_assessment)
```

Endpoint responsibility: `/api/recommend` calls `recommend`; `/api/impact` calls `calculate_impact`; `/api/materials` calls `get_material_catalog`; `/api/foods` can read `data/foods.json` (backend owns endpoint); health, scan, weather and history remain backend responsibilities. OCR output is only an input to manual verification. Outdoor weather may be passed as context but never substitutes for measured storage conditions. `location` is not used to infer recycling collection; supply verified local acceptance explicitly.

### Request fields and units

Use the master-prompt fields exactly; see demo_request.json for all 19 fields. Required for engine: food_id, storage_mode (`ambient`, `chilled`, `frozen`), positive target_shelf_life_days, positive integer quantity_units, positive food_weight_g_per_unit. Optional values can be null. Measured temperature_c, humidity_pct and transport_hours must be known for eligible rankings. `respiration_rate` is in mL CO2/kg/h only if measurement conditions are documented externally; no unqualified conversion or automatic inference. `moisture_pct` and `fat_pct` are percentage points 0–100; `ph` 0–14. Package mass grams per filled unit (include all components); prices and budget INR/unit. `recycling_availability` is a mapping from catalog material ID to true/false/null (true means locally accepted as reported, not recycling actually achieved). Weights use keys `environmental`, `preservation`, `affordability`, `local_recyclability`; nonnegative, any common scale; default 35/30/20/15. Unknown keys and zero totals rejected.

### scenario_assumptions nested proposal

- `illustrative_demo`: boolean; defaults false. True enables labeled hypothetical fixture calculations only; production backend must disable it. Do not populate real evidence using the demo. Synthetic references containing “synthetic” are blocked outside demo mode; this is not authentication.
- `material_evidence`: map keyed by material_id. Each eligible configuration needs a documented food-contact status, `contact_reference`, `indian_conformity_attested` true, `scope_food_id`, `scope_storage_mode`, `performance_reference`, `configuration_matches` true, `food_profile_matches` true, `protection_confirmed` list matching the food profile, `temperature_min_c`, `temperature_max_c`, `humidity_min_pct`, `humidity_max_pct`, `tested_shelf_life_days`, `tested_transport_hours`. Chilled/frozen also require `cold_chain_confirmed`; reusable glass requires `reuse_hygiene_confirmed`. References must identify actual documents and be authenticated outside the engine. A bare attestation is not verified proof; `suitable_candidate` means screening candidate only. Never fabricate references. Mismatched conditions are rejected; missing evidence is verification-required and never ranked in operational mode.
- `common`: shared `food_price_inr_per_kg`, `food_factor_kgco2e_per_kg`, `food_boundary`, `non_overlapping_factors`, `factor_source` (optional; supply factor provenance). Food factor should represent lost-food production/disposal scope excluding packaging; choose equivalent geography, method and period. Non-overlap must be explicitly true to calculate combined emissions. No defaults are assumed.
- `materials`: map of material ID to scenario inputs. `package_weight_g`, `package_cost_inr`, `discard_fraction`, `spoilage_fraction`, `spoilage_range` [lower, upper], `packaging_factor_kgco2e_per_kg`, `packaging_boundary`, `factor_source`. Fractions 0–1, not percentages. Input estimates are not automatically sourced. Use same packaging boundary for all candidates, including production/disposal stages only if consistently included. All inputs nullable except functional unit. If input factor or boundary is missing, corresponding emissions are null.
- `baseline`: same scenario fields for current material. Top-level current_package_weight_g/cost override baseline values when provided. Baseline is arithmetic comparator only; it must be independently reviewed for equivalent preservation.
- `outdoor_weather`: optional contextual backend weather object; never used to overwrite storage conditions.

### Return structure

`recommend` returns status, recommendations, rejected_materials, baseline_impact, pareto_options, warnings, data_confidence, sources. Recommendations contain all agreed fields; `score_breakdown` maps criterion to raw value, normalized score, effective weight %, weighted points; `explanation` contains positive/negative factors, ranking reason, circular redesign suggestions; `confidence` is qualitative evidence completeness. Status is `ok`, `no_eligible_alternatives`, or `illustrative_demo`. Candidate status is `suitable_candidate` or `illustrative_candidate`; exclusion status is `requires_verification` or `unsuitable`. When no eligible options exist, the response is valid and recommends nothing, not a fabricated ranking. Three best at most, deterministic tie by ID. Pareto IDs can include candidates outside top three. Source entries identify research or user-supplied references; no independent document authentication.

### Direct impact interface

```python
result = calculate_impact(baseline_dict, alternative_dict)
```

Each dictionary includes the per-material scenario values plus `quantity_units`, `food_weight_g_per_unit`, `food_id`, `target_shelf_life_days`, `preservation_requirement_id`, `material_id`, and common food factors. Same known food ID, quantity, target and preservation requirement ID are mandatory. The caller must use an ID representing the complete preservation/storage/transport specification, and independently check evidence equivalence. Response includes baseline, alternative, deltas, break_even and warnings. Direct impact endpoint does not run the safety gate; do not use it to bypass recommendation screening. For comparison, use the exact same food factor and food boundary, same packaging boundary and explicit non-overlap. Raw single-scenario results may be displayed even when comparison is unavailable; combined delta is null in that case. `EngineError.as_dict()` returns `{"error":{"code":"...","message":"...","details":null}}`.

## Algorithm and formulas

1. Filter: food category, storage mode, cold-chain guidance, measured temperature/humidity, transport duration, contact documentation, protection tests, preservation target and budget. Missing essential evidence blocks ranking. Broad categories are not interchangeable formulations.
2. Evaluate environmental intensity (kg CO2e per delivered kg, partial lost-food + packaging model), preservation evidence margin (tested days/target, capped at 2, not predicted days), package cost per unit, and local acceptance (binary). Missing or incomparable metrics are omitted for **all** eligible alternatives and remaining positive weights renormalized. If none remain, no ranking. Min–max normalization; reverse direction for cost and emissions, identical values score 50. Weighted points sum to a relative 0–100 score, not accuracy. Local acceptance is not a second emissions measurement; no actual recycling credit is automatically assumed.
3. Dual waste: food kg = units × fill grams / 1000; packaging kg = units × pack grams / 1000; discarded kg = packaging kg × discard fraction; potential food waste kg = food kg × scenario spoilage fraction; food value at risk = waste kg × INR/kg. Packaging cost = units × INR/unit. Packaging emissions = packaging kg × packaging factor; potential lost-food emissions = waste kg × food factor. Sum emissions only for declared non-overlapping boundaries. Range endpoints use explicit low/high spoilage fractions. Report fixed input quantity AND expected delivered food; normalize the partial impact per delivered kg when positive, never assume the same delivered mass. This is not a complete cradle-to-grave LCA and does not quantify all production emissions for retained food. Do not add the two waste masses to make an environmental score.
4. Break-even: packaging emission saving / food emission factor = extra food waste kg; divide by input kg × 100 for percentage points; add to baseline spoilage percentage for absolute threshold. Missing factors, zero denominators, no savings and physically impossible thresholds handled explicitly. This is fixed-input break-even, not a complete LCA or a validated threshold.
5. Pareto: minimize partial emissions per delivered kg and package cost, maximize evidence margin. A candidate is dominated when another is at least as good in all three and strictly better in one. Front only computed if all three metrics comparable across eligible candidates. Balanced = highest weighted score among non-dominated options. No universal winner.

## Limitations

- Current catalog is an evidence-aware research starter, not an approved supplier database. No verified finished-pack Indian conformity certificates or measured spoilage trials included. Production rankings require actual applicable evidence; the backend must authenticate it and verify exact scope. General source references do not establish food-contact suitability. Real product data must be obtained from suppliers/labs and reviewed with a food technologist. NKR film data are typical, old, and test temperature/RH unspecified; not used in safety/scoring.
- Emission factors and costs intentionally missing from real catalog; scenario inputs required. Sample numerical assumptions are synthetic, not real material characteristics or validated values. No real scientific accuracy metrics.
- Commodity profiles are representative; other formulations, modified atmosphere, sterilization, hot filling, wet bakery, UHT, and other specialist cases require additional evidence/rules. No automatic OTR/WVTR-to-shelf-life conversion. Exact composition values are not imputed and scope is attested rather than modeled. Outdoor conditions are contextual.
- The independent /api/reuse model covers return probabilities, finite cycle limits, material purchases, cleaning water and costs. It assumes equivalent hygiene and preservation. A full reusable life-cycle assessment requires additional verified transport, energy, loss and cleaning data.
