import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const html=readFileSync(new URL('./index.html',import.meta.url),'utf8');
const matches=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
if(matches.length!==1)throw new Error('expected one inline script');
const scriptHash=createHash('sha256').update(matches[0][1]).digest('base64');
const csp="default-src 'none'; script-src 'sha256-"+scriptHash+"'; style-src 'unsafe-inline'; img-src 'self' data:; base-uri 'none'; object-src 'none'; connect-src 'none'; form-action 'none'; frame-ancestors 'none'; upgrade-insecure-requests";
const headers={
 'Content-Type':'text/html; charset=utf-8',
 'Content-Security-Policy':csp,
 'X-Frame-Options':'DENY',
 'X-Content-Type-Options':'nosniff',
 'Referrer-Policy':'no-referrer',
 'Permissions-Policy':'camera=(), microphone=(), geolocation=()',
 'Strict-Transport-Security':'max-age=31536000',
 'Cache-Control':'public, max-age=300'
};
const moduleSource='// Generated from index.html by build.mjs; do not edit.\nconst HTML='+JSON.stringify(html)+';\nconst HEADERS='+JSON.stringify(headers)+';\nexport default {fetch(request){\n const method=request.method;\n const path=new URL(request.url).pathname;\n if(method!=="GET"&&method!=="HEAD")return new Response("Method Not Allowed",{status:405,headers:{...HEADERS,"Content-Type":"text/plain; charset=utf-8","Allow":"GET, HEAD","Cache-Control":"no-store"}});\n if(path!=="/")return new Response(method==="HEAD"?null:"Not Found",{status:404,headers:{...HEADERS,"Content-Type":"text/plain; charset=utf-8","Cache-Control":"no-store"}});\n return new Response(method==="HEAD"?null:HTML,{status:200,headers:HEADERS});\n}};\n';
writeFileSync(new URL('./worker.mjs',import.meta.url),moduleSource);
