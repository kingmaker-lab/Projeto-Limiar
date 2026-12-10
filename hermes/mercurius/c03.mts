import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { digest } from './mercurius.mjs';

const examples = [
  ['below_positive_half', '1.0049', '0', '1.00'],
  ['positive_half', '1.0050', '0', '1.01'],
  ['above_positive_half', '1.0051', '0', '1.01'],
  ['below_negative_half_magnitude', '-1.0049', '0', '-1.00'],
  ['negative_half', '-1.0050', '0', '-1.01'],
  ['above_negative_half_magnitude', '-1.0051', '0', '-1.01'],
  ['round_only_after_subtraction', '1.0149', '0.0050', '1.01'],
  ['negative_net', '0', '0.0050', '-0.01'],
  ['negative_zero', '0', '0.0049', '0.00'],
  ['carry_to_next_unit', '9.9950', '0', '10.00'],
  ['exact_cancellation', '12.3456', '12.3456', '0.00'],
  ['upper_bound_net', '100000.0000', '-100000.0000', '200000.00'],
  ['lower_bound_net', '-100000.0000', '100000.0000', '-200000.00'],
].map(([id, gross, discount, expected]) => ({ id, gross, discount, expected }));

const grid = Array.from({ length: 2001 }, (_, index) => {
  const units = index - 1000;
  const magnitude = Math.abs(units);
  const gross = (units < 0 ? '-' : '') + '1.' + String(magnitude).padStart(4, '0');
  const discount = units < 0 ? '-1' : '1';
  return { id: 'grid-' + units, gross, discount, expected: undefined };
});
const cases = [...examples, ...grid];

function toUnits(decimal: string) {
  const match = /^(-?)(\d{1,6})(?:\.(\d{1,4}))?$/.exec(decimal);
  assert(match, 'Decimal input must have at most four fractional digits');
  const [, sign, whole, fraction = ''] = match;
  const units = Number(whole + fraction.padEnd(4, '0'));
  assert(units <= 1_000_000_000, 'Decimal input exceeds the supported magnitude');
  return sign && units ? -units : units;
}

function formatCents(cents: number) {
  assert(Number.isSafeInteger(cents));
  const digits = String(Math.abs(cents)).padStart(3, '0');
  return (cents < 0 ? '-' : '') + digits.slice(0, -2) + '.' + digits.slice(-2);
}

const go: string[] = JSON.parse(execFileSync('go',
  ['run', fileURLToPath(new URL('./oracle.go', import.meta.url)), 'decimal'],
  { input: JSON.stringify(cases), encoding: 'utf8', timeout: 120000 }));
assert.equal(go.length, cases.length);
const results = [];
for (const [index, { id, gross, discount, expected }] of cases.entries()) {
  const output = await globalThis.abap.Classes.ZCL_HERMES_RULES.reconcile_decimal({
    iv_gross_units: toUnits(gross),
    iv_discount_units: toUnits(discount),
  });
  const abap = formatCents(output.get());
  assert.equal(abap, go[index], id + ' ABAP/Go');
  if (expected !== undefined) assert.equal(abap, expected, id + ' expected');
  results.push({ id, gross, discount, abap, go: go[index], expected });
}
const evidence = {
  rule: 'subtract first; round once to cents; ties away from zero',
  cases: cases.length,
  mismatches: 0,
  examples: results.slice(0, examples.length),
  all_results_sha256: digest(results),
};
console.log(JSON.stringify({ scenario: 'C03', status: 'PASS',
  environment: { node: process.version, platform: process.platform, arch: process.arch,
    go: execFileSync('go', ['version'], { encoding: 'utf8', timeout: 10000 }).trim() },
  evidence, evidence_sha256: digest(evidence) }, null, 2));
