const fs=require('fs'),es=require('esbuild')
require('./build.cjs')
fs.mkdirSync('dist/acervo',{recursive:true})
fs.writeFileSync('dist/acervo/index.html',fs.readFileSync('dist/index.html','utf8').replace('<body>','<body><a style="position:fixed;bottom:14px;right:14px;z-index:9999;color:#ffc37d;background:#15110d;padding:10px 16px;border-radius:30px" href="/">← Hélios 2027</a>'))
const js=es.buildSync({entryPoints:['atlas.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
fs.writeFileSync('dist/index.html','<!doctype html><html lang="pt-BR"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Hélios 2027 · Projeto Limiar</title><style>'+fs.readFileSync('atlas.css')+'</style></head><body><div id="root"></div><script>'+js.replace(/<\/script/gi,'<\\/script')+'</script></body></html>')
