#!/bin/sh
# entrypoint.sh
#
# Container startup sequence:
#   1. Run Alembic database migrations (upgrade head)
#   2. Validate environment variables (done inside uvicorn startup hook)
#   3. Start the Uvicorn / FastAPI server
#
# Any step that fails will exit with a non-zero code and Docker will restart
# the container if restart: unless-stopped is configured.

set -e   # exit immediately on any error

echo "======================================"
echo "  Sentinel AI — Starting up"
echo "======================================"

echo "[entrypoint] Running Alembic migrations..."
python -m alembic upgrade head
echo "[entrypoint] Migrations complete."

echo "[entrypoint] Starting API server..."
exec uvicorn run_api:app \
    --host 0.0.0.0 \
    --port 8000 \
    --log-level info
