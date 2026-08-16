"""Lesson 01 - the RAMP experiment: raise concurrent users step by step and watch what breaks.

This is the only command you need to run. It calls load.py at increasing concurrency
levels and prints one table.

    python ramp.py
    python ramp.py --url "http://localhost:8080/cpu?n=2000000"

How to read the table:
  - throughput rises, then FLATTENS  -> that flat point is saturation (the knee).
  - past the knee, p99 explodes      -> requests are not slower, they are QUEUING.
  - the L column should track conc   -> Little's Law: L = throughput x latency.
"""

import argparse

from load import explain_total_failure, run_test


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8080/io?ms=50")
    ap.add_argument("--levels", default="1,2,4,8,16,32,64,128",
                    help="comma-separated concurrency levels")
    ap.add_argument("--duration", type=float, default=6.0, help="seconds measured per level")
    ap.add_argument("--warmup", type=float, default=3.0, help="warm-up before the first level")
    args = ap.parse_args()

    levels = [int(x) for x in args.levels.split(",")]
    total = len(levels) * args.duration + args.warmup

    print(f"URL: {args.url}")
    print(f"{args.duration:g}s per level, about {total:.0f}s total.\n")
    print(f"{'conc':>5} | {'throughput':>11} | {'p50':>8} | {'p95':>8} | {'p99':>9} | {'L':>6} | {'err':>4}")
    print("-" * 68)

    rows = []
    for i, c in enumerate(levels):
        # Warm up only before the first level; after that the JVM is already hot.
        r = run_test(args.url, c, args.duration, warmup=args.warmup if i == 0 else 0.0)

        # Fail fast: a level with zero successes means the setup is broken, not slow.
        # Printing seven more rows of zeros would only hide the real error.
        if r["samples"] == 0:
            print(explain_total_failure(r, args.url))
            return

        rows.append(r)
        print(f"{c:>5} | {r['throughput']:>7.1f} r/s | {r['p50_ms']:>6.1f}ms | "
              f"{r['p95_ms']:>6.1f}ms | {r['p99_ms']:>7.1f}ms | {r['little_L']:>6.1f} | {r['errors']:>4}")

    best = max(rows, key=lambda r: r["throughput"])
    first, last = rows[0], rows[-1]

    print("\n--- Reading the results ---")
    print(f"Peak throughput: {best['throughput']:.1f} req/s at concurrency={best['concurrency']}")
    print("  -> That is this server's ceiling. More clients cannot make it faster.")
    if first["p99_ms"] > 0:
        print(f"p99 grew from {first['p99_ms']:.0f}ms (conc={first['concurrency']}) "
              f"to {last['p99_ms']:.0f}ms (conc={last['concurrency']}) "
              f"= {last['p99_ms'] / first['p99_ms']:.1f}x")
        print("  -> The extra time is QUEUING TIME, not work time.")


if __name__ == "__main__":
    main()
