"""Serve the built React app and local API together."""
import argparse
from pathlib import Path
import uvicorn

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Start the EcoPack AI workspace')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    if not (Path(__file__).resolve().parent / 'frontend/dist/index.html').is_file():
        parser.exit(1, 'Build the dashboard first: npm --prefix frontend ci, then npm --prefix frontend run build.\n')
    uvicorn.run('backend.main:app', host='127.0.0.1', port=args.port)
