# Lesson 01 — The Request Path & Measuring a Single Server

> **Read `START-HERE.md` first.** Run the experiment, watch the numbers move, then come
> back here for the theory behind them. Theory before evidence does not stick.

> **Goal:** stop guessing about performance. By the end you can look at a service and say
> *"it saturates at ~N req/s, p99 explodes past ~M concurrent users, and here's why."*

---

## 1. Why this is lesson 1

Every system design decision later in this roadmap — add a cache, add a replica, shard the
DB, add a queue — is an answer to a question like *"which part is the bottleneck, and how
much headroom do we have?"* If you can't measure one server, you can't reason about a
hundred. Architecture without numbers is decoration.

So before any pattern: understand where time goes in a single request, and what happens to
that time as load increases.

## 2. Mental model: the path of one request

```mermaid
flowchart LR
    C[Client] -->|1. DNS lookup| D[(DNS)]
    C -->|2. TCP + TLS handshake| LB[Load balancer / reverse proxy]
    LB -->|3. route| APP[App server]
    APP -->|4. query| DB[(Database)]
    DB -->|5. rows| APP
    APP -->|6. response| LB --> C
```

Two truths hide in that picture:

1. **Most of the wall-clock time is usually waiting, not computing.** Network hops, disk
   seeks, lock contention, and *queueing* dominate; actual CPU work is often a rounding
   error. Optimizing the wrong 5% is the classic beginner mistake.
2. **Every arrow is a queue.** A request that arrives while the server is busy doesn't get
   served slower — it gets served *later*. That waiting time is what blows up your p99.

## 3. The four ideas you must internalize

### 3.1 Latency ≠ throughput

- **Latency** — how long *one* request takes (seconds).
- **Throughput** — how many requests complete per unit time (req/s).

They are not inverses. A system can have great throughput and terrible latency (deep
queues, big batches), or great latency and poor throughput (fast but single-threaded).
You must state which one you're optimizing; they often trade against each other.

### 3.2 Averages lie — think in percentiles

Given 100 requests where 99 take 10 ms and 1 takes 2 s, the **mean is 30 ms** — a number
that describes *no actual request*. Use percentiles instead:

| Metric | Meaning | Who feels it |
|---|---|---|
| p50 (median) | typical request | the average user, sometimes |
| p95 / p99 | the slow tail | your most active users, every session |
| p999 / max | pathological cases | on-call, at 3am |

**Tail at scale:** if one page makes 10 backend calls in parallel and each has a 1% chance
of being slow, the chance the *page* is slow is `1 - 0.99^10 ≈ 9.6%`. The tail of a
component becomes the median of the system. This is why p99 is a design constraint, not a
vanity metric.

### 3.3 Little's Law — `L = λ × W`

> **concurrency = throughput × latency**

- `L` = requests in flight (in the system)
- `λ` = arrival/completion rate (req/s)
- `W` = time in system (s)

It always holds — no assumptions about distributions. It's how you sanity-check any
capacity claim:

- *"We handle 500 req/s and average latency is 200 ms."* → `L = 500 × 0.2 = 100` requests
  in flight. Do you have 100 threads/connections? If your pool is 50, someone is queueing
  and you're lying about the latency.
- Inverted: with a fixed pool of 200 threads and 100 ms per request, your ceiling is
  `λ = 200 / 0.1 = 2000 req/s`. No amount of client concurrency beats that.

### 3.4 Utilization and the cliff

For a queue, average wait time scales roughly as:

```
W ∝ ρ / (1 - ρ)        where ρ = utilization (0..1)
```

| Utilization | Relative wait |
|---|---|
| 50% | 1× |
| 80% | 4× |
| 90% | 9× |
| 95% | 19× |
| 99% | 99× |

Latency doesn't degrade linearly — it degrades *hyperbolically*. This is **the single most
important curve in system design**: it's why you run servers at 50–70% and not 95%, why
autoscaling triggers early, and why "we still have CPU left" is not a safety argument.

### 3.5 Numbers worth memorizing (order of magnitude)

