# Notes — Lesson 01

## Setup

- Server: JDK 17, fixed thread pool = ____
- Machine: ____ CPU cores, ____ RAM
- Load generator: Python 3.12, closed-loop, ____ threads

## Experiment 1 — Ramp on `/io?ms=50` (server threads = 16)

Prediction before running: throughput ceiling ≈ ______ req/s, because ______________

| Client concurrency | Throughput (req/s) | p50 (ms) | p95 (ms) | p99 (ms) | Errors |
|---|---|---|---|---|---|
| 1 |  |  |  |  |  |
| 2 |  |  |  |  |  |
| 4 |  |  |  |  |  |
| 8 |  |  |  |  |  |
| 16 |  |  |  |  |  |
| 32 |  |  |  |  |  |
| 64 |  |  |  |  |  |
| 128 |  |  |  |  |  |

Knee point (throughput stops growing): ______
What the extra latency past the knee is spent on: ______

## Experiment 2 — Little's Law check

| Concurrency | Throughput λ | Latency W (s) | λ × W | Matches L? |
|---|---|---|---|---|

## Experiment 3 — Pool size sweep

| Server threads | Predicted ceiling | Measured ceiling | Off by |
|---|---|---|---|
| 4 |  |  |  |
| 16 |  |  |  |
| 64 |  |  |  |

## Experiment 4 — `/cpu` vs `/io`

Why more threads help `/io` but not `/cpu`:

## Self-check answers

1.
2.
3.
4.
5.

## Open questions for Claude
