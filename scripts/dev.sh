#!/usr/bin/env bash
set -euo pipefail

export UVICORN_PORT=${UVICORN_PORT:-8000}
export UVICORN_RELOAD=${UVICORN_RELOAD:-1}

python - <<'PY'
import os
from app.core.config import get_settings
from app.db.session import init_engine

settings = get_settings()
print(f"Using DB: {settings.DATABASE_URL}")
PY

exec uvicorn app.main:app --host 0.0.0.0 --port "$UVICORN_PORT" ${UVICORN_RELOAD:+--reload}

