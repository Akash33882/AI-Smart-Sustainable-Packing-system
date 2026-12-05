# EcoPack backend

The FastAPI service runs the bundled packaging engine and uses SQLAlchemy with SQLite. See the [setup guide](../README.md), [API contract](../INTEGRATION.md) and [schema](../contracts/openapi.json). To run only the API, activate the shared environment and run `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000` from the root. Explicit mock fixtures remain available for compatibility tests. Optional weather and OCR failures return structured availability information.
