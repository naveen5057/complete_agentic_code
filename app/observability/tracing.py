import os, inspect, logging, time
from functools import wraps
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

log = logging.getLogger(__name__)


def setup():
    if os.getenv("OTEL_ENABLED", "false").lower() != "true":
        return
    provider = TracerProvider(
        resource=Resource.create(
            {"service.name": os.getenv("OTEL_SERVICE_NAME", "financial-rag")}
        )
    )
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)


def traced(name):
    def decorate(fn):
        def span():
            return trace.get_tracer("financial-rag").start_as_current_span(
                name, record_exception=False, set_status_on_exception=False
            )

        if inspect.iscoroutinefunction(fn):

            @wraps(fn)
            async def wrapped(*args, **kwargs):
                start = time.perf_counter()
                with span() as s:
                    try:
                        return await fn(*args, **kwargs)
                    except Exception as e:
                        s.set_status(trace.Status(trace.StatusCode.ERROR))
                        log.error("%s failed type=%s", name, type(e).__name__)
                        raise
                    finally:
                        log.info(
                            "%s duration_ms=%.1f",
                            name,
                            (time.perf_counter() - start) * 1000,
                        )

            return wrapped

        @wraps(fn)
        def wrapped(*args, **kwargs):
            start = time.perf_counter()
            with span() as s:
                try:
                    return fn(*args, **kwargs)
                except Exception as e:
                    s.set_status(trace.Status(trace.StatusCode.ERROR))
                    log.error("%s failed type=%s", name, type(e).__name__)
                    raise
                finally:
                    log.info(
                        "%s duration_ms=%.1f",
                        name,
                        (time.perf_counter() - start) * 1000,
                    )

        return wrapped

    return decorate
