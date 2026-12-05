import type {AssessmentRequest} from './types';
export type Errors=Partial<Record<keyof AssessmentRequest,string>>;
export function validate(r:AssessmentRequest):Errors {
 const e:Errors={};
 if(!r.food_id.trim())e.food_id='Select a food commodity.';
 const limits:Partial<Record<keyof AssessmentRequest,[number,number,boolean?]>>={moisture_pct:[0,100],fat_pct:[0,100],ph:[0,14],respiration_rate:[0,Number.MAX_VALUE],target_shelf_life_days:[0.01,Number.MAX_VALUE],temperature_c:[-273.15,100],humidity_pct:[0,100],transport_hours:[0,Number.MAX_VALUE],quantity_units:[1,100000000,true],food_weight_g_per_unit:[0.01,Number.MAX_VALUE],current_package_weight_g:[0.01,Number.MAX_VALUE],current_package_cost_inr:[0,Number.MAX_VALUE],budget_inr_per_unit:[0,Number.MAX_VALUE]};
 for(const [k,range] of Object.entries(limits)){const key=k as keyof AssessmentRequest; const v=r[key]; const [min,max,integer]=range!; if(v!==null && (typeof v!=='number'||!Number.isFinite(v)||v<min||v>max||(integer&&!Number.isInteger(v))))e[key]=`Enter ${integer?'a whole number':'a number'} from ${min}${max<1e9?` to ${max}`:' or above'}, or leave unknown.`;}
 for(const key of ['target_shelf_life_days','quantity_units','food_weight_g_per_unit','storage_mode'] as const)if(r[key]===null)e[key]='Required for a comparable assessment.';
 if(r.moisture_pct!==null&&r.fat_pct!==null&&r.moisture_pct+r.fat_pct>100)e.fat_pct='Moisture and fat percentages must not exceed 100% together (same mass basis).';
 const weights=Object.values(r.priority_weights);if(weights.some(w=>!Number.isFinite(w)||w<0||w>100)||Math.abs(weights.reduce((a,b)=>a+b,0)-100)>0.001)e.priority_weights='Priorities must total 100.';
 return e;
}
export const stepFields:(keyof AssessmentRequest)[][]=[['food_id','moisture_pct','fat_pct','ph','respiration_rate'],['target_shelf_life_days','quantity_units','food_weight_g_per_unit','storage_mode','temperature_c','humidity_pct','transport_hours'],['current_material_id','current_package_weight_g','current_package_cost_inr','budget_inr_per_unit','location','recycling_availability'],['priority_weights']];
