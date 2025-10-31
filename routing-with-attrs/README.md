# OpenTelemetry Attribute-Based Routing Demo

An experimental project demonstrating how to route OpenTelemetry traces based on **resource attributes** (like service name, team, or environment) using the OTel Collector's routing processor.

## 🏗️ Architecture Overview

```
┌─────────────────┐  ┌────────────────┐  ┌───────────────┐  ┌───────────────┐
│ payment-service │  │ order-service  │  │user-service   │  │auth-service   │
│ (finance team)  │  │ (commerce team)│  │(platform team)│  │(security team)│
└────────┬────────┘  └──────┬─────────┘  └──────┬────────┘  └───────┬───────┘
         │                  │                   │                   │
         └──────────────────┴───────────────────┴───────────────────┘
                                    │
                            Push (OTLP/HTTP)
                                Port 4318
                                    │
                                    ▼
                        ┌───────────────────────┐
                        │   OTel Collector      │
                        │  (Routing Processor)  │
                        │                       │
                        │ Routes by attribute:  │
                        │ • service.name        │
                        │ • service.team        │
                        │ • deployment.env      │
                        └───────┬───────┬───────┘
                                │       │
                ┌───────────────┘       └───────────────┐
                │                                       │
        Push (OTLP/gRPC)                        Push (OTLP/gRPC)
        Port 4317                               Port 4317
                │                                       │
                ▼                                       ▼
        ┌──────────────┐                        ┌──────────────┐
        │    Jaeger    │                        │    Tempo     │
        │   (UI+DB)    │                        │  (Storage)   │
        │              │                        └──────┬───────┘
        │ Traces from: │                               │
        │ • payment    │                               │ Pull (HTTP)
        │ • order      │                               │ Port 3200
        └──────────────┘                               ▼
                                                ┌──────────────┐
                                                │   Grafana    │
                                                │              │
                                                │ Traces from: │
                                                │ • user       │
                                                │ • auth       │
                                                └──────────────┘
```

## 🔄 Data Flow & Routing Logic

### Routing Table (By Service Name)

| Service | Team | Environment | Routed To | UI Access |
|---------|------|-------------|-----------|-----------|
| **payment-service** | finance | production | Jaeger | http://localhost:16686 |
| **order-service** | commerce | production | Jaeger | http://localhost:16686 |
| **user-service** | platform | staging | Tempo | http://localhost:3000 |
| **auth-service** | security | staging | Tempo | http://localhost:3000 |

### How Routing Works

1. **Four microservices** generate traces with different attributes:
   ```yaml
   resource.attributes:
     service.name: "payment-service"
     service.team: "finance"
     deployment.environment: "production"
   ```

2. **OTel Collector receives** all traces on a single endpoint (port 4318)

3. **Routing Connector** inspects the `service.name` attribute and routes accordingly:
   ```yaml
   connectors:
     routing:
       default_pipelines: []
       error_mode: ignore
       table:
         # Route payment-service to Jaeger pipeline
         - statement: route() where attributes["service.name"] == "payment-service"
           pipelines: [traces/jaeger]
         # Route order-service to Jaeger pipeline
         - statement: route() where attributes["service.name"] == "order-service"
           pipelines: [traces/jaeger]
         # Route user-service to Tempo pipeline
         - statement: route() where attributes["service.name"] == "user-service"
           pipelines: [traces/tempo]
         # Route auth-service to Tempo pipeline
         - statement: route() where attributes["service.name"] == "auth-service"
           pipelines: [traces/tempo]
   ```

4. **Traces are pushed** to the appropriate backend:
   - Production services (payment, order) → **Jaeger**
   - Staging services (user, auth) → **Tempo** → **Grafana**

### Alternative Routing Strategies

The collector configuration can be adjusted to route by different attributes:

#### Example to Route by Environment
```yaml
- statement: route() where attributes["deployment.environment"] == "production"
  pipelines: [traces/jaeger]
```

#### Example to Route by Team
```yaml
- statement: route() where attributes["service.team"] == "production"
  pipelines: [traces/jaeger]
```

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose

### Running the Demo

1. **Start all services**:
```bash
docker-compose up -d
```

2. **Verify all containers are running**:
```bash
docker-compose ps
```

All 9 services should show as "Up".

4. **Watch the services generate traces**:
```bash
# Watch payment service
docker-compose logs -f payment-service

# Watch all services
docker-compose logs -f payment-service order-service user-service auth-service
```

### Accessing the UIs

