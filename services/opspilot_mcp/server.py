import logging
import os
import json
from typing import Any
from unittest import result
import httpx

from mcp.server import MCPServer
from pathlib import Path
from mcp.server.mcpserver.exceptions import ToolError


ORDER_SERVICE_URL = os.getenv(
    "ORDER_SERVICE_URL",
    "http://127.0.0.1:8000",
)

PAYMENT_SERVICE_URL = os.getenv(
    "PAYMENT_SERVICE_URL",
    "http://127.0.0.1:8001",
)

JAEGER_QUERY_URL = os.getenv(
    "JAEGER_QUERY_URL",
    "http://127.0.0.1:16686",
)

mcp = MCPServer("OpsPilot")

def build_diagnosis(result: dict) -> dict:
    order = result.get("order") or {}
    payment = result.get("payment") or {}
    logs = result.get("logs") or []
    health = result.get("payment_service_health") or {}
    trace = result.get("trace") or {}

    order_status = order.get("status")
    payment_status = payment.get("status")

    failed_log = next(
        (
            log for log in logs
            if log.get("event") == "payment_call_failed"
        ),
        None,
    )

    if order_status == "PAID" and payment_status == "SUCCESS":
        return {
            "outcome": "SUCCESS",
            "root_cause": None,
            "confidence": "HIGH",
            "evidence": {
                "order_status": order_status,
                "payment_status": payment_status,
                "payment_service_health": health.get("status"),
                "trace_found": trace.get("trace_id") is not None,
            },
        }

    if failed_log:
        error_type = failed_log.get("error_type")
        error = failed_log.get("error", "")

        if (
            error_type == "ConnectError"
            and "Connection refused" in error
        ):
            return {
                "outcome": "FAILURE",
                "root_cause": "PAYMENT_SERVICE_CONNECTION_REFUSED",
                "confidence": "HIGH",
                "evidence": {
                    "order_status": order_status,
                    "payment_status": payment_status,
                    "error_type": error_type,
                    "error": error,
                    "payment_service_health_now": health.get("status"),
                    "trace_found": trace.get("trace_id") is not None,
                },
            }

    if order_status == "PAYMENT_FAILED":
        return {
            "outcome": "FAILURE",
            "root_cause": "UNKNOWN_PAYMENT_FAILURE",
            "confidence": "LOW",
            "evidence": {
                "order_status": order_status,
                "payment_status": payment_status,
                "payment_service_health_now": health.get("status"),
                "trace_found": trace.get("trace_id") is not None,
            },
        }

    return {
        "outcome": "UNKNOWN",
        "root_cause": None,
        "confidence": "LOW",
        "evidence": {
            "order_status": order_status,
            "payment_status": payment_status,
        },
    }

def fetch_order(order_id: str) -> dict:
    try:
        response = httpx.get(
            f"{ORDER_SERVICE_URL}/orders/{order_id}",
            timeout=5.0,
        )
        response.raise_for_status()
        return response.json()

    except httpx.TimeoutException as exc:
        raise ToolError(f'Order service request timed out') from exc
    except httpx.RequestError as exc:
        raise ToolError(f'Order service is unreachable') from exc
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            raise ToolError(
                f"Order not found: {order_id}"
            ) from exc

        raise ToolError(
            f"Order Service returned HTTP "
            f"{exc.response.status_code}"
        ) from exc
        
def fetch_payment(order_id: str) -> dict:
    try:
        response = httpx.get(
            f"{PAYMENT_SERVICE_URL}/payments/order/{order_id}",
            timeout=5.0,
        )

        if response.status_code == 404:
            return {
                "status": "NOT_FOUND",
            }

        response.raise_for_status()
        return response.json()

    except httpx.RequestError as exc:
        return {
            "status": "UNREACHABLE",
            "error": str(exc),
        }

    except httpx.HTTPStatusError as exc:
        return {
            "status": "ERROR",
            "http_status": exc.response.status_code,
        }

def fetch_logs_for_order(order_id: str) -> list[dict]:
    log_files = [
        Path("logs/order_service.jsonl"),
        Path("logs/payment_service.jsonl"),
    ]

    matches = []

    for log_file in log_files:
        if not log_file.exists():
            continue

        with log_file.open() as f:
            for line in f:
                if order_id in line:
                    try:
                        matches.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass

    return matches

