"""Translate the packaged engine into the public REST contract, without scoring twice."""
from copy import deepcopy

from engine.core import load, recommend as rank

WEIGHT_KEYS = {'cost': 'affordability', 'preservation': 'preservation',
               'environment': 'environmental', 'recyclability': 'local_recyclability'}
LOCAL = {'available': True, 'unavailable': False, 'unknown': None}


def source(record, demo=False):
    attested = record['source_id'] == 'USER_ATTESTATION'
    return {'source_id': record['source_id'], 'title': record['title'],
            'url': record.get('url'), 'notes': record.get('scope'),
            'value_type': ('illustrative' if demo else 'estimated') if attested else 'sourced'}


def catalog(name, label, references):
    refs = load('sources')
    items = load(name)
    for item in items:
        item['name'] = item[label]
        item['sources'] = [source(refs[key]) for key in item[references]]
    return items


def get_food_catalog():
    return catalog('foods', 'food_name', 'source_ids')


def get_material_catalog():
    return catalog('materials', 'material_name', 'evidence_source_ids')


def engine_input(payload):
    values = dict(payload)
    if values['storage_mode'] == 'refrigerated':
        values['storage_mode'] = 'chilled'
    weights = values.get('priority_weights') or {}
    values['priority_weights'] = {WEIGHT_KEYS[k]: v for k, v in weights.items()}
    values['recycling_availability'] = {k: LOCAL[v] for k,v in (values.get('recycling_availability') or {}).items()}
    return values


def metrics(impact, demo):
    if impact is None:
        return None
    comparison = impact.get('baseline_comparison') or {}
    delta = comparison.get('delta', {})
    def savings(key):
        value = delta.get(key)
        return None if value is None else -value
    mass = impact['packaging_used_kg']
    reduction = savings('packaging_used_kg')
    base_mass = comparison.get('baseline', {}).get('packaging_used_kg')
    return {
        'carbon_comparable_to_baseline':delta.get('combined_emissions_kgco2e') is not None if comparison else None,
        'monthly_packaging_kg': mass, 'annual_packaging_kg': None if mass is None else 12 * mass,
        'packaging_waste_kg': impact['packaging_discarded_kg'], 'food_waste_kg': impact['food_waste_kg'],
        'packaging_reduction_kg': reduction, 'annual_material_reduction_kg': None if reduction is None else 12 * reduction,
        'material_reduction_pct': 100 * reduction / base_mass if reduction is not None and base_mass else None,
        'food_waste_reduction_kg': savings('food_waste_kg'), 'cost_savings_inr': savings('packaging_cost_inr'),
        'total_cost_inr': impact['packaging_cost_inr'], 'cost_inr_per_unit': impact['assumptions']['package_cost_inr'],
        'carbon_emissions_kg_co2e': impact['combined_emissions_kgco2e'], 'carbon_reduction_kg_co2e': savings('combined_emissions_kgco2e'),
        **{key:impact[key] for key in ('food_loss_value_inr','packaging_emissions_kgco2e','food_waste_emissions_kgco2e',
                                       'food_quantity_kg','delivered_food_kg','combined_per_kg_delivered_kgco2e')},
        'break_even': comparison.get('break_even'), 'assumptions': impact['assumptions'],
        'boundaries': {'packaging':impact['packaging_boundary'], 'food':impact['food_boundary'],
                       'comparison':comparison.get('comparison_basis'), 'production_period':'month',
                       'annual_projection':'12 identical production months'},
        'value_type': 'illustrative' if demo else 'estimated'
    }


