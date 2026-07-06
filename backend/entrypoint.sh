#!/bin/sh
set -e

echo "Running database migrations..."
alembic upgrade head

if [ "$UVICORN_RELOAD" = "true" ]; then
    echo "Starting uvicorn (reload mode)..."
    exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
else
    echo "Starting uvicorn (workers)..."
    exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
fi
