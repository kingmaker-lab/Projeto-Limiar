import React,{useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {Star,Shape} from './visual'
const base='https://github.com/kingmaker-lab/Projeto-Limiar',path=base+'/tree/main/pesquisa/helios/exp-001/replica'
const fronts=[
['Cerberus','Engenharia de software','Quanto tempo leva para esvaziar uma fila enquanto novos pedidos continuam chegando?','T ≈ Q / (μ − λ)','Processamento (eventos/s)',101,500,240,x=>26000/(x-100),'ms','26 eventos pendentes e 100 chegadas/s, com taxas constantes.','#ffad62'],
['Hades','Engenharia de segurança','Quanto custa detectar um incidente sem deixar de reconhecer eventos legítimos?','Sensibilidade = VP / (VP + FN)','Detecções corretas em 100 casos',0,100,94,x=>x,'%','100 casos positivos. Falsos alarmes exigem uma amostra de negativos.','#8ccaff'],
['Polyglota','Linguagens de programação','Quando vale a pena combinar linguagens na mesma aplicação?','S = 1 / (1 − p + p/4 + 0,05)','Parcela otimizada (%)',0,100,65,x=>1/(1-.0075*x+.05),'×','Trecho otimizado quatro vezes mais rápido, com integração de 5% do tempo original.','#b4a1ff'],
['Hidra','Ouroboros → Hidra','Como medir o custo de manter um serviço criptográfico em operação contínua?','V = B / T','Dados processados (MiB)',1,500,120,x=>x/5,'MiB/s','Janela de cinco segundos. Vazão não demonstra segurança criptográfica.','#73dcbc'],
['Ruby','Engenharia de linguagem','Que parcela do tempo de execução o Ruby dedica à coleta de lixo?','P = 100 × Tgc / T','Tempo de coleta (ms)',0,1000,115,x=>x/10,'%','Janela de um segundo. Compare execuções com a mesma carga.','#ff6678'],
['Gadget','Hardware e sistemas embarcados','Por quanto tempo o cyberdeck consegue operar longe da tomada?','T = E útil / P','Potência média (W)',1,30,6,x=>36/x,'h','Bateria com 36 Wh úteis e consumo constante.','#84dcf9'],
['Ícarus','Desempenho em hardware legado','Quanto da vazão de uma máquina moderna podemos atingir com hardware antigo?','IC = 100 × V legado / V referência','Vazão legada (tarefas/s)',1,250,150,x=>x/2,'%','Referência de 200 tarefas/s, com a mesma qualidade de saída.','#fac77a'],
['Workshop Academy','Educação aberta','Quanto do que ainda faltava aprender foi conquistado depois de uma aula?','g = (pós − pré) / (100 − pré)','Pontuação final',0,100,76,x=>(x-40)/60,'','Pontuação inicial de 40 em 100. O ganho pode ser negativo.','#d8b1fc']]
const fmt=x=>x.toLocaleString('pt-BR',{maximumFractionDigits:3})
function Model({id}){
 let [name,field,q,formula,label,min,max,start,calc,unit,note]=fronts[id], [x,set]=useState(start)
 return <div className="model"><small>Simulação · {field}</small><h2>{name}</h2><p>{q}</p><div className="calc"><b>{formula}</b><strong>{fmt(calc(x))} {unit}</strong></div><label>{label} <b>{x}</b><input type="range" min={min} max={max} value={x} onChange={e=>set(+e.target.value)}/></label><p className="note">{note}</p></div>
}
const results=[['Recuperação','ms',539.389,763.212,743.375],['Drenagem','ms',198.553,360.597,336.525],['Δ CPU','ms',23.899,20.599,4.616],['Δ p95','ms',.033,.9803,-.329]]
function Panel(){
 let [i,set]=useState(0),[metric,unit,...values]=results[i]
 return <section id="dados"><small>Cerberus / EXP-001 · 22 dez 2026</small><h2>O custo da recuperação</h2><p>O consumidor falhou depois de gravar o pedido 61 e antes de confirmar a entrega. A proteção evitou duplicações nas 12 falhas protegidas. O efeito sobre a latência permanece inconclusivo.</p>
 <div className="metrics">{[['48','rodadas'],['9.600','eventos'],['96 mil','consultas'],['12 → 0','duplicações sem e com proteção'],['0','perdas']].map(([v,l])=><div key={l}><strong>{v}</strong>{l}</div>)}</div>
 <div className="tabs">{results.map(([k],j)=><button key={k} aria-pressed={i===j} onClick={()=>set(j)}>{k}</button>)}</div>
 {values.map((x,j)=><div className="bar" key={j}><span>{['Piloto','Repetição 1','Repetição 2'][j]}</span><div style={{background:i===3?'linear-gradient(90deg,transparent 49.8%,#fff6 50%,transparent 50.2%)':''}}><i style={{width:Math.abs(x)/Math.max(...values.map(Math.abs))*(i===3?50:100)+'%',float:x<0?'right':'left',marginInlineStart:i===3&&x>0?'50%':0,marginInlineEnd:x<0?'50%':0,background:x<0?'#8ccaff':''}}/></div><b>{fmt(x)} {unit}</b></div>)}
 <p className="note">{['Da interrupção até a fila vazia, incluindo 250 ms de espera.','Da prontidão do consumidor até a fila vazia.','Diferença pareada de CPU com e sem proteção em operação normal.','Diferença de p95 na drenagem protegida, falha menos controle. Zero no centro. Pares válidos por campanha — 4, 3 e 4.'][i]} Medianas no mesmo N4020. Duas recuperações da primeira repetição ultrapassaram a janela de 1,99 s. Os tempos foram mantidos e esses pares ficaram fora do p95.</p>
 <a className="cta" href="/exp-001/">Ler experimento ↗</a> <a href={path}>Dados brutos ↗</a></section>
}
function App(){
 const [id,set]=useState(0),[lite,toggle]=useState(()=>matchMedia('(prefers-reduced-motion: reduce)').matches)
 useEffect(()=>{function scroll(){const e=document.querySelector('#frentes'),s=-e.getBoundingClientRect().top;set(Math.min(7,Math.max(0,Math.round(7*s/(e.offsetHeight-e.firstElementChild.offsetHeight)))))} scroll();addEventListener('scroll',scroll);addEventListener('resize',scroll);return()=>{removeEventListener('scroll',scroll);removeEventListener('resize',scroll)}},[])
 function go(j){let el=document.querySelector('#frentes');scrollTo({top:el.offsetTop+j*(el.offsetHeight-el.firstElementChild.offsetHeight)/7,behavior:'instant'})}
 return <main className={lite?'lite':''}>
 <header><a href="#inicio" className="logo"><em>☼</em> LIMIAR</a><nav><a href="#frentes">Frentes</a><a href="#dados">Resultados</a><a href="/acervo/">Acervo ↗</a></nav><button aria-pressed={lite} onClick={()=>toggle(!lite)}>{lite?'▷ Animar':'Ⅱ Pausar'}</button></header>
 <section id="inicio"><Star lite={lite}/><div className="copy"><small>Protocolo de pesquisa &nbsp; / &nbsp; 2027</small><h1>Hélios</h1><p>Até onde podemos levar um sistema quando os recursos são limitados?</p><a className="cta" href="#frentes">Explorar as 8 frentes <span>↓</span></a></div>
 <aside><span>01 — 08 &nbsp; / &nbsp; PROJETO LIMIAR</span><a href="/exp-001/">EXP-001 &nbsp; · &nbsp; Cerberus &nbsp; ↗</a></aside></section>
 <div id="frentes"><section className="pin" style={{'--gold':fronts[id][11]}}>
 <div className="shape"><Shape id={id} lite={lite}/></div><Model key={id} id={id}/>
 <div className="control"><button aria-label="Anterior" onClick={()=>go((id+7)%8)}>←</button><select aria-label="Frente de pesquisa" value={id} onChange={e=>go(+e.target.value)}>{fronts.map(([k],i)=><option value={i} key={k}>0{i+1} / {k}</option>)}</select><button aria-label="Próxima" onClick={()=>go((id+1)%8)}>→</button><a href="#dados">Dados ↓</a></div>
 </section></div><Panel/><footer><a href="#inicio">↑ Hélios</a><a href={path+'/modelos.md'}>Modelos matemáticos ↗</a><a href={base}>GitHub ↗</a></footer></main>
}
createRoot(document.getElementById('root')).render(<App/>)
