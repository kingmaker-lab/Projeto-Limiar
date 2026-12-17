const keys = (o, ks) => o != null && typeof o === "object" && !Array.isArray(o)
    && Object.keys(o).length === ks.length && ks.every(k => Object.hasOwn(o, k));
const sha = x => typeof x === "string" && /^(?:[a-f0-9]{40}|[a-f0-9]{64})$/.test(x);
const id = x => typeof x === "string" && /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/.test(x);
const env = ["preview", "production", "staging", "test"];

export function audit(x) {
    if (!keys(x, ["git", "deployment", "smoke"]) || !keys(x.git, ["sha", "ci"])
        || !sha(x.git.sha) || !["passed", "failed", "unverified"].includes(x.git.ci))
        throw new Error("invalid metadata");
    const { deployment: d, smoke: s } = x;
    if (d !== null && (!keys(d, ["environment", "version", "status", "gitSha"])
        || !env.includes(d.environment) || !id(d.version)
        || !["ready", "failed", "pending"].includes(d.status)
        || (d.gitSha !== null && !sha(d.gitSha)))) throw new Error("invalid metadata");
    if (s !== null && (!keys(s, ["environment", "version", "status"])
        || !env.includes(s.environment) || !id(s.version)
        || !["passed", "failed"].includes(s.status))) throw new Error("invalid metadata");
    const revision = !d || d.gitSha === null ? "unverified" : d.gitSha === x.git.sha ? "matched" : "mismatch";
    const functional = !d || !s || d.version !== s.version || d.environment !== s.environment ? "unverified" : s.status;
    const confirmed = revision === "matched" && x.git.ci === "passed" && d.status === "ready" && functional === "passed";
    return { ci: x.git.ci, environment: d?.environment ?? null,
        deployment: d?.status ?? "unverified", revision, functional, confirmed };
}
