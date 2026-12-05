"""Conservative screening, deterministic MCDA and Pareto analysis."""
from pathlib import Path
import json
from functools import lru_cache
from copy import deepcopy
import numpy as np
import pandas as pd
from .validation import EngineError, mapping, obj, number, positive, count
from .impact import one, calculate_impact
DATA=Path(__file__).resolve().parent.parent/'data'
DEFAULT_WEIGHTS={'environmental':35,'preservation':30,'affordability':20,'local_recyclability':15}

@lru_cache(maxsize=4)
def _catalog(name):
    with (DATA/f'{name}.json').open(encoding='utf-8') as f: return json.load(f)

def load(name):
    return deepcopy(_catalog(name))

def get_material_catalog(): return load('materials')

def sources(ids):
    catalog=load('sources'); return [catalog[i] for i in sorted(set(ids)) if i in catalog]

def weights(raw):
    raw=obj(raw,'priority_weights')
    if set(raw)-set(DEFAULT_WEIGHTS): raise EngineError('INVALID_WEIGHTS','Unknown priority weight keys',sorted(set(raw)-set(DEFAULT_WEIGHTS)))
    w={k:number(raw.get(k,v),k,0,required=True) for k,v in DEFAULT_WEIGHTS.items()}
    total=sum(w.values())
    if total<=0 or not np.isfinite(total): raise EngineError('INVALID_WEIGHTS','Weight total must be finite and positive')
    return {k:v/total for k,v in w.items()}

def evidence_gate(m,f,a,e,demo):
    reject=[]; verify=[]; good=[]
    if f['food_id'] not in m['compatible_food_categories']: reject.append('Food category not in configuration shortlist.')
    if a.get('storage_mode')!=f['storage_mode']: reject.append('Storage mode outside representative food profile; review exact commodity.')
    temp=a.get('temperature_c'); humidity=a.get('humidity_pct'); duration=a.get('transport_hours'); target=a['target_shelf_life_days']
    if temp is None: verify.append('Measured storage temperature missing.')
    if humidity is None: verify.append('Measured storage humidity missing.')
    if duration is None: verify.append('Transport duration missing.')
    max_t=f['storage_temperature_max_c']
    if max_t is not None and temp is not None and temp>max_t: reject.append('Storage temperature exceeds conservative cold-storage guidance.')
    if duration is not None and duration>target*24: reject.append('Transport duration exceeds stated preservation target.')
    if not e:
        verify.append('Exact finished-package food-contact and performance evidence not supplied.')
    else:
        if e.get('food_contact_status')!='documented' or not isinstance(e.get('contact_reference'),str) or not e['contact_reference'].strip(): verify.append('Food-contact documentation/reference missing.')
        if not demo and any('synthetic' in str(e.get(k,'')).lower() for k in ('contact_reference','performance_reference')): verify.append('Synthetic references are permitted only in illustrative demo mode.')
        if e.get('food_contact_status')=='incompatible': reject.append('Food-contact documentation indicates incompatibility.')
        if e.get('indian_conformity_attested') is not True: verify.append('Indian conformity documentation not attested; obtain applicable NABL laboratory certificate.')
        if e.get('scope_food_id')!=f['food_id'] or e.get('scope_storage_mode')!=a.get('storage_mode'): verify.append('Documentation scope does not match food and storage mode.')
        if not isinstance(e.get('performance_reference'),str) or not e['performance_reference'].strip(): verify.append('Finished-pack performance evidence missing.')
        if e.get('configuration_matches') is not True: verify.append('Exact configuration, fill, closure and food quantity not confirmed.')
        coverage=e.get('protection_confirmed') or []
        if not isinstance(coverage,list) or not all(isinstance(x,str) for x in coverage): raise EngineError('INVALID_INPUT','protection_confirmed must be a list of strings')
        missing=sorted(set(f['required_protection'])-set(coverage))
        if missing: verify.append('Required protection not documented: '+', '.join(missing))
        for k,value,lo,hi in [('temperature',temp,'temperature_min_c','temperature_max_c'),('humidity',humidity,'humidity_min_pct','humidity_max_pct')]:
            lower=number(e.get(lo),lo,0 if k=='humidity' else None,100 if k=='humidity' else None); upper=number(e.get(hi),hi,0 if k=='humidity' else None,100 if k=='humidity' else None)
            if lower is not None and upper is not None and lower>upper: raise EngineError('INVALID_INPUT',f'Invalid {k} evidence interval')
            if lower is None or upper is None: verify.append(f'{k.title()} limits missing.')
            elif value is not None and not lower<=value<=upper: reject.append(f'{k.title()} outside documented limits.')
        days=number(e.get('tested_shelf_life_days'),'tested_shelf_life_days',0); hours=number(e.get('tested_transport_hours'),'tested_transport_hours',0)
        if days is None: verify.append('Preservation target evidence missing.')
        elif days<target: reject.append('Documented preservation period below target.')
        if hours is None: verify.append('Transport performance evidence missing.')
        elif duration is not None and hours<duration: reject.append('Transport exceeds documented conditions.')
        if e.get('food_profile_matches') is not True: verify.append('Exact formulation, moisture, fat, pH and respiration (when relevant) not confirmed against evidence.')
        if e.get('cold_chain_confirmed') is not True and f['storage_mode'] in ('chilled','frozen'): verify.append('Cold-chain continuity not confirmed.')
        if m['material_id']=='reusable_glass' and e.get('reuse_hygiene_confirmed') is not True: verify.append('Return, cleaning and inspection process not confirmed.')
        if not reject and not verify: good.append('User-attested evidence covers stated food, protection, storage, transport and target. Not independently verified.')
    return ('unsuitable' if reject else 'requires_verification' if verify else 'illustrative_candidate' if demo else 'suitable_candidate',reject+verify,good)

