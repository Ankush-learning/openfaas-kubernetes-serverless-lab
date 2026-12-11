#!/usr/bin/env bash
set -euo pipefail

echo "=== Part 3: Creating Kind cluster 'serverless-lab' ==="
kind create cluster --name serverless-lab --image kindest/node:v1.35.0

echo "=== Verifying cluster ==="
kind get clusters
kubectl get nodes
kubectl cluster-info

echo "=== Part 4: Installing OpenFaaS CE via arkade ==="
if ! command -v arkade >/dev/null 2>&1; then
  curl -sSL https://get.arkade.dev | sudo -E sh
fi

if ! command -v faas-cli >/dev/null 2>&1; then
  arkade get faas-cli
  export PATH="$HOME/.arkade/bin:$PATH"
fi

arkade install openfaas-ce

echo "=== Waiting for OpenFaaS gateway deployment to become ready ==="
kubectl rollout status -n openfaas deploy/gateway --timeout=300s
kubectl get pods -n openfaas
