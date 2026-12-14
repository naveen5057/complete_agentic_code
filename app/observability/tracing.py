import os
from functools import wraps
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

def setup():
    if os.getenv('OTEL_ENABLED','false').lower() != 'true': return
    provider=TracerProvider(resource=Resource.create({'service.name':os.getenv('OTEL_SERVICE_NAME','financial-rag')}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)

def traced(name):
    def decorate(fn):
        @wraps(fn)
        def wrapped(*args,**kwargs):
            with trace.get_tracer('financial-rag').start_as_current_span(name,record_exception=False,set_status_on_exception=False) as span:
                try: return fn(*args,**kwargs)
                except Exception:
                    span.set_status(trace.Status(trace.StatusCode.ERROR)); raise
        return wrapped
    return decorate
