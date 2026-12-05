from uuid import uuid4
from typing import Annotated
from fastapi import APIRouter,Request,Query,File,Form,UploadFile
from starlette.concurrency import run_in_threadpool
from ..schemas import (Health,ReuseRequest,FoodCatalog,MaterialCatalog,AssessmentRequest,RecommendationResponse,ImpactRequest,ImpactResponse,HistoryResponse,ScanResponse,WeatherResponse)
from ..errors import APIError,ERROR_RESPONSES
from ..config import CONTRACT_VERSION
from ..services.scanner import scan_image,result
from engine.reuse import compare_reuse

router=APIRouter(prefix='/api',responses=ERROR_RESPONSES)

@router.post('/reuse', response_model=dict[str,float])
def reuse(body:ReuseRequest):
    return compare_reuse(body.model_dump())

@router.get('/demo/biscuits', response_model=AssessmentRequest)
def biscuit_demo():
    from ..config import ROOT
    import json
    return json.loads((ROOT/'engine/examples/biscuit_assessment.json').read_text(encoding='utf-8'))

@router.get('/health',response_model=Health)
def health(request:Request):
    s=request.app.state; db=s.db.ready() and s.db_initialized
    ready=s.engine.ready and db
    return {'status':'ok' if db and s.engine.catalog_ready and (s.settings.mode=='mock' or ready) else 'degraded','mode':s.settings.mode,'engine_ready':ready,'database_ready':db,'contract_version':CONTRACT_VERSION,'warnings':['Mock mode: illustrative data only; real engine not ready.'] if s.settings.mode=='mock' else ([] if ready else ['Real engine or database unavailable.'])}
@router.get('/materials',response_model=MaterialCatalog)
def materials(request:Request):
    s=request.app.state; s.engine.require_catalog(); return {'mode':s.settings.mode,'items':s.engine.materials}
@router.get('/foods',response_model=FoodCatalog)
def foods(request:Request):
    s=request.app.state; s.engine.require_catalog(); return {'mode':s.settings.mode,'items':s.engine.foods}
@router.post('/recommend',response_model=RecommendationResponse)
def recommend(body:AssessmentRequest,request:Request):
    s=request.app.state
    if not s.db_initialized: raise APIError(503,'DATABASE_UNAVAILABLE','Database unavailable')
    payload=body.model_dump(mode='json'); response=s.engine.recommend(payload,uuid4().hex)
    s.db.store(payload,response.model_dump(mode='json'),s.settings.mode)
    return response
@router.post('/impact',response_model=ImpactResponse)
def impact(body:ImpactRequest,request:Request):
    state = request.app.state
    payload = body.model_dump(mode='json')
    response = state.engine.impact(payload)
    if body.assessment_id:
        if not state.db_initialized:
            raise APIError(503, 'DATABASE_UNAVAILABLE', 'Cannot save simulation')
        state.db.store_simulation(body.assessment_id, state.settings.mode, payload, response.model_dump(mode='json'))
    return response
@router.get('/history',response_model=HistoryResponse)
def history(request:Request,limit:Annotated[int,Query(ge=1,le=100)]=20,offset:Annotated[int,Query(ge=0)]=0):
    s=request.app.state
    if not s.db_initialized: raise APIError(503,'DATABASE_UNAVAILABLE','Database unavailable')
    return s.db.history(s.settings.mode,limit,offset)
@router.get('/weather',response_model=WeatherResponse)
def weather(request:Request,city:Annotated[str,Query(min_length=1,max_length=100)]):
    if not city.strip(): raise APIError(422,'INVALID_CITY','City must not be blank')
    return request.app.state.weather.get(city.strip())
@router.post('/scan',response_model=ScanResponse)
async def scan(request:Request,file:Annotated[UploadFile|None,File()]=None,manual_text:Annotated[str|None,Form(max_length=10000)]=None):
    if file is not None and manual_text is not None:
        await file.close(); raise APIError(422,'AMBIGUOUS_SCAN','Send an image or manual_text, not both')
    if manual_text is not None:
        if not manual_text.strip(): raise APIError(422,'EMPTY_LABEL','Enter visible label text')
        return result('manual',manual_text.strip())
    if file is None: raise APIError(422,'MISSING_IMAGE','Supply file or manual_text')
    try:
        settings=request.app.state.settings
        data=await file.read(settings.max_upload_bytes+1)
        return await run_in_threadpool(scan_image,data,file.content_type,settings)
    finally: await file.close()
