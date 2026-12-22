import { audit } from "./rastro.mjs";

const limit = 65536;
const args = process.argv.slice(2);
if (args.length === 1 && args[0] === "--version") {
    console.log("rastro-integracao 0.1.0");
} else if (args.length === 1 && args[0] === "--help") {
    console.log("Uso: node main.mjs [--json] < metadados.json");
} else if (args.length > 1 || (args.length === 1 && args[0] !== "--json")) {
    console.error("Argumento inválido.");
    process.exitCode = 1;
} else {
    const chunks = [];
    let size = 0;
    try {
        for await (const buf of process.stdin) {
            size += buf.length;
            if (size > limit) break;
            chunks.push(buf);
        }
    } catch {
        console.error("Falha ao ler entrada.");
        process.exitCode = 3;
    }
    if (!process.exitCode) {
        try {
            if (size > limit) throw new Error("input too large");
            const data = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(Buffer.concat(chunks)));
            const result = audit(data);
            console.log(JSON.stringify(result));
            process.exitCode = result.confirmed ? 0 : 2;
        } catch {
            console.error("Metadados inválidos ou acima de 64 KiB.");
            process.exitCode = 1;
        }
    }
}
