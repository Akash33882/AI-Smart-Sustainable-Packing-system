"""Regenerate canonical OpenAPI after an agreed schema change; run from repo root."""
import json
from pathlib import Path
from .main import app

def main():
    path=Path(__file__).resolve().parents[1]/'contracts/openapi.json'
    path.write_text(json.dumps(app.openapi(),indent=2)+'\n',encoding='utf-8')
if __name__=='__main__': main()
