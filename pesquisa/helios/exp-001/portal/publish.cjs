const fs = require('node:fs')
const home = fs.readFileSync('dist/index.html','utf8')
if (!home.includes('<body>')) throw Error('Página inicial incompatível')
const link = '<a href="/exp-001/" style="display:block;position:relative;text-align:center;background:#24180f;padding:11px 4vw;font:14px/1.4 Arial;color:#ffd393;text-decoration:none">Hélios · EXP-001 &nbsp; Quanto custa continuar atendendo durante uma falha? &nbsp; ↗</a>'
fs.writeFileSync('dist/index.html', home.replace('<body>', '<body>'+link))
const code = require('esbuild').buildSync({entryPoints:['experiment.jsx'],platform:'node',bundle:true,write:false,packages:'external'}).outputFiles[0].text
const html = new Function('require',code+';return page')(require)
if (!html.includes('539,39') || !html.includes('summary.txt')) throw Error('Relatório incompleto')
fs.mkdirSync('dist/exp-001',{recursive:true})
fs.writeFileSync('dist/exp-001/index.html','<!doctype html>'+html)
