from fastapi import FastAPI

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
)
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter



def configure_telemetry(
    app: FastAPI,
    service_name: str,
    instrument_httpx: bool = False,
) -> None:
    resource = Resource.create({
        "service.name": service_name,
    })

    provider = TracerProvider(
        resource=resource,
    )

    provider.add_span_processor(
    BatchSpanProcessor(
        OTLPSpanExporter(
            endpoint="http://localhost:4318/v1/traces"
        )
    )
    )

    trace.set_tracer_provider(provider)

    FastAPIInstrumentor.instrument_app(app)

    if instrument_httpx:
        HTTPXClientInstrumentor().instrument()