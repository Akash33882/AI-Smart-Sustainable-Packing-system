"""EcoPack AI: offline, deterministic packaging decision support."""
from .core import recommend, get_material_catalog
from .impact import calculate_impact
from .validation import EngineError
__all__ = ['recommend','calculate_impact','get_material_catalog','EngineError']