def scenario(a,m,over,common,baseline=False):
    allowed={'package_weight_g','package_cost_inr','discard_fraction','spoilage_fraction','spoilage_range','packaging_factor_kgco2e_per_kg','packaging_boundary','factor_source'}
    if set(over)-allowed: raise EngineError('INVALID_INPUT','Material scenario contains unsupported or common-only keys',sorted(set(over)-allowed))
    s={**common,**over}
    mid=m['material_id']; s.update(material_id=mid,food_id=a['food_id'],quantity_units=a['quantity_units'],food_weight_g_per_unit=a['food_weight_g_per_unit'],target_shelf_life_days=a['target_shelf_life_days'],preservation_requirement_id=f"{a['food_id']}:{a['storage_mode']}:{a['target_shelf_life_days']}")
    if baseline:
        if a.get('current_package_weight_g') is not None: s['package_weight_g']=a['current_package_weight_g']
        if a.get('current_package_cost_inr') is not None: s['package_cost_inr']=a['current_package_cost_inr']
    return s

def redesign(m):
    out=['Evaluate label and closure separation with local collector; validate finished package before changing design.','Measure actual package mass and assess material reduction only after equivalent barrier, seal, transport and safety validation.']
    if m['material_id']=='multilayer_pouch': out.append('Investigate mono-material alternatives only with equivalent protective performance; do not remove layers without validation.')
    if m['material_id']=='reusable_glass': out.append('Validate cleaning, return rate, inspection, breakage and reverse transport before reuse comparison.')
    if m['material_id']=='natureflex_film': out.append('Confirm finished-pack compostability evidence and an accepting local facility; do not assume compostability equals recyclability.')
    return out

