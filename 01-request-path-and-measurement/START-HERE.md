# Lesson 01 — Start Here

**What you are about to do:** run a tiny web server, hammer it with a growing number of
simulated users, and watch the exact moment it stops coping. That moment — and the reason
behind it — is the foundation for every other lesson in this repo.

You do not need to write any code yet. Just run two commands and read the table.

---

## Step 1 — start the server (terminal #1)

```powershell
cd D:\Study\system-design-practice\01-request-path-and-measurement\service
javac Server.java
java Server --port 8080 --threads 16
```

You should see:

```
listening on :8080 with 16 worker threads
available cores: 8
```

Leave this terminal running. `--threads 16` means the server can handle **at most 16
requests at the same time**. Everything else waits in line.

## Step 2 — run the experiment (terminal #2)

```powershell
cd D:\Study\system-design-practice\01-request-path-and-measurement\loadgen
python ramp.py
```

This sends traffic at 1, 2, 4, 8, 16, 32, 64, then 128 concurrent users, ~6 seconds each
(about a minute total), and prints one table.

## Step 3 — read the table

Here is a real run from this machine (shortened to 4 levels):

```
 conc |  throughput |      p50 |      p95 |       p99 |      L |  err
--------------------------------------------------------------------
    1 |    16.0 r/s |   62.2ms |   63.7ms |    77.3ms |    1.0 |    0
    4 |    64.1 r/s |   62.4ms |   64.1ms |    64.8ms |    4.0 |    0
   16 |   255.7 r/s |   62.3ms |   65.9ms |    67.4ms |   15.9 |    0
   64 |   260.2 r/s |  247.4ms |  251.6ms |   253.6ms |   62.1 |    0
```

Four things to notice — this **is** the lesson:

1. **From 1 to 16 users, throughput scales perfectly and latency does not move.**
   16 → 64 → 256 req/s while p50 stays at ~62 ms. Those 16 threads were idle capacity;
   you were getting extra work for free.

2. **At 16 users, throughput flattens.** Not a coincidence: 16 threads, each request
   taking ~62 ms, gives a ceiling of `16 / 0.062 ≈ 258 req/s`. The measured 255.7 lands
   on it. **You can predict this number before running anything.**

3. **Past that point, latency grows but throughput does not.** At 64 users, p50 is 247 ms
   instead of 62 ms. The server did not get slower — it still does the same ~62 ms of
   work. The other ~185 ms is spent **waiting in a queue**. 4× the users, 4× the latency,
   0% more work done. Load past the knee is pure loss.

4. **The `L` column tracks the `conc` column** (1.0, 4.0, 15.9, 62.1). That is Little's
   Law (`L = throughput × latency`) confirming itself on your machine.

> **Bonus observation:** you asked for `ms=50` but measured ~62 ms. That gap is real —
> Windows' timer granularity is ~15.6 ms, so `Thread.sleep(50)` usually sleeps longer.
> First rule of measurement: **the number you configured is not the number you got.**
> Always measure; never assume.

## Step 4 — write down what you saw

Open `notes.md` and fill in the table with your real numbers. Then answer, in your own
words:

- What is this server's maximum throughput, and which number in the setup caused it?
- At 128 concurrent users, where does a request spend most of its time?

## Step 5 — now predict, then test

This is the part that turns an observation into a skill. **Write the prediction down
first**, then run the command.

1. Stop the server (`Ctrl+C`) and restart it with `--threads 4`.
   Predict the new throughput ceiling using `threads / measured_latency`. Then run
   `python ramp.py`.
2. Restart with `--threads 64`. Predict again, then measure.
3. Run `python ramp.py --url "http://localhost:8080/cpu?n=2000000"`.
   More threads made `/io` faster. Does it help `/cpu`? Compare `--threads 4` vs
   `--threads 64` and explain the difference. (Hint: the `available cores` line.)

When your predictions land within ~20% of reality, you have finished Lesson 01.

---

Only after all of this, read `README.md` — the full theory (percentiles, the utilization
cliff, the latency numbers worth memorizing). It will make far more sense once you have
seen the numbers move on your own machine.
