import { createHash } from 'node:crypto';
import './generated/init.mjs';
import { transaction } from './storage.mjs';

export const digest = value => createHash('sha256').update(typeof value === 'string' ? value : JSON.stringify(value)).digest('hex');
const int32 = n => Number.isInteger(n) && n >= -2147483648 && n <= 2147483647;

export function decimalUnits(decimal) {
  const match = /^(-?)(\d{1,6})(?:\.(\d{1,4}))?$/.exec(typeof decimal === 'string' ? decimal : '');
  if (!match) throw new Error('Decimal input must have at most four fractional digits');
  const [, sign, whole, fraction = ''] = match;
  const units = Number(whole + fraction.padEnd(4, '0'));
  if (units > 1_000_000_000) throw new Error('Decimal input exceeds the supported magnitude');
  return sign && units ? -units : units;
}

function canonical(doc) {
  if (!doc || typeof doc.id !== 'string' || !/^SYN-[A-Za-z0-9-]{1,56}$/.test(doc.id) ||
    typeof doc.kind !== 'string' || !/^[A-Z]{1,10}$/.test(doc.kind) ||
    !int32(doc.declaredNet)) throw new Error('Invalid synthetic fixture envelope');
  if (doc.amountVersion === 'decimal-v1') {
    return JSON.stringify({ id: doc.id, kind: doc.kind, amountVersion: doc.amountVersion,
      grossUnits: decimalUnits(doc.gross), discountUnits: decimalUnits(doc.discount), declaredNet: doc.declaredNet });
  }
  if (doc.amountVersion !== undefined || ![doc.gross, doc.discount].every(int32)) {
    throw new Error('Invalid monetary envelope');
  }
  return JSON.stringify({ id: doc.id, kind: doc.kind, gross: doc.gross, discount: doc.discount, declaredNet: doc.declaredNet });
}

async function validate(doc) {
  const rules = globalThis.abap.Classes.ZCL_HERMES_RULES;
  const output = doc.amountVersion === 'decimal-v1'
    ? await rules.validate_decimal({ iv_kind: doc.kind, iv_gross_units: doc.grossUnits,
      iv_discount_units: doc.discountUnits, iv_declared_cents: doc.declaredNet })
    : await rules.validate({ iv_kind: doc.kind, iv_gross: doc.gross,
      iv_discount: doc.discount, iv_declared_net: doc.declaredNet });
  const code = output.get();
  if (!['OK', 'UNKNOWN_KIND', 'INVALID_AMOUNTS', 'NET_MISMATCH'].includes(code)) throw new Error('Unexpected ABAP code');
  return code;
}

export async function receive(db, doc) {
  const payload = canonical(doc);
  const fingerprint = digest(payload);
  return transaction(db, async () => {
    const inserted = await db.rows(
      "INSERT INTO journal(id,fingerprint,payload,state) VALUES ($1,$2,$3,'RECEIVED') ON CONFLICT(id) DO NOTHING RETURNING id",
      [doc.id, fingerprint, payload]);
    if (inserted.length === 0) {
      const [known] = await db.rows('SELECT fingerprint FROM journal WHERE id=$1', [doc.id]);
      return known.fingerprint === fingerprint ? 'DUPLICATE' : 'KEY_CONFLICT';
    }
    await db.rows("INSERT INTO audit(document_id,stage,event) VALUES ($1,1,'RECEIVED')", [doc.id]);
    return 'RECEIVED';
  });
}

export async function processDocument(db, id, afterUncommittedResult = async () => {}) {
  return transaction(db, async () => {
    const [item] = await db.rows(
      'SELECT payload,state FROM journal WHERE id=$1' + (db.engine === 'postgres' ? ' FOR UPDATE' : ''),
      [id]);
    if (!item) throw new Error('Document not received');
    if (item.state !== 'RECEIVED') return 'ALREADY_FINALIZED';
    const code = await validate(JSON.parse(item.payload));
    await db.rows('INSERT INTO result(id,code) VALUES ($1,$2)', [id, code]);
    await afterUncommittedResult();
    const state = code === 'OK' ? 'ACCEPTED' : 'REJECTED';
    await db.rows('UPDATE journal SET state=$1 WHERE id=$2', [state, id]);
    await db.rows('INSERT INTO audit(document_id,stage,event) VALUES ($1,2,$2)', [id, state]);
    return code;
  });
}

export async function snapshot(db) {
  const orderId = rows => rows.sort((a, b) => a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
  return {
    journal: orderId(await db.rows('SELECT id, fingerprint, state FROM journal')),
    results: orderId(await db.rows('SELECT id, code FROM result')),
    audit: (await db.rows('SELECT document_id AS id, stage, event FROM audit')).sort(
      (a, b) => a.id < b.id ? -1 : a.id > b.id ? 1 : a.stage - b.stage),
  };
}

export function fixture(seed, suffix, kind = 'NFE') {
  const portion = parseInt(digest([seed, suffix]).slice(0, 6),16);
  const gross = 10000 + portion % 50000;
  const discount = portion % 3000;
  return { id: 'SYN-' + seed + '-' + suffix, kind, gross, discount, declaredNet: gross - discount };
}
