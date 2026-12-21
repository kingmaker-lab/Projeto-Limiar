const fs=require('fs'),es=require('esbuild')
let local=fs.existsSync('node_modules/three')
let js=es.buildSync({entryPoints:['main.jsx'],bundle:true,write:false,minify:true,loader:{'.jpg':'dataurl'},define:{LOCAL:String(local)},external:local?[]:['three']}).outputFiles[0].text
fs.mkdirSync('dist',{recursive:true})
fs.writeFileSync('dist/index.html',`<!doctype html><html lang="pt-BR"><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Hélios — Projeto Limiar</title><style>${fs.readFileSync('style.css')}</style><body><div id="root"></div><script>${js.replace(/<\/script/gi,'<\\/script')}</script></body></html>`)

require('./publish.cjs')
