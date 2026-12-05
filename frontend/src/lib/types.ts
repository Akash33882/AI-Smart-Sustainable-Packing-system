export type Json = null | boolean | number | string | Json[] | {[key:string]:Json};
export type Dict = Record<string,unknown>;
export type Priority = { cost:number; preservation:number; environment:number; recyclability:number };
// Transport contract is versioned in contracts/openapi.json.
export interface AssessmentRequest {
 food_id:string; moisture_pct:number|null; fat_pct:number|null; ph:number|null; respiration_rate:number|null;
 target_shelf_life_days:number|null; storage_mode:'ambient'|'refrigerated'|'frozen'|null; temperature_c:number|null; humidity_pct:number|null; transport_hours:number|null;
 quantity_units:number|null; food_weight_g_per_unit:number|null; current_material_id:string|null; current_package_weight_g:number|null; current_package_cost_inr:number|null;
 budget_inr_per_unit:number|null; location:string|null; recycling_availability:Record<string,'available'|'unavailable'|'unknown'>|null; priority_weights:Priority; scenario_assumptions:Record<string,Json>;
}
export interface Recommendation {
 evidence_details?:Dict;
 material_id:string; material_name:string; rank:number; overall_score:number|null; score_breakdown:Dict; suitability_status:string;
 specifications:Dict; estimated_impact:Dict; explanation:unknown; tradeoffs:unknown; confidence:unknown; sources:unknown;
}
export interface AssessmentResponse {
 pareto_summary?:Dict; evidence_details?:Dict;
 assessment_id:string; status:string; recommendations:Recommendation[]; rejected_materials:unknown[]; baseline_impact:Dict|null; pareto_options:unknown[]; warnings:unknown[]; data_confidence:unknown; sources:unknown;
}
export interface CatalogItem {id:string; name:string; [key:string]:unknown}
export interface AssessmentRecord {request:AssessmentRequest|null; result:AssessmentResponse; created_at?:string; mock?:boolean; latest_simulation?:Dict|null}
export interface ImpactRequest {assessment_id:string; assessment:AssessmentRequest; candidate_material_ids:string[]}
export interface ImpactResponse {baseline_impact:Dict|null; alternatives:Dict[]; warnings?:unknown[]; sensitivity?:unknown; break_even?:unknown; sources?:unknown; [key:string]:unknown}
export interface ScanResponse {extracted_text?:string|null; material_codes?:string[]; material_id?:string|null; warnings?:unknown[]; [key:string]:unknown}
export interface WeatherResponse {city?:string; temperature_c?:number|null; humidity_pct?:number|null; observed_at?:string|null; source?:unknown; warnings?:unknown[]; [key:string]:unknown}
export const initialRequest:AssessmentRequest={food_id:'',moisture_pct:null,fat_pct:null,ph:null,respiration_rate:null,target_shelf_life_days:null,storage_mode:null,temperature_c:null,humidity_pct:null,transport_hours:null,quantity_units:null,food_weight_g_per_unit:null,current_material_id:null,current_package_weight_g:null,current_package_cost_inr:null,budget_inr_per_unit:null,location:null,recycling_availability:null,priority_weights:{cost:20,preservation:30,environment:35,recyclability:15},scenario_assumptions:{}};
