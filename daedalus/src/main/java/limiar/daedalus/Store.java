package limiar.daedalus;

import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.SQLException;

final class Store implements AutoCloseable {
    private final Connection db;

    Store(String path) throws SQLException {
        db = DriverManager.getConnection("jdbc:sqlite:" + path);
        try (var sql = db.createStatement()) {
            sql.execute("PRAGMA busy_timeout = 2000");
            sql.execute("PRAGMA journal_mode = WAL");
            db.setAutoCommit(false);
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
            sql.execute("""
                    CREATE TABLE IF NOT EXISTS samples (
                        agent_id TEXT NOT NULL,
                        received_at INTEGER NOT NULL,
                        cpu REAL NOT NULL,
                        ram_used INTEGER NOT NULL,
                        ram_total INTEGER NOT NULL,
                        disk_used INTEGER NOT NULL,
                        disk_total INTEGER NOT NULL,
                        PRIMARY KEY (agent_id, received_at)
                    ) WITHOUT ROWID
                    """);
            sql.execute("""
                    INSERT INTO samples
                    SELECT id, last_seen, cpu, ram_used, ram_total, disk_used, disk_total
                    FROM agents WHERE last_seen IS NOT NULL
                    ON CONFLICT(agent_id, received_at) DO NOTHING
                    """);
            sql.execute("""
                    CREATE TRIGGER IF NOT EXISTS record_sample AFTER UPDATE OF last_seen ON agents
                    BEGIN
                        INSERT INTO samples VALUES (NEW.id, NEW.last_seen, NEW.cpu,
                            NEW.ram_used, NEW.ram_total, NEW.disk_used, NEW.disk_total);
                        DELETE FROM samples WHERE agent_id = NEW.id AND received_at <= (
                            SELECT received_at FROM samples WHERE agent_id = NEW.id
                            ORDER BY received_at DESC LIMIT 1 OFFSET 120
                        );
                    END
                    """);
            db.commit();
            db.setAutoCommit(true);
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
        if (registered(id)) return false;
        throw new Genesis.RequestError(409, "agent_capacity");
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
        if (registered(id)) throw new Genesis.RequestError(429, "heartbeat_rate");
        throw new Genesis.RequestError(404, "agent_not_registered");
    }

    private boolean registered(String id) throws SQLException {
        try (var query = db.prepareStatement("SELECT 1 FROM agents WHERE id = ?")) {
            query.setString(1, id);
            try (var rows = query.executeQuery()) {
                return rows.next();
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
                sampleFields(agent.putObject("sample"), rows);
            }
        }
        return result;
    }

    synchronized ArrayNode history(String id) throws SQLException {
        if (!registered(id)) throw new Genesis.RequestError(404, "agent_not_registered");
        var result = Genesis.JSON.createArrayNode();
        try (var query = db.prepareStatement("""
                SELECT received_at, cpu, ram_used, ram_total, disk_used, disk_total
                FROM samples WHERE agent_id = ? ORDER BY received_at DESC LIMIT 120
                """)) {
            query.setString(1, id);
            try (var rows = query.executeQuery()) {
                while (rows.next()) {
                    var sample = result.addObject().put("receivedAt", rows.getLong("received_at"));
                    sampleFields(sample, rows);
                }
            }
        }
        return result;
    }

    private static void sampleFields(ObjectNode sample, ResultSet rows) throws SQLException {
        sample.put("cpuPercent", rows.getDouble("cpu"))
                .put("ramUsed", rows.getLong("ram_used"))
                .put("ramTotal", rows.getLong("ram_total"))
                .put("diskUsed", rows.getLong("disk_used"))
                .put("diskTotal", rows.getLong("disk_total"));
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
