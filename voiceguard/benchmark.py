import argparse
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from .analysis import AnalysisEngine
from .models import Conversation, Turn
from .policy import DEFAULT_POLICY


def run(count: int, concurrency: int = 1, failure_rate: float = 0.0) -> dict[str, float | int]:
    """Run a measured workload with optional deterministic simulated failures."""
    engine = AnalysisEngine()
    randomizer = random.Random(7)
    failure_flags = [randomizer.random() < failure_rate for _ in range(count)]
    started = time.perf_counter()

    def analyze_one(index: int) -> float:
        item_started = time.perf_counter()
        if failure_flags[index]:
            raise RuntimeError("simulated workload failure")
        conversation = Conversation(conversation_id=f"benchmark-{index}", turns=[
            Turn(speaker="user", text="I need help with my account"),
            Turn(speaker="agent", text="I can explain the safe verification process."),
        ])
        engine.analyze(conversation, DEFAULT_POLICY)
        return (time.perf_counter() - item_started) * 1000

    latencies: list[float] = []
    failures = 0
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(analyze_one, index) for index in range(count)]
        for future in as_completed(futures):
            try:
                latencies.append(future.result())
            except RuntimeError:
                failures += 1

    elapsed = time.perf_counter() - started
    latencies.sort()
    successful = len(latencies)
    return {
        "count": count, "concurrency": concurrency,
        "failure_rate_requested": failure_rate, "successful": successful,
        "failures": failures, "failure_rate_measured": round(failures / count, 4),
        "elapsed_seconds": round(elapsed, 4),
        "throughput_per_second": round(successful / elapsed, 2),
        "average_latency_ms": round(sum(latencies) / successful, 2) if successful else 0.0,
        "p95_latency_ms": round(latencies[max(0, int(successful * 0.95) - 1)], 2) if successful else 0.0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--failure-rate", type=float, default=0.0)
    args = parser.parse_args()
    print(run(max(1, args.count), max(1, args.concurrency), max(0.0, min(1.0, args.failure_rate))))

