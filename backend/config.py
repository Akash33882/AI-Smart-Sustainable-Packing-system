import os
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT/'backend'/'.env')
load_dotenv(ROOT/'.env')
CONTRACT_VERSION='1.1.0'
@dataclass(frozen=True)
class Settings:
    mode: str = 'real'
    database_url: str = f'sqlite:///{ROOT / "backend" / "ecopack.db"}'
    engine_module: str = 'engine'
    food_catalog_path: str = 'data/foods.json'
    cors_origins: tuple[str,...] = ('http://localhost:5173','http://127.0.0.1:5173')
    weather_api_key: str = ''
    tesseract_cmd: str = ''
    max_upload_bytes: int = 5*1024*1024
    @classmethod
    def from_env(cls):
        mode=os.getenv('ECOPACK_MODE','real').lower()
        if mode not in ('mock','real'): raise ValueError('ECOPACK_MODE must be mock or real')
        return cls(mode=mode,database_url=os.getenv('DATABASE_URL',f'sqlite:///{ROOT / "backend" / ("ecopack_"+mode+".db")}'),engine_module=os.getenv('ENGINE_MODULE','engine'),food_catalog_path=os.getenv('FOOD_CATALOG_PATH','data/foods.json'),cors_origins=tuple(x.strip() for x in os.getenv('CORS_ORIGINS','http://localhost:5173,http://127.0.0.1:5173').split(',') if x.strip()),weather_api_key=os.getenv('OPENWEATHER_API_KEY',''),tesseract_cmd=os.getenv('TESSERACT_CMD',''))
