# Roadmap — System Design, Zero to Hero

30 topics in 5 phases. Each topic = one directory: lesson (`README.md`) + Go practice + `notes.md`.
Rule: finish the current topic before starting the next.
Practice stack: **Java (JDK 17)** for servers/concurrency, **Python 3.12** for load generation and analysis.

Legend: `[ ]` not started · `[~]` in progress · `[x]` done

## Phase 0 — Foundations (think in numbers)

- [~] **01 — Request path & measuring a single server** · latency vs throughput, percentiles, Little's Law, the utilization cliff
- [ ] **02 — Back-of-the-envelope estimation** · QPS, storage, bandwidth, cost; sizing before designing
- [ ] **03 — Concurrency models** · thread-per-request vs event loop vs goroutines; C10K; where the limits actually are

## Phase 1 — Scaling one service

- [ ] **04 — Vertical vs horizontal scaling & statelessness** · what makes a server replaceable
- [ ] **05 — Load balancing** · L4 vs L7, algorithms, health checks, sticky sessions
- [ ] **06 — Caching I: in-process** · cache-aside, TTL, LRU, hit ratio math
- [ ] **07 — Caching II: distributed** · Redis, invalidation, stampede/thundering herd, negative caching
- [ ] **08 — Reverse proxy, CDN, static content** · pushing work to the edge

## Phase 2 — Data

- [ ] **09 — Data modeling & indexing** · why a query gets slow; B-tree vs LSM
- [ ] **10 — Replication** · leader/follower, read replicas, replication lag and the bugs it causes
- [ ] **11 — Partitioning & sharding** · range vs hash, consistent hashing, hot keys, resharding
- [ ] **12 — Transactions & isolation levels** · ACID, anomalies, what your DB actually gives you
- [ ] **13 — CAP / PACELC & consistency models** · linearizable, eventual, read-your-writes
- [ ] **14 — Choosing a datastore** · SQL vs NoSQL vs blob vs search; polyglot persistence

## Phase 3 — Distributed patterns

- [ ] **15 — Async messaging & queues** · decoupling, at-least-once, DLQ, backpressure
- [ ] **16 — Event-driven & the log** · Kafka model, event sourcing, CDC
- [ ] **17 — Idempotency & deduplication** · why "exactly once" is a lie you engineer around
- [ ] **18 — Distributed transactions** · 2PC, Saga, transactional outbox
- [ ] **19 — Coordination & consensus** · leader election, Raft intuition, distributed locks and their traps
- [ ] **20 — Rate limiting & quotas** · token bucket, sliding window, distributed counters
- [ ] **21 — Resilience patterns** · timeouts, retry + backoff + jitter, circuit breaker, bulkhead, load shedding

## Phase 4 — Architecture & operations

- [ ] **22 — Service boundaries & API design** · monolith → services, REST/gRPC, versioning, contracts
- [ ] **23 — Observability** · metrics, logs, traces; SLI/SLO/error budget
- [ ] **24 — Deploying safely** · blue-green, canary, feature flags, migrations without downtime
- [ ] **25 — Security foundations** · authN/authZ, secrets, TLS, multi-tenancy isolation

## Phase 5 — Hero (full designs, end to end)

- [ ] **26 — Design: URL shortener** · ID generation, read-heavy caching, analytics
- [ ] **27 — Design: news feed** · fan-out on write vs read, celebrity problem
- [ ] **28 — Design: chat system** · long-lived connections, presence, ordering, delivery guarantees
- [ ] **29 — Design: payment / idempotent API** · exactly-once semantics under retries, reconciliation
- [ ] **30 — Design: distributed job scheduler** · sharded queues, leases, at-least-once execution, failure recovery

**Capstone** — pick one Phase 5 design and build a working vertical slice with load tests, metrics, and a written design doc.
