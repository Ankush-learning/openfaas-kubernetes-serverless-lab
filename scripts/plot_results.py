#!/usr/bin/env python3
"""Generate performance graphs and summary metrics from OpenFaaS benchmark CSVs."""

import csv
import statistics
from pathlib import Path

import matplotlib.pyplot as plt


RESULTS_DIR = Path("results")
GRAPHS_DIR = Path("graphs")


def load_timings(csv_path: Path) -> tuple[list[int], list[float]]:
    req_ids: list[int] = []
    times_ms: list[float] = []
    with csv_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            req_ids.append(int(row["request_id"]))
            times_ms.append(float(row["time_total_sec"]) * 1000.0)
    return req_ids, times_ms


def summarize(label: str, times_ms: list[float]) -> dict[str, float]:
    stats = {
        "count": len(times_ms),
        "avg_ms": statistics.mean(times_ms),
        "min_ms": min(times_ms),
        "max_ms": max(times_ms),
        "median_ms": statistics.median(times_ms),
        "stdev_ms": statistics.stdev(times_ms) if len(times_ms) > 1 else 0.0,
    }
    print(
        f"{label}: n={stats['count']} | "
        f"avg={stats['avg_ms']:.2f} ms | "
        f"min={stats['min_ms']:.2f} ms | "
        f"max={stats['max_ms']:.2f} ms | "
        f"median={stats['median_ms']:.2f} ms | "
        f"stdev={stats['stdev_ms']:.2f} ms"
    )
    return stats


def main() -> None:
    r1_path = RESULTS_DIR / "replica_1_sequential.csv"
    r2_path = RESULTS_DIR / "replica_2_sequential.csv"

    if not r1_path.exists() or not r2_path.exists():
        raise FileNotFoundError(
            "Expected results/replica_1_sequential.csv and results/replica_2_sequential.csv. "
            "Run 'bash scripts/benchmark.sh' first."
        )

    GRAPHS_DIR.mkdir(parents=True, exist_ok=True)

    req1, t1_ms = load_timings(r1_path)
    req2, t2_ms = load_timings(r2_path)

    s1 = summarize("1 Replica ", t1_ms)
    s2 = summarize("2 Replicas", t2_ms)

    plt.figure(figsize=(10, 5))
    plt.plot(req1, t1_ms, marker="o", linewidth=2, label="1 Replica")
    plt.plot(req2, t2_ms, marker="s", linewidth=2, label="2 Replicas")
    plt.axhline(s1["avg_ms"], linestyle="--", alpha=0.6, label=f"1 Replica Avg ({s1['avg_ms']:.2f} ms)")
    plt.axhline(s2["avg_ms"], linestyle="--", alpha=0.6, label=f"2 Replicas Avg ({s2['avg_ms']:.2f} ms)")
    plt.title("OpenFaaS hello-cloud: Sequential Request Latency (20 Requests)")
    plt.xlabel("Request Number")
    plt.ylabel("Response Time (ms)")
    plt.xticks(req1)
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.legend()
    plt.tight_layout()
    plt.savefig(GRAPHS_DIR / "latency_per_request.png", dpi=150)
    plt.close()

    metrics = ["Minimum", "Average", "Maximum"]
    v1 = [s1["min_ms"], s1["avg_ms"], s1["max_ms"]]
    v2 = [s2["min_ms"], s2["avg_ms"], s2["max_ms"]]

    x = range(len(metrics))
    width = 0.35

    plt.figure(figsize=(8, 5))
    bars1 = plt.bar([i - width / 2 for i in x], v1, width, label="1 Replica")
    bars2 = plt.bar([i + width / 2 for i in x], v2, width, label="2 Replicas")

    for bars in (bars1, bars2):
        for bar in bars:
            h = bar.get_height()
            plt.text(
                bar.get_x() + bar.get_width() / 2,
                h + 0.3,
                f"{h:.2f}",
                ha="center",
                va="bottom",
                fontsize=9,
            )

    plt.title("OpenFaaS hello-cloud: Latency Summary (1 Replica vs 2 Replicas)")
    plt.xticks(list(x), metrics)
    plt.ylabel("Response Time (ms)")
    plt.grid(True, axis="y", linestyle=":", alpha=0.6)
    plt.legend()
    plt.tight_layout()
    plt.savefig(GRAPHS_DIR / "summary_comparison.png", dpi=150)
    plt.close()

    print(f"\nSaved graphs to {GRAPHS_DIR.resolve()}")


if __name__ == "__main__":
    main()