| Operation | Time |
|---|---|
| L1 cache reference | ~1 ns |
| Main memory reference | ~100 ns |
| SSD random read | ~100 µs |
| Round trip within a datacenter | ~0.5 ms |
| Disk (HDD) seek | ~10 ms |
| Round trip CA → Netherlands | ~150 ms |

Rule of thumb: **memory is ~1000× faster than SSD, SSD ~100× faster than a cross-continent
round trip.** These ratios drive every caching and placement decision later.

---

## 4. Practice

The code is already written and runnable — see `START-HERE.md` for the exact commands.
Your job in this lesson is **predict → measure → explain**, not typing code.

### What is provided

| Component | File | Role |
|---|---|---|
| Service | `service/Server.java` | JDK `HttpServer` with a **fixed thread pool** (`--threads`), so the concurrency limit is explicit and visible |
| Endpoints | — | `/fast` (trivial), `/io?ms=50` (blocking call), `/cpu?n=...` (CPU-bound), `/stats` (live in-flight count) |
| Load generator | `loadgen/load.py` | Closed loop: N workers, each "send → wait → send". Reports p50/p95/p99/max, throughput, and `L` |
| Ramp driver | `loadgen/ramp.py` | Sweeps concurrency levels and prints the whole table in one run |

### The experiments

For each one, **write the prediction in `notes.md` before running**:

1. **Ramp:** `/io?ms=50` against a 16-thread server, concurrency `1 → 128`.
   Where does throughput flatten?
2. **The knee:** past that point p99 climbs while throughput doesn't. What is the server
   doing during those extra milliseconds?
3. **Little's Law:** check `L ≈ throughput × latency` at each level. Cross-check against
   `/stats` while a test runs.
4. **Pool size:** rerun with `--threads 4` and `--threads 64`. Compute the new ceiling as
   `threads / latency` *first*, then measure. Within 20%?
5. **CPU vs IO:** ramp `/cpu` instead. More threads helped `/io` — why not here?
   (Compare with the `available cores` line the server prints.)

### Done criteria

- [ ] A table in `notes.md`: concurrency → throughput, p50, p99, errors.
- [ ] You can state this service's saturation point in req/s and explain what limits it.
- [ ] You predicted the `--threads 64` ceiling within ~20% before measuring.
- [ ] You can explain, in one paragraph, where the extra latency goes past the knee.

### Optional extension (only if the above is comfortable)

Delete the body of `percentile()` in `load.py` and reimplement it from the definition —
percentiles are computed by hand often enough that the mechanics should be muscle memory.

---

## 5. Self-check (answer in `notes.md`, no peeking)

1. A service handles 2,000 req/s with p50 = 20 ms and p99 = 900 ms. What is likely
   happening, and which number would you attack first?
2. You add a second identical server behind a load balancer. Which improves: latency,
   throughput, or both? Under what condition does latency improve?
3. Your thread pool has 50 threads and each request takes 100 ms. A PM asks for 1,000
   req/s. Is that possible? What are your three options?
4. Why can a system at 70% CPU be "full" while one at 95% CPU is fine?
5. A page fans out to 20 services, each with p99 = 100 ms. Estimate the page's p99. Why is
   this worse than intuition suggests?

## 6. Traps this lesson exists to prevent

- **Optimizing the mean.** Users experience the tail; SLOs are written on percentiles.
- **Load testing open-loop with an under-powered client.** If the load generator is the
  bottleneck, you're measuring Python, not the server. Watch client CPU.
- **No warm-up.** The JVM is slow for the first few thousand requests (interpretation
  before JIT). Discard the first ~10 seconds of samples.
- **Averaging percentiles.** p99 of two servers is *not* the average of their p99s.
  Percentiles don't add — collect raw samples and merge, or use histograms.
- **Single run = truth.** Repeat each measurement; variance itself is a finding.

## 7. What this unlocks

Lesson 02 (back-of-the-envelope estimation) uses these measured numbers as inputs: once
you know one server's ceiling, "how many servers for 1M users?" becomes arithmetic instead
of hand-waving.
