#!/usr/bin/env bash
set -euo pipefail

# Run Alembic migrations (online, async env configured in app/db/migrations/env.py)

alembic -c app/db/migrations/alembic.ini upgrade head

