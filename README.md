# OpenTelemetry Routing Demos

A collection of experimental projects demonstrating advanced routing capabilities of the OpenTelemetry Collector. These demos showcase different strategies for intelligently routing telemetry data to multiple backends based on signal type, resource attributes, and other criteria.

## 📦 What's Inside

This repository contains two independent demo projects, each exploring a different routing pattern:

### 1. [Routing by Signal Type](./routing-by-signal/)

Demonstrates how to split OpenTelemetry telemetry data **by signal type**, routing traces and metrics to different backends.

- **Traces** → Grafana Tempo → Grafana UI
- **Metrics** → otel-tui (Terminal UI)

**Key Learning**: How to use the OTel Collector to separate different signal types from a single application into specialized storage backends optimized for each signal type.

[📖 Read the full documentation](./routing-by-signal/README.md)

### 2. [Routing by Resource Attributes](./routing-with-attrs/)

Demonstrates how to route traces **based on resource attributes** like service name, team ownership, or deployment environment.

- **Production services** (payment, order) → Jaeger
- **Staging services** (user, auth) → Tempo → Grafana

**Key Learning**: How to use the OTel Collector's routing processor to direct telemetry from different services to team-specific or environment-specific backends.

[📖 Read the full documentation](./routing-with-attrs/README.md)

## 🎯 Why Route Telemetry?

These demos illustrate real-world patterns for:

- **Cost Optimization**: Route high-volume signals to cheaper storage
- **Team Autonomy**: Different teams own different observability backends
- **Compliance & Security**: Isolate sensitive telemetry data
- **Tool Migration**: Gradually migrate from one observability stack to another
- **Environment Separation**: Different retention policies for prod vs staging
- **Signal-Specific Optimization**: Use specialized backends (traces vs metrics vs logs)

## 🚀 Getting Started

Each demo is self-contained with its own:
- Docker Compose setup
- OTel Collector configuration
- Sample applications generating telemetry
- Backend services (Tempo, Jaeger, Grafana, etc.)

Navigate to either directory and follow the Quick Start instructions in the respective README:
- [routing-by-signal/README.md](./routing-by-signal/README.md)
- [routing-with-attrs/README.md](./routing-with-attrs/README.md)

## 🔧 Prerequisites

All demos require:
- **Docker** (20.10+)
- **Docker Compose** (2.0+)

No application code changes needed - just `docker-compose up` and explore!

## 📚 Learn More

- [OpenTelemetry Documentation](https://opentelemetry.io/docs/)
- [OTel Collector Configuration](https://opentelemetry.io/docs/collector/configuration/)
- [Routing Processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/routingprocessor)
- [OTel Connector Concept](https://opentelemetry.io/docs/collector/configuration/#connectors)
