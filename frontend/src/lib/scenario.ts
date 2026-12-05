import type {AssessmentRequest, Json} from './types';
import {isDict} from './format';

export const scenarioFields=[
  {key:'quantity_units',label:'Monthly production (packets)',min:1,max:100000000,integer:true},
  {key:'budget_inr_per_unit',label:'Budget per pack (₹)',min:0},
  {key:'current_package_weight_g',label:'Existing package weight (g)',min:0.001},
  {key:'alternative_package_weight_g',label:'Alternative package weight (g)',min:0.001},
  {key:'current_package_cost_inr',label:'Existing package cost (₹)',min:0},
  {key:'alternative_package_cost_inr',label:'Alternative package cost (₹)',min:0},
  {key:'temperature_c',label:'Storage temperature (°C)',min:-273.15,max:100},
  {key:'humidity_pct',label:'Storage humidity (%)',min:0,max:100},
  {key:'baseline_spoilage_pct',label:'Assumed existing spoilage (%)',min:0,max:100},
  {key:'alternative_spoilage_pct',label:'Assumed alternative spoilage (%)',min:0,max:100},
];
const object=(value:unknown):Record<string,Json>=>isDict(value)?{...value} as Record<string,Json>:{};
export function scenarioRequest(original:AssessmentRequest,mid:string,values:Record<string,string>,mode:string){
  const a=structuredClone(original);
  const opts=object(a.scenario_assumptions), baseline=object(opts.baseline), cases=object(opts.materials), candidate=object(cases[mid]);
  if(mode)a.storage_mode=mode as AssessmentRequest['storage_mode'];
  a.priority_weights={cost:20,preservation:30,environment:35,recyclability:15,...object(a.priority_weights)} as AssessmentRequest['priority_weights'];
  for(const key of Object.keys(a.priority_weights) as (keyof typeof a.priority_weights)[]){
    if(values[key])a.priority_weights[key]=Number(values[key]);
  }
  if(Object.values(a.priority_weights).some(x=>!Number.isFinite(x)||x<0)||Object.values(a.priority_weights).every(x=>x===0))throw new Error('Enter nonnegative priorities with a positive total.');
  for(const field of scenarioFields){
    if(!values[field.key])continue;
    const value=Number(values[field.key]);
    if(!Number.isFinite(value)||value<field.min||(field.max!==undefined&&value>field.max)||(field.integer&&!Number.isInteger(value)))throw new Error('Check '+field.label+'.');
    if(field.key.endsWith('spoilage_pct')){
      const dest=field.key.startsWith('baseline')?baseline:candidate;
      dest.spoilage_fraction=value/100;
      const range=dest.spoilage_range;
      if(Array.isArray(range)&&range.length===2){
        dest.spoilage_range=[Math.min(Number(range[0]),value/100),Math.max(Number(range[1]),value/100)];
      }
    }else if(field.key==='alternative_package_weight_g')candidate.package_weight_g=value;
    else if(field.key==='alternative_package_cost_inr')candidate.package_cost_inr=value;
    else Object.assign(a,{[field.key]:value});
  }
  a.scenario_assumptions={...opts,baseline,materials:{...cases,[mid]:candidate}};
  return a;
}
