import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const html=readFileSync(new URL('./index.html',import.meta.url),'utf8');
const src=html.match(/<script>([\s\S]*?)<\/script>/)[1];
// DOM harness exercises real inline code; not a browser/rendering test.
class El {
 constructor(dataset={}) {this.dataset=dataset;this.style={};this.attrs={};this.handlers={};this.classes=new Set();this.classList={toggle:(k,v)=>v?this.classes.add(k):this.classes.delete(k)};}
 setAttribute(k,v){this.attrs[k]=v}
 addEventListener(k,v){this.handlers[k]=v}
 getAttribute(k){return this.attrs[k]}
 removeAttribute(k){delete this.attrs[k]}
 contains(other){return this===other}
 focus(){this.focused=true}
 getBoundingClientRect(){return {top:this.top??900}}
 click(){this.handlers.click()}
}
for(const reduced of [false,true]){
 const ids=[...html.matchAll(/id="([^"]+)"/g)].map(m=>m[1]);
 assert.equal(ids.length,new Set(ids).size);
 const els=new Map(ids.map(k=>[k,new El()]));
 const diff=['one','two'].map(diff=>new El({diff})),dims=['one','two'].map(dim=>new El({dim}));
 const body=new El(),document=new El();
 Object.assign(document,{body,hidden:false,getElementById:k=>{assert.ok(els.has(k));return els.get(k)},querySelectorAll:s=>s==='[data-diff]'?diff:dims,querySelector:()=>new El()});
 let inter;class IntersectionObserver{constructor(cb){inter=cb}observe(){}}
 const reduce=new El();reduce.matches=reduced;
 const anchors=Array.from(html.match(/<nav[^>]*>([\s\S]*?)<\/nav>/)[1].matchAll(/href="(#[^"]+)"/g),m=>Object.assign(new El(),{hash:m[1]}));
 const links=els.get('links'),menu=els.get('menu');
 links.querySelectorAll=()=>anchors;
 document.documentElement={scrollHeight:3000};
 const window=Object.assign(new El(),{IntersectionObserver,innerHeight:700,scrollY:0});
 const matchMedia=query=>query.includes('reduced-motion')?reduce:new El();
 vm.runInNewContext(src,{document,window,IntersectionObserver,matchMedia,Intl,requestAnimationFrame:fn=>fn()});
 assert.equal(anchors[0].attrs['aria-current'],'location');
 menu.click();assert.equal(menu.attrs['aria-expanded'],'true');
 document.handlers.keydown({key:'Escape'});assert.ok(menu.focused);
 assert.equal(menu.attrs['aria-expanded'],'false');
 menu.click();links.click();assert.equal(menu.attrs['aria-expanded'],'false');
 menu.click();document.handlers.pointerdown({target:body});assert.equal(menu.attrs['aria-expanded'],'false');
 els.get('ouroboros').top=90;window.scrollY=600;window.handlers.scroll();
 assert.equal(anchors[1].attrs['aria-current'],'location');assert.ok(!anchors[0].attrs['aria-current']);
 window.scrollY=2300;window.handlers.scroll();
 assert.equal(anchors.at(-1).attrs['aria-current'],'location');
 assert.equal(els.get('progress').style.transform,'scaleX(1)');
 const val=k=>els.get(k).textContent;
 assert.deepEqual([0,1,2,3].map(i=>val('value'+i)),['54','16','14','16']);
 diff[1].click();assert.deepEqual([0,1,2,3].map(i=>val('value'+i)),['28','16','16','18']);
 assert.equal(diff[1].attrs['aria-pressed'],'true');diff[0].click();assert.equal(val('value0'),'54');
 assert.equal(val('pair-count'),'65.536');dims[0].click();assert.equal(val('pair-count'),'16');assert.equal(val('inverse-count'),'64');
 dims[1].click();assert.equal(val('pair-count'),'65.536');assert.equal(val('prod-count'),'4.704');assert.equal(val('inverse-count'),'1.048.576');
 const motion=els.get('motion-control');assert.equal(motion.attrs['aria-pressed'],String(!reduced));assert.equal(body.classes.has('motion-on'),!reduced);
 if(!reduced){motion.click();assert.equal(body.classes.has('motion-off'),true);motion.click();assert.equal(body.classes.has('motion-on'),true);inter([{isIntersecting:false}]);assert.equal(body.classes.has('motion-off'),true);inter([{isIntersecting:true}]);assert.equal(body.classes.has('motion-on'),true);document.hidden=true;document.handlers.visibilitychange();assert.equal(body.classes.has('motion-off'),true);document.hidden=false;document.handlers.visibilitychange();assert.equal(body.classes.has('motion-on'),true);reduce.matches=true;reduce.handlers.change();assert.equal(motion.disabled,true);assert.equal(body.classes.has('motion-off'),true)}
 console.log('Simulated DOM: reduced='+reduced+' PASS');
}
