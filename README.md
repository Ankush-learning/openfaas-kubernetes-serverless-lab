# Experiment 7: Deploy and Evaluate Serverless Framework on Kubernetes (OpenFaaS)

This repository contains the complete implementation, deployment configuration, automated benchmarking scripts, and graph-generation utilities for **Experiment 7: Deploy and Evaluate Serverless Framework on Kubernetes** using **Kind**, **Helm/arkade**, and **OpenFaaS Community Edition (CE)**.

## Objective
Deploy a Python serverless function (`hello-cloud`) on a local Kubernetes cluster using OpenFaaS, invoke it over HTTP through the OpenFaaS Gateway, manually scale it from 1 replica to 2 replicas, and evaluate its latency and resource utilization.

---

## Architecture Overview

```mermaid
flowchart LR
    Client["Client (curl / benchmark.sh)"] -->|HTTP Basic Auth :8080| PF["kubectl port-forward"]
    PF --> GW["OpenFaaS Gateway (openfaas ns)"]
    GW --> SVC["hello-cloud Service (openfaas-fn ns)"]
    SVC --> P1["Pod 1: hello-cloud (Python3 HTTP)"]
    SVC --> P2["Pod 2: hello-cloud (Scaled Replica)"]
```

---

## Repository Structure

```text
openfaas-kubernetes-serverless-lab/
├── hello-cloud/
│   ├── handler.py              # Python serverless function handler
│   └── requirements.txt        # Python dependencies
├── hello-cloud.yml             # OpenFaaS stack configuration
├── scripts/
│   ├── setup_cluster.sh        # Creates Kind cluster & installs OpenFaaS CE
│   ├── benchmark.sh            # Runs 1-replica & 2-replica 20-request benchmarks
│   ├── plot_results.py         # Generates latency & comparison graphs from CSVs
│   └── cleanup.sh              # Tears down OpenFaaS and Kind cluster
└── README.md
```

---

## Prerequisites & Recommended Environment

| Component | Recommendation |
| :--- | :--- |
| Operating System | Windows 10/11 64-bit with WSL2 (Ubuntu 24.04 LTS) or Linux |
| RAM | 16 GB recommended (64 GB lab system preferred; 8 GB may struggle with full OpenFaaS stack) |
| Processor | 4 cores or more (Hardware Virtualization enabled in BIOS) |
| Free Storage | 30 GB or more |
| Required Tools | Docker Desktop (WSL2 backend), `kubectl`, `kind`, `helm`, `arkade`, `faas-cli`, `python3` + `matplotlib` |

---

## Step-by-Step Execution Guide

### 1. Create the Kubernetes Cluster & Install OpenFaaS
```bash
bash scripts/setup_cluster.sh
```
This runs:
- `kind create cluster --name serverless-lab --image kindest/node:v1.35.0`
- Installs `arkade` and `faas-cli`
- Installs OpenFaaS CE (`arkade install openfaas-ce`) and waits for the gateway pod to become ready.

### 2. Port-Forward & Authenticate with OpenFaaS Gateway
In **Terminal 1** (keep open):
```bash
kubectl port-forward -n openfaas svc/gateway 8080:8080
```

In **Terminal 2**:
```bash
export OPENFAAS_URL=http://127.0.0.1:8080
PASSWORD=$(kubectl get secret -n openfaas basic-auth -o jsonpath="{.data.basic-auth-password}" | base64 --decode)
echo -n "$PASSWORD" | faas-cli login --gateway "$OPENFAAS_URL" --username admin --password-stdin
faas-cli list
```

### 3. Configure, Build, Push, and Deploy `hello-cloud`
1. Pull the Python HTTP template:
   ```bash
   faas-cli template store pull python3-http
   ```
2. Update `YOUR_DOCKERHUB_USERNAME` in `hello-cloud.yml` with your Docker Hub username.
3. Log in to Docker Hub and deploy:
   ```bash
   docker login
   faas-cli up -f hello-cloud.yml
   ```
4. Verify deployment:
   ```bash
   faas-cli list
   kubectl get pods -n openfaas-fn
   kubectl get deployments -n openfaas-fn
   ```

### 4. Invoke and Inspect Logs
```bash
curl -u "admin:$PASSWORD" http://127.0.0.1:8080/function/hello-cloud
```
Expected JSON response:
```json
{
  "message": "Hello from Serverless Computing!",
  "platform": "OpenFaaS",
  "orchestration": "Kubernetes",
  "function": "hello-cloud"
}
```
Check runtime logs:
```bash
kubectl logs deployment/hello-cloud -n openfaas-fn
```

### 5. Run Scaling & Performance Benchmarks
```bash
bash scripts/benchmark.sh
```
This script:
- Scales `hello-cloud` to **1 replica**, sends 1 warm-up request, records **20 sequential requests** to `results/replica_1_sequential.csv`, and captures CPU/memory usage (`kubectl top pods` / `docker stats --no-stream`).
- Scales `hello-cloud` to **2 replicas**, repeats the warm-up + **20 sequential requests** to `results/replica_2_sequential.csv`, and captures resource usage.

### 6. Generate Performance Graphs
```bash
pip install matplotlib
python3 scripts/plot_results.py
```
This generates:
- `graphs/latency_per_request.png` — Request 1–20 response time comparison (1 vs. 2 replicas)
- `graphs/summary_comparison.png` — Minimum, Average, and Maximum latency comparison bar chart

---

## Observation Tables

### Table 1: Deployment Observations
| Parameter | Observation |
| :--- | :--- |
| Kubernetes cluster | `serverless-lab` |
| Node status | `Ready` |
| Framework | OpenFaaS (CE) |
| Function | `hello-cloud` |
| Programming language | Python (`python3-http`) |
| Initial replicas | `1` |
| Scaled replicas | `2` |
| Function status | `Running` |

### Table 2: Performance Observations *(populate after running `scripts/benchmark.sh`)*
| Measurement | One Replica | Two Replicas |
| :--- | :---: | :---: |
| Number of requests | 20 | 20 |
| Average response time (ms) | _TBD_ | _TBD_ |
| Minimum response time (ms) | _TBD_ | _TBD_ |
| Maximum response time (ms) | _TBD_ | _TBD_ |
| CPU usage | _TBD_ | _TBD_ |
| Memory usage | _TBD_ | _TBD_ |

---

## Key Concepts & Analysis Notes
- **Manual Scaling vs. Autoscaling**: `kubectl scale deployment hello-cloud --replicas=2 -n openfaas-fn` performs manual replica scaling; Kubernetes maintains the desired state by replacing failed pods automatically.
- **Sequential vs. Concurrent Load**: Sequential `curl` requests send one request at a time, so 2 replicas do not necessarily reduce single-request latency compared to 1 replica. Under **concurrent load**, multiple replicas distribute incoming requests across pods to improve throughput and reduce tail latency.
- **Resource Measurement**: If Kubernetes Metrics Server is not installed (`Metrics API not available`), `docker stats --no-stream` is used as the fallback measurement source.

---

## Cleanup
```bash
bash scripts/cleanup.sh
```
This removes the `hello-cloud` function, uninstalls OpenFaaS, deletes the `openfaas` and `openfaas-fn` namespaces, and deletes the `serverless-lab` Kind cluster.
