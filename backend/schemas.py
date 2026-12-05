from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

ID = Annotated[str, Field(min_length=1,max_length=100,pattern=r'^[A-Za-z0-9][A-Za-z0-9_.-]*$')]
Pct = Annotated[float, Field(ge=0,le=100)]
Nonnegative = Annotated[float, Field(ge=0,le=1e12)]
Positive = Annotated[float, Field(gt=0,le=1e12)]
Text = Annotated[str, Field(min_length=1,max_length=300)]
Object = dict[str, JsonValue]
class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False, str_strip_whitespace=True)

class AssessmentRequest(Strict):
    food_id: ID
    moisture_pct: Pct | None = None
    fat_pct: Pct | None = None
    ph: Annotated[float,Field(ge=0,le=14)] | None = None
    respiration_rate: Nonnegative | None = None
    target_shelf_life_days: Positive
    storage_mode: Literal['ambient','refrigerated','frozen','controlled_atmosphere','other']
    temperature_c: Annotated[float,Field(ge=-273.15,le=100)] | None = None
    humidity_pct: Pct | None = None
    transport_hours: Nonnegative | None = None
    quantity_units: Annotated[int,Field(gt=0,le=100000000)]
    food_weight_g_per_unit: Positive
    current_material_id: ID | None = None
    current_package_weight_g: Positive | None = None
    current_package_cost_inr: Nonnegative | None = None
    budget_inr_per_unit: Nonnegative | None = None
    location: Text | None = None
    recycling_availability: dict[ID, Literal['available','unavailable','unknown']] | None = None
    priority_weights: dict[Literal['preservation','cost','environment','recyclability'], Nonnegative] | None = None
    scenario_assumptions: Object | None = None
    @model_validator(mode='before')
    @classmethod
    def normalize_engine_inputs(cls, value):
        if not isinstance(value, dict):
            return value
        value = dict(value)
        if value.get('storage_mode') == 'chilled':
            value['storage_mode'] = 'refrigerated'
        if isinstance(value.get('priority_weights'), dict):
            aliases = {'environmental':'environment','affordability':'cost','local_recyclability':'recyclability'}
            weights = {aliases.get(k,k): v for k,v in value['priority_weights'].items()}
            if len(weights) != len(value['priority_weights']):
                raise ValueError('Duplicate priority names')
            value['priority_weights'] = weights
        if isinstance(value.get('recycling_availability'), dict):
            value['recycling_availability'] = {k: ('available' if v is True else 'unavailable' if v is False else 'unknown' if v is None else v) for k,v in value['recycling_availability'].items()}
        return value

    @model_validator(mode='after')
    def check_values(self):
        if self.moisture_pct is not None and self.fat_pct is not None and self.moisture_pct+self.fat_pct>100:
            raise ValueError('Moisture and fat percentages cannot sum above 100')
        if self.priority_weights is not None and (set(self.priority_weights)!={'preservation','cost','environment','recyclability'} or sum(self.priority_weights.values())<=0):
            raise ValueError('Supply all four priority weights with a positive total, or null')
        return self

class Source(Strict):
    source_id: ID
    title: Text
    url: str | None = None
    value_type: Literal['sourced','estimated','illustrative','missing']
    notes: str | None = None

class ImpactMetrics(Strict):
    carbon_comparable_to_baseline: bool | None = None
    monthly_packaging_kg: float | None = None
    annual_packaging_kg: float | None = None
    packaging_reduction_kg: float | None = None
    annual_material_reduction_kg: float | None = None
    material_reduction_pct: float | None = None
    food_waste_reduction_kg: float | None = None
    cost_savings_inr: float | None = None
    food_loss_value_inr: float | None = None
    carbon_reduction_kg_co2e: float | None = None
    cost_inr_per_unit: float | None = None
    combined_per_kg_delivered_kgco2e: float | None = None
    food_quantity_kg: float | None = None
    delivered_food_kg: float | None = None
    packaging_emissions_kgco2e: float | None = None
    food_waste_emissions_kgco2e: float | None = None
    boundaries: Object = Field(default_factory=dict)
    break_even: Object | None = None
    packaging_waste_kg: Annotated[float,Field(ge=0)] | None = None
    food_waste_kg: Annotated[float,Field(ge=0)] | None = None
    carbon_emissions_kg_co2e: Annotated[float,Field(ge=0)] | None = None
    total_cost_inr: Annotated[float,Field(ge=0)] | None = None
    value_type: Literal['sourced','estimated','illustrative','missing']
    assumptions: Object = Field(default_factory=dict)
    sources: list[Source] = Field(default_factory=list)

class Recommendation(Strict):
    material_id: ID
    material_name: Text
    rank: Annotated[int,Field(ge=1)]
    overall_score: Pct | None
    score_breakdown: dict[str,Pct | None]
    suitability_status: Literal['eligible','illustrative']
    specifications: Object
    estimated_impact: ImpactMetrics | None
    explanation: str
    evidence_details: Object = Field(default_factory=dict)
    tradeoffs: list[str]
    confidence: Literal['high','medium','low','unknown','illustrative']
    sources: list[Source]

class RejectedMaterial(Strict):
    material_id: ID
    material_name: Text
    reasons: list[str] = Field(min_length=1)
    suitability_status: Literal['ineligible','insufficient_data']
    sources: list[Source]

