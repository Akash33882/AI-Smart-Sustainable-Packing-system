"""Run the browser suite against a real app and disposable SQLite database."""
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep

import uvicorn

frontend = Path(__file__).resolve().parents[1]
root = frontend.parent
sys.path.insert(0, str(root))
with TemporaryDirectory() as folder, socket.socket() as sock:
    os.environ.update(ECOPACK_MODE='real', ENGINE_MODULE='engine', OPENWEATHER_API_KEY='',
                      DATABASE_URL=f'sqlite:///{Path(folder) / "browser.db"}')
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config('backend.main:app', log_level='warning'))
    worker = Thread(target=server.run, kwargs={'sockets':[sock]}, daemon=True)
    worker.start()
    try:
        deadline = monotonic() + 20
        while not server.started:
            if not worker.is_alive() or monotonic() > deadline:
                raise RuntimeError('Browser test server failed to start')
            sleep(.05)
        result = subprocess.run(['node', 'node_modules/@playwright/test/cli.js','test'], cwd=frontend,
                                env={**os.environ,'ECOPACK_TEST_URL':f'http://127.0.0.1:{port}'})
    finally:
        server.should_exit = True
        worker.join(15)
    sys.exit(result.returncode)
