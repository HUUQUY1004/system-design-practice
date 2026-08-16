// Lesson 01 — practice service.
//
// Build & run (JDK 17, no Maven/Gradle needed):
//   cd 01-request-path-and-measurement\service
//   javac Server.java
//   java Server --port 8080 --threads 16
//
// The FIXED thread pool is the heart of this lesson: it is the `L` in Little's Law.
// Requests beyond `threads` do not run slower — they WAIT IN A QUEUE.

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicLong;

public class Server {

    // Requests currently being handled — the server-side check of Little's Law.
    static final AtomicLong inFlight = new AtomicLong();

    public static void main(String[] args) throws IOException {
        Map<String, String> opts = parseArgs(args);
        int port = Integer.parseInt(opts.getOrDefault("port", "8080"));
        int threads = Integer.parseInt(opts.getOrDefault("threads", "16"));

        HttpServer server = HttpServer.create(new InetSocketAddress(port), 0);

        // Fixed pool: at most `threads` requests execute at once; the rest sit in a queue.
        ExecutorService pool = Executors.newFixedThreadPool(threads);
        server.setExecutor(pool);

        server.createContext("/fast", Server::handleFast);
        server.createContext("/io", Server::handleIo);
        server.createContext("/cpu", Server::handleCpu);
        server.createContext("/stats", Server::handleStats);

        server.start();
        System.out.printf("listening on :%d with %d worker threads%n", port, threads);
        System.out.println("available cores: " + Runtime.getRuntime().availableProcessors());
    }

    /** Cheapest endpoint: the floor of this server's latency, the ceiling of its throughput. */
    static void handleFast(HttpExchange ex) throws IOException {
        inFlight.incrementAndGet();
        try {
            respond(ex, 200, "ok");
        } finally {
            inFlight.decrementAndGet();
        }
    }

    /**
     * Simulates a BLOCKING call to a database or another service. Query param: ms (default 50).
     * The thread is held but does no work — which is exactly why a bigger pool helps here.
     */
    static void handleIo(HttpExchange ex) throws IOException {
        inFlight.incrementAndGet();
        try {
            long ms = longParam(ex, "ms", 50);
            Thread.sleep(ms);
            respond(ex, 200, "io done in " + ms + "ms");
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            respond(ex, 500, "interrupted");
        } finally {
            inFlight.decrementAndGet();
        }
    }

    /**
     * Simulates real CPU-bound work. Query param: n (iterations, default 1_000_000).
     * Unlike /io the thread is BUSY here, so growing the pool past the core count
     * will NOT raise throughput.
     */
    static void handleCpu(HttpExchange ex) throws IOException {
        inFlight.incrementAndGet();
        try {
            long n = longParam(ex, "n", 1_000_000);
            long h = 1125899906842597L; // prime seed, and the result is used — the JIT cannot delete the loop
            for (long i = 0; i < n; i++) {
                h = 31 * h + i;
            }
            respond(ex, 200, "cpu done n=" + n + " hash=" + h);
        } finally {
            inFlight.decrementAndGet();
        }
    }

    /** Server-side truth for `L`. Poll this while a load test is running. */
    static void handleStats(HttpExchange ex) throws IOException {
        respond(ex, 200, "{\"inFlight\":" + inFlight.get() + "}");
    }

    // ---------- helpers ----------

    static void respond(HttpExchange ex, int status, String body) throws IOException {
        byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
        ex.getResponseHeaders().set("Content-Type", "text/plain; charset=utf-8");
        ex.sendResponseHeaders(status, bytes.length);
        try (OutputStream os = ex.getResponseBody()) {
            os.write(bytes);
        }
    }

    static long longParam(HttpExchange ex, String name, long fallback) {
        String v = queryParams(ex).get(name);
        if (v == null) return fallback;
        try {
            return Long.parseLong(v);
        } catch (NumberFormatException e) {
            return fallback;
        }
    }

    static Map<String, String> queryParams(HttpExchange ex) {
        Map<String, String> params = new HashMap<>();
        String raw = ex.getRequestURI().getRawQuery();
        if (raw == null || raw.isEmpty()) return params;
        for (String pair : raw.split("&")) {
            int i = pair.indexOf('=');
            if (i > 0) params.put(pair.substring(0, i), pair.substring(i + 1));
        }
        return params;
    }

    static Map<String, String> parseArgs(String[] args) {
        Map<String, String> opts = new HashMap<>();
        for (int i = 0; i + 1 < args.length; i += 2) {
            opts.put(args[i].replaceFirst("^--", ""), args[i + 1]);
        }
        return opts;
    }
}
