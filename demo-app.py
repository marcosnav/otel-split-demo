import time
import random
import os
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.sdk.resources import Resource

# Get OTLP endpoint from environment
otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")
service_name = os.getenv("OTEL_SERVICE_NAME", "demo-service")

# Create resource
resource = Resource(attributes={
    "service.name": service_name,
    "service.version": "1.0.0",
    "deployment.environment": "demo"
})

# Setup Tracing
trace_provider = TracerProvider(resource=resource)
span_exporter = OTLPSpanExporter(
    endpoint=f"{otlp_endpoint}/v1/traces"
)
trace_provider.add_span_processor(BatchSpanProcessor(span_exporter))
trace.set_tracer_provider(trace_provider)
tracer = trace.get_tracer(__name__)

# Setup Metrics
metric_exporter = OTLPMetricExporter(
    endpoint=f"{otlp_endpoint}/v1/metrics"
)
metric_reader = PeriodicExportingMetricReader(
    metric_exporter,
    export_interval_millis=5000
)
meter_provider = MeterProvider(
    resource=resource,
    metric_readers=[metric_reader]
)
metrics.set_meter_provider(meter_provider)
meter = metrics.get_meter(__name__)

# Create metrics
request_counter = meter.create_counter(
    "http.server.requests",
    description="Total number of HTTP requests",
    unit="1"
)

response_time = meter.create_histogram(
    "http.server.duration",
    description="HTTP request duration",
    unit="ms"
)

active_connections = meter.create_up_down_counter(
    "http.server.active_connections",
    description="Number of active connections",
    unit="1"
)

# Simulate application behavior
def simulate_request():
    """Simulate an HTTP request with traces and metrics"""
    
    # Create a trace
    with tracer.start_as_current_span("handle_request") as span:
        # Simulate some attributes
        endpoint = random.choice(["/api/users", "/api/products", "/api/orders"])
        method = random.choice(["GET", "POST", "PUT"])
        status_code = random.choices([200, 201, 400, 404, 500], weights=[70, 10, 10, 5, 5])[0]
        
        span.set_attribute("http.method", method)
        span.set_attribute("http.route", endpoint)
        span.set_attribute("http.status_code", status_code)
        
        # Simulate processing time
        duration_ms = random.uniform(10, 500)
        
        # Add metrics
        request_counter.add(1, {
            "http.method": method,
            "http.route": endpoint,
            "http.status_code": status_code
        })
        
        response_time.record(duration_ms, {
            "http.method": method,
            "http.route": endpoint
        })
        
        # Simulate work with child spans
        with tracer.start_as_current_span("database_query") as db_span:
            db_span.set_attribute("db.system", "postgresql")
            db_span.set_attribute("db.operation", "SELECT")
            time.sleep(duration_ms / 2000)  # Simulate DB query
        
        with tracer.start_as_current_span("business_logic") as logic_span:
            logic_span.set_attribute("component", "user_service")
            time.sleep(duration_ms / 2000)  # Simulate business logic
        
        # Simulate errors occasionally
        if status_code >= 400:
            span.set_status(trace.Status(trace.StatusCode.ERROR, f"HTTP {status_code}"))
            span.record_exception(Exception(f"HTTP Error {status_code}"))

def main():
    print(f"Demo app started. Sending telemetry to {otlp_endpoint}")
    print("Traces -> Grafana Tempo | Metrics -> otel-tui")
    print("-" * 50)
    
    try:
        while True:
            # Simulate varying load
            num_requests = random.randint(1, 3)
            
            # Update active connections
            active_connections.add(num_requests)
            
            for _ in range(num_requests):
                simulate_request()
                print(f"Generated request with traces and metrics")
            
            active_connections.add(-num_requests)
            
            # Wait before next batch
            time.sleep(random.uniform(10, 15))
            
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        # Cleanup
        trace_provider.shutdown()
        meter_provider.shutdown()

if __name__ == "__main__":
    main()
