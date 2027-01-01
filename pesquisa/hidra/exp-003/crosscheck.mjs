// Independent audit using the other marginal (columns).
import fs from 'node:fs';
import assert from 'node:assert/strict';
const report=JSON.parse(fs.readFileSync(new URL('./results.json',import.meta.url),'utf8'));
for(const {m,purity_transition_counts:rows,ordered_pairs:total} of report.enumerations){
  const n=2**m;
  const fn=Array.from({length:n**n},(_,id)=>{
    let k=id; return Array.from({length:n},()=>{const x=k%n;k=Math.floor(k/n);return x});
  });
  const counts=new Map();
  for(const f of fn){
    let first=0;
    for(let r=0;r<n;r++)for(let q=0;q<n;q++)if(f[r]===f[q])first++;
    for(const g of fn){
      const c=Array.from({length:n},()=>Array(n).fill(0));
      for(let r=0;r<n;r++)c[r^g[f[r]]][f[r]]++;
      let second=0;
      for(let j=0;j<n;j++)for(let k=0;k<n;k++){
        let overlap=0;
        for(let a=0;a<n;a++)overlap+=c[j][a]*c[k][a];
        second+=overlap*overlap;
      }
      const key=first+','+second;
      counts.set(key,(counts.get(key)??0)+1);
    }
  }
  assert.equal(counts.size,rows.length);
  assert.equal([...counts.values()].reduce((a,b)=>a+b,0),total);
  for(const row of rows)assert.equal(counts.get(row.first_numerator+','+row.second_numerator),row.chains);
  console.log('m='+m+': '+total+' ordered pairs, all transitions matched');
}

