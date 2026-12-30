import { readFile, mkdir, writeFile } from 'node:fs/promises';
import { resolve, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { verifyReports, readPinnedReports } from './verify-archive.mjs';

const snapshot = 'b022fa51440c89c8cc5ead235dbdfb86c063f137';
const source = 'https://github.com/kingmaker-lab/Projeto-Limiar/tree/' + snapshot + '/hermes/mercurius';
const esc = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export async function buildStatic({base = new URL('./results/', import.meta.url), out} = {}) {
  if (!out) throw new Error('output directory required');
  // Validate every archived report before writing any public output.
  const reports = await readPinnedReports(readFile, base);
  const audit = verifyReports(reports);
  const render = reports.render;
  const report = {
    ...render, mode:'historical_verified_archive', sourceArchiveRevision:snapshot,
    liveDatabaseChecked:false, archiveAudit:audit,
    limitations:['Arquivo histórico; não é telemetria ao vivo.', 'Dados sintéticos, não validação fiscal ou SAP HANA nativo.', 'Verificação de metadados de backup; binários não revalidados.']
  };
  const items = Object.entries(render.scenarios).map(([name,status]) => '<li><code>'+esc(name)+'</code><span>'+esc(status)+'</span></li>').join('');
  const html = `<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Mercurius | Arquivo científico do Projeto Limiar</title><link rel="stylesheet" href="/style.css"></head>
<body><main><header><p class="label">PROJETO LIMIAR / HERMES / EXP-001</p><h1>Mercurius</h1><p class="subtitle">Evidência histórica verificada offline · sem dependência do banco hospedado</p><p>Relatório Render arquivado em <time datetime="${esc(render.verifiedAt)}">03/12/2026</time>. Não é uma execução ou verificação de disponibilidade em tempo real.</p></header>
<section aria-labelledby="metrics"><h2 id="metrics">Verificação do acervo</h2><div class="grid"><article><strong>${audit.verifiedReports}</strong><p>arquivos verificados</p></article><article><strong>${audit.recomputedEvidenceDigests}</strong><p>hashes recalculados</p></article><article><strong>${audit.c03Parity.checkedDocuments}</strong><p>documentos sintéticos C03 por motor</p></article><article><strong>${audit.c03Restore.rounds}</strong><p>rodadas de restauração</p></article></div></section>
<section><h2>Piloto · seed ${esc(render.seed)}</h2><ul class="cases">${items}</ul><p>SQLite e PostgreSQL: evidência local idêntica; ${render.persistedResults} resultados persistidos e ${render.auditEvents} eventos de auditoria.</p><p class="digest">SHA-256 da evidência: <code>${esc(render.evidence_sha256)}</code></p></section>
<section><h2>Limitações</h2><p>Somente documentos sintéticos. Sem SAP HANA nativo, validade fiscal, teste de disponibilidade atual do banco ou revalidação de arquivos binários de backup. O hash verifica integridade, não autenticação por assinatura.</p><p>Os testes permanecem no repositório e podem ser executados em um PostgreSQL descartável. <a href="${source}">Acervo e instruções de reprodução</a>.</p></section>
<footer><a class="button" href="/report.json">Relatório JSON verificado</a><p>Revisão do piloto: <code>${esc(render.revision)}</code><br>Revisão do acervo: <code>${snapshot}</code></p></footer></main></body></html>\n`;
  const css = `*{box-sizing:border-box}body{margin:0;background:#070f20;color:#e4edff;font:1rem/1.6 system-ui,sans-serif}main{max-width:900px;padding:3rem 1.2rem;margin:auto}header{border-bottom:1px solid #344864;padding-bottom:1.5rem}.label{letter-spacing:.15em;color:#8fbaf7;font-size:.8rem;font-weight:700}h1{font-size:clamp(2.8rem,9vw,5.7rem);line-height:1;letter-spacing:-.06em;margin:.4rem 0;color:#a8c8ff}.subtitle{font-size:1.2rem;color:#a9bfdc}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:12px}article{padding:1rem;background:#131f35;border:1px solid #324764;border-radius:.7rem}article strong{font-size:2rem;color:#9edff4}article p{margin:0}.cases{list-style:none;padding:0}.cases li{display:flex;justify-content:space-between;gap:1rem;border-bottom:1px solid #2b405d;padding:.5rem 0;overflow-wrap:anywhere}.cases span{font-weight:bold;color:#8ce0ae}a{color:#95d2ff}code{overflow-wrap:anywhere}.button{display:inline-block;padding:.6rem 1rem;background:#193e69;border:1px solid #79b7ff;border-radius:5px}footer{border-top:1px solid #344864;margin-top:2rem;padding-top:1.5rem}a:focus-visible{outline:3px solid #ffe097}@media(max-width:400px){main{padding:1.4rem .9rem}.cases li{display:block}.cases span{display:block}}\n`;
  const headers = `/*\n  X-Content-Type-Options: nosniff\n  X-Frame-Options: DENY\n  Content-Security-Policy: default-src 'none'; style-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'\n  Referrer-Policy: no-referrer\n  X-Robots-Tag: noindex, nofollow\n  Cache-Control: public, max-age=300\n`;
  await mkdir(out,{recursive:true});
  for(const [name,content] of Object.entries({'index.html':html,'style.css':css,'report.json':JSON.stringify(report,null,2)+'\n','_headers':headers})) await writeFile(join(out,name),content);
  return report;
}
if(process.argv[1] && fileURLToPath(import.meta.url)===resolve(process.argv[1])) {
  await buildStatic({out:resolve(process.argv[2]||'dist-archive')});
}