def fetch_service_health(service_name: str) -> dict:
    service_urls = {
        "order": ORDER_SERVICE_URL,
        "payment": PAYMENT_SERVICE_URL,
    }

    base_url = service_urls.get(service_name.lower())

    if base_url is None:
        return {
            "service": service_name,
            "status": "UNKNOWN_SERVICE",
        }

    try:
        response = httpx.get(
            f"{base_url}/health",
            timeout=3.0,
        )
        response.raise_for_status()

        return {
            "service": service_name,
            "status": "HEALTHY",
            "details": response.json(),
        }

    except httpx.RequestError as exc:
        return {
            "service": service_name,
            "status": "UNREACHABLE",
            "error": str(exc),
        }

    except httpx.HTTPStatusError as exc:
        return {
            "service": service_name,
            "status": "UNHEALTHY",
            "http_status": exc.response.status_code,
        }
    
def fetch_trace_for_order(order_id: str) -> dict:
    response = httpx.get(
        f"{JAEGER_QUERY_URL}/api/traces",
        params={
            "service": "order-service",
            "tags": json.dumps({
                "order.id": order_id,
            }),
            "limit": 1,
        },
        timeout=5.0,
    )

    response.raise_for_status()

    data = response.json()
    traces = data.get("data", [])

    if not traces:
        return {
            "status": "NOT_FOUND",
        }

    trace_data = traces[0]
    processes = trace_data.get("processes", {})

    spans = []

    for span in trace_data.get("spans", []):
        process_id = span.get("processID")
        process = processes.get(process_id, {})

        spans.append({
            "service": process.get(
                "serviceName",
                process_id,
            ),
            "operation": span.get("operationName"),
            "duration_us": span.get("duration"),
        })

    return {
        "status": "FOUND",
        "trace_id": trace_data.get("traceID"),
        "spans": spans,
    }

@mcp.tool()
def get_order(order_id: str) ->dict[str, Any]:
    """Low-level order lookup."""
    return fetch_order(order_id)

@mcp.tool()
def get_payment(order_id: str) -> dict[str, Any]:
    """Low-level payment lookup."""
    return fetch_payment(order_id)

@mcp.tool()
def get_service_health(service_name: str) -> dict[str, Any]:
    """Check service health."""
    return fetch_service_health(service_name)

@mcp.tool()
def search_logs(order_id: str) -> dict:
    """Search service logs associated with an order."""
    return fetch_logs_for_order(order_id)

@mcp.tool()
def investigate_order(order_id: str) -> dict:
    """
    Primary OpsPilot tool for diagnosing failed or stuck orders.
    """

    order_id = order_id.strip().strip('"').strip("'")

    result = {
        "order_id": order_id,
        "order": fetch_order(order_id),
        "payment": fetch_payment(order_id),
        "logs": fetch_logs_for_order(order_id),
        "payment_service_health": fetch_service_health("payment"),
    }

    try:
        trace = fetch_trace_for_order(order_id)
        trace_summary = {
            "trace_id": trace.get("trace_id"),
            "services": [],
        }
        for span in trace.get("spans", []):
            if span["operation"] in {
                    "POST /orders",
                    "POST",
                    "POST /payments",
                }:
                trace_summary["services"].append(span)

        result["trace"] = trace_summary
    except httpx.RequestError as exc:
        result["trace"] = {
            "status": "JAEGER_UNREACHABLE",
            "error": str(exc),
        }

    except httpx.HTTPStatusError as exc:
        result["trace"] = {
            "status": "ERROR",
            "http_status": exc.response.status_code,
        }

    result["diagnosis"] = build_diagnosis(result)

    return json.dumps(result)

@mcp.tool()
def get_trace_for_order(order_id: str) -> str:
    """
    Find the distributed trace associated with an order.
    """
    order_id = order_id.strip().strip('"').strip("'")

    try:
        return json.dumps(
            fetch_trace_for_order(order_id)
        )

    except httpx.RequestError as exc:
        return json.dumps({
            "status": "JAEGER_UNREACHABLE",
            "error": str(exc),
        })

    except httpx.HTTPStatusError as exc:
        return json.dumps({
            "status": "ERROR",
            "http_status": exc.response.status_code,
        })
    
if __name__== "__main__":
    mcp.run()