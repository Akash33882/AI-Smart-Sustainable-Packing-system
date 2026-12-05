"""Synthetic fixture solely for testing calculation paths. No real product values."""
import json
from pathlib import Path

def assessment():
    ids=['ldpe_pouch','pp_pouch','pet_jar','glass_jar']
    e={i:dict(food_contact_status='documented',contact_reference='SYNTHETIC test fixture — no certificate',indian_conformity_attested=True,scope_food_id='rice_grains',scope_storage_mode='ambient',performance_reference='SYNTHETIC performance fixture — not a test report',configuration_matches=True,food_profile_matches=True,protection_confirmed=['moisture','seal'],temperature_min_c=15,temperature_max_c=35,humidity_min_pct=20,humidity_max_pct=80,tested_shelf_life_days=d,tested_transport_hours=24) for i,d in zip(ids,[30,45,60,60])}
    cases={i:dict(package_weight_g=w,package_cost_inr=c,discard_fraction=1,spoilage_fraction=s,spoilage_range=[max(0,s-.01),s+.01],packaging_factor_kgco2e_per_kg=p,packaging_boundary='synthetic packaging production only',factor_source='Illustrative test fixture only') for i,w,c,s,p in zip(ids,[12,9,55,250],[3,4,12,18],[.02,.03,.01,.005],[2.5,2,2,1])}
    return dict(food_id='rice_grains',moisture_pct=None,fat_pct=None,ph=None,respiration_rate=None,target_shelf_life_days=30,storage_mode='ambient',temperature_c=25,humidity_pct=55,transport_hours=12,quantity_units=1000,food_weight_g_per_unit=500,current_material_id='ldpe_pouch',current_package_weight_g=12,current_package_cost_inr=3,budget_inr_per_unit=20,location='Illustrative locality',recycling_availability=dict(zip(ids,[False,True,True,True])),priority_weights=dict(environmental=35,preservation=30,affordability=20,local_recyclability=15),scenario_assumptions=dict(illustrative_demo=True,material_evidence=e,materials=cases,baseline=cases['ldpe_pouch'],common=dict(food_price_inr_per_kg=60,food_factor_kgco2e_per_kg=2,food_boundary='synthetic lost food production only, excludes packaging',non_overlapping_factors=True,factor_source='Illustrative test fixture only')))
if __name__=='__main__':
    from engine import recommend
    root=Path(__file__).parent
    a=assessment(); r=recommend(a)
    for name,value in [('demo_request.json',a),('demo_response.json',r)]: (root/name).write_text(json.dumps(value,indent=2,allow_nan=False))
    print([(x['material_id'],x['overall_score']) for x in r['recommendations']])
