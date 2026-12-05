from collections.abc import Mapping
import math
class EngineError(ValueError):
    def __init__(self, code, message, details=None):
        self.code, self.message, self.details = code, message, details
        super().__init__(message)
    def as_dict(self):
        return {'error': {'code': self.code, 'message': self.message, 'details': self.details}}

def mapping(value, name):
    if hasattr(value, 'model_dump'): value = value.model_dump(mode='json')
    if not isinstance(value, Mapping): raise EngineError('INVALID_INPUT',f'{name} must be an object')
    return dict(value)

def number(value, name, lo=None, hi=None, required=False):
    if value is None and not required: return None
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or (lo is not None and value<lo) or (hi is not None and value>hi):
        raise EngineError('INVALID_INPUT', f'{name} must be a finite number in the permitted range', {'min':lo,'max':hi})
    return float(value)

def positive(value,name):
    v=number(value,name,required=True)
    if v<=0: raise EngineError('INVALID_INPUT',f'{name} must be positive')
    return v

def count(value):
    n=positive(value,'quantity_units')
    if not n.is_integer(): raise EngineError('INVALID_INPUT','quantity_units must be an integer')
    return int(n)

def obj(value,name): return {} if value is None else mapping(value,name)
