"""Idempotently seed an explicitly mock-only assessment. Never runs a real engine."""
import json
from pathlib import Path
from .config import Settings
from .main import create_app
from fastapi.testclient import TestClient

def main():
    settings=Settings.from_env()
    if settings.mode!='mock': raise SystemExit('Set ECOPACK_MODE=mock before seeding synthetic demo data.')
    payload=json.loads((Path(__file__).resolve().parents[1]/'contracts/examples/recommend.request.json').read_text())
    with TestClient(create_app(settings)) as c:
        if c.get('/api/history?limit=1').json()['total']:
            print('Demo assessment already present; skipping.'); return
        r=c.post('/api/recommend',json=payload); r.raise_for_status(); print('Mock assessment:',r.json()['assessment_id'])
if __name__=='__main__': main()