class RecommendationResponse(Strict):
    assessment_id: ID
    status: Literal['success','no_eligible_materials','data_unavailable','illustrative_demo','mock']
    recommendations: list[Recommendation]
    rejected_materials: list[RejectedMaterial]
    baseline_impact: ImpactMetrics | None
    pareto_summary: Object = Field(default_factory=dict)
    evidence_details: Object = Field(default_factory=dict)
    pareto_options: list[ID]
    warnings: list[str]
    data_confidence: Literal['high','medium','low','unknown','illustrative']
    sources: list[Source]
    @model_validator(mode='after')
    def enforce_status(self):
        if self.status=='success' and (not self.recommendations or any(r.suitability_status!='eligible' for r in self.recommendations)):
            raise ValueError('Success must contain only eligible materials')
        if self.status in ('no_eligible_materials','data_unavailable') and self.recommendations:
            raise ValueError('Non-success must not rank materials')
        if self.status in ('mock','illustrative_demo') and any(r.suitability_status!='illustrative' for r in self.recommendations):
            raise ValueError('Mock results must be illustrative')
        ids=[r.material_id for r in self.recommendations]
        rejected=[r.material_id for r in self.rejected_materials]
        if len(ids)!=len(set(ids)) or len(rejected)!=len(set(rejected)) or set(ids)&set(rejected) or not set(self.pareto_options)<=set(ids):
            raise ValueError('Invalid material references or overlap')
        if [r.rank for r in self.recommendations]!=list(range(1,len(ids)+1)):
            raise ValueError('Ranks must be sequential')
        return self

class ImpactRequest(Strict):
    assessment_id: ID | None = None
    assessment: AssessmentRequest
    candidate_material_ids: list[ID] = Field(min_length=1,max_length=50)
    @model_validator(mode='after')
    def unique(self):
        if len(set(self.candidate_material_ids))!=len(self.candidate_material_ids): raise ValueError('Duplicate candidate materials')
        return self
class ImpactOption(Strict):
    material_id: ID
    impact: ImpactMetrics | None
    suitability_status: Literal['eligible','ineligible','insufficient_data','illustrative']
    warnings: list[str]
class ImpactResponse(Strict):
    ranking: list[Object] = Field(default_factory=list)
    sensitivity: list[Object] = Field(default_factory=list)
    status: Literal['success','data_unavailable','no_eligible_materials','illustrative_demo','mock']
    baseline_impact: ImpactMetrics | None
    alternatives: list[ImpactOption]
    warnings: list[str]
    sources: list[Source]
    @model_validator(mode='after')
    def guard(self):
        for a in self.alternatives:
            if a.suitability_status in ('ineligible','insufficient_data') and a.impact is not None: raise ValueError('Unsafe or unverified candidate cannot be compared')
            if self.status not in ('mock','illustrative_demo') and a.suitability_status=='illustrative': raise ValueError('Illustrative option in real response')
        return self

class CatalogItem(BaseModel):
    model_config=ConfigDict(extra='allow',strict=True,allow_inf_nan=False)
    name: Text
    sources: list[Source]
class FoodItem(CatalogItem):
    food_id: ID
class MaterialItem(CatalogItem):
    material_id: ID
class FoodCatalog(Strict):
    mode: Literal['mock','real']
    items: list[FoodItem]
class MaterialCatalog(Strict):
    mode: Literal['mock','real']
    items: list[MaterialItem]
class ReuseRequest(Strict):
    monthly_fills: Annotated[int,Field(ge=1,le=100000000)]
    cycle_limit: Annotated[int,Field(ge=1,le=1000)]
    return_rate_pct: Pct
    replacement_pct: Pct
    single_weight_g: Nonnegative
    reusable_weight_g: Nonnegative
    single_cost_inr: Nonnegative
    reusable_cost_inr: Nonnegative
    wash_cost_inr: Nonnegative
    cleaning_water_l: Nonnegative
    return_transport_inr: Nonnegative

class Health(Strict):
    status: Literal['ok','degraded']
    mode: Literal['mock','real']
    engine_ready: bool
    database_ready: bool
    contract_version: str
    warnings: list[str]
class ErrorDetail(Strict):
    code: str
    message: str
    details: JsonValue | None = None
class ErrorResponse(Strict):
    error: ErrorDetail
class HistoryItem(Strict):
    latest_simulation: Object | None = None
    assessment_id: ID
    created_at: str
    mode: Literal['mock','real']
    request: AssessmentRequest
    response: RecommendationResponse
class HistoryResponse(Strict):
    items: list[HistoryItem]
    total: int
    limit: int
    offset: int
class ScanMatch(Strict):
    code: str
    material_name: str
    evidence: str
class ScanResponse(Strict):
    status: Literal['success','unavailable','no_text','manual']
    extracted_text: str
    candidate_matches: list[ScanMatch]
    confidence: Pct | None
    requires_confirmation: bool = True
    warnings: list[str]
class WeatherResponse(Strict):
    status: Literal['success','unavailable']
    location: str
    temperature_c: float | None
    humidity_pct: Pct | None
    timestamp: str | None
    source: str | None
    cached: bool
    warnings: list[str]
