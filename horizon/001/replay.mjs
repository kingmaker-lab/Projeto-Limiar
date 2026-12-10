// Horizon 001: replay sintético, sem relógio real, rede ou acesso ao host.
const cutoff = 100; // ms virtuais
const fixtures = [
  { name: "quiet", origin: [], input: [{at: 80, type: "end", count: 0}], expected: ["complete", 0] },
  { name: "missing_window", origin: [], input: [], expected: ["unknown", 0] },
  { name: "maintenance", origin: ["benign"], input: [
    {at: 20, type: "event", seq: 1, label: "benign"}, {at: 80, type: "end", count: 1}],
    expected: ["complete", 0] },
  { name: "gap_and_signal", origin: ["signal", "benign"], input: [
    {at: 20, type: "event", seq: 1, label: "signal"}, {at: 80, type: "end", count: 2}],
    expected: ["incomplete", 1] },
  { name: "late", origin: ["benign"], input: [
    {at: 110, type: "event", seq: 1, label: "benign"}, {at: 80, type: "end", count: 1}],
    expected: ["incomplete", 0] },
  { name: "duplicate", origin: ["signal"], input: [
    {at: 20, type: "event", seq: 1, label: "signal"},
    {at: 30, type: "event", seq: 1, label: "signal"}, {at: 80, type: "end", count: 1}],
    expected: ["complete", 1] },
];

function assess(input) {
  const events = new Map();
  const marks = [];
  for (const row of input) {
    if (row.at > cutoff) continue;
    if (row.type === "end") marks.push(row.count);
    if (row.type === "event" && !events.has(row.seq)) events.set(row.seq, row.label);
  }
  let coverage = "unknown";
  if (marks.length === 1) {
    const count = marks[0];
    coverage = events.size === count &&
      [...events.keys()].every(seq => Number.isInteger(seq) && seq >= 1 && seq <= count)
      ? "complete" : "incomplete";
  }
  const alerts = [...events.values()].filter(label => label === "signal").length;
  return {coverage, alerts};
}

const rows = fixtures.map(({name, origin, input, expected}) => {
  // Validação feita à parte. O núcleo recebe somente as entregas do adaptador.
  for (const row of input) {
    if (row.type === "end" && row.count !== origin.length) throw Error(name + ": fechamento incompatível");
    if (row.type === "event" && origin[row.seq - 1] !== row.label) throw Error(name + ": evento incompatível");
  }
  const {coverage, alerts} = assess(input);
  if (expected[0] !== coverage || expected[1] !== alerts) throw Error(name + ": falha");
  return {name, coverage, alerts,
    late: input.filter(row => row.type === "event" && row.at > cutoff).length,
    baseline: alerts ? "alert" : "no_alert"};
});
console.log(JSON.stringify(rows, null, 2));
