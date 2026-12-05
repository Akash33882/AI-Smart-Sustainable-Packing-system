import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse
from .config import Settings,CONTRACT_VERSION
from .database import Database
from .services.engine import EngineAdapter
from .services.weather import WeatherService
from .api.routes import router
from .errors import install, error
log=logging.getLogger('ecopack')

# ASGI receive guard: bound body even for chunked uploads before multipart parsing.
class BodyLimit:
    def __init__(self,app,max_upload): self.app=app; self.max_upload=max_upload
    async def __call__(self,scope,receive,send):
        if scope['type']!='http': return await self.app(scope,receive,send)
        limit=self.max_upload+65536 if scope['path']=='/api/scan' else 262144
        if scope['method'] not in ('POST','PUT','PATCH'): return await self.app(scope,receive,send)
        headers=dict(scope['headers'])
        try: length=int(headers.get(b'content-length',b'0'))
        except ValueError: length=limit+1
        if length>limit: return await error(413,'PAYLOAD_TOO_LARGE','Request exceeds size limit')(scope,receive,send)
        chunks=[]; total=0
        while True:
            msg=await receive()
            if msg['type']=='http.disconnect': return
            total+=len(msg.get('body',b''))
            if total>limit: return await error(413,'PAYLOAD_TOO_LARGE','Request exceeds size limit')(scope,receive,send)
            chunks.append(msg.get('body',b''))
            if not msg.get('more_body',False): break
        consumed=False
        async def replay():
            nonlocal consumed
            if not consumed:
                consumed=True; return {'type':'http.request','body':b''.join(chunks),'more_body':False}
            return await receive()
        await self.app(scope,replay,send)

def create_app(settings=None):
    settings=settings or Settings.from_env()
    @asynccontextmanager
    async def lifespan(app):
        s=app.state; s.settings=settings; s.db=Database(settings.database_url); s.engine=EngineAdapter(settings); s.weather=WeatherService(settings.weather_api_key); s.db_initialized=False
        s.engine.initialize()
        try:
            s.db.initialize()
            if s.engine.catalog_ready: s.db.seed(s.engine.foods,s.engine.materials)
            s.db_initialized=True
        except Exception as exc: log.error('Database initialization failed: %s',type(exc).__name__)
        log.info('EcoPack mode=%s engine_ready=%s database_ready=%s',settings.mode,s.engine.ready,s.db_initialized)
        try: yield
        finally: s.db.engine.dispose()
    app=FastAPI(title='EcoPack AI',version=CONTRACT_VERSION,description='Local decision support, not food-safety certification. Mock mode is illustrative only.',lifespan=lifespan)
    app.add_middleware(BodyLimit,max_upload=settings.max_upload_bytes)
    app.add_middleware(CORSMiddleware,allow_origins=list(settings.cors_origins),allow_credentials=False,allow_methods=['GET','POST','OPTIONS'],allow_headers=['Content-Type','Accept'])
    install(app); app.include_router(router)
    from .config import ROOT
    from fastapi import HTTPException
    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles
    dist = ROOT / 'frontend' / 'dist'
    if (dist / 'index.html').is_file():
        app.mount('/assets', StaticFiles(directory=dist / 'assets'), name='assets')
        @app.get('/{page:path}', include_in_schema=False)
        def frontend(page:str):
            if page.split('/')[0] in {'api','assets'} or '.' in page:
                raise HTTPException(404, 'Resource not found')
            return FileResponse(dist / 'index.html', headers={'Cache-Control':'no-cache'})
    return app
app=create_app()
