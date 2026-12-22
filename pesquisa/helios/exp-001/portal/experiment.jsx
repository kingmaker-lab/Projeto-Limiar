import React from 'react'
import {renderToStaticMarkup} from 'react-dom/server'
const repo='https://github.com/kingmaker-lab/Projeto-Limiar/tree/main/pesquisa/helios/exp-001'
const css=`
*{box-sizing:border-box}body{margin:0;color:#fff7e9;background:radial-gradient(circle at 92% 5%,#522209,transparent 32rem),#08090c;font:17px/1.55 Arial,sans-serif}main{width:min(92%,940px);margin:auto;padding-bottom:72px}nav,section,footer{display:flex;gap:18px;align-items:center;flex-wrap:wrap}nav{justify-content:space-between;border-bottom:1px solid #ffffff33;padding:24px 0;margin-bottom:64px}a,small,b,summary{color:#ffbf70}small,nav{font:14px monospace;letter-spacing:.08em}h1{font-size:clamp(36px,6vw,70px);line-height:1.04;letter-spacing:-.045em;margin:20px 0}p{max-width:72ch;color:#d6d2cf}section{margin:38px 0}article{flex:1 1 210px;border-top:1px solid #98552a;padding-top:14px}b{display:block;font-size:36px}h2{margin-top:48px;line-height:1.15}table{width:100%;border-collapse:collapse;font-size:clamp(13px,2vw,16px)}th,td{padding:12px 4px;text-align:right;border-bottom:1px solid #ffffff24}th:first-child{text-align:left}td{font-variant-numeric:tabular-nums}details{margin:28px 0}summary{cursor:pointer}footer{padding-top:20px;border-top:1px solid #ffffff33}`
function Report(){
 return <html lang="pt-BR"><head><meta charSet="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/><title>Hélios EXP-001 · Continuidade durante a recuperação</title><style>{css}</style></head>
 <body><main><nav><a href="/">← HÉLIOS</a> EXP-001 / N4020</nav>
 <small>REPETIÇÃO LOCAL · 22 DE DEZEMBRO DE 2026</small>
 <h1>A proteção evitou duplicações nas três campanhas</h1>
 <p>Em 48 rodadas no mesmo Celeron N4020, o consumidor interrompido repetiu o efeito 61 nas 12 falhas sem proteção. Nas 12 falhas protegidas, nenhuma duplicação. Não houve perdas entre os 9.600 eventos. As 96 mil consultas locais compartilham as mesmas rodadas.</p>
 <table><thead><tr><th>Indicador</th><th>Piloto</th><th>Rep. 1</th><th>Rep. 2</th></tr></thead><tbody>
 <tr><th>Duplicações sem proteção</th><td>4</td><td>4</td><td>4</td></tr><tr><th>Duplicações com proteção</th><td>0</td><td>0</td><td>0</td></tr><tr><th>Fora da janela</th><td>0/8</td><td>2/8</td><td>0/8</td></tr><tr><th>Recuperação (ms)</th><td>539,389</td><td>763,212</td><td>743,375</td></tr><tr><th>Drenagem (ms)</th><td>198,553</td><td>360,597</td><td>336,525</td></tr><tr><th>Δ CPU (ms)</th><td>23,899</td><td>20,599</td><td>4,616</td></tr>
 </tbody></table>
 <p>Os tempos de recuperação e drenagem são medianas de quatro falhas protegidas por campanha. Δ CPU mede o custo mediano pareado da proteção sem falha. A janela termina 1,99 s após o início da carga. Se a fila esvazia mais tarde, parte da recuperação ocorre sem novas chegadas.</p><p>Os cálculos do piloto coincidiram exatamente com o resumo publicado. A primeira repetição excedeu a janela nos blocos 1 com proteção (2,678 s) e 2 sem proteção (3,276 s). O analisador original rejeitou essa campanha. A segunda passou integralmente. Na drenagem protegida, a mediana das diferenças de p95 foi +0,033 ms no piloto (4 pares), +0,980 ms na primeira repetição (3 pares válidos) e −0,329 ms na segunda (4 pares). O efeito na latência permanece inconclusivo. A integridade se repetiu para a falha após o commit e antes da confirmação. Outra máquina, falha do produtor, rede e carga sustentada ainda precisam de testes.</p>
 <a href={repo+'/replica'}>Dados, scripts e auditoria ↗</a> · <a href={repo+'/replica/modelos.md'}>Modelos das oito frentes ↗</a>
 <h2>Piloto original · 21 de dezembro</h2>
 <section>{[['0 de 800','efeitos perdidos ou duplicados com proteção e falha'],['539,39 ms','da interrupção até a fila vazia'],['198,55 ms','da prontidão até a fila vazia']].map(([n,t])=><article key={n}><b>{n}</b>{t}</article>)}</section>
 <h2>O que mudou com a proteção?</h2>
 <table><thead><tr><th>Durante a falha</th><th>Sem proteção</th><th>Com proteção</th></tr></thead>
 <tbody>{[['Duplicações totais','4','0'],['Perdas totais','0','0'],['Fila no reinício','26','26'],['Recuperação (ms)','551,46','539,39'],['Drenagem (ms)','214,35','198,55']].map(([name,a,b])=><tr key={name}><th>{name}</th><td>{a}</td><td>{b}</td></tr>)}</tbody></table>
 <p>Medianas de quatro blocos, exceto os totais. A recuperação inclui uma espera programada de 250 ms. A diferença de tempo entre as configurações não demonstra ganho de velocidade.</p>
 <h2>O que sentiu quem continuou usando o sistema?</h2>
 <p>Com proteção, o p95 das consultas aumentou em <strong>0,033 ms</strong> na mediana das diferenças por bloco durante a drenagem. No pior par, aumentou 1,244 ms. Cada comparação usa os mesmos pedidos na rodada sem falha.</p>
 <details open><summary>p95 na drenagem com proteção · milissegundos</summary>
 <table><thead><tr><th>Bloco</th><th>Sem falha</th><th>Com falha</th><th>Diferença</th></tr></thead><tbody>
 {['0,4307 0,4484 +0,0177','0,6075 1,8519 +1,2444','1,1016 1,1495 +0,0478','0,3998 0,4056 +0,0058'].map((r,i)=><tr key={r}><th>{i+1}</th>{r.split(' ').map(x=><td key={x}>{x}</td>)}</tr>)}</tbody></table></details>
 <h2>Quanto custa a proteção sem falha?</h2>
 <p>Por rodada, a diferença mediana pareada foi de +23,9 ms de CPU. O pico de memória residente variou +42 KiB no produtor e −108 KiB no consumidor. A dispersão entre blocos impede atribuir um custo fixo à proteção.</p>
 <details><summary>Como reproduzir e interpretar o piloto</summary><p>16 rodadas no Celeron N4020. Cada uma recebeu 200 eventos e 2.000 consultas locais em dois segundos. O consumidor encerrou após gravar o efeito 61 em SQLite e antes de confirmar a entrega. A fila permaneceu na memória do produtor. A consulta independente mediu o tempo desde o agendamento até a resposta. Rede, queda do produtor e carga prolongada ficaram fora do ensaio.</p></details>
 <footer><a href={repo}>Código e método ↗</a><a href={repo.replace('/tree/','/blob/')+'/final.jsonl'}>Dados brutos ↗</a><a href={repo.replace('/tree/','/blob/')+'/summary.txt'}>Resultados por bloco ↗</a></footer></main></body></html>
}
var page=renderToStaticMarkup(<Report/>)
