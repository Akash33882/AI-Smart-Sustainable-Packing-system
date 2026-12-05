import {useState} from 'react';
import {Field,Notice} from './ui';
import {isDict,label} from '../lib/format';
import type {AssessmentRequest,CatalogItem,Json} from '../lib/types';

type Collection = NonNullable<AssessmentRequest['recycling_availability']>;
export function RecyclingFields({items,value,onChange}:{items:CatalogItem[];value:Collection|null;onChange:(v:Collection)=>void}){
  return <details className="disclosure"><summary>Local recycling and composting access</summary>
    <p className="muted my-3">Record local acceptance for each exact format. For compostable film, confirm access to a facility accepting the finished pack.</p>
    <div className="fields-grid">{items.map(m=><Field key={m.id} id={'local-'+m.id} label={m.name}>
      <select id={'local-'+m.id} value={value?.[m.id]??'unknown'} onChange={e=>onChange({...value,[m.id]:e.target.value as Collection[string]})}>
        <option value="unknown">Unknown</option><option value="available">Accepting facility available</option><option value="unavailable">Unavailable</option>
      </select></Field>)}</div></details>;
}

export function EvidenceEditor({assessment,materials,onChange}:{assessment:AssessmentRequest;materials:CatalogItem[];onChange:(v:Record<string,Json>)=>void}){
  const [mid,setMid]=useState('');
  const opts=assessment.scenario_assumptions;
  const [raw,setRaw]=useState<string|null>(null);
  const [error,setError]=useState('');
  const selected=materials.find(m=>m.id===mid);
  const template=()=> {
    const evidence=isDict(opts.material_evidence)?opts.material_evidence:{};
    const cases=isDict(opts.materials)?opts.materials:{};
    return {...opts,material_evidence:{...evidence,[mid]:evidence[mid]??{
      food_contact_status:'unknown',contact_reference:null,performance_reference:null,indian_conformity_attested:false,
      scope_food_id:assessment.food_id,scope_storage_mode:assessment.storage_mode==='refrigerated'?'chilled':assessment.storage_mode,
      protection_confirmed:[],configuration_matches:false,food_profile_matches:false,cold_chain_confirmed:false,
      reuse_hygiene_confirmed:false,temperature_min_c:null,temperature_max_c:null,humidity_min_pct:null,humidity_max_pct:null,
      tested_shelf_life_days:null,tested_transport_hours:null}},
      materials:{...cases,[mid]:cases[mid]??{package_weight_g:null,package_cost_inr:null,spoilage_fraction:null,
        discard_fraction:null,spoilage_range:null,packaging_factor_kgco2e_per_kg:null,packaging_boundary:null,factor_source:null}},
      baseline:opts.baseline??{},common:opts.common??{food_price_inr_per_kg:null,food_factor_kgco2e_per_kg:null,
        food_boundary:null,non_overlapping_factors:false,factor_source:null}};
  };
  return <details className="disclosure"><summary>Finished-pack evidence and calculation inputs</summary>
    <p className="muted my-3">A category match alone leaves a candidate awaiting verification. Supply supplier or test references, confirmed protection tags and measured limits for your exact pack. Enter spoilage as a fraction from 0 to 1.</p>
    <Field id="evidence-material" label="Material to document"><select id="evidence-material" value={mid} onChange={e=>setMid(e.target.value)}>
      <option value="">Select configuration</option>{materials.map(m=><option key={m.id} value={m.id}>{m.name}</option>)}</select></Field>
    {selected&&<button type="button" className="btn secondary" onClick={()=>{setRaw(JSON.stringify(template(),null,2));setError('');}}>Prepare {label(mid)} fields</button>}
    <Field id="scenario-evidence" label="Scenario and evidence (JSON)" hint="Apply edits before continuing. Empty fields remain unknown.">
      <textarea id="scenario-evidence" rows={12} spellCheck={false} value={raw??JSON.stringify(opts,null,2)} onChange={e=>setRaw(e.target.value)}/></Field>
    <button type="button" className="btn secondary" disabled={raw===null} onClick={()=>{try{const v=JSON.parse(raw??'{}');if(!isDict(v))throw new Error('Expected a JSON object.');onChange(v as Record<string,Json>);setRaw(null);setError('');}catch(e){setError(e instanceof Error?e.message:'Invalid JSON');}}}>Apply evidence edits</button>
    {error&&<Notice error>{error}</Notice>}{raw!==null&&<p className="field-error">Unapplied edits</p>}
  </details>;
}
