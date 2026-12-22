# Real-Time Financial Fraud Detection Streaming System

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Apache Kafka](https://img.shields.io/badge/Apache_Kafka-3.8_KRaft-231F20?style=flat&logo=apachekafka&logoColor=white)](https://kafka.apache.org/)
[![Redis](https://img.shields.io/badge/Redis-7.0_Alpine-DC382D?style=flat&logo=redis&logoColor=white)](https://redis.io/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16_Alpine-4169E1?style=flat&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![LightGBM](https://img.shields.io/badge/ML-LightGBM_%2B_Isolation_Forest-FFA500?style=flat)](https://lightgbm.readthedocs.io/)
[![Tests](https://img.shields.io/badge/Tests-100%20Passed-brightgreen?style=flat&logo=pytest&logoColor=white)](tests/)
[![Code Style](https://img.shields.io/badge/Code_Style-Ruff-black?style=flat)](https://github.com/astral-sh/ruff)

A production-grade, distributed, event-driven streaming system for **real-time financial fraud detection**. Built following industry-standard **PEP 517/518 `src-layout`** architecture, it processes high-frequency payment transaction streams with sub-millisecond sliding-window feature extraction in Redis, hybrid machine learning scoring on CPU, deterministic compliance rules, micro-batched PostgreSQL persistence, and live WebSocket alert fan-out.

> [!TIP]
> **Complete Beginner?** You can run the entire system in **Zero-Docker Simulation Mode** in under 3 minutes without installing Docker, Kafka, Redis, or PostgreSQL! Jump straight to [Section 2: Beginner Fast-Track](#2-beginner-fast-track-zero-docker-simulation-in-3-minutes).

---

## Table of Contents

- [1. System Overview & Architecture](#1-system-overview--architecture)
- [2. Beginner Fast-Track: Zero-Docker Simulation in 3 Minutes](#2-beginner-fast-track-zero-docker-simulation-in-3-minutes)
- [3. Full Production Setup (With Docker Infrastructure)](#3-full-production-setup-with-docker-infrastructure)
  - [3.1 Prerequisites](#31-prerequisites)
  - [3.2 Environment & Dependency Setup](#32-environment--dependency-setup)
  - [3.3 Launch & Verify Docker Containers](#33-launch--verify-docker-containers)
- [4. End-to-End Pipeline Execution Guide](#4-end-to-end-pipeline-execution-guide)
  - [4.1 Stage 3: Train & Benchmark Hybrid ML Models](#41-stage-3-train--benchmark-hybrid-ml-models)
  - [4.2 Stage 4: Run High-Frequency Kafka Producer](#42-stage-4-run-high-frequency-kafka-producer)
  - [4.3 Stage 5: Redis Real-Time Feature Store Benchmark](#43-stage-5-redis-real-time-feature-store-benchmark)
  - [4.4 Stage 6: Real-Time Fraud Consumer Worker](#44-stage-6-real-time-fraud-consumer-worker)
  - [4.5 Stage 7: PostgreSQL Micro-Batching Persistence Buffer](#45-stage-7-postgresql-micro-batching-persistence-buffer)
  - [4.6 Stage 8: Real-Time Threat Alert Listener](#46-stage-8-real-time-threat-alert-listener)
  - [4.7 Stage 9: FastAPI WebSocket Gateway & REST Hub](#47-stage-9-fastapi-websocket-gateway--rest-hub)
  - [4.11 AWS Cloud Deployment Guide (Option 1 & Option 2)](#411-aws-cloud-deployment-guide-option-1--option-2)
    - [Option Comparison (EC2 vs Enterprise Managed AWS)](#option-comparison)
    - [Step 0: Billing Guardrail & Prerequisites](#step-0-billing-guardrail--prerequisites-both-options)
    - [Option 1: Single EC2 VM + Docker Compose ($100 Free Tier Recommended)](#option-1-single-ec2-vm--docker-compose-recommended-for-100-free-tier)
    - [Option 2: Enterprise Managed AWS (EKS + MSK + RDS + ElastiCache + ALB)](#option-2-enterprise-managed-aws-eks--msk--rds--elasticache--alb)
    - [AWS Troubleshooting Quick Reference](#aws-troubleshooting-quick-reference)
- [5. How the Detection Engine Works (Under the Hood)](#5-how-the-detection-engine-works-under-the-hood)
  - [5.1 Hybrid Machine Learning Model](#51-hybrid-machine-learning-model)
  - [5.2 Deterministic Security & Compliance Rules](#52-deterministic-security--compliance-rules)
  - [5.3 Composite Risk Score & Verdict Formulation](#53-composite-risk-score--verdict-formulation)
- [6. REST API & WebSocket Endpoint Reference](#6-rest-api--websocket-endpoint-reference)
- [7. Project Directory Tour (Standard `src-layout`)](#7-project-directory-tour-standard-src-layout)
- [8. Automated Testing & Code Quality](#8-automated-testing--code-quality)
- [9. Beginner Troubleshooting & FAQ](#9-beginner-troubleshooting--faq)
- [10. Project Roadmap & Architectural Lifecycle](#10-project-roadmap--architectural-lifecycle)

---

## 1. System Overview & Architecture

When a user initiates an online transaction (e.g. credit card payment), the bank has less than **50 milliseconds** to answer: *Is this payment legitimate, suspicious, or fraudulent?*

This repository implements the entire life cycle of an event-driven fraud prevention platform:

```mermaid
flowchart TD
    subgraph Ingestion["1. Ingestion Layer"]
        PROD["Synthetic Kafka Producer (Faker)\nKeyed by user_id | Configurable TPS"]
    end

    subgraph Streaming["2. Streaming Backbone"]
        KAFKA["Apache Kafka 3.8 (KRaft)\nTopic: transactions (3 Partitions)"]
    end

    subgraph Processing["3. Feature & Inference Engine (< 5.7 ms SLA)"]
        WORKER["Fraud Consumer Worker\n(asyncio + confluent-kafka)"]
        REDIS_FS[("Redis 7 Feature Store\nSorted Sets Sliding Windows (60s & 10m)")]
        ML["Hybrid ML Engine\nLightGBM (Supervised) + Isolation Forest (Anomaly)"]
        RULES["Deterministic Rule Engine\n(Card Testing, Spikes, OFAC, Nocturnal ATO)"]
    end

    subgraph Storage["4. Persistence & Event Fan-Out"]
        PG[("PostgreSQL 16\nMicro-Batching Buffer (< 50ms)")]
        REDIS_PS["Redis Pub/Sub\nchannel:fraud-alerts (< 0.2 ms)"]
    end

    subgraph Gateway["5. Edge Delivery & Live Operations"]
        API["FastAPI WebSocket Gateway (Port 8000)\nConnectionManager (< 2 ms)"]
        DASH["Real-Time Security Dashboard\n(Live Alert Feed & KPI Telemetry)"]
    end

    PROD -->|Produce JSON Event| KAFKA
    KAFKA -->|Poll Batch| WORKER
    WORKER <-->|Lua Atomic Read/Write| REDIS_FS
    WORKER -->|Assemble Vector| ML
    WORKER -->|Apply Overrides| RULES
    WORKER -->|Dual-Trigger Micro-Batch| PG
    WORKER -->|Threat Alerts Only| REDIS_PS
    REDIS_PS -->|Subscribe Lifespan Bridge| API
    API -->|Broadcast WebSocket Frames| DASH
```

### The 5 Core Subsystems
1. **Event Ingestion:** Transactions are published to Kafka keyed strictly by `user_id`, guaranteeing chronological intra-partition ordering.
2. **Real-Time Velocity Features:** Sliding-window statistics (e.g. transactions in last 60 seconds, cumulative spend in last 10 minutes) are extracted atomically in Redis using compiled Lua scripts in `< 0.5 ms`.
3. **Hybrid AI Inference & Rules:** Supervised LightGBM evaluates known fraud patterns, Unsupervised Isolation Forest flags novel anomalies, and hard business rules enforce regulatory compliance.
4. **Micro-Batched Persistence:** Persists scored events, rule triggers, and point-in-time feature snapshots to PostgreSQL using `asyncpg` with a 50-item / 50ms dual-trigger buffer.
5. **Real-Time Alert Fan-Out:** High-risk threats (`FLAGGED` or `REJECTED`) are broadcast via Redis Pub/Sub to a horizontally scalable FastAPI WebSocket gateway.

Detailed system blueprints and design trade-offs are documented in [docs/01-architecture.md](docs/01-architecture.md).

---

## 2. Beginner Fast-Track: Zero-Docker Simulation in 3 Minutes

Don't have Docker installed? No problem! Every single subsystem in this repository includes an **offline in-memory simulation engine** so you can learn, experiment, and run everything locally:

### Step 1: Install Dependencies
```bash
# 1. Install uv (if not already installed)
# Windows (PowerShell):
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
# Linux / macOS:
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. Synchronize all project dependencies
uv sync
```

### Step 2: Run All 120 Automated Unit Tests
```bash
uv run pytest
```
*Expected output: `120 passed` (or 119 passed, 1 skipped) in ~20 seconds.*

### Step 3: Test Saved AI Model Inference on 10 Demo Transactions
```bash
uv run fraud-infer
```
*Scores 10 sample transactions across normal, velocity attack, and impossible travel patterns, outputting structured risk scores and decisions.*

### Step 4: Run Real-Time Consumer with In-Memory Simulation
```bash
uv run fraud-consumer --mock --max-messages 25
```
*Simulates the full consumer pipeline: retrieves velocity features from an in-memory Sorted Set store, scores transactions through LightGBM and Isolation Forest, applies deterministic rules, and logs verdicts.*

### Step 5: Start the Streaming Gateway & Open Interactive Docs
```bash
uv run fraud-gateway --port 8000
```
Open your web browser:
- **Interactive Swagger Documentation:** [`http://localhost:8000/docs`](http://localhost:8000/docs)
- **Deep Health Check:** [`http://localhost:8000/healthz`](http://localhost:8000/healthz)
- **Live System Metrics:** [`http://localhost:8000/api/v1/metrics`](http://localhost:8000/api/v1/metrics)

### Step 6: Test MLOps Drift Detection & Continuous Retraining
```bash
uv run python scripts/run_retraining.py --simulate-drift --dry-run
```
*Simulates statistical data & concept drift, evaluates Population Stability Index (PSI) and KS-test statistics, fits candidate models, validates promotion gates (PR-AUC >= 0.85, P95 latency <= 3.0 ms), and outputs governance audit summary.*

---

## 3. Full Production Setup (With Docker Infrastructure)

### 3.1 Prerequisites
Ensure the following tools are installed on your machine:
- **Docker Desktop** (or Docker Engine v24+ with Compose v2.20+)
- **Git**
- **uv** (v0.4.0 or newer)
- **Python 3.12** (managed automatically via `uv` or installed locally)

### 3.2 Environment & Dependency Setup
```bash
# 1. Create your local environment configuration from template
# Windows PowerShell:
Copy-Item .env.example .env
# Linux / macOS:
cp .env.example .env

# 2. Synchronize virtual environment with all core & dev dependencies
uv sync
```

### 3.3 Launch & Verify Docker Containers
From the root directory:
```bash
# 1. Start Apache Kafka (KRaft), PostgreSQL 16, and Redis 7 in background
docker compose up -d

# 2. Check running container status
docker compose ps
```
All 3 containers should display `healthy`:
- `fraud-kafka` (Apache Kafka 3.8.0 KRaft — port 9092)
- `fraud-postgres` (PostgreSQL 16 Alpine — port 5432)
- `fraud-redis` (Redis 7.0 Alpine — port 6379)

#### Test Individual Service Health:
```bash
# Verify PostgreSQL
docker compose exec postgres pg_isready -U postgres -d fraud_detection

# Verify Redis
docker compose exec redis redis-cli ping

# Verify Kafka broker
docker compose exec kafka /opt/kafka/bin/kafka-broker-api-versions.sh --bootstrap-server localhost:9092
```

---

## 4. End-to-End Pipeline Execution Guide

Run each component in separate terminal windows to observe the live distributed pipeline in action.

### 4.1 Stage 3: Train & Benchmark Hybrid ML Models
Trains the supervised LightGBM classifier and unsupervised Isolation Forest on `data/raw/transactions_10k.csv`, evaluates PR-AUC against the validation split, benchmarks CPU latency (< 1.0 ms), and serializes the model to `artifacts/fraud_model.joblib`:
```bash
uv run fraud-train
# Or:
uv run python -m fraud_detection.ml.train
```

### 4.2 Stage 4: Run High-Frequency Kafka Producer
Streams realistic transactions generated with `Faker` alongside injected fraud attacks (velocity bursts, impossible travel, high-dollar outliers):
```bash
# 1. Stream 50 transactions per second into Kafka topic 'transactions' with 2% anomaly injection:
uv run python scripts/run_producer.py --tps 50 --anomaly-rate 0.02

# Or using the installed CLI entrypoint:
uv run fraud-producer --tps 50 --anomaly-rate 0.02

# 2. Offline Dry-Run Mode (emits 10 formatted events to console without requiring Kafka):
uv run python scripts/run_producer.py --dry-run --max-events 10
```

### 4.3 Stage 5: Redis Real-Time Feature Store Benchmark
Validates sliding-window velocity aggregations using atomic Lua scripts under concurrent load:
```bash
# 1. Run concurrency benchmark against live Redis (5,000 ops across 50 async workers):
uv run python scripts/run_benchmark.py --num-ops 5000 --concurrency 50

# Or using the installed CLI entrypoint:
uv run fraud-redis-benchmark --num-ops 5000 --concurrency 50

# 2. Inspect active Sorted Set keys and verify 30-minute key TTL in Redis:
docker compose exec redis redis-cli KEYS "user:*:tx_history"
docker compose exec redis redis-cli TTL "user:<user_id>:tx_history"
```

### 4.4 Stage 6: Real-Time Fraud Consumer Worker
Pulls batches from Kafka, extracts Redis velocity features, executes ML models and deterministic rules, scores risk, and routes verdicts:
```bash
# 1. Start continuous Kafka fraud consumer worker:
uv run python scripts/run_consumer.py --auto-offset-reset latest

# Or using the installed CLI entrypoint:
uv run fraud-consumer --auto-offset-reset latest

# 2. Run simulation mode (stops after 50 transactions without requiring Kafka):
uv run fraud-consumer --mock --max-messages 50
```

### 4.5 Stage 7: PostgreSQL Micro-Batching Persistence Buffer
Persists evaluated transactions, rule triggers, and point-in-time feature snapshots into PostgreSQL:
```bash
# 1. Run standalone micro-batch persistence worker demo (persists 100 transactions):
uv run python scripts/run_persistence_worker.py --count 100

# In offline simulation mode:
uv run python scripts/run_persistence_worker.py --count 100 --mock

# 2. Inspect persisted records and summary metrics directly in PostgreSQL:
docker compose exec postgres psql -U postgres -d fraud_detection -c "SELECT status, count(*), round(avg(risk_score), 4) as avg_risk, round(sum(amount), 2) as volume FROM transactions GROUP BY status;"
```

### 4.6 Stage 8: Real-Time Threat Alert Listener
Subscribes to Redis Pub/Sub channel `channel:fraud-alerts` and formats live threat cards in the terminal:
```bash
# 1. Run terminal threat alert subscriber:
uv run python scripts/listen_alerts.py --mock --max-alerts 10

# Or via installed entrypoint:
uv run fraud-listen-alerts --mock --max-alerts 10

# 2. In live Docker mode, subscribe directly using redis-cli:
docker compose exec redis redis-cli SUBSCRIBE channel:fraud-alerts
```

### 4.7 Stage 9: FastAPI WebSocket Gateway & REST Hub
Starts the ASGI streaming server bridging Redis Pub/Sub alerts to web browsers over WebSockets:
```bash
# 1. Launch FastAPI gateway server:
uv run python scripts/run_gateway.py --port 8000

# Or via installed entrypoint:
uv run fraud-gateway --port 8000

# Or via Uvicorn directly:
uv run uvicorn main:app --port 8000 --reload
```

### 4.8 Stage 10: Real-Time Operations Dashboard & Stress/Chaos Testing
Launch the mission control operations dashboard, run sustained 100+ TPS load tests, and verify consumer crash resilience:
```bash
# 1. Open the Real-Time Mission Control Dashboard in your browser:
# Start the gateway server (if not already running)
uv run python scripts/run_gateway.py --port 8000
# Navigate to: http://localhost:8000/dashboard/

# 2. Run sustained 100+ TPS end-to-end stress test benchmark (profiles per-hop latencies):
uv run python scripts/stress_test.py --mock --tps 100 --duration 5

# 3. Run chaos engineering worker crash and offset recovery verification harness:
uv run python scripts/chaos_test.py --mock
```

### 4.9 Stage 11: MLOps: Experiment Tracking, Model Registry & Continuous Retraining
Monitors statistical feature drift (Population Stability Index [PSI], Kolmogorov-Smirnov [KS-test]), tracks experiments, validates model governance gates, and executes continuous retraining:
```bash
# 1. Baseline Drift Check: Normal check on live batches (retraining skipped if PSI < 0.10):
uv run python -W ignore scripts/run_retraining.py

# 2. Simulated Drift Trial (Dry-Run): Injects 3.5x amount spike to test detection & quality gates without replacing active production model:
uv run python -W ignore scripts/run_retraining.py --simulate-drift --dry-run

# 3. Automated Retraining & Live Promotion: Evaluates gates and promotes new Champion model (updates artifacts/fraud_model.joblib):
uv run python -W ignore scripts/run_retraining.py --simulate-drift

# 4. Force Retraining: Immediately retrain candidate models, evaluate gates, and update registry:
uv run python -W ignore scripts/run_retraining.py --force

# 5. Instant Built-in MLOps Dashboard (Opens interactive HTML dashboard in default browser):
uv run python scripts/visualize_mlops.py

# 6. Official MLflow UI (Zero-Error SQLite Backend on http://localhost:5002):
# First, sync tracked runs to SQLite database:
uv run python -c "import json, glob, mlflow; mlflow.set_tracking_uri('sqlite:///mlflow.db'); [ (mlflow.set_experiment(d['experiment']), mlflow.start_run(run_name=d['run_name']), mlflow.log_params(d.get('params',{})), mlflow.log_metrics(d.get('metrics',{})), mlflow.end_run()) for p in glob.glob('artifacts/mlruns/*/*/run_meta.json') for d in [json.load(open(p))] ]; print('Synced to MLflow DB!')"
# Then launch MLflow UI single-worker server:
uv run mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5002 --workers 1

# 7. Run MLOps Automated Test Suite (12 unit and integration tests):
uv run pytest tests/test_mlops.py -v

# 8. Clean all Stage 11 MLOps Artifacts (Reset to clean state):
Remove-Item -Recurse -Force ./mlruns, ./mlflow.db, artifacts/mlruns, artifacts/model_registry, artifacts/mlops_dashboard.html, artifacts/candidate_model_*.joblib, artifacts/mlflow.db -ErrorAction SilentlyContinue
```

### 4.10 Stage 12: CI/CD Quality Gates & Multi-Stage Container Packaging
Run local CI quality gates (`ruff`, `mypy`, `pytest --cov`), verify CI/CD workflow & Dockerfile definitions, or build the lean multi-stage Docker images:
```bash
# 1. Run Ruff linter & Mypy static type checker:
uv run ruff check .
uv run mypy src/fraud_detection

# 2. Verify Stage 12 CI/CD workflows & multi-stage Dockerfile specifications:
uv run pytest tests/test_cicd.py -v

# 3. Build multi-stage production Docker images locally:
docker build -f Dockerfile.producer -t fraud-producer:latest .
docker build -f Dockerfile.consumer -t fraud-consumer:latest .
docker build -f Dockerfile.api -t fraud-api:latest .
```

### 4.11 AWS Cloud Deployment Guide (Option 1 & Option 2)

This repository can be deployed on AWS using either a **cost-optimized single EC2 VM** (best for a **$100 AWS Free Tier / credit** budget and short demos) or a **full enterprise managed architecture** (`VPC` + `EKS` + `MSK` + `RDS` + `ElastiCache` + `ALB` + `ECR` + `Secrets Manager`).

#### Option Comparison

| Dimension | Option 1: Single EC2 + Docker Compose | Option 2: Enterprise Managed AWS |
| :--- | :--- | :--- |
| **Stack** | 1x EC2 (`t3.xlarge` or `t3.large` + swap) running all 6 containers via `docker-compose.prod.yml` | EKS (or ECS Fargate) + Amazon MSK (3 brokers) + RDS PostgreSQL 16 + ElastiCache Redis 7 + ALB + ECR + Secrets Manager |
| **Setup Time** | ~10 minutes | ~45–60 minutes |
| **2-Hour Test Cost** | **~$0.30–$0.40** (`t3.xlarge`) | **~$1.50–$4.00** (only if deleted immediately after testing!) |
| **Idle Billing Risk** | **Low** (`Stop` stops compute billing; only small EBS fee) | **High** (EKS Control Plane, NAT Gateway, ALB, MSK bill hourly even with 0 traffic until **deleted**) |
| **High Availability** | Single-node (dev/demo/portfolio) | Multi-AZ HA, auto-scaling, managed failover |
| **Best For** | Quick live deployment, demos, interviews on $100 budget | Real production workloads & hands-on enterprise cloud learning |

> [!WARNING]
> **Critical for $100 AWS Credit Users:** Never leave **Option 2** (`EKS`, `MSK`, `RDS`, `ElastiCache`, `NAT Gateway`, `ALB`) running overnight. Stopping nodes does **not** stop all hourly charges—always complete the [Cleanup Checklist](#option-2-full-cleanup-checklist-avoid-hidden-billing) as soon as testing finishes.

---

#### Step 0: Billing Guardrail & Prerequisites (Both Options)

1. **Create an AWS Billing Budget Alert first:**
   - Open **AWS Console → Billing and Cost Management → Budgets → Create budget**.
   - Choose **Cost budget** (Monthly), set amount to **`$50`** (or **`$80`**), and configure email alerts at **50%**, **80%**, and **100%**.
2. **Choose a low-latency AWS Region** (e.g., `ap-south-1` Mumbai, `ap-southeast-1` Singapore, or `us-east-1` N. Virginia). Keep all resources in the **same region** to avoid cross-region data transfer fees.
3. *(Optional for Option 2)* Install local CLI tools:
   - `aws` CLI v2 (`aws configure`)
   - `kubectl`
   - `eksctl` (or Terraform)
   - `docker` (with Buildx)

---

#### Option 1: Single EC2 VM + Docker Compose (Recommended for $100 Free Tier)

All 6 services in [`docker-compose.prod.yml`](docker-compose.prod.yml) have the following memory limits (**~9.2 GB total**):

| Service | Container Name | Memory Limit | Exposed Port |
| :--- | :--- | :--- | :--- |
| `kafka` (KRaft) | `fraud-kafka` | `2560m` (JVM `-Xmx1536M`) | `127.0.0.1:9092` (internal only) |
| `postgres` (16) | `fraud-postgres` | `2048m` | `127.0.0.1:5432` (internal only) |
| `consumer` | `fraud-consumer` | `2048m` | — |
| `redis` (7) | `fraud-redis` | `1024m` (`maxmemory 768mb`) | `127.0.0.1:6379` (internal only) |
| `api` (FastAPI) | `fraud-api` | `1024m` | `80:8000` and `8000:8000` |
| `producer` | `fraud-producer` | `512m` | — |

##### 1.1 Launch the EC2 Instance
In **AWS Console → EC2 → Launch instance**:
- **Name:** `fraud-detection-demo`
- **AMI:** `Ubuntu Server 24.04 LTS (HVM), SSD Volume Type` (`64-bit x86`)
- **Instance type:**
  - **Recommended (short test, zero tweaking):** `t3.xlarge` (4 vCPU, **16 GB RAM**)
  - **Budget / Free-tier alternative:** `t3.large` or `m7i-flex.large` (2 vCPU, **8 GB RAM**) + **4 GB swap file** (Step 1.3)
- **Key pair:** Create a new RSA `.pem` key pair (e.g., `fraud-demo-key.pem`) and store it safely.
- **Storage:** **`30 GiB` `gp3`** root volume *(do not leave at default `8 GiB` — Docker images and Kafka/Postgres volumes need extra space)*.
- **Security Group (Firewall Rules):**

| Type | Protocol | Port | Source | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| SSH | TCP | `22` | **My IP** | Secure SSH access only from your machine |
| HTTP | TCP | `80` | `0.0.0.0/0` | FastAPI gateway, `/dashboard/`, `/mlops`, WebSocket |
| HTTPS | TCP | `443` | `0.0.0.0/0` | *(Optional)* Enable only if configuring a domain + SSL |

> Keep ports `9092`, `5432`, and `6379` **closed** in the Security Group. `docker-compose.prod.yml` already binds them to `127.0.0.1`.

##### 1.2 SSH into the EC2 Instance
```bash
# On Linux / macOS / WSL (restrict key permissions first):
chmod 400 ~/Downloads/fraud-demo-key.pem
ssh -i ~/Downloads/fraud-demo-key.pem ubuntu@<EC2_PUBLIC_IP>

# On Windows PowerShell:
ssh -i "$HOME\Downloads\fraud-demo-key.pem" ubuntu@<EC2_PUBLIC_IP>
```
> [!TIP]
> - **Browser `EC2 Instance Connect`:** If connecting from the AWS Console fails with `Error establishing SSH connection`, either use PowerShell SSH above or temporarily allow SSH (`22`) from `0.0.0.0/0` in your Security Group.
> - **Windows `.pem` `bad permissions` / `Permission denied`:** Copy the key to `$HOME\.ssh\` and restrict permissions:
>   ```powershell
>   Copy-Item "$HOME\Downloads\fraud-demo-key.pem" "$HOME\.ssh\fraud-demo-key.pem" -Force
>   icacls "$HOME\.ssh\fraud-demo-key.pem" /inheritance:r
>   icacls "$HOME\.ssh\fraud-demo-key.pem" /grant:r "${env:USERDOMAIN}\${env:USERNAME}:R"
>   ```

##### 1.3 Install Docker Engine, Compose Plugin & Optional Swap
```bash
# 1. Update packages & install prerequisites
sudo apt-get update && sudo apt-get upgrade -y
sudo apt-get install -y ca-certificates curl gnupg git

# 2. Install official Docker Engine + Compose v2 plugin
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# 3. Allow 'ubuntu' user to run docker without sudo
sudo usermod -aG docker ubuntu
newgrp docker

# 4. Verify Docker & Compose
docker --version && docker compose version

# 5. (Required ONLY if you chose t3.large 8 GB RAM — skip on t3.xlarge)
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
free -h
```

##### 1.4 Clone Repository & Create `.env`
```bash
git clone https://github.com/abubinfahd/realtime-fraud-detection.git
cd realtime-fraud-detection

# Optional: switch to aws-deploy branch if deploying from this branch
git checkout aws-deploy

# Create production .env file (replace CHANGE_ME with a strong random password)
cat <<'EOF' > .env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=CHANGE_ME_STRONG_PASSWORD_123
POSTGRES_DB=fraud_detection
KAFKA_CLUSTER_ID=MkU3OEVBNTcwNTJENDM2Qk
PRODUCER_TARGET_TPS=25
PRODUCER_ANOMALY_RATE=0.05
CONTAINER_REGISTRY=ghcr.io/abubinfahd/realtime-fraud-detection
IMAGE_TAG=latest
EOF
```

##### 1.5 Start the 6-Service Production Stack
Choose **Path A** (fastest, uses prebuilt GHCR images) or **Path B** (builds images directly on EC2):

**Path A — Pull prebuilt images from GHCR (Recommended):**
```bash
# Only needed if GHCR packages are private:
# echo "<GITHUB_PAT_WITH_READ_PACKAGES>" | docker login ghcr.io -u <GITHUB_USERNAME> --password-stdin

docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d
```

**Path B — Build images directly on EC2 (No GHCR access required):**
> [!IMPORTANT]
> `artifacts/*` is gitignored, so `artifacts/fraud_model.joblib` is **not** in Git. Both `Dockerfile.api` and `Dockerfile.consumer` copy this file at build time—train it once before building locally!

```bash
# 1. Install OpenMP runtime (required by LightGBM on Ubuntu)
sudo apt-get install -y libgomp1

# 2. Install uv & generate artifacts/fraud_model.joblib
curl -LsSf https://astral.sh/uv/install.sh | sh
source "$HOME/.local/bin/env"
uv sync
uv run fraud-train

# Optional: train using a custom CSV uploaded via scp (e.g. ~/data.csv):
#   (from local PowerShell) scp -i "$HOME\.ssh\fraud-demo-key.pem" "path\to\transactions.csv" ubuntu@<EC2_PUBLIC_IP>:~/data.csv
#   uv run fraud-train --data-path ~/data.csv

# 3. Build all 3 application images & start the full 6-service stack
docker compose -f docker-compose.prod.yml up -d --build
```

##### 1.6 Verify Deployment & Test Live Endpoints
Wait ~30–60 seconds for Kafka, PostgreSQL, and Redis healthchecks to turn green:
```bash
# 1. Check all 6 containers are Up (healthy where defined)
docker compose -f docker-compose.prod.yml ps

# 2. Tail logs if any service is restarting
docker compose -f docker-compose.prod.yml logs -f --tail=50 api consumer producer

# 3. Verify database ingestion
docker compose -f docker-compose.prod.yml exec postgres \
  psql -U postgres -d fraud_detection -c "SELECT status, count(*), round(avg(risk_score), 4) AS avg_risk FROM transactions GROUP BY status;"

# 4. Verify Redis velocity keys
docker compose -f docker-compose.prod.yml exec redis redis-cli KEYS "user:*:tx_history" | head -n 5

# 5. Probe API health locally on the VM
curl -s http://localhost/healthz | python3 -m json.tool
```

Open these URLs in your browser (replace `<EC2_PUBLIC_IP>`):
- **Live Operations Dashboard (WebSocket):** `http://<EC2_PUBLIC_IP>/dashboard/`
- **MLOps Mission Control:** `http://<EC2_PUBLIC_IP>/mlops`
- **Swagger UI (test `POST /api/v1/predict`):** `http://<EC2_PUBLIC_IP>/docs`
- **Health Probe:** `http://<EC2_PUBLIC_IP>/healthz`
- **Gateway Metrics:** `http://<EC2_PUBLIC_IP>/api/v1/metrics`

##### 1.7 *(Optional)* Enable HTTPS (`wss://`) with Caddy + Domain
If you point a domain (e.g., `fraud.example.com`) `A` record to `<EC2_PUBLIC_IP>`:
1. Open **HTTPS (`443`)** in the EC2 Security Group.
2. Remap `fraud-api` in `docker-compose.prod.yml` so host port `80` is free for Caddy (leave `"8000:8000"`).
3. Install Caddy and configure `/etc/caddy/Caddyfile`:
   ```caddyfile
   fraud.example.com {
       reverse_proxy localhost:8000
   }
   ```
4. `sudo systemctl reload caddy` — Caddy automatically provisions a Let's Encrypt TLS certificate and upgrades WebSockets to `wss://`.

##### 1.8 Stop or Terminate After Testing (Save Your $100 Credit)
- **Pause & resume later (keeps data & images):**
  - AWS Console → **EC2 → Instances → Select instance → Instance state → Stop instance**
  - *(Compute billing stops immediately; only `30 GiB gp3` EBS storage accrues ~$2.40/month if left stopped.)*
- **Delete completely ($0 ongoing cost):**
  - AWS Console → **EC2 → Instances → Select instance → Instance state → Terminate instance** (confirm EBS volume deletes on termination).

---

#### Option 2: Enterprise Managed AWS (EKS + MSK + RDS + ElastiCache + ALB)

This architecture mirrors a real high-availability financial production platform across multiple Availability Zones (AZs):

```mermaid
flowchart TD
    USER["Users / Analysts\n(HTTPS + WSS)"] --> ALB["AWS Application Load Balancer\n(ACM TLS + WAF, Public Subnets)"]

    subgraph VPC["AWS VPC (Multi-AZ)"]
        subgraph EKS["Amazon EKS Cluster (Private Subnets)"]
            API["fraud-api Deployment\n(2+ Replicas, Port 8000)"]
            CONS["fraud-consumer Deployment\n(3 Replicas = 3 Partitions)"]
            PROD["fraud-producer Deployment\n(1 Replica)"]
        end

        MSK[("Amazon MSK (Kafka)\n3 Brokers | RF=3 | min.ISR=2")]
        RDS[("Amazon RDS PostgreSQL 16\nMulti-AZ")]
        REDIS[("Amazon ElastiCache Redis 7\nReplication Group (Multi-AZ)")]
    end

    ECR["Amazon ECR\n(Container Images)"] -.-> EKS
    SM["AWS Secrets Manager\n+ IRSA IAM Roles"] -.-> EKS
    S3["Amazon S3\n(Model Artifacts)"] -.-> EKS
    CW["CloudWatch Logs & Metrics"]
    EKS --> CW

    ALB --> API
    PROD -->|acks=all + idempotence| MSK
    MSK --> CONS
    CONS <--> REDIS
    CONS --> RDS
    API <--> REDIS
    API --> RDS
```

> [!WARNING]
> **Codebase Compatibility Notes (Read Before Deploying Option 2):**
> 1. **Amazon MSK Auth/TLS:** `src/fraud_detection/streaming/config.py` (`to_librdkafka_dict`) and `FraudConsumer` currently configure `librdkafka` without `security.protocol=SSL` or `SASL_SSL`. For a quick lab test inside private subnets, select **Unauthenticated access (plaintext port `9092`)** restricted strictly by Security Group to the EKS node group SG. For hardened production TLS/IAM, add `security.protocol` / `sasl.*` settings to `ProducerConfig` and `FraudConsumer`.
> 2. **ElastiCache Redis TLS:** `Settings.redis_url` in `src/fraud_detection/core/config.py` uses the `redis://` scheme (not `rediss://`). For quick testing inside private subnets, disable in-transit encryption (locked down by SG), or update `redis_url` to `rediss://` when enabling encryption in transit.
> 3. **ElastiCache Mode:** Create the Redis replication group with **Cluster mode disabled** so atomic multi-command Lua scripts (`user:{id}:tx_history`) and Redis Pub/Sub (`channel:fraud-alerts`) work identically to standalone Redis.
> 4. **Kafka Durability Env Vars:** This repo already defaults to `KAFKA_PRODUCER_ACKS=all` and `KAFKA_PRODUCER_ENABLE_IDEMPOTENCE=true`, and exposes `KAFKA_TOPIC_PARTITIONS`, `KAFKA_TOPIC_REPLICATION_FACTOR`, and `KAFKA_TOPIC_MIN_INSYNC_REPLICAS`.

##### 2.1 Set Shell Variables
```bash
export AWS_REGION="ap-south-1"   # Change to your preferred region
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export PROJECT="fraud-detection"
export CLUSTER_NAME="eks-fraud-demo"
```

##### 2.2 Build & Push All 3 Images to Amazon ECR
Remember to train `artifacts/fraud_model.joblib` first if it does not exist locally:
```bash
# 1. Ensure model artifact exists (gitignored!)
uv sync && uv run fraud-train

# 2. Create 3 ECR repositories
for svc in fraud-api fraud-consumer fraud-producer; do
  aws ecr create-repository --repository-name "$svc" --region "$AWS_REGION" || true
done

# 3. Login Docker to ECR
aws ecr get-login-password --region "$AWS_REGION" | \
  docker login --username AWS --password-stdin "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

# 4. Build & push linux/amd64 images
for svc in api consumer producer; do
  docker build --platform linux/amd64 -f "Dockerfile.${svc}" -t "fraud-${svc}:latest" .
  docker tag "fraud-${svc}:latest" "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/fraud-${svc}:latest"
  docker push "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/fraud-${svc}:latest"
done
```

##### 2.3 Provision VPC & EKS Cluster (with `eksctl`)
```bash
# Creates a dedicated Multi-AZ VPC (public + private subnets + NAT) and EKS cluster (~15–20 min)
eksctl create cluster \
  --name "$CLUSTER_NAME" \
  --region "$AWS_REGION" \
  --nodegroup-name "fraud-workers" \
  --node-type "t3.medium" \
  --nodes 2 \
  --nodes-min 2 \
  --nodes-max 4 \
  --managed \
  --node-private-networking

# Capture VPC ID, Private Subnets, and Worker Security Group for RDS / Redis / MSK
export VPC_ID=$(aws eks describe-cluster --name "$CLUSTER_NAME" --region "$AWS_REGION" \
  --query "cluster.resourcesVpcConfig.vpcId" --output text)
export NODE_SG=$(aws eks describe-cluster --name "$CLUSTER_NAME" --region "$AWS_REGION" \
  --query "cluster.resourcesVpcConfig.clusterSecurityGroupId" --output text)
echo "VPC_ID=$VPC_ID | NODE_SG=$NODE_SG"
```

##### 2.4 Provision Managed Data Services (in the SAME VPC & Private Subnets)
Create dedicated Security Groups allowing **only `$NODE_SG`** inbound access:
- **RDS PostgreSQL 16** (`db.t4g.micro` or `db.t3.small` for testing; `Multi-AZ` enabled for real prod):
  - Inbound SG rule: TCP `5432` from `$NODE_SG`
  - Initial DB name: `fraud_detection`, Master user: `postgres`, strong password
  - **Initialize schema** (from a bastion/temporary pod inside the VPC):
    ```bash
    psql "postgresql://postgres:<DB_PASSWORD>@<RDS_ENDPOINT>:5432/fraud_detection" -f database/init.sql
    ```
- **Amazon ElastiCache for Redis 7** (`cache.t4g.micro` for testing; Multi-AZ Replication Group with **Cluster mode disabled** for prod):
  - Inbound SG rule: TCP `6379` from `$NODE_SG`
  - Encryption in transit: **Disabled** (unless you update `Settings.redis_url` to `rediss://`)
- **Amazon MSK (Managed Streaming for Apache Kafka)** *(takes ~20–30 min to create)*:
  - 3 brokers across 3 AZs (`kafka.t3.small` for lab tests; `kafka.m5.large`+ for prod)
  - Inbound SG rule: TCP `9092` (plaintext) from `$NODE_SG`
  - Access control: **Unauthenticated plaintext** (see compatibility note above; lock down strictly via SG!)
  - Copy the **Plaintext Bootstrap Brokers** string (e.g., `b-1.xxx:9092,b-2.xxx:9092,b-3.xxx:9092`).
  - Configure topic durability (`KAFKA_TOPIC_REPLICATION_FACTOR=3`, `KAFKA_TOPIC_MIN_INSYNC_REPLICAS=2`, `KAFKA_TOPIC_PARTITIONS=3`).

*(Optional Production Hardening)*:
- Store `POSTGRES_PASSWORD` (and `REDIS_PASSWORD` if enabled) in **AWS Secrets Manager** and sync via **External Secrets Operator** with **IRSA** (IAM Roles for Service Accounts) instead of static Kubernetes Secrets.
- Upload `artifacts/fraud_model.joblib` to a versioned **S3 bucket** to decouple model updates from Docker image rebuilds.

##### 2.5 Deploy Kubernetes Manifests to EKS
1. Create namespace and secret:
   ```bash
   kubectl create namespace fraud

   kubectl -n fraud create secret generic fraud-secrets \
     --from-literal=POSTGRES_USER="postgres" \
     --from-literal=POSTGRES_PASSWORD="<RDS_PASSWORD>"

   kubectl -n fraud create configmap fraud-config \
     --from-literal=ENVIRONMENT="production" \
     --from-literal=USE_MOCK_STORES="false" \
     --from-literal=POSTGRES_HOST="<RDS_ENDPOINT>" \
     --from-literal=POSTGRES_PORT="5432" \
     --from-literal=POSTGRES_DB="fraud_detection" \
     --from-literal=REDIS_HOST="<ELASTICACHE_PRIMARY_ENDPOINT>" \
     --from-literal=REDIS_PORT="6379" \
     --from-literal=KAFKA_BOOTSTRAP_SERVERS="<MSK_BOOTSTRAP_BROKERS>" \
     --from-literal=KAFKA_TOPIC_TRANSACTIONS="transactions" \
     --from-literal=KAFKA_PRODUCER_ACKS="all" \
     --from-literal=KAFKA_PRODUCER_ENABLE_IDEMPOTENCE="true" \
     --from-literal=KAFKA_TOPIC_PARTITIONS="3" \
     --from-literal=KAFKA_TOPIC_REPLICATION_FACTOR="3" \
     --from-literal=KAFKA_TOPIC_MIN_INSYNC_REPLICAS="2"
   ```

2. Apply workloads (`fraud-deploy.yaml` — replace `<ACCOUNT_ID>` and `<REGION>`):
   ```yaml
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: fraud-api
     namespace: fraud
   spec:
     replicas: 2
     selector:
       matchLabels:
         app: fraud-api
     template:
       metadata:
         labels:
           app: fraud-api
       spec:
         containers:
           - name: api
             image: <ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com/fraud-api:latest
             ports:
               - containerPort: 8000
             envFrom:
               - configMapRef: { name: fraud-config }
               - secretRef: { name: fraud-secrets }
             readinessProbe:
               httpGet: { path: /readyz, port: 8000 }
               initialDelaySeconds: 10
               periodSeconds: 10
             livenessProbe:
               httpGet: { path: /livez, port: 8000 }
               initialDelaySeconds: 15
               periodSeconds: 20
             resources:
               requests: { cpu: "250m", memory: "512Mi" }
               limits: { cpu: "1000m", memory: "1Gi" }
   ---
   apiVersion: v1
   kind: Service
   metadata:
     name: fraud-api-svc
     namespace: fraud
     annotations:
       service.beta.kubernetes.io/aws-load-balancer-type: "external"
       service.beta.kubernetes.io/aws-load-balancer-nlb-target-type: "ip"
       service.beta.kubernetes.io/aws-load-balancer-scheme: "internet-facing"
   spec:
     type: LoadBalancer
     selector:
       app: fraud-api
     ports:
       - port: 80
         targetPort: 8000
   ---
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: fraud-consumer
     namespace: fraud
   spec:
     replicas: 3   # Matches KAFKA_TOPIC_PARTITIONS=3 for parallel consumption
     selector:
       matchLabels:
         app: fraud-consumer
     template:
       metadata:
         labels:
           app: fraud-consumer
       spec:
         containers:
           - name: consumer
             image: <ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com/fraud-consumer:latest
             envFrom:
               - configMapRef: { name: fraud-config }
               - secretRef: { name: fraud-secrets }
             resources:
               requests: { cpu: "500m", memory: "1Gi" }
               limits: { cpu: "1000m", memory: "2Gi" }
   ---
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: fraud-producer
     namespace: fraud
   spec:
     replicas: 1
     selector:
       matchLabels:
         app: fraud-producer
     template:
       metadata:
         labels:
           app: fraud-producer
       spec:
         containers:
           - name: producer
             image: <ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com/fraud-producer:latest
             args: ["--tps", "25"]
             envFrom:
               - configMapRef: { name: fraud-config }
               - secretRef: { name: fraud-secrets }
             resources:
               requests: { cpu: "200m", memory: "256Mi" }
               limits: { cpu: "500m", memory: "512Mi" }
   ```
   *(For production HTTPS/WSS + WAF, install the **AWS Load Balancer Controller** and expose `fraud-api-svc` via an **ALB `Ingress`** with an **ACM TLS certificate** and increased `idle_timeout.timeout_seconds=3600` for WebSockets.)*

3. Apply and verify:
   ```bash
   kubectl apply -f fraud-deploy.yaml
   kubectl -n fraud get pods,svc
   kubectl -n fraud logs -f deployment/fraud-consumer --tail=30

   # Fetch public endpoint URL
   export API_URL=$(kubectl -n fraud get svc fraud-api-svc -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')
   echo "Dashboard: http://${API_URL}/dashboard/"
   echo "Health:    http://${API_URL}/healthz"
   echo "Docs:      http://${API_URL}/docs"
   ```

##### Option 2: Full Cleanup Checklist (Avoid Hidden Billing!)
Delete resources in this **exact order** once testing is complete:
```bash
# 1. Remove Kubernetes workloads & Load Balancer FIRST (so AWS deletes the ELB/NLB cleanly)
kubectl delete namespace fraud

# 2. Delete MSK cluster (AWS Console or CLI — takes ~10–15 min)
aws kafka delete-cluster --cluster-arn "<MSK_CLUSTER_ARN>" --region "$AWS_REGION"

# 3. Delete ElastiCache Redis replication group
aws elasticache delete-replication-group --replication-group-id "<REDIS_GROUP_ID>" --region "$AWS_REGION"

# 4. Delete RDS instance (skip final snapshot for test cleanup)
aws rds delete-db-instance --db-instance-identifier "<RDS_ID>" --skip-final-snapshot --region "$AWS_REGION"

# 5. Delete EKS cluster (also removes worker nodes, NAT Gateway, and EKS-created VPC)
eksctl delete cluster --name "$CLUSTER_NAME" --region "$AWS_REGION"

# 6. Delete ECR repositories & unused images
for svc in fraud-api fraud-consumer fraud-producer; do
  aws ecr delete-repository --repository-name "$svc" --force --region "$AWS_REGION"
done
```
Finally, double-check **AWS Console → EC2 → Load Balancers / NAT Gateways / Elastic IPs / Volumes** to confirm **zero** orphaned resources remain.

---

#### AWS Troubleshooting Quick Reference

| Issue | Likely Cause | Fix |
| :--- | :--- | :--- |
| `COPY artifacts/fraud_model.joblib: not found` | `artifacts/*` is gitignored when building locally | Run `uv run fraud-train` before `docker build` / `up --build` |
| Container killed (`Exit Code 137` / OOM) | Running on `t3.large` (8 GB) without swap | Add the 4 GB swap file (Step 1.3) or upgrade to `t3.xlarge` |
| Cannot open `http://<IP>/dashboard/` | Port `80` blocked or wrong IP | Allow TCP `80` from `0.0.0.0/0` in EC2 Security Group; verify `docker compose ps` |
| MSK / RDS / Redis connection timeout in EKS | Missing Security Group inbound rule | Allow TCP `9092` (MSK), `5432` (RDS), `6379` (Redis) **from `$NODE_SG`** |
| MSK SSL/TLS handshake failure | Plaintext client vs TLS broker | Use unauthenticated plaintext inside private VPC for lab tests, or add `security.protocol` / SASL config for hardened prod |
| WebSocket disconnects every 60s behind ALB | Default ALB idle timeout is 60s | Set ALB `idle_timeout.timeout_seconds=3600` (and keep client reconnect backoff active) |
| Unexpected bill after testing Option 2 | Left EKS/MSK/ALB/NAT running | Follow the full cleanup checklist above and verify AWS Billing Dashboard after 24h |

---

## 5. How the Detection Engine Works (Under the Hood)

### 5.1 Hybrid Machine Learning Model
The system uses a two-pronged AI strategy executed in **under 3.0 ms** on CPU:
- **LightGBM Classifier (Supervised):** Trained on historical transactions with severe class imbalance (`scale_pos_weight ≈ 199.0`). It outputs a calibrated fraud probability $P(\text{fraud}) \in [0.0, 1.0]$.
- **Isolation Forest (Unsupervised):** Builds an ensemble of random isolation trees to detect zero-day fraud patterns, high-dimensional anomalies, and unusual behavior without requiring historical labels.

### 5.2 Deterministic Security & Compliance Rules
Machine learning probabilities can occasionally produce false negatives on high-risk compliance violations. The deterministic rule engine evaluates strict guardrails that immediately override the decision:

| Rule Code | Trigger Condition | Override Verdict | Fraud Reason |
| :--- | :--- | :--- | :--- |
| **`RULE_01`** | Velocity `tx_count_1m >= 8` | `REJECTED` | Automated card testing / bot attack |
| **`RULE_02`** | Amount `amount >= $25,000.00` | `FLAGGED` | High-value single charge threshold |
| **`RULE_03`** | Calculated displacement speed $> 900\text{ km/h}$ between consecutive transactions | `REJECTED` | Geographic impossibility (Velocity anomaly) |
| **`RULE_04`** | Country on OFAC / Sanctions blacklist | `REJECTED` | Regulatory compliance violation |
| **`RULE_05`** | New device + Hour between 2:00 AM – 4:30 AM + Amount $> 5 \times \text{median}$ | `FLAGGED` | Nocturnal account takeover (ATO) |

### 5.3 Composite Risk Score & Verdict Formulation
The composite risk score ($R \in [0.0000, 1.0000]$) combines supervised probability, anomaly score, and rule penalties:

$$R = \min\left(1.0, \; 0.65 \cdot P_{\text{lgbm}} + 0.35 \cdot S_{\text{anomaly}} + \sum \text{Penalties}_{\text{rules}}\right)$$

- **Decision Thresholds:**
  - $R < 0.4000$ $\rightarrow$ **`APPROVED`** (Normal transaction)
  - $0.4000 \le R < 0.7500$ $\rightarrow$ **`FLAGGED`** (Queued for secondary review / 2FA challenge)
  - $R \ge 0.7500$ $\rightarrow$ **`REJECTED`** (Transaction blocked immediately)

---

## 6. REST API & WebSocket Endpoint Reference

The FastAPI gateway hosts both REST endpoints and real-time streaming WebSockets:

| Method | Endpoint | Description | Sample Response / Event |
| :--- | :--- | :--- | :--- |
| `GET` | `/dashboard/` | Real-time operations mission control single-page app | Interactive dark glassmorphism dashboard UI |
| `GET` | `/healthz` | Comprehensive component health (Kafka, Redis, Postgres) | `{"status": "healthy", "components": {...}}` |
| `POST` | `/api/v1/predict` | Synchronous real-time fraud scoring API | `{"transaction_id": "...", "status": "APPROVED", "risk_score": 0.082}` |
| `GET` | `/api/v1/metrics` | Real-time streaming throughput and latency metrics | `{"total_processed": 1420, "average_latency_ms": 1.45}` |
| `GET` | `/api/v1/alerts/recent` | Recent high-risk alerts for dashboard hydration | `[{"transaction_id": "...", "status": "REJECTED", "risk_score": 0.94}]` |
| `GET` | `/api/v1/alerts/summary` | Aggregate alert breakdown (count by status & rules) | `{"flagged_count": 12, "rejected_count": 8}` |
| `WS` | `/ws/live-stream` | Real-time WebSocket feed fanning out threat alerts | Streams `FRAUD_ALERT` JSON payload frames in `< 2 ms` |
| `GET` | `/docs` | Interactive Swagger UI API documentation | Interactive OpenAPI browser testing page |

---

## 7. Project Directory Tour (Standard `src-layout`)

This repository strictly adheres to modern Python packaging best practices (PEP 517 / PEP 518). All application code lives inside `src/fraud_detection/` as an installable package, and all runnable CLI scripts reside in `scripts/`:

```text
real-time-fraud-detection/
│
├── artifacts/                       # Serialized model bundles and metadata (fraud_model.joblib)
├── dashboard/                       # Single-page operations mission control dashboard
│   ├── index.html                   # HTML5 dark glassmorphism layout, KPI cards & tickers
│   └── app.js                       # Resilient WebSocket client, backoff reconnect & Web Audio chime
├── data/
│   └── raw/
│       ├── transactions_10k.csv     # 10k synthetic transaction dataset (1.0% multi-modal fraud)
│       └── demo_inference_10.csv    # 10 diverse demo transactions for inference validation
│
├── database/
│   └── init.sql                     # PostgreSQL schema DDL, indexes & foreign key fixtures
│
├── docs/                            # Architectural blueprints, stage specs, and Bengali guide
│   ├── 01-architecture.md           # System architecture, data flow, failure boundaries
│   ├── Real_Time_Fraud_Detection_Bengali_Guide.md   # Complete beginner Bengali guide (Markdown)
│   ├── Real_Time_Fraud_Detection_Bengali_Guide.docx # Complete beginner Bengali guide (Word Document)
│   ├── stage-01-infrastructure.md   # Stage 1: Docker Compose, KRaft, networking & volumes
│   ├── stage-02-database.md         # Stage 2: PostgreSQL schema, indexes & query performance
│   ├── stage-03-ml-pipeline.md      # Stage 3: LightGBM + Isolation Forest offline pipeline
│   ├── stage-04-kafka-producer.md   # Stage 4: High-frequency Kafka producer with Token Bucket
│   ├── stage-05-redis-feature-store.md # Stage 5: Redis sliding-window velocity feature store
│   ├── stage-06-inference-engine.md # Stage 6: Real-time Kafka consumer, rules & ML scoring
│   ├── stage-07-postgres-persistence.md # Stage 7: PostgreSQL async micro-batch persistence
│   ├── stage-08-redis-pubsub.md     # Stage 8: Redis Pub/Sub threat alert fan-out
│   ├── stage-09-fastapi-websocket.md # Stage 9: FastAPI ASGI WebSocket streaming hub
│   ├── stage-10-dashboard-and-stress-testing.md # Stage 10: Real-time operational dashboard
│   ├── stage-11-mlops-pipeline.md   # Stage 11: Drift detection & model retraining
│   └── stage-12-cicd-pipeline.md    # Stage 12: GitHub Actions CI/CD & container packaging
│
├── scripts/                         # Executable utility and standalone runner scripts
│   ├── run_producer.py              # Synthetic transaction producer launcher
│   ├── run_consumer.py              # Real-time fraud consumer worker launcher
│   ├── run_persistence_worker.py    # PostgreSQL micro-batching buffer demo
│   ├── run_gateway.py               # FastAPI streaming gateway server launcher
│   ├── run_benchmark.py             # Redis feature store concurrency benchmark launcher
│   ├── run_retraining.py            # MLOps continuous retraining & drift monitor launcher
│   ├── listen_alerts.py             # Real-time terminal threat alert listener
│   ├── stress_test.py               # 100+ TPS end-to-end stress test & latency profiling
│   ├── chaos_test.py                # Worker crash, offset recovery & DB deduplication
│   └── generate_bengali_guide.py    # Comprehensive Bengali guide compiler (.docx & .md)
│
├── src/
│   └── fraud_detection/             # Core application package (Single Source of Truth)
│       ├── core/                    # Shared settings (pydantic-settings) & structured JSON logger
│       ├── schemas/                 # Pydantic V2 data contracts (Transaction, Alert)
│       ├── rules/                   # Deterministic security & compliance rule engine
│       ├── ml/                      # Machine learning training, evaluate & CPU inference
│       ├── mlops/                   # Experiment tracking, model registry & drift detection
│       ├── storage/                 # Redis feature store, Lua scripts & Postgres connection pool
│       ├── streaming/               # Kafka producer, consumer worker & persistence buffer
│       └── api/                     # FastAPI ASGI gateway, WebSocket manager & routes
│
├── tests/                           # Automated Pytest suite (120 tests across all stages)
├── .env.example                     # Environment variables configuration template
├── .gitignore                       # Git exclusions (Python, Docker, artifacts, secrets)
├── .pre-commit-config.yaml          # Pre-commit hooks (Ruff linter/formatter, security checks)
├── docker-compose.yml               # Kafka KRaft, PostgreSQL 16, Redis 7 orchestration
├── main.py                          # Primary FastAPI application entrypoint (Uvicorn server)
├── pyproject.toml                   # Package definition, uv dependencies, pytest & CLI entrypoints
└── README.md                        # Project documentation and reproduction guide
```

---

## 8. Automated Testing & Code Quality

The repository includes a comprehensive automated test suite with **120 tests** covering every layer of the system:

```bash
# 1. Run all unit tests
uv run pytest

# 2. Run tests with verbose output and test names
uv run pytest -v

# 3. Run Stage 11 MLOps test suite (tracking, registry, drift detector):
uv run pytest tests/test_mlops.py -v

# 4. Run tests with code coverage report
uv run pytest --cov=fraud_detection --cov-report=term-missing
```

### Pre-Commit Quality Hooks
We maintain zero-warning code quality via `ruff` and `pre-commit`:
```bash
# 1. Install pre-commit hooks into git (runs automatically on 'git commit')
uv run pre-commit install

# 2. Run all hooks manually across all files
uv run pre-commit run --all-files

# 3. Format and lint code with Ruff
uv run ruff check --fix
uv run ruff format
```

---

## 9. Beginner Troubleshooting & FAQ

### Q1: I don't have Docker installed. Can I still run this project?
**Yes!** Every component has a built-in simulation mode that works 100% offline in Python memory:
- **Consumer:** `uv run fraud-consumer --mock --max-messages 20`
- **Producer:** `uv run python scripts/run_producer.py --dry-run --max-events 10`
- **Redis Benchmark:** `uv run python scripts/run_benchmark.py --mock --num-ops 1000`
- **Persistence Worker:** `uv run python scripts/run_persistence_worker.py --mock --count 50`
- **Alert Listener:** `uv run python scripts/listen_alerts.py --mock --max-alerts 5`
- **Stress Benchmark:** `uv run python scripts/stress_test.py --mock --tps 100 --duration 5`
- **Chaos Resilience:** `uv run python scripts/chaos_test.py --mock`
- **MLOps Retraining:** `uv run python scripts/run_retraining.py --simulate-drift --dry-run`

### Q2: Port already in use error (`8000`, `5432`, `6379`, or `9092`)
If a local service is already using one of these ports:
- **Port 8000:** Specify a different port when launching: `uv run fraud-gateway --port 8080`.
- **Port 5432 / 6379 / 9092:** You may have a local PostgreSQL or Redis service running outside Docker. Either stop your local service (`sudo systemctl stop postgresql` / `net stop postgresql`) or edit the host port mappings in `docker-compose.yml` (e.g. change `"5432:5432"` to `"5433:5432"`).

### Q3: How do I inspect data stored in PostgreSQL and Redis?
```bash
# Query PostgreSQL transactions table:
docker compose exec postgres psql -U postgres -d fraud_detection -c "SELECT transaction_ref, amount, status, risk_score FROM transactions LIMIT 5;"

# Inspect Redis Sorted Set keys:
docker compose exec redis redis-cli KEYS "user:*:tx_history"
```

### Q4: How do I cleanly reset or tear down everything?
```bash
# Stop containers while preserving database and volume data:
docker compose down

# Stop containers and wipe all database volumes (fresh start):
docker compose down -v
```

---

## 10. Project Roadmap & Architectural Lifecycle

```text
Progress: [██████████████████████] 13 of 13 Stages Completed (100%)
```

The system is constructed as a 13-stage production engineering blueprint organized into 5 architectural phases:

### 🏗️ Phase 1: Storage Foundations & Container Infrastructure
| Stage | Component | Core Architecture & Deliverables | Spec Link | Status |
| :---: | :--- | :--- | :---: | :---: |
| **01** | **Container Orchestration** | Redpanda/Kafka KRaft cluster, Redis 7 Alpine, PostgreSQL 16 compose infrastructure | [`stage-01`](docs/stage-01-infrastructure.md) | `✅ Complete` |
| **02** | **Relational Schema Design** | Optimized B-Tree indexed schemas, connection pooling, idempotency constraints | [`stage-02`](docs/stage-02-database.md) | `✅ Complete` |

### 🧠 Phase 2: Feature Engineering & Machine Learning
| Stage | Component | Core Architecture & Deliverables | Spec Link | Status |
| :---: | :--- | :--- | :---: | :---: |
| **03** | **Offline ML Training** | Dual-model ensemble (LightGBM + Isolation Forest), sub-2ms CPU inference benchmark | [`stage-03`](docs/stage-03-ml-pipeline.md) | `✅ Complete` |
| **05** | **Real-Time Feature Store** | Atomic Redis Lua scripts with sliding-window aggregations (1m, 5m, 1h, 24h) | [`stage-05`](docs/stage-05-redis-feature-store.md) | `✅ Complete` |

### ⚡ Phase 3: Real-Time Streaming & Scoring Pipeline
| Stage | Component | Core Architecture & Deliverables | Spec Link | Status |
| :---: | :--- | :--- | :---: | :---: |
| **04** | **High-Frequency Producer** | Synthetic payment transaction generator, Token Bucket rate-limiting (100–1000 TPS) | [`stage-04`](docs/stage-04-kafka-producer.md) | `✅ Complete` |
| **06** | **Inference Consumer Engine** | Real-time Kafka consumer, deterministic rules, hybrid ML scoring & verdict engine | [`stage-06`](docs/stage-06-inference-engine.md) | `✅ Complete` |
| **07** | **Micro-Batched Persistence** | Dynamic size & time-flush queue buffer into PostgreSQL with zero event loss | [`stage-07`](docs/stage-07-postgres-persistence.md) | `✅ Complete` |
| **08** | **Pub/Sub Threat Broadcasting** | Redis Pub/Sub broadcast channel for high-risk threat alerts & incident events | [`stage-08`](docs/stage-08-redis-pubsub.md) | `✅ Complete` |

### 🖥️ Phase 4: API Gateway, Live Dashboard & Reliability
| Stage | Component | Core Architecture & Deliverables | Spec Link | Status |
| :---: | :--- | :--- | :---: | :---: |
| **09** | **FastAPI ASGI Gateway** | WebSocket live stream fan-out, health probes, Prometheus metrics & REST API | [`stage-09`](docs/stage-09-fastapi-websocket.md) | `✅ Complete` |
| **10** | **Operations Dashboard & Chaos** | Mission control visualizer, sustained 100+ TPS stress benchmarks, worker crash resilience | [`stage-10`](docs/stage-10-dashboard-and-stress-testing.md) | `✅ Complete` |

### 🚀 Phase 5: Production MLOps, CI/CD & Cloud Deployment
| Stage | Component | Core Architecture & Deliverables | Spec Link | Status |
| :---: | :--- | :--- | :---: | :---: |
| **11** | **MLOps & Drift Monitoring** | Feature drift detection (PSI / KS-test), experiment tracking, model registry & auto-retraining | [`stage-11`](docs/stage-11-mlops-pipeline.md) | `✅ Complete` |
| **12** | **CI/CD Automation** | GitHub Actions multi-matrix validation, Ruff linting, test suite coverage & Docker packaging | [`stage-12`](docs/stage-12-cicd-pipeline.md) | `✅ Complete` |
| **13** | **Cloud Production Deployment** | AWS EC2 Docker Compose & Enterprise Managed AWS (EKS + MSK + RDS + ElastiCache) | [`Section 4.11`](#411-aws-cloud-deployment-guide-option-1--option-2) | `✅ Complete` |
