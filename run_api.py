"""
run_api.py

FastAPI server entry point.

Usage:
    python run_api.py                           # local development
    uvicorn run_api:app --host 0.0.0.0 --port 8000  # production / Docker

Swagger UI : http://localhost:8000/docs
ReDoc      : http://localhost:8000/redoc
"""

import uvicorn

from api.app import create_app

# Build the application (imported by uvicorn when used as run_api:app)
app = create_app()

if __name__ == "__main__":
    uvicorn.run(
        "run_api:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info",
    )
