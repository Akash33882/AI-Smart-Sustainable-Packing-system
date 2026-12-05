import logging
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from .schemas import ErrorResponse
log=logging.getLogger('ecopack')
class APIError(Exception):
    def __init__(self,status,code,message,details=None):
        self.status,self.code,self.message,self.details=status,code,message,details

def error(status,code,message,details=None):
    return JSONResponse(status_code=status,content={'error':{'code':code,'message':message,'details':details}})

def install(app):
    @app.exception_handler(APIError)
    async def custom(request:Request,exc:APIError): return error(exc.status,exc.code,exc.message,exc.details)
    @app.exception_handler(RequestValidationError)
    async def validation(request:Request,exc:RequestValidationError):
        return error(422,'VALIDATION_ERROR','Invalid request fields',[{'field':'.'.join(map(str,e['loc'])),'message':e['msg']} for e in exc.errors()])
    @app.exception_handler(HTTPException)
    async def http(request:Request,exc:HTTPException): return error(exc.status_code,'HTTP_ERROR',str(exc.detail))
    from sqlalchemy.exc import SQLAlchemyError
    @app.exception_handler(SQLAlchemyError)
    async def database_error(request:Request, exc:SQLAlchemyError):
        log.error('SQLite operation failed: %s', type(exc).__name__)
        return error(503, 'DATABASE_UNAVAILABLE', 'Database operation failed. Check storage availability and retry.')
    @app.exception_handler(Exception)
    async def unexpected(request:Request,exc:Exception):
        log.error('Unhandled API error: %s',type(exc).__name__)
        return error(500,'INTERNAL_ERROR','Unexpected server error')
ERROR_RESPONSES={n:{'model':ErrorResponse,'description':d} for n,d in [(400,'Bad input'),(413,'Payload too large'),(415,'Unsupported media'),(422,'Invalid request'),(500,'Internal failure'),(502,'Engine response invalid'),(503,'Service unavailable')]}
