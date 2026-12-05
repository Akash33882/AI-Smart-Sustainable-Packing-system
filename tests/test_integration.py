import io, json, sys, types
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select,func
from backend.config import Settings
from backend.main import create_app
from backend.database import FoodProfile, Material, Assessment, RecommendationRecord, Scenario, Provenance
from backend.services import scanner
from backend.services.engine import json_safe

ROOT=Path(__file__).resolve().parents[1]
SRC={'source_id':'test_fixture','title':'Synthetic test double, not scientific evidence','value_type':'illustrative'}

def assessment(food='demo_food',material='demo_material_a'):
    return {'food_id':food,'moisture_pct':None,'fat_pct':None,'ph':None,'respiration_rate':None,'target_shelf_life_days':5,'storage_mode':'refrigerated','temperature_c':None,'humidity_pct':None,'transport_hours':None,'quantity_units':100,'food_weight_g_per_unit':500,'current_material_id':material,'current_package_weight_g':None,'current_package_cost_inr':None,'budget_inr_per_unit':None,'location':None,'recycling_availability':None,'priority_weights':None,'scenario_assumptions':None}

@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(Settings(mode='mock',database_url=f'sqlite:///{tmp_path}/mock.db'))) as c: yield c

@pytest.fixture
def real(tmp_path,monkeypatch):
    m=types.ModuleType('ecopack_test_double')
    m.get_food_catalog=lambda:[{'food_id':'test_food','name':'Test food','sources':[SRC]}]
    m.get_material_catalog=lambda:[{'material_id':'test_material','name':'Test material','sources':[SRC]}]
    def rec(p):
        missing=p['moisture_pct'] is None
        empty=p['target_shelf_life_days']>100
        r={'material_id':'test_material','material_name':'Test material','rank':1,'overall_score':None,'score_breakdown':{},'suitability_status':'eligible','specifications':{},'estimated_impact':None,'explanation':'Test-only eligibility branch','tradeoffs':[],'confidence':'unknown','sources':[SRC]}
        return {'status':'data_unavailable' if missing else ('no_eligible_materials' if empty else 'success'),'recommendations':[] if missing or empty else [r],'rejected_materials':[{'material_id':'test_material','material_name':'Test material','reasons':['Synthetic rejection branch'],'suitability_status':'insufficient_data' if missing else 'ineligible','sources':[SRC]}] if missing or empty else [],'baseline_impact':None,'pareto_options':[] if missing or empty else ['test_material'],'warnings':['Synthetic test double only'],'data_confidence':'unknown','sources':[SRC]}
    def impact(p):
        return {'status':'data_unavailable','baseline_impact':None,'alternatives':[{'material_id':x,'impact':None,'suitability_status':'insufficient_data','warnings':['Test-only missing evidence']} for x in p['candidate_material_ids']],'warnings':[],'sources':[SRC]}
    m.recommend=rec;m.calculate_impact=impact
    monkeypatch.setitem(sys.modules,m.__name__,m)
    with TestClient(create_app(Settings(mode='real',database_url=f'sqlite:///{tmp_path}/real.db',engine_module=m.__name__))) as c: yield c,m

def test_mock_health_catalogs(client):
    h=client.get('/api/health').json(); assert h['mode']=='mock' and not h['engine_ready'] and h['database_ready']
    assert client.get('/api/foods').json()['items'][0]['food_id']=='demo_food'
    assert len(client.get('/api/materials').json()['items'])==2

def test_mock_workflow_and_history(client):
    p=assessment(); r=client.post('/api/recommend',json=p); assert r.status_code==200,r.text
    result=r.json(); assert result['status']=='mock' and result['recommendations'][0]['suitability_status']=='illustrative'
    imp=client.post('/api/impact',json={'assessment':p,'candidate_material_ids':['demo_material_a']}); assert imp.status_code==200 and imp.json()['status']=='mock'
    hist=client.get('/api/history').json(); assert hist['total']==1 and hist['items'][0]['assessment_id']==result['assessment_id'] and hist['items'][0]['request']['moisture_pct'] is None
    with client.app.state.db.session() as s:
        for model in (Assessment,RecommendationRecord,Scenario): assert s.scalar(select(func.count()).select_from(model))==1
        assert s.scalar(select(func.count()).select_from(Provenance))>0

@pytest.mark.parametrize('update',[{'moisture_pct':101},{'quantity_units':0},{'quantity_units':1.5},{'ph':15},{'food_id':'unknown'},{'current_material_id':'unknown'},{'moisture_pct':90,'fat_pct':20},{'priority_weights':{'cost':0}},{'extra':1},{'temperature_c':-300},{'quantity_units':'100'}])
def test_invalid(client,update):
    r=client.post('/api/recommend',json={**assessment(),**update}); assert r.status_code==422 and r.json()['error']['code']

def test_real_engine_success_no_eligible_missing(real):
    c,m=real; assert c.get('/api/health').json()['engine_ready']
    p=assessment('test_food','test_material')
    for update,status in [({},'data_unavailable'),({'moisture_pct':50},'success'),({'moisture_pct':50,'target_shelf_life_days':120},'no_eligible_materials')]:
        r=c.post('/api/recommend',json={**p,**update}); assert r.status_code==200,r.text; assert r.json()['status']==status
        if status!='success': assert not r.json()['recommendations']
    assert c.get('/api/history').json()['total']==3
    r=c.post('/api/impact',json={'assessment':p,'candidate_material_ids':['test_material']}); assert r.status_code==200 and r.json()['status']=='data_unavailable'

