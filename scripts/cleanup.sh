#!/usr/bin/env bash
set -euo pipefail

echo "=== Part 11: Cleaning up OpenFaaS and Kind cluster ==="
faas-cli remove hello-cloud || true
helm uninstall openfaas -n openfaas || true
kubectl delete namespace openfaas openfaas-fn || true
kind delete cluster --name serverless-lab || true

echo "=== Cleanup complete ==="
