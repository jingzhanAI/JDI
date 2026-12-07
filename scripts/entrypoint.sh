#!/bin/sh

set -eu

echo "JDI: Applying database migrations..."

alembic upgrade head

echo "JDI: Database migration completed."

echo "JDI: Starting application..."

exec "$@"
