"""Lesson 01 - closed-loop load generator.

Closed loop = each worker sends one request, WAITS for the response, then sends the next.
So requests in flight == number of workers == `L` in Little's Law. That is what makes the
numbers interpretable.

Single run:
    python load.py --url "http://localhost:8080/io?ms=50" --concurrency 16 --duration 10

Python 3.12 standard library only - no pip install required.
"""

import argparse
import http.client
import math
import threading
import time
from urllib.parse import urlparse


def _worker(url, stop_at, latencies, errors, lock, first_error):
    """Loop until the deadline, recording each request's latency in seconds.

    One persistent TCP connection per worker, so we measure the server rather than
    TCP handshakes.

    Errors are counted AND their message is kept. A load generator that reports
    "17 errors" without saying what they were is a load generator you cannot debug.
    """
    parts = urlparse(url)
    host, port = parts.hostname, parts.port or 80
    path = parts.path + (("?" + parts.query) if parts.query else "")
    conn = http.client.HTTPConnection(host, port, timeout=30)
    local, local_errors, local_first_error = [], 0, None

    while time.perf_counter() < stop_at:
        start = time.perf_counter()
        try:
            conn.request("GET", path)
            resp = conn.getresponse()
            body = resp.read()  # the body must be drained before the connection can be reused
            elapsed = time.perf_counter() - start
            if resp.status != 200:
                local_errors += 1
                if local_first_error is None:
                    local_first_error = f"HTTP {resp.status}: {body[:120].decode('utf-8', 'replace')}"
            else:
                local.append(elapsed)
        except Exception as e:
            local_errors += 1
            if local_first_error is None:
                local_first_error = f"{type(e).__name__}: {e}"
            conn.close()
            conn = http.client.HTTPConnection(host, port, timeout=30)

    conn.close()
    with lock:
        latencies.extend(local)
        errors[0] += local_errors
        if first_error[0] is None:
            first_error[0] = local_first_error


def percentile(sorted_values, p):
    """The p-th percentile (p in 0..100) of an already-sorted list. Nearest-rank method."""
    n = len(sorted_values)
    if n == 0:
        return 0.0
    k = math.ceil(p / 100 * n) - 1
    return sorted_values[max(0, min(n - 1, k))]


def run_test(url, concurrency, duration, warmup=3.0):
    """Run one measurement and return a stats dict. Warm-up samples are DISCARDED.

    Warm-up exists because the JVM interprets bytecode before the JIT compiles hot paths.
    Without it the first few thousand requests are several times slower and p99 is noise.
    """
    if warmup > 0:
        _run_phase(url, concurrency, warmup)
    return _run_phase(url, concurrency, duration)


def _run_phase(url, concurrency, duration):
    latencies, errors, lock, first_error = [], [0], threading.Lock(), [None]
    started = time.perf_counter()
    stop_at = started + duration

    threads = [
        threading.Thread(target=_worker,
                         args=(url, stop_at, latencies, errors, lock, first_error),
                         daemon=True)
        for _ in range(concurrency)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    wall = time.perf_counter() - started
    latencies.sort()
    n = len(latencies)
    mean = (sum(latencies) / n) if n else 0.0
    throughput = n / wall if wall else 0.0

    return {
        "concurrency": concurrency,
        "samples": n,
        "errors": errors[0],
        "first_error": first_error[0],
        "throughput": throughput,
        "mean_ms": mean * 1000,
        "p50_ms": percentile(latencies, 50) * 1000,
        "p95_ms": percentile(latencies, 95) * 1000,
        "p99_ms": percentile(latencies, 99) * 1000,
        "max_ms": (latencies[-1] * 1000) if n else 0.0,
        # Little's Law: L = throughput x latency. Should come out close to `concurrency`.
        "little_L": throughput * mean,
    }


def explain_total_failure(result, url):
    """Turn 'everything failed' into something actionable instead of a wall of zeros."""
    parts = urlparse(url)
    port = parts.port or 80
    lines = [
        "",
        f"FAILED: 0 successful requests, {result['errors']} errors.",
        f"  first error: {result['first_error']}",
        "",
        "Check, in this order:",
        f"  1. Is the server running, and on port {port}? It prints its port on startup.",
        f"     PowerShell:  netstat -ano | Select-String \":{port}\"",
        "  2. Does the server's --port match the port in this --url?",
        "  3. Try one request by hand:",
        f"     PowerShell:  curl.exe http://{parts.hostname}:{port}/fast",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--concurrency", type=int, default=16)
    ap.add_argument("--duration", type=float, default=10.0, help="seconds actually measured")
    ap.add_argument("--warmup", type=float, default=3.0, help="seconds discarded as warm-up")
    args = ap.parse_args()

    r = run_test(args.url, args.concurrency, args.duration, args.warmup)
    if r["samples"] == 0:
        print(explain_total_failure(r, args.url))
        return

    print(f"URL         : {args.url}")
    print(f"concurrency : {r['concurrency']}   (= requests in flight, i.e. L)")
    print(f"samples     : {r['samples']}  (errors: {r['errors']})")
    print(f"throughput  : {r['throughput']:.1f} req/s")
    print(f"mean        : {r['mean_ms']:.1f} ms")
    print(f"p50         : {r['p50_ms']:.1f} ms   <- the typical request")
    print(f"p95         : {r['p95_ms']:.1f} ms")
    print(f"p99         : {r['p99_ms']:.1f} ms   <- the tail; this is what users complain about")
    print(f"max         : {r['max_ms']:.1f} ms")
    print(f"Little's L  : {r['little_L']:.1f}  (throughput x latency, should be ~{args.concurrency})")


if __name__ == "__main__":
    main()
