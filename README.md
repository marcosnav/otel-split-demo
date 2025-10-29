# OpenTelemetry Signal Splitting Demo

An experimental project demonstrating how to split OpenTelemetry telemetry data by signal type, routing **traces** to Grafana Tempo and **metrics** to otel-tui using the OpenTelemetry Collector.

## 🏗️ Architecture Overview

```
┌──────────────────────────┐
│  Demo App (demo-app.py)  │ (Generates traces & metrics)
└──────┬───────────────────┘
       │ Push (OTLP/HTTP)
       │ Port 4318
       ▼
┌─────────────────────┐
│  OTel Collector     │ (Routes by signal type)
└──────┬──────┬───────┘
       │      │
       │      └─────────────────┐
       │ Push (OTLP/gRPC)       │ Push (OTLP/HTTP)
       │ Port 4317              │ Port 4318
       ▼                        ▼
┌─────────────┐         ┌─────────────┐
│   Tempo     │         │  otel-tui   │
│  (Traces)   │         │  (Metrics)  │
└──────┬──────┘         └─────────────┘
       │
       │ Pull (HTTP)
       │ Port 3200
       ▼
┌─────────────┐
│   Grafana   │ (Visualization)
└─────────────┘
```

## 🔄 Data Flow & Interaction Patterns

### Push vs Pull Model

| Component | Role | Pattern | Protocol | Port |
|-----------|------|---------|----------|------|
| **Demo App** | Producer | **Push** to Collector | OTLP/HTTP | 4318 |
| **OTel Collector** | Router | **Push** to Tempo (traces) | OTLP/gRPC | 4317 |
| **OTel Collector** | Router | **Push** to otel-tui (metrics) | OTLP/HTTP | 4318 |
| **Tempo** | Storage | Receives & stores traces | OTLP/gRPC | 4317 |
| **Grafana** | Visualizer | **Pull** from Tempo | HTTP API | 3200 |
| **otel-tui** | Visualizer | Receives & displays metrics | OTLP/HTTP | 4319 |

### Detailed Flow

#### 1️⃣ **Telemetry Generation (Demo App)**
- Python application using OpenTelemetry SDK
- Generates both traces and metrics from simulated HTTP requests
- **Pushes** all telemetry to OTel Collector via OTLP/HTTP on port 4318
- Uses batch export for efficiency

#### 2️⃣ **Signal Routing (OTel Collector)**
The collector acts as an intelligent router:
- Receives mixed telemetry (traces + metrics) on a single endpoint
- **Splits by signal type** using separate pipelines:
  - **Traces Pipeline**: `receivers → processors → OTLP exporter (Tempo)`
  - **Metrics Pipeline**: `receivers → processors → OTLP HTTP exporter (otel-tui)`
- Applies processing (batching, memory limiting) before export
- **Pushes** traces to Tempo via OTLP/gRPC (port 4317)
- **Pushes** metrics to otel-tui via OTLP/HTTP (port 4318 internal, 4319 host)

#### 3️⃣ **Trace Storage (Tempo)**
- Receives traces via OTLP/gRPC protocol
- Stores traces in local filesystem (volume: `tempo-data`)
- Exposes query API on port 3200 for retrieval
- **Passive role**: Waits for Grafana to query

#### 4️⃣ **Trace Visualization (Grafana)**
- **Pulls** trace data from Tempo's HTTP API (port 3200)
- User-driven queries via TraceQL or search interface
- Does not store data - purely a visualization layer
- Auto-configured with Tempo as datasource

#### 5️⃣ **Metrics Visualization (otel-tui)**
- Receives metrics via OTLP/HTTP protocol
- Real-time terminal UI displaying metrics as they arrive
- In-memory storage only (no persistence)
- Interactive TUI for exploring metric streams

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Git

### Running the Demo

1. **Clone the repository**:
```bash
git clone git@github.com:marcosnav/otel-split-demo.git
cd otel-split-demo
```

2. **Start all services**:
```bash
docker-compose up -d
```

3. **Verify all containers are running**:
```bash
docker-compose ps
```

All services should show as "Up".

### Accessing the UIs

#### View Traces in Grafana
1. Open http://localhost:3000
2. Navigate to **Explore** (compass icon in sidebar)
3. Ensure **Tempo** is selected as the data source
4. Example TraceQL queries to try out:
```traceql
{ span.http.status_code >= 400 }
```
```traceql
{ span.http.route = "/api/users" }
```
```traceql
{ span.http.method = "POST" && span.http.status_code >= 400 }
```

#### View Metrics in otel-tui
```bash
docker attach otel-tui
```
- Use arrow keys to navigate
- Press `Ctrl+P` then `Ctrl+Q` to detach without stopping

#### Check Demo App Logs
```bash
docker-compose logs -f demo-app
```

## 📊 Understanding the Telemetry

### Traces Generated
- **Spans**: `handle_request`, `database_query`, `business_logic`
- **Attributes**: HTTP method, route, status code, database info
- **Sampling**: All traces captured (100%)

### Metrics Generated
- `http.server.requests` (Counter): Total requests by endpoint/method/status
- `http.server.duration` (Histogram): Request latency distribution
- `http.server.active_connections` (UpDownCounter): Concurrent connections

## 🔧 Key Configuration Files

| File | Purpose |
|------|---------|
| `docker-compose.yml` | Orchestrates all services |
| `otel-collector-config.yaml` | Defines trace/metric pipelines and routing |
| `tempo-config.yaml` | Configures trace storage backend |
| `grafana-datasources.yaml` | Auto-configures Grafana → Tempo connection |
| `demo-app.py` | Generates sample telemetry data |

## 🎯 Use Cases

This architecture pattern is useful for:
- **Signal-specific backends**: Different storage optimizations for traces vs metrics
- **Cost optimization**: Route high-volume metrics to cheaper storage
- **Compliance**: Separate sensitive trace data from general metrics
- **Team separation**: Different teams owning different signal types
- **Tool migration**: Gradually migrate from one observability stack to another

## 🛠️ Troubleshooting

### No traces in Grafana?
```bash
# Check if Tempo is receiving data
docker-compose logs tempo | grep -i "trace"

# Check collector is forwarding traces
docker-compose logs otel-collector | grep -i "tempo"
```

### No metrics in otel-tui?
```bash
# Check if demo-app is running
docker-compose logs demo-app

# Check collector metric pipeline
docker-compose logs otel-collector | grep -i "metric"
```

### Port conflicts?
```bash
# Check what's using the ports
lsof -i :3000  # Grafana
lsof -i :4317  # OTel Collector gRPC
lsof -i :4318  # OTel Collector HTTP
```

## 🧹 Cleanup

```bash
# Stop all services
docker-compose down

# Remove volumes (deletes all stored data)
docker-compose down -v
```

## 📚 Learn More

- [OpenTelemetry Docs](https://opentelemetry.io/docs/)
- [OTel Collector Configuration](https://opentelemetry.io/docs/collector/configuration/)
- [Grafana Tempo](https://grafana.com/docs/tempo/latest/)
- [TraceQL Query Language](https://grafana.com/docs/tempo/latest/traceql/)
