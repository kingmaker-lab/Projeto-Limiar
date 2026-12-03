package limiar.daedalus;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.sql.SQLException;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.concurrent.Executors;
import java.util.concurrent.Semaphore;

public final class Genesis {
    static final ObjectMapper JSON = new ObjectMapper()
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
            .enable(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY);
    private static final int BODY_LIMIT = 1024;
    private static final long MAX_BYTES = 9_007_199_254_740_991L;

    private final Map<String, byte[]> credentials;
    private final Store store;
    private final long offlineMs;
    private final Semaphore streams = new Semaphore(8);

    private Genesis(Store store, Map<String, byte[]> credentials, long offlineMs) {
        this.store = store;
        this.credentials = credentials;
        this.offlineMs = offlineMs;
    }

    public static void main(String[] args) throws Exception {
        Map<String, byte[]> credentials;
        int port;
        int offlineSeconds;
        String path = System.getenv().getOrDefault("DAEDALUS_DB", "daedalus.sqlite");
        try {
            credentials = credentials();
            port = envInt("DAEDALUS_PORT", 8080, 0, 65535);
            offlineSeconds = envInt("DAEDALUS_OFFLINE_SECONDS", 35, 5, 3600);
            if (path.isBlank() || path.equals(":memory:") || path.startsWith("file:")) {
                throw new IllegalArgumentException();
            }
        } catch (IllegalArgumentException | IOException invalid) {
            System.err.println("Configuração Daedalus inválida. Consulte as variáveis no README.");
            System.exit(2);
            return;
        }
        System.setProperty("jdk.httpserver.maxConnections", "64");
        System.setProperty("sun.net.httpserver.maxReqHeaderSize", "8192");
        System.setProperty("sun.net.httpserver.maxReqTime", "10");
        System.setProperty("sun.net.httpserver.maxRspTime", "70");
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 32);
        var executor = Executors.newVirtualThreadPerTaskExecutor();
        var store = new Store(path);
        var app = new Genesis(store, credentials, offlineSeconds * 1000L);
        server.setExecutor(executor);
        server.createContext("/", app::handle);
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            server.stop(1);
            executor.shutdownNow();
            try {
                store.close();
            } catch (SQLException failure) {
                System.err.println("Falha ao fechar SQLite.");
            }
        }));
        server.start();
        System.out.println("Daedalus em http://127.0.0.1:" + server.getAddress().getPort());
    }

    private static int envInt(String name, int fallback, int min, int max) {
        int value = Integer.parseInt(System.getenv().getOrDefault(name, Integer.toString(fallback)));
        if (value < min || value > max) throw new IllegalArgumentException();
        return value;
    }

    private static Map<String, byte[]> credentials() throws IOException {
        String raw = System.getenv("DAEDALUS_AGENT_TOKENS");
        if (raw == null || raw.length() > 20_000) throw new IllegalArgumentException();
        JsonNode tree = JSON.readTree(raw);
        if (tree == null || !tree.isObject() || tree.isEmpty() || tree.size() > 100) {
            throw new IllegalArgumentException();
        }
        var tokens = new HashSet<String>();
        var result = new HashMap<String, byte[]>();
        for (var entry : tree.properties()) {
            String token = entry.getValue().asText("");
            if (!validId(entry.getKey()) || !entry.getValue().isTextual()
                    || !token.matches("[A-Za-z0-9_-]{32,128}") || !tokens.add(token)) {
                throw new IllegalArgumentException();
            }
            result.put(entry.getKey(), token.getBytes(StandardCharsets.US_ASCII));
        }
        return Map.copyOf(result);
    }

    private static boolean validId(String id) {
        return id.matches("[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}");
    }

    private void handle(HttpExchange exchange) throws IOException {
        var headers = exchange.getResponseHeaders();
        headers.set("Cache-Control", "no-store");
        headers.set("X-Content-Type-Options", "nosniff");
        headers.set("Content-Security-Policy",
                "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                        + "base-uri 'none'; frame-ancestors 'none'");
        try {
            String host = exchange.getRequestHeaders().getFirst("Host");
            if (host == null || !host.matches("(?i)(127\\.0\\.0\\.1|localhost)(:[0-9]{1,5})?")) {
                throw new RequestError(403, "invalid_host");
            }
            String path = exchange.getRequestURI().getRawPath();
            switch (path) {
                case "/" -> asset(exchange, "index.html", "text/html; charset=utf-8");
                case "/app.js" -> asset(exchange, "app.js", "text/javascript; charset=utf-8");
                case "/style.css" -> asset(exchange, "style.css", "text/css; charset=utf-8");
                case "/health" -> {
                    method(exchange, "GET");
                    store.check();
                    json(exchange, 200, Map.of("status", "ok", "version", "0.1.2"));
                }
                case "/api/v1/agents" -> {
                    method(exchange, "GET");
                    json(exchange, 200, snapshot());
                }
                case "/api/v1/audit" -> {
                    method(exchange, "GET");
                    json(exchange, 200, store.audit());
                }
                case "/api/v1/events" -> {
                    method(exchange, "GET");
                    events(exchange);
                }
                default -> agentRoute(exchange, path);
            }
        } catch (RequestError rejected) {
            json(exchange, rejected.status, Map.of("error", rejected.getMessage()));
        } catch (SQLException failure) {
            System.err.println("Falha SQLite, código " + failure.getErrorCode());
            if (exchange.getResponseCode() == -1) {
                json(exchange, 503, Map.of("error", "storage_unavailable"));
            }
        } finally {
            exchange.close();
        }
    }

    private void agentRoute(HttpExchange exchange, String path) throws IOException, SQLException {
        String[] parts = path.split("/", -1);
        if (parts.length != 6 || !parts[1].equals("api") || !parts[2].equals("v1")
                || !parts[3].equals("agents") || !validId(parts[4])
                || !(parts[5].equals("register") || parts[5].equals("heartbeat")
                || parts[5].equals("history"))) {
            throw new RequestError(404, "not_found");
        }
        String id = parts[4];
        if (parts[5].equals("history")) {
            method(exchange, "GET");
            json(exchange, 200, store.history(id));
            return;
        }
        method(exchange, "POST");
        String auth = exchange.getRequestHeaders().getFirst("Authorization");
        byte[] expected = credentials.get(id);
        if (expected == null || auth == null || auth.length() > 135 || !auth.startsWith("Bearer ")
                || !MessageDigest.isEqual(expected, auth.substring(7).getBytes(StandardCharsets.UTF_8))) {
            exchange.getResponseHeaders().set("WWW-Authenticate", "Bearer");
            throw new RequestError(401, "unauthorized");
        }
        var body = body(exchange);
        long now = System.currentTimeMillis();
        if (parts[5].equals("register")) {
            if (!body.isEmpty()) throw new RequestError(400, "invalid_registration");
            boolean created = store.register(id, now);
            json(exchange, created ? 201 : 200, Map.of("id", id));
            return;
        }
        store.heartbeat(id, now, Sample.parse(body));
        exchange.sendResponseHeaders(204, -1);
    }

    private static JsonNode body(HttpExchange exchange) throws IOException {
        String type = exchange.getRequestHeaders().getFirst("Content-Type");
        if (type == null || !type.split(";", 2)[0].strip().equalsIgnoreCase("application/json")) {
            throw new RequestError(415, "expected_json");
        }
        byte[] bytes = exchange.getRequestBody().readNBytes(BODY_LIMIT + 1);
        if (bytes.length > BODY_LIMIT) throw new RequestError(413, "payload_too_large");
        try {
            JsonNode value = JSON.readTree(bytes);
            if (value != null && value.isObject()) return value;
        } catch (JsonProcessingException invalid) {
            throw new RequestError(400, "invalid_json");
        }
        throw new RequestError(400, "invalid_json");
    }

    record Sample(Double cpuPercent, Long ramUsed, Long ramTotal, Long diskUsed, Long diskTotal) {
        static Sample parse(JsonNode body) {
            if (body.size() != 5) throw new RequestError(400, "invalid_sample");
            JsonNode cpu = body.path("cpuPercent");
            Double percent = null;
            if (!cpu.isNull()) {
                if (!cpu.isNumber() || !Double.isFinite(cpu.doubleValue())
                        || cpu.doubleValue() < 0 || cpu.doubleValue() > 100) {
                    throw new RequestError(400, "invalid_sample");
                }
                percent = cpu.doubleValue();
            }
            Long ramUsed = bytes(body, "ramUsed");
            Long ramTotal = bytes(body, "ramTotal");
            Long diskUsed = bytes(body, "diskUsed");
            Long diskTotal = bytes(body, "diskTotal");
            validatePair(ramUsed, ramTotal);
            validatePair(diskUsed, diskTotal);
            return new Sample(percent, ramUsed, ramTotal, diskUsed, diskTotal);
        }

        private static void validatePair(Long used, Long total) {
            if ((used == null) != (total == null) || (total != null && (total < 1 || used > total))) {
                throw new RequestError(400, "invalid_sample");
            }
        }

        private static Long bytes(JsonNode body, String name) {
            var field = body.path(name);
            if (field.isNull()) return null;
            if (!field.isIntegralNumber() || !field.canConvertToLong()
                    || field.longValue() < 0 || field.longValue() > MAX_BYTES) {
                throw new RequestError(400, "invalid_sample");
            }
            return field.longValue();
        }
    }

    private JsonNode snapshot() throws SQLException {
        return store.agents(System.currentTimeMillis(), offlineMs);
    }

    private void events(HttpExchange exchange) throws SQLException, IOException {
        if (!streams.tryAcquire()) throw new RequestError(503, "stream_capacity");
        try {
            exchange.getResponseHeaders().set("Content-Type", "text/event-stream; charset=utf-8");
            exchange.getResponseHeaders().set("X-Accel-Buffering", "no");
            exchange.sendResponseHeaders(200, 0);
            var out = exchange.getResponseBody();
            JsonNode previous = null;
            for (int tick = 0; tick < 28; tick++) {
                JsonNode current = snapshot();
                if (!current.equals(previous)) {
                    out.write(("event: agents\ndata: " + JSON.writeValueAsString(current) + "\n\n")
                            .getBytes(StandardCharsets.UTF_8));
                    out.flush();
                    previous = current;
                } else if (tick % 5 == 0) {
                    out.write(": keepalive\n\n".getBytes(StandardCharsets.UTF_8));
                    out.flush();
                }
                Thread.sleep(2000);
            }
        } catch (InterruptedException interrupted) {
            Thread.currentThread().interrupt();
        } finally {
            streams.release();
        }
    }

    private static void method(HttpExchange exchange, String expected) {
        if (!expected.equals(exchange.getRequestMethod())) {
            exchange.getResponseHeaders().set("Allow", expected);
            throw new RequestError(405, "method_not_allowed");
        }
    }

    private static void asset(HttpExchange exchange, String file, String type) throws IOException {
        method(exchange, "GET");
        try (var content = Genesis.class.getResourceAsStream("/web/" + file)) {
            if (content == null) throw new RequestError(404, "not_found");
            send(exchange, 200, type, content.readAllBytes());
        }
    }

    private static void json(HttpExchange exchange, int status, Object value) throws IOException {
        send(exchange, status, "application/json; charset=utf-8", JSON.writeValueAsBytes(value));
    }

    private static void send(HttpExchange exchange, int status, String type, byte[] data)
            throws IOException {
        exchange.getResponseHeaders().set("Content-Type", type);
        exchange.sendResponseHeaders(status, data.length);
        exchange.getResponseBody().write(data);
    }

    static final class RequestError extends RuntimeException {
        final int status;

        RequestError(int status, String code) {
            super(code);
            this.status = status;
        }
    }
}
