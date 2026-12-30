const fs=require('node:fs'), es=require('esbuild')
const {execFileSync}=require('node:child_process')
const standalone = process.argv.includes('--standalone')
const archive = standalone ? 'https://helios-limiar.vercel.app' : ''
if (!standalone) {
  require('./build.cjs')
  fs.mkdirSync('dist/acervo',{recursive:true})
  fs.writeFileSync('dist/acervo/index.html',fs.readFileSync('dist/index.html','utf8').replace('<body>','<body><a style="position:fixed;bottom:14px;right:14px;z-index:9999;color:#ffc37d;background:#15110d;padding:10px 16px;border-radius:30px" href="/">← Hélios 2027</a>'))
}

execFileSync(process.execPath,['solar.cjs','dist'])
const options={
  define:{'process.env.HELIOS_ARCHIVE':JSON.stringify(archive)},
  entryPoints:['atlas.jsx'],outdir:'dist',bundle:true,minify:true,metafile:true,
  format:'esm',splitting:true,entryNames:'assets/[name]-[hash]',chunkNames:'assets/[name]-[hash]'
}
const build=es.buildSync(options)
const file=Object.entries(build.metafile.outputs).find(([_,obj])=>obj.entryPoint==='atlas.jsx')[0].slice(4)
const css=es.transformSync(fs.readFileSync('atlas.css','utf8'),{loader:'css',minify:true}).code
fs.writeFileSync('dist/index.html',`<!doctype html><html lang="pt-BR"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hélios 2027 · Projeto Limiar</title>
<meta name="theme-color" content="#05080e">
<meta name="description" content="Conheça as oito frentes do Protocolo Hélios, teste modelos matemáticos e explore os resultados do Cerberus no Projeto Limiar.">
<link rel="preload" href="/disc.png" as="image" fetchpriority="high">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Ccircle cx='16' cy='16' r='10' fill='%23ffb156'/%3E%3Ccircle cx='16' cy='16' r='14' fill='none' stroke='%23ffb156' stroke-width='2' stroke-dasharray='1 3'/%3E%3C/svg%3E">
<style>${css}</style></head><body><div id="root"></div>
<noscript>Ative JavaScript para explorar as frentes ou <a href="${archive}/exp-001/">leia o relatório do EXP-001</a>.</noscript>
<script type="module" src="${file}"></script></body></html>`)

