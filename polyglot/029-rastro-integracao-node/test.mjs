import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { test } from "node:test";
import { audit } from "./rastro.mjs";
const good = () => ({ git: { sha: "a".repeat(40), ci: "passed" },
    deployment: { gitSha: "a".repeat(40), status: "ready", environment: "preview", version: "preview-1" },
    smoke: { environment: "preview", version: "preview-1", status: "passed" } });
const run = (input, args = []) => spawnSync(process.execPath,
    [fileURLToPath(new URL("./main.mjs", import.meta.url)), ...args], { input, encoding: "utf-8" });

test("coherent deployment, revision and independent smoke confirm", () => {
    assert.equal(audit(good()).confirmed, true);
    const r = run(JSON.stringify(good()), ["--json"]);
    assert.equal(r.status, 0);
    assert.equal(JSON.parse(r.stdout).confirmed, true);
    assert.doesNotMatch(r.stdout, /aaaaaa|preview-1/);
});
test("READY alone does not confirm functional behavior", () => {
    const x = good(); x.smoke = null;
    assert.equal(audit(x).functional, "unverified");
    assert.equal(run(JSON.stringify(x)).status, 2);
    x.deployment = null;
    assert.equal(audit(x).confirmed, false);
});
test("mismatched revision or smoke target does not confirm", () => {
    const x = good(); x.deployment.gitSha = "b".repeat(40);
    assert.equal(audit(x).revision, "mismatch");
    x.smoke.environment = "production";
    assert.equal(audit(x).functional, "unverified");
    x.smoke.environment = x.deployment.environment; x.smoke.version = "other";
    assert.equal(audit(x).functional, "unverified");
});
test("CI or smoke failure blocks confirmation", () => {
    const x = good(); x.git.ci = "failed";
    assert.equal(audit(x).confirmed, false);
    x.git.ci = "passed"; x.smoke.status = "failed";
    assert.equal(audit(x).confirmed, false);
});
test("unknown fields, invalid UTF-8 and oversized records fail without echo", () => {
    const x = good(); x.deployment.token = "redacted-sentinel";
    for (const data of [JSON.stringify(x), Buffer.from([0xff]), " ".repeat(65537)]) {
        const r = run(data);
        assert.equal(r.status, 1); assert.equal(r.stdout, "");
        assert.doesNotMatch(r.stderr, /redacted-sentinel/);
    }
    assert.equal(run("", ["--help"]).status, 0);
    assert.equal(run("", ["--version"]).status, 0);
});