def assess(payload):
    a = engine_input(payload)
    result = rank(a, limit=None)
    demo = result['status'] == 'illustrative_demo'
    candidates = []
    warnings = list(result['warnings'])
    for r in result['recommendations']:
        mid = r['material_id']
        spec = r['specifications']
        evidence = spec['user_attested_conditions']
        impact = metrics(r['estimated_impact'], demo)
        if impact['carbon_comparable_to_baseline'] is False:
            warnings.append(f"{r['material_name']} has missing factors or incompatible emission boundaries. A baseline carbon comparison is unavailable.")
        saving = impact['carbon_reduction_kg_co2e']
        if impact['packaging_reduction_kg'] is not None and impact['packaging_reduction_kg'] > 0 and saving is not None and saving < 0:
            warnings.append(f"{r['material_name']} uses less packaging but increases combined scenario emissions.")
        candidates.append({
            'material_id':mid, 'material_name':r['material_name'], 'rank':r['rank'], 'overall_score':r['overall_score'],
            'score_breakdown':{k:v['normalized_score'] for k,v in r['score_breakdown'].items()},
            'evidence_details':{'weights_and_points':r['score_breakdown'], **r['confidence'],
                                'advantages':r['explanation']['positive_factors'], 'disadvantages':r['explanation']['negative_factors'],
                                'validation':['Verify references against the exact pack and formulation.',
                                              'Validate sealing, migration, transport and target shelf life under actual storage conditions.']},
            'suitability_status':'illustrative' if demo else 'eligible', 'estimated_impact':impact,
            'specifications':{**spec, 'food_compatibility':spec['compatible_food_categories'],
                              'food_contact_evidence':evidence['contact_reference'],
                              'local_recycling':(payload.get('recycling_availability') or {}).get(mid, 'unknown'),
                              'circular_redesign':r['explanation']['circular_redesign']},
            'explanation':r['explanation']['ranking_reason'], 'tradeoffs':r['tradeoffs'],
            'confidence':'illustrative' if demo else 'low', 'sources':[source(s,demo) for s in r['sources']]
        })
    rejected = [{**r, 'suitability_status':'ineligible' if r['suitability_status']=='unsuitable' else 'insufficient_data',
                 'sources':[source(s,demo) for s in r['sources']]} for r in result['rejected_materials']]
    return {'status':'illustrative_demo' if demo else 'success' if candidates else 'no_eligible_materials',
            'recommendations':candidates, 'rejected_materials':rejected, 'warnings':warnings,
            'baseline_impact':metrics(result['baseline_impact'], demo),
            'pareto_options':result['pareto_options']['non_dominated'], 'pareto_summary':result['pareto_options'],
            'data_confidence':'illustrative' if demo else 'low' if candidates else 'unknown',
            'evidence_details':result['data_confidence'], 'sources':[source(s) for s in result['sources']]}


recommend = assess


def calculate_impact(request):
    payload = request['assessment']
    result = assess(payload)
    candidates = {r['material_id']: r for r in result['recommendations']}
    excluded = {r['material_id']: r for r in result['rejected_materials']}
    options, sensitivity = [], []
    cases = (payload.get('scenario_assumptions') or {}).get('materials') or {}
    for mid in request['candidate_material_ids']:
        r = candidates.get(mid) or excluded[mid]
        options.append({'material_id':mid, 'impact':r.get('estimated_impact'), 'suitability_status':r['suitability_status'],
                        'warnings':r.get('reasons',[])})
        if mid not in candidates:
            continue
        case = cases.get(mid) or {}
        interval, point = case.get('spoilage_range'), case.get('spoilage_fraction')
        if interval is None or point is None:
            continue
        for label, rate in zip(('Low','Entered','High'), (interval[0],point,interval[1])):
            trial = deepcopy(payload)
            trial['scenario_assumptions']['materials'][mid]['spoilage_fraction'] = rate
            ranked = result if rate == point else assess(trial)
            option = next(x for x in ranked['recommendations'] if x['material_id']==mid)
            sensitivity.append({'material_id':mid, 'scenario':label,'spoilage_pct':100*rate,
                                'rank':option['rank'], 'first_choice':ranked['recommendations'][0]['material_name'],
                                'combined_kg_co2e':option['estimated_impact']['carbon_emissions_kg_co2e']})
    ranking = [{k:r[k] for k in ('rank','material_id','material_name','overall_score')} for r in result['recommendations']]
    return {**{k:result[k] for k in ('status','baseline_impact','warnings','sources')},
            'alternatives':options,'sensitivity':sensitivity,'ranking':ranking}
