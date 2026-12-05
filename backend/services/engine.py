import importlib, json, logging, math
from engine.validation import EngineError
from pathlib import Path
from datetime import datetime,date
from collections.abc import Mapping
from pydantic import BaseModel, ValidationError
from ..config import ROOT
from ..schemas import FoodItem, MaterialItem, RecommendationResponse, ImpactResponse
from ..errors import APIError
log=logging.getLogger('ecopack.engine')
MOCK_SOURCE={'source_id':'mock_fixture','title':'Synthetic UI fixture; no scientific claim','value_type':'illustrative'}
MOCK_WARNING='MOCK DATA ONLY. Not a packaging recommendation or validated impact calculation.'

def json_safe(x):
    if isinstance(x,BaseModel): return json_safe(x.model_dump(mode='python'))
    if x is None or isinstance(x,(str,bool,int)): return x
    if isinstance(x,float): return x if math.isfinite(x) else None
    if isinstance(x,(datetime,date)): return x.isoformat()
    if isinstance(x,Mapping): return {str(k):json_safe(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)): return [json_safe(v) for v in x]
    if type(x).__module__.startswith('numpy'):
        return json_safe(x.tolist() if hasattr(x,'tolist') else x.item())
    if type(x).__module__.startswith('pandas'):
        if type(x).__name__ in ('NAType','NaTType'): return None
        if type(x).__name__=='DataFrame': return json_safe(x.to_dict(orient='records'))
        if type(x).__name__=='Series': return json_safe(x.to_dict())
    raise TypeError(f'Unsupported engine output type: {type(x).__name__}')

class EngineAdapter:
    def __init__(self,settings):
        self.settings=settings; self.module=None; self.ready=False; self.catalog_ready=False; self.foods=[]; self.materials=[]
    def initialize(self):
        try:
            if self.settings.mode=='mock':
                catalog=json.loads((Path(__file__).resolve().parents[1]/'fixtures/mock_catalog.json').read_text())
                foods,materials=catalog['foods'],catalog['materials']
            else:
                self.module=importlib.import_module('backend.services.packaging' if self.settings.engine_module=='engine' else self.settings.engine_module)
                for name in ('recommend','calculate_impact','get_material_catalog'):
                    if not callable(getattr(self.module,name,None)): raise TypeError(f'Engine missing {name}')
                materials=self.module.get_material_catalog()
                if callable(getattr(self.module,'get_food_catalog',None)): foods=self.module.get_food_catalog()
                else:
                    path=Path(self.settings.food_catalog_path)
                    foods=json.loads((ROOT/path).read_text(encoding='utf-8'))
            self.foods=[FoodItem.model_validate(x).model_dump(mode='json') for x in json_safe(foods)]
            self.materials=[MaterialItem.model_validate(x).model_dump(mode='json') for x in json_safe(materials)]
            for items,key in [(self.foods,'food_id'),(self.materials,'material_id')]:
                if not items or len({x[key] for x in items})!=len(items): raise ValueError('Empty or duplicate catalog')
            self.catalog_ready=True; self.ready=self.settings.mode=='real'
        except Exception as exc:
            self.ready=False; self.catalog_ready=False; self.foods=[]; self.materials=[]
            log.error('Engine initialization failed: %s',type(exc).__name__)
    def require_catalog(self):
        if not self.catalog_ready: raise APIError(503,'ENGINE_UNAVAILABLE','Engine or authoritative catalog unavailable. Check startup logs and configuration.')
    def validate_ids(self,assessment,candidates=()):
        self.require_catalog()
        foods={x['food_id'] for x in self.foods}; materials={x['material_id'] for x in self.materials}
        if assessment['food_id'] not in foods: raise APIError(422,'UNKNOWN_FOOD','Unknown food_id')
        ids=set(candidates)
        if assessment['current_material_id']: ids.add(assessment['current_material_id'])
        if assessment['recycling_availability']: ids.update(assessment['recycling_availability'])
        if ids-materials: raise APIError(422,'UNKNOWN_MATERIAL','Unknown material identifier',sorted(ids-materials))
    def recommend(self,assessment,aid):
        self.validate_ids(assessment)
        try:
            if self.settings.mode=='mock':
                raw={'status':'mock','recommendations':[{'material_id':'demo_material_a','material_name':'Demo material A (fictional)','rank':1,'overall_score':None,'score_breakdown':{},'suitability_status':'illustrative','specifications':{},'estimated_impact':None,'explanation':'UI fixture only; compatibility has not been assessed.','tradeoffs':['No real scientific evidence.'],'confidence':'illustrative','sources':[MOCK_SOURCE]}],'rejected_materials':[],'baseline_impact':None,'pareto_options':[],'warnings':[MOCK_WARNING],'data_confidence':'illustrative','sources':[MOCK_SOURCE]}
            else:
                raw=self._call('recommend',assessment)
                if raw.get('status')=='mock': raise ValueError('Mock response in real mode')
            response=RecommendationResponse.model_validate({**raw,'assessment_id':aid})
            known={m['material_id'] for m in self.materials}
            if any(r.material_id not in known for r in response.recommendations+response.rejected_materials): raise ValueError('Unknown engine material')
            return response
        except APIError: raise
        except (ValidationError,TypeError,ValueError,AttributeError,KeyError) as exc:
            log.error('Invalid recommendation payload: %s',type(exc).__name__)
            raise APIError(502,'ENGINE_CONTRACT_ERROR','Recommendation engine returned an invalid response') from exc
    def impact(self,request):
        self.validate_ids(request['assessment'],request['candidate_material_ids'])
        try:
            if self.settings.mode=='mock':
                raw={'status':'mock','baseline_impact':None,'alternatives':[{'material_id':i,'impact':None,'suitability_status':'illustrative','warnings':[MOCK_WARNING]} for i in request['candidate_material_ids']],'warnings':[MOCK_WARNING],'sources':[MOCK_SOURCE]}
            else:
                raw=self._call('calculate_impact',request)
                if raw.get('status')=='mock': raise ValueError('Mock response in real mode')
            response=ImpactResponse.model_validate(raw)
            if sorted(a.material_id for a in response.alternatives)!=sorted(request['candidate_material_ids']): raise ValueError('Mismatched impact candidates')
            return response
        except APIError: raise
        except (ValidationError,TypeError,ValueError,AttributeError,KeyError) as exc:
            log.error('Invalid impact payload: %s',type(exc).__name__)
            raise APIError(502,'ENGINE_CONTRACT_ERROR','Impact engine returned an invalid response') from exc
    def _call(self,name,payload):
        if not self.ready: raise APIError(503,'ENGINE_UNAVAILABLE','Real engine unavailable')
        try: result=getattr(self.module,name)(payload)
        except EngineError as exc:
            raise APIError(422,exc.code,exc.message,exc.details) from exc
        except Exception as exc:
            log.error('Engine execution failed: %s: %s',name,type(exc).__name__)
            raise APIError(503,'ENGINE_EXECUTION_ERROR','Engine calculation failed; retry or check data') from exc
        return json_safe(result)
