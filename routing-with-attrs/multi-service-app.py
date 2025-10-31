import time
import random
import os
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource

# Get configuration from environment
otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")
service_name = os.getenv("SERVICE_NAME", "unknown-service")
service_team = os.getenv("SERVICE_TEAM", "unknown-team")
deployment_env = os.getenv("DEPLOYMENT_ENV", "development")

# Create resource with custom attributes
resource = Resource(attributes={
    "service.name": service_name,
    "service.version": "1.0.0",
    "service.team": service_team,
    "deployment.environment": deployment_env,
})

# Setup Tracing
trace_provider = TracerProvider(resource=resource)
span_exporter = OTLPSpanExporter(
    endpoint=f"{otlp_endpoint}/v1/traces"
)
trace_provider.add_span_processor(BatchSpanProcessor(span_exporter))
trace.set_tracer_provider(trace_provider)
tracer = trace.get_tracer(__name__)

# Service-specific configurations
SERVICE_CONFIGS = {
    "payment-service": {
        "endpoints": ["/api/payments", "/api/refunds", "/api/invoices"],
        "operations": ["process_payment", "validate_card", "check_fraud"],
        "error_rate": 0.05,
    },
    "order-service": {
        "endpoints": ["/api/orders", "/api/cart", "/api/checkout"],
        "operations": ["create_order", "update_inventory", "send_notification"],
        "error_rate": 0.03,
    },
    "user-service": {
        "endpoints": ["/api/users", "/api/profile", "/api/preferences"],
        "operations": ["get_user", "update_profile", "fetch_settings"],
        "error_rate": 0.02,
    },
    "auth-service": {
        "endpoints": ["/api/login", "/api/logout", "/api/refresh"],
        "operations": ["validate_token", "check_permissions", "audit_log"],
        "error_rate": 0.08,
    },
}

def simulate_request(config):
    """Simulate a request with traces"""
    
    endpoint = random.choice(config["endpoints"])
    method = random.choice(["GET", "POST", "PUT", "DELETE"])
    
    # Determine if this request will error
    has_error = random.random() < config["error_rate"]
    status_code = random.choice([400, 500]) if has_error else random.choice([200, 201])
    
    # Create parent span for the request
    with tracer.start_as_current_span(f"{method} {endpoint}") as span:
        span.set_attribute("http.method", method)
        span.set_attribute("http.route", endpoint)
        span.set_attribute("http.status_code", status_code)
        span.set_attribute("service.team", service_team)
        span.set_attribute("deployment.environment", deployment_env)
        
        # Simulate processing time
        duration_ms = random.uniform(10, 300)
        
        # Simulate business logic with child spans
        operation = random.choice(config["operations"])
        with tracer.start_as_current_span(operation) as op_span:
            op_span.set_attribute("operation.type", "business_logic")
            time.sleep(duration_ms / 3000)
        
        # Simulate database interaction
        with tracer.start_as_current_span("database_query") as db_span:
            db_span.set_attribute("db.system", "postgresql")
            db_span.set_attribute("db.operation", "SELECT" if method == "GET" else "INSERT")
            db_span.set_attribute("db.table", endpoint.split("/")[-1])
            time.sleep(duration_ms / 3000)
        
        # Simulate external API call (sometimes)
        if random.random() > 0.7:
            with tracer.start_as_current_span("external_api_call") as api_span:
                api_span.set_attribute("http.url", "https://api.external.com/v1/resource")
                api_span.set_attribute("http.method", "GET")
                time.sleep(duration_ms / 3000)
        
        # Handle errors
        if has_error:
            error_msg = f"HTTP {status_code}: Request failed"
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            span.record_exception(Exception(error_msg))
            print(f"[{service_name}] ❌ Error: {method} {endpoint} -> {status_code}")
        else:
            span.set_status(trace.Status(trace.StatusCode.OK))
            print(f"[{service_name}] ✓ Success: {method} {endpoint} -> {status_code}")

def main():
    config = SERVICE_CONFIGS.get(service_name)
    
    if not config:
        print(f"Unknown service: {service_name}")
        return
    
    print(f"{'='*60}")
    print(f"Service: {service_name}")
    print(f"Team: {service_team}")
    print(f"Environment: {deployment_env}")
    print(f"Sending traces to: {otlp_endpoint}")
    print(f"{'='*60}\n")
    
    try:
        while True:
            # Simulate varying request load
            num_requests = random.randint(1, 3)
            
            for _ in range(num_requests):
                simulate_request(config)
            
            # Wait before next batch
            time.sleep(random.uniform(3, 7))
            
    except KeyboardInterrupt:
        print(f"\n[{service_name}] Shutting down...")
    finally:
        trace_provider.shutdown()

if __name__ == "__main__":
    main()
