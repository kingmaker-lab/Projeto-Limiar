import assert from 'node:assert/strict';
import { test } from 'node:test';
import { mkdtemp, readFile, cp, rm, writeFile, readdir } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { buildStatic } from './build-static-archive.mjs';
test('deterministic HTML/JSON/CSS, historical label and pinned archive',async()=>{
 const root=await mkdtemp(join(tmpdir(),'mercurius-static-'));
 try{
 const a=join(root,'a'),b=join(root,'b');
 const result=await buildStatic({out:a}); await buildStatic({out:b});
 for(const f of await readdir(a))assert.deepEqual(await readFile(join(a,f)),await readFile(join(b,f)));
 assert.equal(result.mode,'historical_verified_archive');
 assert.equal(result.liveDatabaseChecked,false);
 assert.equal(result.archiveAudit.verifiedReports,8);
 assert.equal(result.archiveAudit.recomputedEvidenceDigests,7);
 assert.equal(result.archiveAudit.c03Parity.checkedDocuments,3009);
 assert.equal(result.archiveAudit.c03Restore.binaryBackupVerified,false);
 assert.equal(result.status,'passed');
 const html=await readFile(join(a,'index.html'),'utf8');
 assert.match(html,/Não é uma execução/);assert.match(html,/report\.json/);assert.match(html,/03\/12\/2026/);
 assert.doesNotMatch(html,/<script|postgres:\/\//i);
 const h=await readFile(join(a,'_headers'),'utf8');assert.match(h,/frame-ancestors 'none'/);
 }finally{await rm(root,{recursive:true,force:true})}
});
test('tampered archive fails closed before any public output',async()=>{
 const root=await mkdtemp(join(tmpdir(),'mercurius-tamper-'));
 try{
 const files=join(root,'results'),out=join(root,'dist');
 await cp(new URL('./results/',import.meta.url),files,{recursive:true});
 const p=join(files,'sqlite-2301.json');await writeFile(p,(await readFile(p,'utf8'))+' ');
 await assert.rejects(buildStatic({base:pathToFileURL(files+'/'),out}),/digest does not match/);
 await assert.rejects(readdir(out),{code:'ENOENT'});
 }finally{await rm(root,{recursive:true,force:true})}
});
