import { DatabaseSync } from 'node:sqlite';
import { Client } from 'pg';

export async function openDatabase(options) {
  if (options.engine === 'sqlite') {
    const db = new DatabaseSync(options.file);
    db.exec('PRAGMA foreign_keys=ON; PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL; PRAGMA busy_timeout=5000;');
    return {
      engine: 'sqlite',
      exec: async sql => db.exec(sql),
      rows: async (sql, args = []) => db.prepare(sql.replace(/\$[1-9][0-9]*/g, '?')).all(...args).map(row => ({ ...row })),
      close: async () => db.close(),
    };
  }
  if (options.engine !== 'postgres' || !/^hermes_[a-f0-9]{16}$/.test(options.schema)) {
    throw new Error('Isolated Postgres schema required');
  }
  const client = new Client({ connectionString: process.env.HERMES_DATABASE_URL, connectionTimeoutMillis: 6000, statement_timeout: 9000 });
  try {
    await client.connect();
    if (options.create) await client.query('CREATE SCHEMA ' + options.schema);
    await client.query('SET search_path TO ' + options.schema + ', pg_catalog');
  } catch (error) {
    await client.end().catch(() => {});
    throw error;
  }
  return {
    engine: 'postgres',
    exec: async sql => { await client.query(sql); },
    rows: async (sql, args = []) => (await client.query(sql, args)).rows,
    drop: async () => { await client.query('DROP SCHEMA ' + options.schema + ' CASCADE'); },
    close: async () => client.end(),
  };
}

export const ddl = `
CREATE TABLE journal (
  id TEXT PRIMARY KEY,
  fingerprint TEXT NOT NULL,
  payload TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('RECEIVED','ACCEPTED','REJECTED'))
);
CREATE TABLE result (
  id TEXT PRIMARY KEY REFERENCES journal(id),
  code TEXT NOT NULL
);
CREATE TABLE audit (
  document_id TEXT NOT NULL REFERENCES journal(id),
  stage INTEGER NOT NULL CHECK (stage IN (1,2)),
  event TEXT NOT NULL,
  PRIMARY KEY (document_id, stage)
);
`;

export async function transaction(db, run) {
  await db.exec(db.engine === 'sqlite' ? 'BEGIN IMMEDIATE' : 'BEGIN');
  try {
    const result = await run();
    await db.exec('COMMIT');
    return result;
  } catch (error) {
    await db.exec('ROLLBACK').catch(() => {});
    throw error;
  }
}
