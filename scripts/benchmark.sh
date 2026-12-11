#!/usr/bin/env bash
set -euo pipefail

OPENFAAS_URL="${OPENFAAS_URL:-http://127.0.0.1:8080}"
FUNCTION_NAME="${FUNCTION_NAME:-hello-cloud}"
NUM_REQUESTS="${NUM_REQUESTS:-20}"
RESULTS_DIR="results"

mkdir -p "$RESULTS_DIR"

PASSWORD=$(kubectl get secret -n openfaas basic-auth -o jsonpath="{.data.basic-auth-password}" | base64 --decode)

run_sequential_benchmark() {
  local replicas=$1
  local out_csv="$RESULTS_DIR/replica_${replicas}_sequential.csv"
  local stats_txt="$RESULTS_DIR/replica_${replicas}_resources.txt"

  echo "=== Scaling $FUNCTION_NAME to $replicas replica(s) ==="
  kubectl scale deployment "$FUNCTION_NAME" --replicas="$replicas" -n openfaas-fn
  kubectl rollout status deployment/"$FUNCTION_NAME" -n openfaas-fn --timeout=120s
  kubectl get pods -n openfaas-fn

  echo "=== Warm-up request ==="
  curl -s -u "admin:$PASSWORD" "$OPENFAAS_URL/function/$FUNCTION_NAME" > /dev/null

  echo "=== Running $NUM_REQUESTS sequential requests ($replicas replica(s)) ==="
  echo "request_id,time_total_sec" > "$out_csv"
  for i in $(seq 1 "$NUM_REQUESTS"); do
    t=$(curl -s -u "admin:$PASSWORD" -o /dev/null -w "%{time_total}" "$OPENFAAS_URL/function/$FUNCTION_NAME")
    echo "Request $i: ${t} seconds"
    echo "${i},${t}" >> "$out_csv"
  done

  echo "=== Capturing CPU and memory usage ==="
  {
    echo "--- kubectl top pods -n openfaas-fn ---"
    kubectl top pods -n openfaas-fn 2>&1 || true
    echo ""
    echo "--- docker stats --no-stream ---"
    docker stats --no-stream 2>&1 || true
  } > "$stats_txt"
  cat "$stats_txt"
}

run_sequential_benchmark 1
run_sequential_benchmark 2

echo "=== Benchmark complete! Results saved in $RESULTS_DIR/ ==="
echo "Run 'python3 scripts/plot_results.py' to generate summary tables and graphs."
