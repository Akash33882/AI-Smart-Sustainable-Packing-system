import copy, json
import pytest
from engine import recommend, calculate_impact, get_material_catalog, EngineError
from engine.examples.make_demo import assessment

@pytest.fixture
def a(): return assessment()
def rec(r,mid): return next(x for x in r['recommendations'] if x['material_id']==mid)
def rejected(r,mid): return next(x for x in r['rejected_materials'] if x['material_id']==mid)
def impact_s(a,mid):
    s=a['scenario_assumptions']; return {**s['common'],**s['materials'][mid], 'material_id':mid,'food_id':a['food_id'],'quantity_units':a['quantity_units'],'food_weight_g_per_unit':a['food_weight_g_per_unit'],'target_shelf_life_days':a['target_shelf_life_days'],'preservation_requirement_id':'fixed-demo'}

def test_catalog_no_fabricated_numbers():
    mats=get_material_catalog(); assert len(mats)>=10
    assert len({m['material_id'] for m in mats})==len(mats)
    assert all(m['carbon_emission_factor_kgco2e_per_kg'] is None for m in mats)
    assert all(m['otr'] is None or m['otr']['value_status']=='supplier_typical' for m in mats)

def test_demo_three_and_json(a):
    r=recommend(a); assert len(r['recommendations'])==3
    assert all(x['suitability_status']=='illustrative_candidate' for x in r['recommendations'])
    assert [x['rank'] for x in r['recommendations']]==[1,2,3]
    json.dumps(r,allow_nan=False); assert r==recommend(a)

def test_no_evidence_no_ranking(a):
    a['scenario_assumptions']=None; r=recommend(a); assert not r['recommendations']; assert r['status']=='no_eligible_alternatives'
    assert rejected(r,'ldpe_pouch')['suitability_status']=='requires_verification'

def test_safety_not_overridden(a):
    a['priority_weights']={'environmental':100,'preservation':0,'affordability':0,'local_recyclability':0}
    a['scenario_assumptions']['material_evidence']['pp_pouch']['food_contact_status']='incompatible'
    assert rejected(recommend(a),'pp_pouch')['suitability_status']=='unsuitable'

def test_budget(a):
    a['budget_inr_per_unit']=0; assert not recommend(a)['recommendations']

def test_invalid_number(a):
    a['humidity_pct']=101
    with pytest.raises(EngineError) as e: recommend(a)
    assert e.value.as_dict()['error']['code']=='INVALID_INPUT'

@pytest.mark.parametrize('field,value',[('quantity_units',1.5),('food_weight_g_per_unit',0),('ph',-1),('temperature_c',float('nan'))])
def test_invalid_inputs(a,field,value):
    a[field]=value
    with pytest.raises(EngineError): recommend(a)

def test_weight_shift(a):
    a['priority_weights']={'environmental':0,'preservation':0,'affordability':100,'local_recyclability':0}
    assert recommend(a)['recommendations'][0]['material_id']=='ldpe_pouch'

def test_zero_weights(a):
    a['priority_weights']={k:0 for k in a['priority_weights']}
    with pytest.raises(EngineError): recommend(a)

def test_missing_environment(a):
    del a['scenario_assumptions']['materials']['pp_pouch']['spoilage_fraction']; r=recommend(a)
    assert 'environmental' not in r['data_confidence']['effective_criteria']; assert r['pareto_options']['status']=='unavailable'

def test_weather_not_substituted(a):
    a['temperature_c']=None; a['scenario_assumptions']['outdoor_weather']={'temperature_c':25}; assert not recommend(a)['recommendations']

def test_humidity_out_of_scope(a):
    a['humidity_pct']=90; assert not recommend(a)['recommendations']

def test_dairy_cold(a):
    a.update(food_id='dairy',storage_mode='chilled',temperature_c=20); r=recommend(a); assert rejected(r,'hdpe_bottle')['suitability_status']=='unsuitable'

def test_frozen_cold(a):
    a.update(food_id='frozen_foods',storage_mode='frozen',temperature_c=-10); assert rejected(recommend(a),'ldpe_pouch')['suitability_status']=='unsuitable'

@pytest.mark.parametrize('food,mode',[('dry_snacks','ambient'),('bakery','ambient'),('fresh_vegetables','chilled'),('fruits','chilled'),('spices','ambient'),('oils','ambient')])
def test_other_foods(a,food,mode):
    a.update(food_id=food,storage_mode=mode); a['scenario_assumptions']=None
    r=recommend(a); assert not r['recommendations']; assert len(r['rejected_materials'])==len(get_material_catalog())

def test_break_even_and_tradeoff(a):
    base=impact_s(a,'ldpe_pouch'); alt=impact_s(a,'pp_pouch'); r=calculate_impact(base,alt)
    assert r['baseline']['food_quantity_kg']==500
    assert r['alternative']['packaging_used_kg']==9
    assert r['alternative']['food_waste_kg']==15
    assert r['break_even']['additional_food_waste_kg']==pytest.approx(6)
    assert r['break_even']['additional_spoilage_percentage_points']==pytest.approx(1.2)
    assert r['delta']['combined_emissions_kgco2e']==pytest.approx(-2)
    alt['spoilage_fraction']=.05; alt['spoilage_range']=[.04,.06]
    r=calculate_impact(base,alt); assert r['delta']['combined_emissions_kgco2e']>0

def test_identical(a):
    s=impact_s(a,'ldpe_pouch'); r=calculate_impact(s,s); assert r['delta']['combined_emissions_kgco2e']==0; assert r['break_even']['status']=='no_packaging_emission_benefit'

def test_incomparable(a):
    s=impact_s(a,'ldpe_pouch'); t=impact_s(a,'pp_pouch'); t['packaging_boundary']='different'; r=calculate_impact(s,t); assert r['delta']['combined_emissions_kgco2e'] is None
    t['quantity_units']=5
    with pytest.raises(EngineError): calculate_impact(s,t)

def test_zero_factor(a):
    s=impact_s(a,'ldpe_pouch'); t=impact_s(a,'pp_pouch'); s['food_factor_kgco2e_per_kg']=t['food_factor_kgco2e_per_kg']=0
    assert calculate_impact(s,t)['break_even']['status']=='zero_food_emission_factor'

def test_unknown_spoilage(a):
    s=impact_s(a,'ldpe_pouch'); t=impact_s(a,'pp_pouch'); del t['spoilage_fraction']; r=calculate_impact(s,t)
    assert r['alternative']['food_waste_kg'] is None; assert r['alternative']['food_waste_range_kg'] is not None

def test_pareto(a):
    r=recommend(a); p=r['pareto_options']; assert p['status']=='computed'; assert p['lowest_cost']=='ldpe_pouch'; assert p['balanced'] in p['non_dominated']

def test_identical_scores(a):
    s=a['scenario_assumptions']; original=s['materials']['ldpe_pouch']; e=s['material_evidence']['ldpe_pouch']
    for mid in s['materials']: s['materials'][mid]=copy.deepcopy(original); s['material_evidence'][mid]=copy.deepcopy(e); a['recycling_availability'][mid]=True
    r=recommend(a); assert all(x['overall_score']==50 for x in r['recommendations']); assert len(r['pareto_options']['non_dominated'])==4

def test_incomplete_barrier(a):
    a['scenario_assumptions']['material_evidence']['pp_pouch']['protection_confirmed']=['seal']; assert rejected(recommend(a),'pp_pouch')['suitability_status']=='requires_verification'


def test_demo_cannot_become_real_by_toggle(a):
    a['scenario_assumptions']['illustrative_demo']=False
    assert not recommend(a)['recommendations']