#### View Jaeger Traces (payment-service, order-service)
1. Open http://localhost:16686
2. Select service: **payment-service** or **order-service**
3. Click **Find Traces**
4. You should see traces with attributes like:
   - `service.team`: finance / commerce
   - `deployment.environment`: production

#### View Tempo Traces via Grafana (user-service, auth-service)
1. Open http://localhost:3000
2. Navigate to **Explore**
3. Select **Tempo** datasource
4. Try these TraceQL queries:
```traceql
# Find all user-service traces
{ resource.service.name = "user-service" }

# Find all auth-service traces
{ resource.service.name = "auth-service" }

# Find traces from platform team
{ resource.service.team = "platform" }

# Find traces from staging environment
{ resource.deployment.environment = "staging" }
```

#### Verify Routing is Working

Check collector logs to see routing decisions:
```bash
docker-compose logs otel-collector | grep -i "routing"
```

## 📊 Understanding the Services

### Service Characteristics

| Service | Endpoints | Operations | Error Rate |
|---------|-----------|------------|------------|
| **payment-service** | /api/payments, /api/refunds, /api/invoices | process_payment, validate_card, check_fraud | 5% |
| **order-service** | /api/orders, /api/cart, /api/checkout | create_order, update_inventory, send_notification | 3% |
| **user-service** | /api/users, /api/profile, /api/preferences | get_user, update_profile, fetch_settings | 2% |
| **auth-service** | /api/login, /api/logout, /api/refresh | validate_token, check_permissions, audit_log | 8% |

### Trace Structure

Each trace includes:
- **Parent span**: HTTP request (e.g., `POST /api/payments`)
- **Child spans**:
  - Business logic operation
  - Database query
  - External API call (randomly)
- **Attributes**:
  - HTTP method, route, status code
  - Service team, deployment environment
  - Database system, operation, table
  - Error information (if applicable)

## 🎯 Use Cases for Attribute-Based Routing

### 1. **Team Separation**
Route traces to team-specific backends:
- Finance team → Their own Jaeger instance
- Platform team → Shared Tempo/Grafana

### 2. **Environment Isolation**
- Production traces → High-retention, reliable backend
- Staging/Dev traces → Lower-cost, shorter retention

### 3. **Cost Optimization**
- High-volume services → Cheaper storage (e.g., Tempo)
- Critical services → Premium features (e.g., Jaeger with full analysis)

### 4. **Compliance & Security**
- PCI-compliant services → Secure, isolated backend
- General services → Standard backend

### 5. **Multi-Tenancy**
- Customer A services → Backend A
- Customer B services → Backend B

### 6. **Migration Strategy**
- Legacy services → Old backend (Jaeger)
- New services → New backend (Tempo)
- Gradually migrate by changing routing rules

## 🔧 Key Configuration Files

| File | Purpose |
|------|---------|
| `docker-compose.yml` | Orchestrates 4 services + collector + 2 backends |
| `otel-collector-config.yaml` | Defines routing processor with attribute-based rules |
| `multi-service-app.py` | Simulates microservices with different attributes |
| `tempo-attribute-config.yaml` | Configures Tempo for staging services |
| `grafana-attribute-datasources.yaml` | Connects Grafana to Tempo |

## 🛠️ Troubleshooting

### No traces in Jaeger?
```bash
# Check if payment/order services are running
docker-compose logs payment-service order-service

# Check collector routing
docker-compose logs otel-collector | grep -i "jaeger"

# Verify Jaeger is receiving data
curl http://localhost:16686/api/services
```

### No traces in Tempo/Grafana?
```bash
# Check if user/auth services are running
docker-compose logs user-service auth-service

# Check collector routing
docker-compose logs otel-collector | grep -i "tempo"

# Verify Tempo health
curl http://localhost:3200/ready
```

### Routing not working?
```bash
# Verify attribute names match exactly
docker-compose logs otel-collector

# Check if services are setting attributes correctly
docker-compose exec payment-service env | grep SERVICE
```

## 🧹 Cleanup

```bash
# Stop all services
docker-compose down

# Remove volumes (deletes all stored data)
docker-compose down -v
```

## 📚 Learn More

- [OTel Routing Processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/routingprocessor)
- [Jaeger Documentation](https://www.jaegertracing.io/docs/)
- [Grafana Tempo](https://grafana.com/docs/tempo/latest/)
- [Resource Attributes](https://opentelemetry.io/docs/specs/semconv/resource/)
