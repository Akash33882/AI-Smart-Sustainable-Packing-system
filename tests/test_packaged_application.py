from copy import deepcopy
import pytest
from fastapi.testclient import TestClient
from backend.config import Settings
from backend.main import create_app


def test_packaged_workflow_survives_restart(tmp_path):
    settings = Settings(database_url=f'sqlite:///{tmp_path}/app.db')
    with TestClient(create_app(settings)) as client:
        assert client.get('/api/health').json()['engine_ready']
        foods = client.get('/api/foods').json()['items']
        materials = client.get('/api/materials').json()['items']
        assert len(foods) == len({f['food_id'] for f in foods}) == 9
        assert len(materials) == len({m['material_id'] for m in materials}) == 14
        assert all(item['sources'] and item['name'] for item in foods + materials)
        demo = client.get('/api/demo/biscuits').json()
        initial = client.post('/api/recommend', json=demo)
        assert initial.status_code == 200, initial.text
        result = initial.json()
        assert result['status'] == 'illustrative_demo'
        assert result['recommendations'][0]['material_id'] == 'pp_pouch'
        impact = result['recommendations'][0]['estimated_impact']
        assert result['baseline_impact']['monthly_packaging_kg'] == 150
        assert [impact[k] for k in ('monthly_packaging_kg','packaging_reduction_kg','annual_material_reduction_kg','material_reduction_pct')] == [90,60,720,40]
        assert impact['break_even']['alternative_spoilage_threshold_pct'] == pytest.approx(5)
        changed = deepcopy(demo)
        changed['scenario_assumptions']['materials']['pp_pouch']['spoilage_fraction'] = .08
        sim = client.post('/api/impact', json={'assessment_id':result['assessment_id'],'assessment':changed,'candidate_material_ids':['pp_pouch']})
        assert sim.status_code == 200, sim.text
        updated = sim.json()
        assert updated['ranking'][0]['material_id'] == 'ldpe_pouch'
        assert updated['alternatives'][0]['impact']['carbon_reduction_kg_co2e'] < 0
        assert len(updated['sensitivity']) == 3
        changed['budget_inr_per_unit'] = 0
        blocked = client.post('/api/impact', json={'assessment':changed,'candidate_material_ids':['pp_pouch']}).json()
        assert blocked['ranking'] == [] and blocked['alternatives'][0]['impact'] is None
    with TestClient(create_app(settings)) as restarted:
        history = restarted.get('/api/history').json()
        assert history['total'] == 1
        row = history['items'][0]
        assert row['response'] == result and row['request'] == demo
        assert row['latest_simulation']['result'] == updated


def test_real_catalog_is_conservative(tmp_path):
    with TestClient(create_app(Settings(database_url=f'sqlite:///{tmp_path}/app.db'))) as c:
        demo=c.get('/api/demo/biscuits').json()
        for food,mode in [('dry_snacks','ambient'),('bakery','ambient'),('fresh_vegetables','refrigerated'),('fruits','refrigerated'),('dairy','refrigerated'),('rice_grains','ambient'),('oils','ambient')]:
            response=c.post('/api/recommend',json={**demo,'food_id':food,'storage_mode':mode,'scenario_assumptions':None})
            assert response.status_code == 200, response.text
            assert response.json()['recommendations'] == [] and len(response.json()['rejected_materials']) == 14
        demo['scenario_assumptions']['material_evidence']['pp_pouch']['food_contact_status']='incompatible'
        demo['priority_weights']={'environment':100,'preservation':0,'cost':0,'recyclability':0}
        screened=c.post('/api/recommend',json=demo).json()
        assert all(r['material_id']!='pp_pouch' for r in screened['recommendations'])
        demo['scenario_assumptions']['common']['food_factor_kgco2e_per_kg']=None
        assert not c.post('/api/recommend',json=demo).json()['recommendations']
        demo['priority_weights']=None
        metrics=c.post('/api/recommend',json=demo).json()['recommendations'][0]['estimated_impact']
        assert metrics['carbon_emissions_kg_co2e'] is None
        demo['scenario_assumptions']['materials']['pp_pouch']['spoilage_fraction']=2
        assert c.post('/api/recommend',json=demo).status_code == 422
def test_reuse_cycle_limits(tmp_path):
    with TestClient(create_app(Settings(database_url=f'sqlite:///{tmp_path}/app.db'))) as c:
        s=dict(monthly_fills=100,cycle_limit=10,return_rate_pct=100,replacement_pct=0,single_weight_g=15,
               reusable_weight_g=100,single_cost_inr=4,reusable_cost_inr=20,wash_cost_inr=1,cleaning_water_l=.5,return_transport_inr=1)
        result=c.post('/api/reuse',json=s).json()
        assert result['expected_fills_per_reusable']==10
        assert result['monthly_material_saving_kg']==.5 and result['monthly_cleaning_water_l']==45
        assert c.post('/api/reuse',json={**s,'return_rate_pct':0}).json()['expected_fills_per_reusable']==1
        assert c.post('/api/reuse',json={**s,'cycle_limit':0}).status_code==422