def test_engine_error_and_invalid_output(real):
    c,m=real; p=assessment('test_food','test_material')
    def fail(_): raise RuntimeError('test')
    m.recommend=fail; r=c.post('/api/recommend',json=p); assert r.status_code==503 and r.json()['error']['code']=='ENGINE_EXECUTION_ERROR'
    m.recommend=lambda _:{'status':'success'}; r=c.post('/api/recommend',json=p); assert r.status_code==502
    assert c.get('/api/history').json()['total']==0

def test_unavailable_engine(tmp_path):
    with TestClient(create_app(Settings(mode='real',database_url=f'sqlite:///{tmp_path}/missing.db',engine_module='nonexistent_ecopack_module'))) as c:
        assert c.get('/api/health').json()['status']=='degraded'; assert c.get('/api/materials').status_code==503
        assert c.post('/api/recommend',json=assessment()).status_code==503

def test_reseed_idempotent(client):
    db=client.app.state.db; e=client.app.state.engine; db.seed(e.foods,e.materials); db.seed(e.foods,e.materials)
    with db.session() as s:
        assert s.scalar(select(func.count()).select_from(FoodProfile))==1
        assert s.scalar(select(func.count()).select_from(Material))==2

def test_weather_unavailable_and_failure(client,monkeypatch):
    assert client.get('/api/weather?city=Mysuru').json()['status']=='unavailable'
    client.app.state.weather.key='fake-test-only'
    def fail(*a,**kw): raise TimeoutError()
    monkeypatch.setattr('backend.services.weather.httpx.get',fail)
    assert client.get('/api/weather?city=Mysuru').json()['status']=='unavailable'

def test_weather_success_cache(client,monkeypatch):
    import httpx
    client.app.state.weather.key='fake-test-only'
    monkeypatch.setattr('backend.services.weather.httpx.get',lambda *a,**kw:httpx.Response(200,request=httpx.Request('GET','https://example.invalid'),json={'name':'Test city','sys':{'country':'XX'},'main':{'temp':25,'humidity':60},'dt':1700000000}))
    assert client.get('/api/weather?city=Test').json()['cached'] is False
    assert client.get('/api/weather?city=Test').json()['cached'] is True

def test_scanner_manual_and_invalid(client):
    r=client.post('/api/scan',data={'manual_text':'PET HDPE RIC 5'}); assert r.status_code==200,r.text
    assert {m['code'] for m in r.json()['candidate_matches']}=={'PET','HDPE','PP'} and r.json()['requires_confirmation']
    assert client.post('/api/scan',files={'file':('x.txt',b'abc','text/plain')}).status_code==415
    assert client.post('/api/scan',files={'file':('x.png',b'abc','image/png')}).status_code==422
    assert client.post('/api/scan',files={'file':('x.png',b'x'*(5*1024*1024+1),'image/png')}).status_code==413

def test_ocr_failure(client,monkeypatch):
    Image=pytest.importorskip('PIL.Image'); tess=pytest.importorskip('pytesseract')
    image=Image.new('RGB',(20,20)); b=io.BytesIO(); image.save(b,format='PNG')
    def fail(*a,**kw): raise RuntimeError('Tesseract unavailable')
    monkeypatch.setattr(tess,'image_to_data',fail)
    r=client.post('/api/scan',files={'file':('x.png',b.getvalue(),'image/png')}); assert r.status_code==200 and r.json()['status']=='unavailable'

def test_frontend_cors_and_contract(client):
    r=client.options('/api/recommend',headers={'Origin':'http://localhost:5173','Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'}); assert r.status_code==200 and r.headers['access-control-allow-origin']=='http://localhost:5173'
    assert client.get('/api/foods',headers={'Origin':'http://localhost:5173'}).headers['access-control-allow-origin']=='http://localhost:5173'
    assert client.get('/openapi.json').json()==json.loads((ROOT/'contracts/openapi.json').read_text(encoding='utf-8'))

def test_json_safe():
    assert json_safe({'x':float('nan')})=={'x':None}
    np=pytest.importorskip('numpy'); assert json_safe(np.array([1,2]))==[1,2]

def test_unsafe_rank_rejected(real):
    c,m=real; original=m.recommend
    def bad(p):
        r=original(p); r['recommendations'][0]['suitability_status']='ineligible'; return r
    m.recommend=bad
    r=c.post('/api/recommend',json={**assessment('test_food','test_material'),'moisture_pct':50}); assert r.status_code==502

def test_real_impact_success_shape_and_guard(real):
    c,m=real; p=assessment('test_food','test_material')
    # Synthetic numeric sentinels verify transport of metrics, not scientific validity.
    metrics={'packaging_waste_kg':1.0,'food_waste_kg':2.0,'carbon_emissions_kg_co2e':3.0,'total_cost_inr':4.0,'value_type':'illustrative','assumptions':{'test_only':True},'sources':[SRC]}
    def impact(_):
        return {'status':'success','baseline_impact':metrics,'alternatives':[{'material_id':'test_material','impact':metrics,'suitability_status':'eligible','warnings':['Test only']}],'warnings':['Synthetic test double'],'sources':[SRC]}
    m.calculate_impact=impact
    r=c.post('/api/impact',json={'assessment':p,'candidate_material_ids':['test_material']}); assert r.status_code==200,r.text
    assert r.json()['alternatives'][0]['impact']['food_waste_kg']==2.0
    def bad(q):
        out=impact(q); out['alternatives'][0]['suitability_status']='ineligible'; return out
    m.calculate_impact=bad
    assert c.post('/api/impact',json={'assessment':p,'candidate_material_ids':['test_material']}).status_code==502
