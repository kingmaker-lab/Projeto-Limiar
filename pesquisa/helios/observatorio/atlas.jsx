import React,{useEffect,useState,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {Star,Shape} from './visual'
const archive=process.env.HELIOS_ARCHIVE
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

const names=fronts.map(row=>row[0])
const format=new Intl.NumberFormat('pt-BR',{maximumFractionDigits:3})
const fmt=x=>format.format(x)
const two=i=>String(i).padStart(2,'0')
const results=[
  ['Recuperação','ms',539.3886,763.2121,743.3745],
  ['Drenagem','ms',198.5535,360.5967,336.5246],
  ['Δ CPU','ms',23.8993795,20.5986945,4.615536],
  ['Δ p95','ms',.0328,.9803,-.329]
]
const details=[
  'Tempo com proteção, da interrupção até a fila vazia. Inclui 250 ms de espera.',
  'Tempo com proteção, da prontidão do consumidor até a fila vazia.',
  'Diferença pareada de CPU com e sem proteção em operação normal.',
  'Diferença de p95 na drenagem protegida, falha menos controle. O centro marca o zero. Foram 4, 3 e 4 pares válidos, respectivamente.'
]

function Arrow({angle=0}){
  return <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" style={{transform:'rotate('+angle+'deg)'}}><path d="M3 12h17M12 4l8 8-8 8" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round"/></svg>
}
function Wordmark(){
  return <h1 aria-label="Hélios"><svg viewBox="0 0 610 122" role="img" aria-label="Hélios">
    <defs><linearGradient id="metal" x1="0" y1="0" x2=".2" y2="1"><stop stopColor="#fff"/><stop offset=".55" stopColor="#fffaf2"/><stop offset="1" stopColor="#ddd9d3"/></linearGradient></defs>
    <g fill="url(#metal)">
      <path d="M0 27h17v38h63V27h17v93H80V80H17v40H0z"/>
      <path d="M121 27h91v15h-91zM121 65h83v15h-66v25h74v15h-91z"/>
      <path fill="#ffab53" d="M151 17l19-17h23l-23 17z"/>
      <path d="M233 27h17v77h70v16h-87zM341 27h17v93h-17z"/>
      <path fillRule="evenodd" d="M417 26h31q38 0 38 36v23q0 36-38 36h-31q-38 0-38-36V62q0-36 38-36Zm1 16q-22 0-22 21v21q0 21 22 21h29q22 0 22-21V63q0-21-22-21Z"/>
      <path d="M609 27l-10 15h-62q-12 0-12 10v3q0 10 12 10h42q30 0 30 26v3q0 26-30 26h-75l10-15h64q14 0 14-11v-3q0-11-14-11h-42q-28 0-28-25v-3q0-25 28-25z"/>
    </g>
  </svg></h1>
}

function Header({area,lite,toggle}){
  return <header>
    <a href="#inicio" className="logo" aria-label="Limiar · início">
      <svg width="39" height="39" viewBox="0 0 44 44" fill="none" aria-hidden="true">
        <circle cx="22" cy="22" r="18" stroke="currentColor" strokeDasharray="1 3.04" strokeWidth="4"/>
        <path d="M6 26a16.5 16.5 0 0 1 32 0M2 28h40m-34 4h28m-24 4h20" stroke="currentColor" strokeWidth="1.5"/>
        <path fill="currentColor" d="M11 25a11.4 11.4 0 0 1 22 0Z"/>
      </svg>LIMIAR
    </a>
    <nav aria-label="Principal">
      {[['inicio','Início'],['frentes','Frentes'],['dados','Resultados']].map(([k,n])=>
        <a key={k} aria-current={area===k?'location':undefined} href={'#'+k}>{n}</a>)}
      <a href={archive+'/acervo/'}>Acervo <Arrow angle={-45}/></a>
    </nav>
    <button className="motion" aria-label={lite?'Ativar animações':'Pausar animações'} title={lite?'Ativar animações':'Pausar animações'} onClick={()=>toggle(!lite)}>
      <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" fill="currentColor">
        <path d={lite?'M4 2l10 6-10 6Z':'M4 3h2.5v10H4zm5.5 0H12v10H9.5z'}/>
      </svg><span>{lite?'Animar':'Pausar'}</span>
    </button>
  </header>
}

function Model({id,x,set}){
  const [name,field,q,formula,label,min,max,,calc,unit,note]=fronts[id]
  return <article className={id===7?"model long":"model"}>
    <small>Simulação &nbsp; / &nbsp; {field}</small>
    <h2>{name}</h2>
    <p>{q}</p>
    <div className="calc"><code>{formula}</code><output htmlFor={'var'+id}>{fmt(calc(x))} <span>{unit}</span></output></div>
    <label>{label} <b>{x}</b>
      <input type="range" id={'var'+id} min={min} max={max} value={x}
        style={{'--level':(x-min)/(max-min)*100+'%'}} onChange={e=>set(+e.target.value)}/>
    </label>
    <p className="note">{note}</p>
  </article>
}

function Panel(){
  const [i,set]=useState(0),[metric,unit,...values]=results[i]
  const range=Math.max(...values.map(Math.abs))
  return <section id="dados">
    <div className="intro"><small>Cerberus &nbsp; / &nbsp; EXP-001 &nbsp; / &nbsp; 22 dez 2026</small>
      <h2>O custo da recuperação</h2>
      <p>O consumidor falhou depois de gravar o pedido 61 e antes de confirmar a entrega. A proteção evitou duplicações nas 12 falhas protegidas. O efeito sobre a latência permanece inconclusivo.</p>
    </div>
    <dl className="metrics">{[['48','rodadas'],['9.600','eventos'],['96 mil','consultas'],[<span className="comparison" aria-label="12 sem proteção e 0 com proteção">12 <Arrow/> 0</span>,'duplicações sem e com proteção'],['0','perdas']].map(([v,l])=><div key={l}><dt>{l}</dt><dd>{v}</dd></div>)}</dl>
    <div className="dataGrid">
      <div className="graph">
        <div className="tabs" role="group" aria-label="Escolher métrica">{results.map(([k],j)=>
          <button key={k} aria-pressed={i===j} onClick={()=>set(j)}>{k}</button>)}</div>
        <div aria-live="polite" aria-label={metric}>
          {values.map((x,j)=>{
            const width=Math.abs(x)/range*(i===3?50:100)
            return <div className="bar" key={j}><span>{['Piloto','Repetição 1','Repetição 2'][j]}</span>
              <div className={i===3?'signed':''}><i style={{width:width+'%',left:(i===3?50-(x<0?width:0):0)+'%',background:x<0?'#7bddf9':''}}/></div>
              <b>{fmt(x)} {unit}</b></div>
          })}
        </div>
      </div>
      <div className="context"><h3>{metric} <span>/ ms</span></h3>
        <p className="note">{details[i]} Medianas no mesmo N4020. Na primeira repetição, a fila esvaziou depois do limite de 1,99 s em duas rodadas, uma por condição de proteção. Mantivemos os tempos e excluímos os pares afetados do p95.</p>
        <a className="inline" href={archive+'/exp-001/'}>Ler experimento <Arrow angle={-45}/></a>
        <a className="inline" href={path}>Dados brutos <Arrow angle={-45}/></a>
      </div>
    </div>
  </section>
}

const initialMotion=()=>{
  if(matchMedia('(prefers-reduced-motion: reduce)').matches)return true
  try{return localStorage.getItem('helios-pausado')==='1'}catch{return false}
}
function App(){
  const [id,setId]=useState(0),[lite,setLite]=useState(initialMotion)
  const [values,setValues]=useState(()=>fronts.map(f=>f[7]))
  const [area,setArea]=useState('inicio')
  const journey=useRef(),layout=useRef({origin:0,stride:1,results:0})
  function toggle(v){setLite(v);try{localStorage.setItem('helios-pausado',v?'1':'0')}catch{}}
  useEffect(()=>{
    const media=matchMedia('(prefers-reduced-motion: reduce)')
    function preference(){setLite(initialMotion())}
    media.addEventListener('change',preference)
    function read(){
      const {origin,stride,results}=layout.current
      const pos=window.scrollY
      const index=stride===1?null:Math.min(7,Math.max(0,Math.round((pos-origin)/stride)))
      const next=pos>=results-innerHeight*.4?'dados':pos>=origin-innerHeight*.45?'frentes':'inicio'
      if(index!==null&&layout.current.id!==index){layout.current.id=index;setId(index)}
      if(layout.current.area!==next){layout.current.area=next;setArea(next)}
    }
    function measure(){
      const e=journey.current,origin=e.offsetTop,results=e.nextElementSibling.offsetTop
      layout.current={origin,results,stride:Math.max(1,(e.offsetHeight-e.firstElementChild.offsetHeight)/7)}
      read()
    }
    measure()
    const ro=new ResizeObserver(measure)
    ro.observe(journey.current);ro.observe(journey.current.firstElementChild);ro.observe(document.getElementById('inicio'))
    window.addEventListener('scroll',read,{passive:true})
    if(['#dados','#inicio','#frentes'].includes(location.hash))document.querySelector(location.hash).scrollIntoView({behavior:'instant'})
    return ()=>{ro.disconnect();removeEventListener('scroll',read);media.removeEventListener('change',preference)}
  },[])
  function go(j){
    const {origin,stride}=layout.current
    if(stride===1){setId(j);journey.current.scrollIntoView();return}
    const top=origin+j*stride
    const hop=Math.abs(top-scrollY)>innerHeight*1.25
    if(hop&&!lite&&area!=='frentes')journey.current.firstElementChild.animate?.([{opacity:.25,transform:'translateY(14px)'},{opacity:1,transform:'none'}],{duration:400,easing:'ease-out'})
    window.scrollTo({top,behavior:lite||hop?'instant':'smooth'})
    if(location.hash!=='#frentes')history.replaceState(null,'','#frentes')
  }
  const color=fronts[id][11]
  return <main className={lite?'lite':''}>
    <Header area={area} lite={lite} toggle={toggle}/>
    <section id="inicio">
      <div className="hero">
        <div className="copy">
          <small>Protocolo de pesquisa <i/> 2027</small>
          <Wordmark/>
          <p>Até onde podemos levar um sistema quando os recursos são limitados?</p>
          <a className="cta" href="#frentes">Explorar as 8 frentes <Arrow angle={90}/></a>
        </div>
        <Star lite={lite} names={names} select={go}/>
      </div>
      <a className="report" href={archive+'/exp-001/'}>
        <div className="reportTitle"><svg width="50" height="30" viewBox="0 0 50 30" fill="none" aria-hidden="true"><path stroke="currentColor" strokeWidth="1.5" d="M0 16h10l4-7 6 17 6-24 6 19 4-9 3 4h11"/></svg><span>EXP–001</span> Cerberus</div>
        <div className="figures"><span>48 <b>rodadas</b></span><span>9.600 <b>eventos</b></span><span>96 mil <b>consultas</b></span></div>
        <div className="more">Ver relatório <Arrow angle={-45}/></div>
      </a>
    </section>
    <div id="frentes" ref={journey}>
      <section className="pin" style={{'--accent':color}} aria-label="Frentes de pesquisa">
        <div className="duo">
          <div className="shape">
            <div className="outline"/><div className="counter">{two(id+1)} <span>/ 08</span></div>
            <Shape id={id} lite={lite} color={color} scale={(values[id]-fronts[id][5])/(fronts[id][6]-fronts[id][5])}/>
          </div>
          <Model id={id} key={id} x={values[id]} set={x=>setValues(old=>old.map((v,j)=>j===id?x:v))}/>
        </div>
        <div className="control">
          <button aria-label="Anterior" className="step" onClick={()=>go((id+7)%8)}><Arrow angle={180}/></button>
          <div className="rail" role="group" aria-label="Escolher frente">{names.map((name,j)=>
            <button key={name} aria-pressed={id===j} onClick={()=>go(j)}><span>{two(j+1)}</span>{j===7?'Academy':name}</button>)}</div>
          <select aria-label="Frente de pesquisa" value={id} onChange={e=>go(+e.target.value)}>
            {names.map((k,i)=><option value={i} key={k}>{two(i+1)} / {i===7?'Academy':k}</option>)}</select>
          <button aria-label="Próxima" className="step" onClick={()=>go((id+1)%8)}><Arrow/></button>
          <a className="inline" href="#dados">Dados <Arrow angle={90}/></a>
        </div>
      </section>
    </div>
    <Panel/>
    <footer><a href="#inicio"><Arrow angle={-90}/> Hélios</a><a href={path+'/modelos.md'}>Modelos matemáticos <Arrow angle={-45}/></a><a href={base}>GitHub <Arrow angle={-45}/></a></footer>
  </main>
}
createRoot(document.getElementById('root')).render(<App/>)
