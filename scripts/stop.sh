#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

stop_service() {
    local service="$1"
    local pid_file=".run/${service}.pid"

    if [[ ! -f "$pid_file" ]]; then
        echo "$service: No PID file found"
        return
    fi

    local pid
    pid=$(cat "$pid_file")

    if kill -0 "$pid" 2>/dev/null; then
        local command
        command=$(ps -p "$pid" -o command=)

        if [[ "$command" != *"services.${service}_service.app.main:app"* ]]; then
            echo "ERROR: PID $pid does not belong to $service"
            return 1
        fi

        echo "Stopping $service (PID: $pid)..."
        kill -TERM "$pid"

        for i in {1..15}; do
            if ! kill -0 "$pid" 2>/dev/null; then
                break
            fi
            sleep 1
        done

        if kill -0 "$pid" 2>/dev/null; then
            echo "ERROR: $service did not stop"
            return 1
        fi
    fi

    rm -f "$pid_file"
    echo "$service stopped"
}

stop_service order
stop_service payment

echo "Stopping infrastructure..."
docker compose down

echo "OpsPilot stopped."