#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

PYTHON=".venv/bin/python"

mkdir -p logs .run

wait_for_service() {
    local service="$1"
    local port="$2"

    echo "Waiting for $service..."

    for i in {1..30}; do
        if curl -fsS --max-time 1 \
            "http://127.0.0.1:${port}/health" \
            > /dev/null 2>&1; then

            echo "$service is healthy"
            return 0
        fi

        sleep 1
    done

    echo "ERROR: $service failed health check"
    echo "Check logs/${service}.log"
    return 1
}

# Check for port conflicts
for port in 8000 8001; do
    if lsof -tiTCP:"$port" -sTCP:LISTEN >/dev/null; then
        echo "ERROR: Port $port is already in use"
        exit 1
    fi
done

echo "Starting infrastructure..."
docker compose up -d --wait

echo "Initializing database schema..."
"$PYTHON" -m scripts.init_db

echo "Starting Payment Service..."
nohup "$PYTHON" -m uvicorn \
    services.payment_service.app.main:app \
    --port 8001 \
    > logs/payment.log 2>&1 < /dev/null &

echo $! > .run/payment.pid

wait_for_service payment 8001

echo "Starting Order Service..."
nohup "$PYTHON" -m uvicorn \
    services.order_service.app.main:app \
    --port 8000 \
    > logs/order.log 2>&1 < /dev/null &

echo $! > .run/order.pid
wait_for_service order 8000

echo "OpsPilot is ready."