def recommend(assessment, *, limit=3):
    a=mapping(assessment,'assessment'); f=next((x for x in load('foods') if x['food_id']==a.get('food_id')),None)
    if not f: raise EngineError('UNKNOWN_FOOD','Unknown food_id',a.get('food_id'))
    a['quantity_units']=count(a.get('quantity_units')); a['food_weight_g_per_unit']=positive(a.get('food_weight_g_per_unit'),'food_weight_g_per_unit'); a['target_shelf_life_days']=positive(a.get('target_shelf_life_days'),'target_shelf_life_days')
    for k,lo,hi in [('moisture_pct',0,100),('fat_pct',0,100),('ph',0,14),('respiration_rate',0,None),('temperature_c',None,None),('humidity_pct',0,100),('transport_hours',0,None),('current_package_weight_g',0,None),('current_package_cost_inr',0,None),('budget_inr_per_unit',0,None)]: a[k]=number(a.get(k),k,lo,hi)
    if a.get('storage_mode') not in ('ambient','chilled','frozen'): raise EngineError('INVALID_INPUT','storage_mode must be ambient, chilled or frozen')
    w=weights(a.get('priority_weights')); opts=obj(a.get('scenario_assumptions'),'scenario_assumptions'); demo=opts.get('illustrative_demo') is True
    evidence=obj(opts.get('material_evidence'),'material_evidence'); cases=obj(opts.get('materials'),'materials'); common=obj(opts.get('common'),'common'); local=obj(a.get('recycling_availability'),'recycling_availability')
    if set(opts)-{'illustrative_demo','common','materials','material_evidence','baseline','outdoor_weather'}:
        raise EngineError('INVALID_INPUT','Unknown scenario field',sorted(set(opts)-{'illustrative_demo','common','materials','material_evidence','baseline','outdoor_weather'}))
    if set(common)-{'food_price_inr_per_kg','food_factor_kgco2e_per_kg','food_boundary','non_overlapping_factors','factor_source'}: raise EngineError('INVALID_INPUT','Common scenario may contain only food factors, food price and boundary assumptions')
    catalog=get_material_catalog(); byid={m['material_id']:m for m in catalog}; baseline_id=a.get('current_material_id')
    if baseline_id is not None and baseline_id not in byid: raise EngineError('UNKNOWN_MATERIAL','Unknown current_material_id')
    if set(evidence)-set(byid) or set(cases)-set(byid) or set(local)-set(byid): raise EngineError('UNKNOWN_MATERIAL','Unknown material in evidence/scenarios/recycling availability')
    for key,value in local.items():
        if value is not None and not isinstance(value,bool): raise EngineError('INVALID_INPUT','Local recycling availability must be true, false or null per material ID')
    warnings=['Decision support only; no food-safety certification or validated shelf-life prediction.','Food and packaging scientific values are not imputed. User-attested references are not independently authenticated.','Environmental estimates are partial scenario calculations, not a full LCA.']
    if demo: warnings.insert(0,'ILLUSTRATIVE DEMO ONLY: hypothetical documentation and numerical assumptions are not real product evidence; do not use to procure packaging.')
    if opts.get('outdoor_weather') is not None: warnings.append('Outdoor weather supplied as context only; measured storage temperature and humidity are unchanged.')
    if a.get('temperature_c') is None or a.get('humidity_pct') is None: warnings.append('Enter measured storage conditions; outdoor weather cannot substitute.')
    if f['food_id'] in ('fresh_vegetables','fruits'): warnings.append('Respiration and gas exchange require commodity-specific validation; no MAP gas composition predicted.')
    missing_food=[k for k in ('moisture_pct','fat_pct','ph','respiration_rate') if a.get(k) is None]
    if missing_food: warnings.append('Unknown food characteristics: '+', '.join(missing_food))
    baseline_s=None; baseline_impact=None
    if baseline_id is not None:
        warnings.append('Current packaging baseline is an arithmetic comparator, not independently screened or validated; verify equivalent preservation before adoption.')
        baseline_s=scenario(a,byid[baseline_id],obj(opts.get('baseline'),'baseline'),common,True); baseline_impact=one(baseline_s)
    eligible=[]; rejected=[]
    for m in catalog:
        mid=m['material_id']; e=obj(evidence.get(mid),'material evidence'); status,reasons,good=evidence_gate(m,f,a,e,demo)
        s=scenario(a,m,obj(cases.get(mid),'material scenario'),common); impact=one(s)
        cost=s.get('package_cost_inr'); budget=a['budget_inr_per_unit']
        if budget is not None and cost is None: reasons.append('Cost unknown; budget compliance cannot be established.'); status='requires_verification' if status!='unsuitable' else status
        elif budget is not None and cost>budget: reasons.append('Package cost exceeds budget.'); status='unsuitable'
        src=sources(m['evidence_source_ids']+f['source_ids']+['WARM']); refs=[{'source_id':'USER_ATTESTATION','title':str(e.get(k)), 'scope':'Illustrative fixture, not actual evidence' if demo else 'User-supplied, not independently verified'} for k in ('contact_reference','performance_reference') if e.get(k)]
        if status not in ('suitable_candidate','illustrative_candidate'):
            rejected.append({'material_id':mid,'material_name':m['material_name'],'suitability_status':status,'reasons':reasons,'sources':src+refs}); continue
        # Preservation score is based only on evidence margin, capped at twice the requested period; no shelf-life prediction.
        preservation=min(2,e['tested_shelf_life_days']/a['target_shelf_life_days'])
        comp=calculate_impact(baseline_s,s) if baseline_s is not None else None
        impact['baseline_comparison']=comp
        eligible.append({'material_id':mid,'material_name':m['material_name'],'suitability_status':status,'specifications':{**m,'user_attested_conditions':e},'estimated_impact':impact,'explanation':{'positive_factors':good,'negative_factors':impact['missing_data']+(['Local recycling unavailable'] if local.get(mid) is False else ['Local recycling availability unknown'] if local.get(mid) is None else []),'ranking_reason':None,'circular_redesign':redesign(m)},'tradeoffs':['No validated prediction of shelf life or spoilage.','Local acceptance is user-reported; does not establish actual recycling.'],'confidence':{'level':'illustrative_only' if demo else 'limited_user_attestation','basis':'Generic catalog plus user-attested scope; no independent certificate authentication','missing_data':missing_food+impact['missing_data']},'sources':src+refs,'_raw':{'environmental':impact['combined_per_kg_delivered_kgco2e'],'preservation':preservation,'affordability':cost,'local_recyclability':None if local.get(mid) is None else int(local[mid])},'_scope':(impact['packaging_boundary'],impact['food_boundary'],impact['assumptions']['food_factor_kgco2e_per_kg'],impact['assumptions']['non_overlapping_factors'])})
    pareto={ 'status':'unavailable','non_dominated':[],'lowest_cost':None,'lowest_environmental_impact':None,'balanced':None}
    active=[]
    if eligible:
        frame=pd.DataFrame([r['_raw'] for r in eligible],index=[r['material_id'] for r in eligible]); scopes={r['_scope'] for r in eligible}
        comparable_env=len(scopes)==1 and all(r['_scope'][3] is True for r in eligible)
        available=[k for k in w if frame[k].notna().all() and (k!='environmental' or comparable_env)]
        active=[k for k in available if w[k]>0]; total=sum(w[k] for k in active)
        if not active: warnings.append('No complete comparable positively weighted criteria; no ranking produced.')
        omitted=[k for k in w if k not in available]
        if omitted: warnings.append('Criteria omitted for all candidates due to missing or incomparable data: '+', '.join(omitted))
        for k in active:
            vals=frame[k].to_numpy(dtype=float); low,high=float(vals.min()),float(vals.max())
            # Equal alternatives receive the same neutral score, no artificial distinction.
            norm=np.full(len(vals),0.5) if high==low else (vals-low)/(high-low)
            if high!=low and k in ('environmental','affordability'): norm=1-norm
            frame[k+'_normalized']=norm
        for r in eligible:
            mid=r['material_id']; breakdown={k:{'raw_value':r['_raw'][k],'normalized_score':float(frame.loc[mid,k+'_normalized']*100) if k in active else None,'effective_weight_pct':100*w[k]/total if k in active else 0,'weighted_points':float(frame.loc[mid,k+'_normalized']*100*w[k]/total) if k in active else None} for k in w}
            r['score_breakdown']=breakdown; r['overall_score']=round(sum(x['weighted_points'] or 0 for x in breakdown.values()),6) if active else None
            r['explanation']['positive_factors'] += [k+' favorable relative to candidates' for k in active if breakdown[k]['normalized_score']>50]
            r['explanation']['negative_factors'] += [k+' less favorable relative to candidates' for k in active if breakdown[k]['normalized_score']<50]
            r['explanation']['ranking_reason']='Weighted normalized criteria: '+', '.join(active)+'; lower environmental intensity and cost preferred, higher preservation evidence margin and local acceptance preferred. Relative to this candidate set.'
        if active:
            eligible.sort(key=lambda r:(-r['overall_score'],r['material_id']))
            for i,r in enumerate(eligible,1): r['rank']=i
        if all(k in available for k in ('environmental','affordability','preservation')):
            def v(r): return np.array([r['_raw']['environmental'],r['_raw']['affordability'],-r['_raw']['preservation']])
            front=[r for r in eligible if not any(np.all(v(o)<=v(r)) and np.any(v(o)<v(r)) for o in eligible if o is not r)]
            pareto={'status':'computed','non_dominated':[r['material_id'] for r in front],'lowest_cost':min(front,key=lambda r:(r['_raw']['affordability'],r['material_id']))['material_id'],'lowest_environmental_impact':min(front,key=lambda r:(r['_raw']['environmental'],r['material_id']))['material_id'],'balanced':max(front,key=lambda r:r['overall_score'])['material_id'] if active else None}
        for r in eligible: r.pop('_raw'); r.pop('_scope')
        if not active:
            rejected.extend({'material_id':r['material_id'],'material_name':r['material_name'],'suitability_status':r['suitability_status'],'reasons':['No comparable positively weighted criteria for ranking.'],'sources':r['sources']} for r in eligible)
    recs=eligible[:limit] if active else []
    return {'status':'illustrative_demo' if demo else 'ok' if recs else 'no_eligible_alternatives','recommendations':recs,'rejected_materials':rejected,'baseline_impact':baseline_impact,'pareto_options':pareto,'warnings':warnings,'data_confidence':{'level':'illustrative_only' if demo else 'limited' if recs else 'insufficient','missing_food_fields':missing_food,'effective_criteria':active,'requested_weights_pct':{k:v*100 for k,v in w.items()},'eligible_count':len(eligible),'basis':'Evidence completeness and provenance, not prediction probability'},'sources':sources(list(load('sources')))}
