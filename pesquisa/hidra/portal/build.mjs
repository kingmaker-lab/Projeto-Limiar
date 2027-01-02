import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const html=readFileSync(new URL('./index.html',import.meta.url),'utf8');
const matches=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
if(matches.length!==1)throw new Error('expected one inline script');
const scriptHash=createHash('sha256').update(matches[0][1]).digest('base64');
const csp="default-src 'none'; script-src 'sha256-"+scriptHash+"'; style-src 'unsafe-inline'; img-src 'self' data:; font-src 'self'; base-uri 'none'; object-src 'none'; connect-src 'none'; form-action 'none'; frame-ancestors 'none'; upgrade-insecure-requests";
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
const assets={};
for(const [name,type] of Object.entries({
 'hidra.webp':'image/webp',
 'DMSans_400Regular.woff':'font/woff',
 'DMSans_700Bold.woff':'font/woff',
 'SpaceGrotesk_700Bold.woff':'font/woff',
 'OFL-DM-Sans.txt':'text/plain; charset=utf-8',
 'OFL-Space-Grotesk.txt':'text/plain; charset=utf-8'
})){
 const path='/assets/'+name;
 const data=readFileSync(new URL('.'+path,import.meta.url));
 const version=createHash('sha256').update(data).digest('hex').slice(0,8);
 if(!name.endsWith('.txt')&&!html.includes('assets/'+name+'?v='+version))throw new Error('Missing version for '+name);
 assets[path]={type,version,bytes:data.toString('base64')};
}

function handle(request){
 const method=request.method;
 const url=new URL(request.url);
 const fail=(status,message,extra={})=>new Response(method==='HEAD'?null:message,{
   status,headers:{...HEADERS,'Content-Type':'text/plain; charset=utf-8','Cache-Control':'no-store',...extra}
 });
 if(method!=='GET'&&method!=='HEAD')return fail(405,'Method Not Allowed',{Allow:'GET, HEAD'});
 if(url.pathname==='/')return new Response(method==='HEAD'?null:HTML,{headers:HEADERS});
 if(!Object.hasOwn(ASSETS,url.pathname))return fail(404,'Not Found');
 const asset=ASSETS[url.pathname];
 const immutable=url.searchParams.get('v')===asset.version;
 const body=method==='HEAD'?null:Uint8Array.from(atob(asset.bytes),c=>c.charCodeAt(0));
 return new Response(body,{headers:{
   ...HEADERS,'Content-Type':asset.type,
   'Cache-Control':immutable?'public, max-age=31536000, immutable':'public, max-age=300'
 }});
}

const moduleSource=[
 '// Generated from index.html and assets/ by build.mjs; do not edit.',
 'const HTML='+JSON.stringify(html)+';',
 'const HEADERS='+JSON.stringify(headers)+';',
 'const ASSETS='+JSON.stringify(assets)+';',
 handle.toString(),
 'export default {fetch:handle};',''
].join('\n');
writeFileSync(new URL('./worker.mjs',import.meta.url),moduleSource);
