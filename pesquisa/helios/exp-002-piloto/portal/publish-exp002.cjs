'use strict';
const fs = require('node:fs');
const path = require('node:path');
function appendReport(root='dist') {
 const page=fs.readFileSync(path.join(__dirname,'exp-002.html'),'utf8');
 if(!page.includes('144.000') || !page.includes('PARTIAL ASCENSION')) throw new Error('EXP-002 incompleto');
 const target=path.join(root,'exp-002');
 fs.mkdirSync(target,{recursive:true});
 fs.writeFileSync(path.join(target,'index.html'),page);
 const banner='<a href="/exp-002/" style="display:block;position:relative;z-index:3;text-align:center;padding:12px;background:#2c1c12;color:#ffbf70;font:14px/1.5 system-ui;text-decoration:underline">Novo · Hélios EXP-002 — resultados da recuperação controlada ↗</a>';
 for (const p of ['index.html','acervo/index.html','exp-001/index.html']) {
  const f=path.join(root,p);
  const old=fs.readFileSync(f,'utf8');
  if(!old.includes('<body>')) throw new Error('HTML incompatível: '+p);
  if(!old.includes('href="/exp-002/"')) fs.writeFileSync(f,old.replace('<body>','<body>'+banner));
 }
}
module.exports={appendReport};
if(require.main===module){require('./overlay.cjs');appendReport();}
