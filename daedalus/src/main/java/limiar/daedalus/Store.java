package limiar.daedalus;

import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;

final class Store implements AutoCloseable {
    private final Connection db;

    Store(String path) throws SQLException {
        db = DriverManager.getConnection("jdbc:sqlite:" + path);
        try (var sql = db.createStatement()) {
            sql.execute("PRAGMA busy_timeout = 2000");
            sql.execute("PRAGMA journal_mode = WAL");
            sql.execute("""
                    CREATE TABLE IF NOT EXISTS agents (
                        id TEXT PRIMARY KEY,
                        registered_at INTEGER NOT NULL,
                        last_seen INTEGER,
                        cpu REAL,
                        ram_used INTEGER,
                        ram_total INTEGER,
                        disk_used INTEGER,
                        disk_total INTEGER
                    )
                    """);
            sql.execute("""
                    CREATE TABLE IF NOT EXISTS audit (
                        agent_id TEXT NOT NULL,
                        action TEXT NOT NULL,
                        at INTEGER NOT NULL
                    )
                    """);
            sql.execute("""
                    CREATE TRIGGER IF NOT EXISTS audit_registration AFTER INSERT ON agents
                    BEGIN
                        INSERT INTO audit VALUES (NEW.id, 'registered', NEW.registered_at);
                    END
                    """);
        } catch (SQLException failure) {
            db.close();
            throw failure;
        }
    }

    synchronized boolean register(String id, long now) throws SQLException {
        try (var query = db.prepareStatement("""
                INSERT INTO agents(id, registered_at)
                SELECT ?, ? WHERE (SELECT COUNT(*) FROM agents) < 100
                ON CONFLICT(id) DO NOTHING
                """)) {
            query.setString(1, id);
            query.setLong(2, now);
            if (query.executeUpdate() == 1) return true;
        }
        try (var query = db.prepareStatement("SELECT 1 FROM agents WHERE id = ?")) {
            query.setString(1, id);
            try (var rows = query.executeQuery()) {
                if (rows.next()) return false;
                throw new Genesis.RequestError(409, "agent_capacity");
            }
        }
    }

    synchronized void heartbeat(String id, long now, Genesis.Sample sample) throws SQLException {
        try (var query = db.prepareStatement("""
                UPDATE agents SET last_seen = ?, cpu = ?, ram_used = ?, ram_total = ?,
                    disk_used = ?, disk_total = ?
                WHERE id = ? AND (last_seen IS NULL OR last_seen <= ?)
                """)) {
            query.setLong(1, now);
            query.setDouble(2, sample.cpuPercent());
            query.setLong(3, sample.ramUsed());
            query.setLong(4, sample.ramTotal());
            query.setLong(5, sample.diskUsed());
            query.setLong(6, sample.diskTotal());
            query.setString(7, id);
            query.setLong(8, now - 1000);
            if (query.executeUpdate() == 1) return;
        }
        try (var query = db.prepareStatement("SELECT 1 FROM agents WHERE id = ?")) {
            query.setString(1, id);
            try (var rows = query.executeQuery()) {
                if (rows.next()) throw new Genesis.RequestError(429, "heartbeat_rate");
                throw new Genesis.RequestError(404, "agent_not_registered");
            }
        }
    }

    synchronized ArrayNode agents(long now, long offlineMs) throws SQLException {
        var result = Genesis.JSON.createArrayNode();
        try (var sql = db.createStatement();
             var rows = sql.executeQuery("SELECT * FROM agents ORDER BY id")) {
            while (rows.next()) {
                ObjectNode agent = result.addObject();
                agent.put("id", rows.getString("id"));
                agent.put("registeredAt", rows.getLong("registered_at"));
                long seen = rows.getLong("last_seen");
                if (rows.wasNull()) {
                    agent.put("status", "pending").putNull("lastSeen").putNull("sample");
                    continue;
                }
                agent.put("lastSeen", seen);
                agent.put("status", now - seen >= offlineMs ? "offline" : "online");
                agent.putObject("sample")
                        .put("cpuPercent", rows.getDouble("cpu"))
                        .put("ramUsed", rows.getLong("ram_used"))
                        .put("ramTotal", rows.getLong("ram_total"))
                        .put("diskUsed", rows.getLong("disk_used"))
                        .put("diskTotal", rows.getLong("disk_total"));
            }
        }
        return result;
    }

    synchronized ArrayNode audit() throws SQLException {
        var result = Genesis.JSON.createArrayNode();
        try (var sql = db.createStatement();
             var rows = sql.executeQuery("SELECT * FROM audit ORDER BY rowid DESC LIMIT 100")) {
            while (rows.next()) {
                result.addObject().put("agentId", rows.getString("agent_id"))
                        .put("action", rows.getString("action")).put("at", rows.getLong("at"));
            }
        }
        return result;
    }

    synchronized void check() throws SQLException {
        try (var sql = db.createStatement();
             var rows = sql.executeQuery("SELECT id FROM agents LIMIT 1")) {
            rows.next();
        }
    }

    @Override
    public synchronized void close() throws SQLException {
        db.close();
    }
}
