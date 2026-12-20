/* ===================== Consultas: preguntas sobre los documentos con la API de Claude ===================== */
const CQV='__CQV__';
const CQ={cat:null,ip:null,ic:null,sh:{},lib:{},pas:{}};
const CQ_MODELS=[['claude-sonnet-5-5','Claude Sonnet 5.5 (recomendado)',2,10],['claude-opus-5-5','Claude Opus 5.5 (más profundo, el doble de caro)',4,20],['claude-haiku-5-5','Claude Haiku 5.5 (rápido y barato)',.1,.5]];
const CQ_CATS={historico:'Contexto histórico y judío',exegesis:'Exégesis',teologia:'Teología',at:'Antiguo Testamento',liturgia:'Liturgia',padres:'Padres y tradición',espiritual:'Aplicación espiritual'};
const cqNrm=s=>String(s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();
const cqUrl=f=>'consultas/'+f+'?v='+CQV;
async function cqJSON(f){const r=await fetch(cqUrl(f));if(!r.ok)throw new Error('No se pudo cargar '+f+' ('+r.status+')');return r.json()}
async function cqLoad(){
  if(!CQ.cat){const [c,ip,ic]=await Promise.all([cqJSON('catalogo.json'),cqJSON('indice_pasajes.json'),cqJSON('indice_citas.json')]);
    c.libros.forEach(l=>CQ.lib[l.id]=l);c.pasajes.forEach(p=>CQ.pas[p.id]=p);CQ.ip=ip;CQ.ic=ic;CQ.cat=c}
  return CQ}
function cqShard(lid,k){const key=lid+'-'+k;if(!CQ.sh[key])CQ.sh[key]=cqJSON('c/'+key+'.json').catch(e=>{delete CQ.sh[key];throw e});return CQ.sh[key]}
async function cqChunk(id){const m=/^(L\d+)-(\d+)$/.exec(id||'');if(!m)return null;await cqLoad();const i=+m[2],S=CQ.cat.shard;const l=CQ.lib[m[1]];if(!l||Math.floor(i/S)>=l.shards)return null;const sh=await cqShard(m[1],Math.floor(i/S));return sh[i%S]||null}

/* ---------- citas bíblicas ---------- */
const CQAB=(()=>{const m={};const add=(b,...f)=>f.forEach(x=>m[cqNrm(x).replace(/[\s.]/g,'')]=b);BK.forEach((k,i)=>add(i,k.ab,k.name));
  [[0,'Gen'],[1,'Exo','Éx'],[2,'Lev'],[3,'Num'],[4,'Deut'],[6,'Jc'],[8,'1Sam','1Sm'],[9,'2Sam','2Sm'],[10,'1Re','1Rey'],[11,'2Re','2Rey'],[12,'1Cr'],[13,'2Cr'],[15,'Neh'],[16,'Tob'],[19,'1Mac'],[20,'2Mac'],[21,'Job'],[22,'Salmo','Salmos','Ps'],[23,'Cant'],[24,'Lam'],[25,'Prov'],[26,'Ecl','Qoh'],[27,'Sab'],[28,'Sir','Eclo'],[29,'Isa'],[30,'Jer'],[31,'Bar'],[32,'Ezeq'],[33,'Dan'],[34,'Oseas'],[36,'Amós'],[38,'Jonás'],[39,'Miq'],[44,'Zac'],[45,'Mal'],
   [46,'Mateo','Mat'],[47,'Marcos','Mr'],[48,'Lucas','Luc'],[49,'Juan'],[50,'Hechos','Hech'],[51,'Rom','Ro'],[52,'1Cor'],[53,'2Cor'],[54,'Gál','Gal'],[55,'Efe'],[56,'Fil'],[58,'1Tes'],[59,'2Tes'],[60,'1Tim'],[61,'2Tim'],[62,'Tit'],[64,'Heb'],[65,'Sant'],[66,'1Pe','1Pd'],[67,'2Pe','2Pd'],[71,'Jud'],[72,'Apoc']].forEach(a=>add(...a));return m})();
function cqRefs(s){const out=[];let b=null;
  for(let p of String(s||'').split(/;/)){p=p.trim();
    const m=/^((?:[123]\s?)?[A-Za-zÁÉÍÓÚáéíóúÑñ]+)\.?\s*(.*)$/.exec(p);
    if(m){const k=cqNrm(m[1]).replace(/\s/g,'');if(k in CQAB){b=CQAB[k];p=m[2]}else continue}
    if(b===null)continue;
    const r=/^(\d+)(?:\s*[,:]\s*(\d+))?(?:\s*[-–]\s*(\d+)(?:\s*[,:]\s*(\d+))?)?/.exec(p);if(!r)continue;
    const c=+r[1],v=r[2]?+r[2]:0;let c2=c,v2=v||999;
    if(r[3]){if(r[4]){c2=+r[3];v2=+r[4]}else if(v)v2=+r[3];else{c2=+r[3];v2=999}}
    out.push([b,c,v,c2,v2])}
  return out}
const cqLe=(a,b,c,d)=>a<c||(a===c&&b<=d);
const cqOver=(r,s)=>r[0]===s[0]&&cqLe(r[1],r[2],s[3],s[4])&&cqLe(s[1],s[2],r[3],r[4]);
const cqFmt=r=>BK[r[0]].ab+' '+r[1]+(r[2]?','+r[2]+(r[3]!==r[1]?'-'+r[3]+','+r[4]:(r[4]!==r[2]&&r[4]!==999?'-'+r[4]:'')):(r[3]!==r[1]?'-'+r[3]:''));
function cqChIdx(b,c){const ch=BK[b]&&BK[b].ch;if(!ch)return -1;const i=ch.findIndex(x=>x.n===String(c));return i>=0?i:(c-1<ch.length?c-1:-1)}

/* ---------- herramientas que usa Claude ---------- */
function cqMeta(c){const l=CQ.lib[c.id.split('-')[0]];return{id:c.id,autor:l.autor,libro:l.titulo,seccion:[...(c.sec||[]).slice(-2),c.sub].filter(Boolean).join(' › ')||undefined,pagina:c.pag||undefined}}
function cqItem(c,extra){const o=cqMeta(c);Object.assign(o,extra||{});o.texto=c.t.length>2600?c.t.slice(0,2600)+' […]':c.t;
  if(c.notas&&c.notas.length)o.notas=c.notas.join(' | ').slice(0,700);if(c.cats&&c.cats.length)o.categorias=c.cats;return o}
function cqDiverse(L,max,per){const out=[],cnt={},rest=[];for(const x of L){const l=x[0].split('-')[0];if((cnt[l]||0)<per){cnt[l]=(cnt[l]||0)+1;out.push(x)}else rest.push(x);if(out.length>=max)break}
  return out.length<max?out.concat(rest.slice(0,max-out.length)):out}
async function cqItems(ids,extra,ctx){const cs=await Promise.all(ids.map(cqChunk));const out=[];cs.forEach((c,i)=>{if(c){out.push(cqItem(c,extra&&extra[i]));if(ctx)ctx.src[c.id]=cqSrc(c)}});return out}
function cqSrc(c){return{l:c.id.split('-')[0],s:[...(c.sec||[]).slice(-1),c.sub].filter(Boolean).join(' › '),p:c.pag||0}}
function cqPasInfo(p){const L=CQ.ip[p.id]||[];const cats={};L.forEach(x=>(x[3]||[]).forEach(k=>cats[k]=(cats[k]||0)+1));
  return{id:p.id,titulo:p.titulo,citas_y_paralelos:p.citas,otros_nombres:p.alias.slice(0,4),grupo:p.grupo,textos_en_la_biblioteca:L.length,por_categoria:cats,
    AT_tradicion:p.at,AT_citado_por_los_autores:p.at_autores.slice(0,10).map(x=>x[0]+' ('+x[1]+(x[1]>1?' libros)':' libro)')),NT_citado_por_los_autores:p.nt_autores.slice(0,6).map(x=>x[0])}}
const CQ_STOP=new Set('de la el los las del en y a que por con para un una su sus al lo como se es pasaje evangelio parabola sobre segun mas o'.split(' '));
const CQT={
  async buscar_pasaje({consulta},ctx){await cqLoad();const rs=cqRefs(consulta);let res=[];
    if(rs.length){for(const p of CQ.cat.pasajes){let n=0;for(const r of rs)for(const q of p.rangos)if(cqOver(r,q))n++;if(n)res.push([n+(p.n?.1:0),p])}}
    else{const ws=cqNrm(consulta).match(/[a-z0-9]+/g)||[];const W=ws.filter(w=>w.length>2&&!CQ_STOP.has(w));const q=cqNrm(consulta).trim();
      for(const p of CQ.cat.pasajes){const names=[p.titulo,...p.alias].map(cqNrm);let sc=0;
        for(const n of names){const nw=n.match(/[a-z0-9]+/g)||[];let s=W.filter(w=>nw.some(x=>x===w||(w.length>4&&x.startsWith(w.slice(0,w.length-1))))).length/Math.max(1,W.length);if(n.includes(q))s+=1;sc=Math.max(sc,s)}
        if(/primer/.test(q)&&/segund/.test(cqNrm(p.titulo)))sc-=.5;if(/segund/.test(q)&&/segund/.test(cqNrm(p.titulo)))sc+=.3;
        if(sc>=.5)res.push([sc,p])}}
    res.sort((a,b)=>b[0]-a[0]||b[1].n-a[1].n);res=res.slice(0,6).map(x=>cqPasInfo(x[1]));
    ctx.st('🔎 Pasaje: '+consulta+(res.length?' → '+res.slice(0,3).map(p=>p.titulo).join(' · '):' (sin resultados)'));
    return res.length?{pasajes:res}:{pasajes:[],aviso:'No he encontrado ese pasaje. Prueba con la cita (p. ej. "Lc 15,11-32").'}},
  async textos_de_pasaje({pasaje_id,categoria,max=10,desde=0},ctx){await cqLoad();const p=CQ.pas[pasaje_id];if(!p)return{error:'No existe el pasaje '+pasaje_id};
    max=Math.min(+max||10,16);let L=CQ.ip[pasaje_id]||[];if(categoria&&CQ_CATS[categoria])L=L.filter(x=>(x[3]||[]).includes(categoria));
    L=L.filter(x=>!ctx.vistos.has(x[0]));const sel=cqDiverse(L.slice(+desde||0),max,3);sel.forEach(x=>ctx.vistos.add(x[0]));
    ctx.st('📚 '+p.titulo+(categoria?' · '+(CQ_CATS[categoria]||categoria):'')+': '+sel.length+' textos');
    const it=await cqItems(sel.map(x=>x[0]),sel.map(x=>({relevancia:x[1],enlace:x[2]})),ctx);
    return{pasaje:p.titulo,citas:p.citas,total_disponibles:L.length,devueltos:it.length,textos:it}},
  async textos_de_cita({cita,max=10,desde=0},ctx){await cqLoad();const rs=cqRefs(cita);if(!rs.length)return{error:'Cita no reconocida: '+cita+'. Usa el formato "Lc 3,4-7".'};
    max=Math.min(+max||10,16);const best={};
    for(const r of rs)for(let c=r[1];c<=Math.min(r[3],r[1]+3);c++){const L=(CQ.ic[r[0]]||{})[c]||[];
      for(const [id,v1,v2,src] of L){const q=[r[0],c,v1,c,v2];if(!cqOver(r,q))continue;const span=Math.min(v2,200)-v1;const sc=(src==='t'?2:1)+(span<=12?2:span<=40?1:0);if(!best[id]||best[id]<sc)best[id]=sc}}
    let L=Object.entries(best).filter(x=>!ctx.vistos.has(x[0])).sort((a,b)=>b[1]-a[1]||(a[0]<b[0]?-1:1));
    const sel=cqDiverse(L.slice(+desde||0),max,3);sel.forEach(x=>ctx.vistos.add(x[0]));
    ctx.st('📖 '+rs.map(cqFmt).join('; ')+': '+sel.length+' textos que lo citan');
    return{cita:rs.map(cqFmt).join('; '),total_disponibles:L.length,textos:await cqItems(sel.map(x=>x[0]),null,ctx)}},
  async buscar_texto({expresion,max=10,libros},ctx){await cqLoad();const q=cqNrm(expresion).replace(/[«»"“”]/g,'').replace(/\s+/g,' ').trim();if(q.length<3)return{error:'Expresión demasiado corta'};
    const words=q.match(/[a-z0-9]+/g).filter(w=>w.length>2&&!CQ_STOP.has(w));max=Math.min(+max||10,16);
    const libs=CQ.cat.libros.filter(l=>!libros||!libros.length||libros.includes(l.id));const jobs=[];libs.forEach(l=>{for(let k=0;k<l.shards;k++)jobs.push([l.id,k])});
    const exact=[],loose=[];let done=0;ctx.st('🔍 Buscando «'+expresion+'» en todos los libros…',true);
    const work=async([lid,k])=>{const sh=await cqShard(lid,k);for(const c of sh){if(c.dup)continue;const t=cqNrm(c.t);const i=t.indexOf(q);
        if(i>=0)exact.push([c,i,(t.split(q).length-1)]);else if(words.length>1&&words.every(w=>t.includes(w)))loose.push([c,-1,1])}
      done++;if(done%10===0)ctx.st('🔍 Buscando «'+expresion+'»… '+Math.round(100*done/jobs.length)+' %',true)};
    for(let i=0;i<jobs.length;i+=6)await Promise.all(jobs.slice(i,i+6).map(work));
    const A=(exact.length?exact:loose).filter(x=>!ctx.vistos.has(x[0].id)).sort((a,b)=>b[2]-a[2]);
    const sel=cqDiverse(A.map(x=>[x[0].id,x]),max,3).map(x=>x[1]);sel.forEach(x=>ctx.vistos.add(x[0].id));
    ctx.st('🔍 «'+expresion+'»: '+(exact.length||loose.length)+' textos'+(exact.length?'':' (con todas las palabras, sin la expresión exacta)'));
    return{expresion,coincidencia:exact.length?'exacta':'todas las palabras',total:A.length,textos:sel.map(([c])=>{ctx.src[c.id]=cqSrc(c);return cqItem(c)})}},
  async leer_contexto({id,antes=1,despues=1},ctx){await cqLoad();const m=/^(L\d+)-(\d+)$/.exec(id||'');if(!m)return{error:'id no válido'};const n=+m[2];const ids=[];
    for(let i=Math.max(0,n-Math.min(+antes||0,4));i<=n+Math.min(+despues||0,4);i++)ids.push(m[1]+'-'+String(i).padStart(5,'0'));
    ctx.st('📄 Contexto de '+CQ.lib[m[1]].corto+', '+CQ.lib[m[1]].titulo);return{textos:await cqItems(ids,null,ctx)}}
};
const CQ_TOOLS=[
  {name:'buscar_pasaje',description:'Busca pasajes del Evangelio en la sinopsis de la biblioteca, por cita (p. ej. "Lc 3,4-7", "Mc 6,30-44") o por nombre ("hijo pródigo", "primera multiplicación de los panes"). Devuelve id, título, citas de los paralelos en los cuatro evangelios, pasajes del AT de la tradición, AT que citan los autores al comentarlo y nº de textos por categoría. Si conoces la cita, búscala por cita.',
   input_schema:{type:'object',properties:{consulta:{type:'string',description:'Cita en formato "Lc 15,11-32" o nombre del pasaje'}},required:['consulta']}},
  {name:'textos_de_pasaje',description:'Devuelve los textos de la biblioteca que comentan un pasaje (de buscar_pasaje), ordenados por relevancia y variados por autor. Puede filtrarse por categoría: historico (contexto histórico y judío), exegesis, teologia, at (Antiguo Testamento y tipología), liturgia, padres, espiritual. Llámala varias veces (otra categoría o con "desde") para tener más material. No repite textos ya devueltos.',
   input_schema:{type:'object',properties:{pasaje_id:{type:'string'},categoria:{type:'string',enum:Object.keys(CQ_CATS)},max:{type:'integer',description:'máx. 16, por defecto 10'},desde:{type:'integer'}},required:['pasaje_id']}},
  {name:'textos_de_cita',description:'Devuelve los textos de la biblioteca que citan expresamente unos versículos (de cualquier libro de la Biblia, también del AT o de las cartas). Útil para un versículo concreto o una expresión cuyo versículo conoces.',
   input_schema:{type:'object',properties:{cita:{type:'string',description:'Formato "Mt 3,7" o "Is 40,3-5"; varias separadas por ";"'},max:{type:'integer'},desde:{type:'integer'}},required:['cita']}},
  {name:'buscar_texto',description:'Busca una expresión literal (sin distinguir tildes ni mayúsculas) en el texto completo de todos los libros. Es más lenta: úsala para expresiones concretas, nombres o temas que no se encuentran por pasaje o cita.',
   input_schema:{type:'object',properties:{expresion:{type:'string'},max:{type:'integer'},libros:{type:'array',items:{type:'string'},description:'ids de libros (L01…) para limitar la búsqueda'}},required:['expresion']}},
  {name:'leer_contexto',description:'Devuelve los fragmentos anteriores y posteriores de un texto (por su id), para leerlo en su contexto.',
   input_schema:{type:'object',properties:{id:{type:'string'},antes:{type:'integer'},despues:{type:'integer'}},required:['id']}}];
CQ_TOOLS[CQ_TOOLS.length-1].cache_control={type:'ephemeral'};

function cqSystem(){return `Eres un asistente de estudio de la Sagrada Escritura dentro de la app «Agenda». Tienes una biblioteca de comentarios al Evangelio dividida en fragmentos, y herramientas para consultarla. El usuario te pregunta sobre pasajes del Evangelio (por cita, p. ej. "Lc 3,4-7", o por nombre, p. ej. "hijo pródigo"), sobre expresiones concretas y su significado, o te pide comparar pasajes. Quiere saber qué dicen los autores: contexto histórico y teológico, exégesis, paralelos y pasajes del Antiguo Testamento que los iluminan.

Biblioteca:
${CQ.cat.libros.map(l=>l.id+' · '+l.titulo+' — '+l.autor).join('\n')}

Cómo trabajar:
- Usa primero las herramientas, sin escribir nada antes. Normalmente: buscar_pasaje → textos_de_pasaje (y otra vez con la categoría que pida el usuario, o varias si la pregunta es general) → textos_de_cita para versículos concretos → buscar_texto para expresiones literales. Para comparar, consulta cada pasaje. Si una herramienta no da resultados, prueba otra vía (otra cita, el paralelo, la expresión).
- Reúne material suficiente (normalmente 15-40 textos) antes de responder, pero no repitas búsquedas inútiles.

Cómo responder (en español, en Markdown, como una respuesta cuidada de chat):
- Basa la respuesta en los textos de la biblioteca. Si añades algo de conocimiento general, dilo («dato general, no de la biblioteca»).
- Cita textualmente lo más significativo: la cita entre comillas latinas «…», copiada exactamente del texto (puedes abreviar con […]), seguida SIEMPRE de su id entre dobles corchetes, así: «…» [[L14-00627]]. Nombra al autor en la frase («Como explica Benedicto XVI…»). Cuando resumas una idea de un texto sin citarlo literalmente, pon también su [[id]] al final de la frase. Nunca inventes ids ni citas.
- Organiza con títulos breves (##) cuando la respuesta sea larga: p. ej. contexto, exégesis, paralelos, Antiguo Testamento, para la meditación. Señala las diferencias entre los paralelos cuando importen.
- Escribe las citas bíblicas en formato «Lc 3,4-7», «Is 40,3».
- No hagas una lista de fuentes al final: los [[id]] ya enlazan con el texto original.`}

/* ---------- llamada a la API (en streaming) ---------- */
function cqKey(){return LS.get('cq.key','')}
function cqModel(){return LS.get('cq.model',CQ_MODELS[0][0])}
async function cqCall(body,onText,signal){
  const r=await fetch('https://api.anthropic.com/v1/messages',{method:'POST',signal,headers:{'content-type':'application/json','x-api-key':cqKey(),'anthropic-version':'2023-06-01','anthropic-dangerous-direct-browser-access':'true'},body:JSON.stringify(Object.assign({},body,{stream:true}))});
  if(!r.ok){let t=await r.text();try{t=JSON.parse(t).error.message}catch(e){}
    throw new Error(r.status===401?'La clave de la API no es válida (revísala en ⚙ Ajustes de Consultas).':r.status===429?'Límite de uso de la API alcanzado; espera un poco. ('+t+')':r.status===529?'La API está saturada en este momento; vuelve a intentarlo.':'Error de la API ('+r.status+'): '+t)}
  const rd=r.body.getReader(),dec=new TextDecoder();let buf='';const msg={content:[],usage:{},stop:null};
  for(;;){const {done,value}=await rd.read();if(done)break;buf+=dec.decode(value,{stream:true});let i;
    while((i=buf.indexOf('\n\n'))>=0){const ev=buf.slice(0,i);buf=buf.slice(i+2);const dl=ev.split('\n').find(l=>l.startsWith('data:'));if(!dl)continue;let d;try{d=JSON.parse(dl.slice(5))}catch(e){continue}
      if(d.type==='message_start')Object.assign(msg.usage,d.message.usage||{});
      else if(d.type==='content_block_start'){const b=d.content_block;msg.content[d.index]=b.type==='tool_use'?{type:'tool_use',id:b.id,name:b.name,_j:''}:b.type==='text'?{type:'text',text:''}:null}
      else if(d.type==='content_block_delta'){const b=msg.content[d.index];if(!b)continue;if(d.delta.type==='text_delta'){b.text+=d.delta.text;onText&&onText(msg.content.filter(x=>x&&x.type==='text').map(x=>x.text).join(''))}else if(d.delta.type==='input_json_delta')b._j+=d.delta.partial_json}
      else if(d.type==='content_block_stop'){const b=msg.content[d.index];if(b&&b.type==='tool_use'){try{b.input=b._j?JSON.parse(b._j):{}}catch(e){b.input={}}delete b._j}}
      else if(d.type==='message_delta'){msg.stop=d.delta.stop_reason;Object.assign(msg.usage,d.usage||{})}
      else if(d.type==='error')throw new Error('Error de la API: '+(d.error&&d.error.message||'desconocido'))}}
  msg.content=msg.content.filter(b=>b&&!(b.type==='text'&&!b.text.trim()));return msg}
function cqCost(u,model){const m=CQ_MODELS.find(x=>x[0]===model)||CQ_MODELS[0];return((u.input_tokens||0)+(u.cache_creation_input_tokens||0)*1.25+(u.cache_read_input_tokens||0)*.1)*m[2]/1e6+(u.output_tokens||0)*m[3]/1e6}
function cqWithCache(msgs){const M=msgs.map(m=>({role:m.role,content:typeof m.content==='string'?[{type:'text',text:m.content}]:m.content.map(b=>Object.assign({},b))}));
  const last=M[M.length-1];last.content[last.content.length-1].cache_control={type:'ephemeral'};return M}

/* ---------- estado: consulta actual y archivo ---------- */
let CQcur=LS.get('cq.cur',null),CQrun=null;
if(CQcur)CQcur.turns.forEach(t=>{if(t.run){delete t.run;delete t.live;if(!t.a)t.err='Consulta interrumpida.'}});
function cqArch(){return LS.get('cq.arch',[])}
function cqSave(){LS.set('cq.cur',CQcur);if(CQcur&&CQcur.arch){const A=cqArch();const i=A.findIndex(x=>x.id===CQcur.id);if(i>=0){A[i]=cqStrip(CQcur);LS.set('cq.arch',A)}}}
function cqStrip(t){return{id:t.id,f:t.f,turns:t.turns.map(x=>({q:x.q,a:x.a,c:x.c||0,m:x.m})),src:t.src,arch:1}}
function cqNew(){CQcur={id:'c'+Date.now().toString(36),f:new Date().toISOString(),turns:[],src:{}};cqSave()}

async function cqAsk(q){
  if(!cqKey()){location.hash='#/cqs';return}
  await cqLoad();if(!CQcur)cqNew();
  const turn={q,a:'',st:[],run:1,m:cqModel()};CQcur.turns.push(turn);cqSave();cqPaint();
  const ctrl=new AbortController();CQrun={ctrl,turn};
  const ctx={src:CQcur.src,vistos:new Set(),st:(s,rep)=>{if(rep&&turn.st.length&&turn.st[turn.st.length-1].startsWith(s.slice(0,12)))turn.st[turn.st.length-1]=s;else turn.st.push(s);cqPaintTurn(turn)}};
  // conversación: preguntas y respuestas anteriores (sin los resultados de las herramientas, para no gastar)
  const msgs=[];CQcur.turns.slice(0,-1).forEach(t=>{if(t.a){msgs.push({role:'user',content:t.q});msgs.push({role:'assistant',content:t.a})}});msgs.push({role:'user',content:q});
  const usage={};const add=u=>{for(const k in u)if(typeof u[k]==='number')usage[k]=(usage[k]||0)+u[k]};
  try{
    for(let it=0;it<12;it++){
      const body={model:turn.m,max_tokens:8000,system:[{type:'text',text:cqSystem(),cache_control:{type:'ephemeral'}}],tools:CQ_TOOLS,messages:cqWithCache(msgs)};
      if(it>=10)body.tool_choice={type:'none'};
      const m=await cqCall(body,txt=>{turn.live=txt;cqPaintTurn(turn)},ctrl.signal);add(m.usage);turn.live='';
      msgs.push({role:'assistant',content:m.content});
      const tools=m.content.filter(b=>b.type==='tool_use');
      if(m.stop!=='tool_use'||!tools.length){turn.a=m.content.filter(b=>b.type==='text').map(b=>b.text).join('\n\n').trim();if(m.stop==='max_tokens')turn.a+='\n\n*(Respuesta cortada por longitud.)*';break}
      const res=[];for(const b of tools){let out;try{out=CQT[b.name]?await CQT[b.name](b.input||{},ctx):{error:'herramienta desconocida'}}catch(e){out={error:String(e.message||e)}}
        res.push({type:'tool_result',tool_use_id:b.id,content:JSON.stringify(out)})}
      msgs.push({role:'user',content:res})}
  }catch(e){turn.err=e.name==='AbortError'?'Consulta detenida.':String(e.message||e)}
  turn.c=cqCost(usage,turn.m);turn.u=usage;delete turn.run;delete turn.live;CQrun=null;cqSave();cqPaint()}

/* ---------- enlaces a la Biblia de la app ---------- */
const CQ_SOLO_CV=new Set(['dan','mal','job','rut','os','am','ab','ag','so','mi','si','na','ne','est','col','jud','tit','sant','bar','ba','pr','juan','pedro','judas','tito','marcos','mateo','lucas']);
const CQ_BIBRX=/(^|[^\w>#/=-])((?:[123]\s?)?[A-ZÁÉÍÓÚ][a-záéíóúñ]{0,11})\.?\s?(\d{1,3})(?:\s?[,:]\s?(\d{1,3})(?:\s?[-–]\s?(\d{1,3})(?!\s?[,:]\d))?)?(?:\s?(ss?|s\.s\.)\.?)?(?![\d\w])/g;
function cqBibHref(b,c,v){const ci=cqChIdx(b,c);return ci<0?null:'#/r/'+b+'/'+ci+(v?'/'+v:'')}
function cqBibLinks(s){return s.replace(CQ_BIBRX,(m,pre,bk,c,v,v2,ss,off,str)=>{
    const k=cqNrm(bk).replace(/\s/g,'');const b=CQAB[k];if(b===undefined)return m;
    if(!v&&(CQ_SOLO_CV.has(k)||k.length>5&&b!==22))return m;
    const h=cqBibHref(b,+c,v?+v:0);if(!h)return m;
    return pre+'<a class="cqb" href="'+h+'">'+m.slice(pre.length)+'</a>'+'\u0001'+b})
  // continuaciones: «Lc 3,4-7; 9,10-17» / «Mt 5,3. 12»
  .replace(/<\/a>\u0001(\d+)((?:\s?;\s?(?:y\s)?\d{1,3}\s?[,:]\s?\d{1,3}(?:\s?[-–]\s?\d{1,3})?)+)/g,(m,b,rest)=>'</a>'+rest.replace(/(\d{1,3})\s?[,:]\s?(\d{1,3})(\s?[-–]\s?\d{1,3})?/g,(x,c,v)=>{const h=cqBibHref(+b,+c,+v);return h?'<a class="cqb" href="'+h+'">'+x+'</a>':x}))
  .replace(/\u0001\d+/g,'')}
/* ---------- Markdown -> HTML ---------- */
function cqInline(s,src){
  s=esc(s);
  s=s.replace(/`([^`]+)`/g,'<code>$1</code>').replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>').replace(/(^|[^*])\*([^*\s][^*]*)\*/g,'$1<i>$2</i>').replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g,'<a href="$2" target="_blank" rel="noopener">$1</a>');
  s=cqBibLinks(s);
  s=s.replace(/\[\[\s*(L\d{2}-\d{5})\s*\]\]/g,(m,id)=>cqCite(id,src));
  return s}
function cqCite(id,src){const s=src&&src[id],l=s&&CQ.lib[s.l]||CQ.lib[id.split('-')[0]];const lab=l?(l.corto+' · '+l.titulo):id;
  return `<a class="cqc" href="#/cqt/${id}" title="${esc(lab+(s&&s.s?' — '+s.s:''))}">${esc(l?l.corto:id)}<span>${esc(l?' · '+l.titulo:'')}</span> ↗</a>`}
function cqMd(md,src){const L=String(md||'').replace(/\r/g,'').split('\n');let h='',i=0;
  const para=[];const flush=()=>{if(para.length){h+='<p>'+cqInline(para.join(' '),src)+'</p>';para.length=0}};
  while(i<L.length){const l=L[i];let m;
    if(!l.trim()){flush();i++;continue}
    if((m=/^(#{1,4})\s+(.*)$/.exec(l))){flush();const n=Math.min(4,m[1].length+1);h+=`<h${n}>${cqInline(m[2],src)}</h${n}>`;i++;continue}
    if(/^\s*([-*_])(\s*\1){2,}\s*$/.test(l)){flush();h+='<hr>';i++;continue}
    if(/^\s*>/.test(l)){flush();const q=[];while(i<L.length&&/^\s*>/.test(L[i])){q.push(L[i].replace(/^\s*>\s?/,''));i++}h+='<blockquote>'+cqMd(q.join('\n'),src)+'</blockquote>';continue}
    if(/^\s*\|.*\|\s*$/.test(l)&&i+1<L.length&&/^\s*\|?\s*:?-{2,}/.test(L[i+1])){flush();const row=x=>x.trim().replace(/^\||\|$/g,'').split('|').map(c=>c.trim());
      const hd=row(l);i+=2;let t='<div class="cqtw"><table><tr>'+hd.map(c=>'<th>'+cqInline(c,src)+'</th>').join('')+'</tr>';
      while(i<L.length&&/^\s*\|/.test(L[i])){t+='<tr>'+row(L[i]).map(c=>'<td>'+cqInline(c,src)+'</td>').join('')+'</tr>';i++}h+=t+'</table></div>';continue}
    if((m=/^(\s*)([-*+]|\d+[.)])\s+(.*)$/.exec(l))){flush();const ord=/\d/.test(m[2]);const items=[];
      while(i<L.length&&(m=/^(\s*)([-*+]|\d+[.)])\s+(.*)$/.exec(L[i]))){let it=m[3];i++;while(i<L.length&&L[i].trim()&&/^\s{2,}\S/.test(L[i])&&!/^\s*([-*+]|\d+[.)])\s/.test(L[i])){it+=' '+L[i].trim();i++}items.push(it)}
      h+=(ord?'<ol>':'<ul>')+items.map(x=>'<li>'+cqInline(x,src)+'</li>').join('')+(ord?'</ol>':'</ul>');continue}
    para.push(l.trim());i++}
  flush();return h}

/* ---------- exportar ---------- */
function cqToMd(t){const fn=[],idx={};const ref=(id)=>{if(!(id in idx)){idx[id]=fn.length+1;const s=t.src&&t.src[id]||{},l=CQ.lib[s.l||id.split('-')[0]]||{};fn.push(`[^${idx[id]}]: ${l.autor||''}, *${l.titulo||id}*${s.s?', '+s.s:''}${s.p?', p. '+s.p:''}.`)}return '[^'+idx[id]+']'};
  let o='# Consulta · '+new Date(t.f).toLocaleDateString('es-ES',{day:'numeric',month:'long',year:'numeric'})+'\n\n';
  t.turns.forEach((x,i)=>{o+=(t.turns.length>1?'## '+(i+1)+'. ':'## ')+x.q.replace(/\n+/g,' ')+'\n\n'+String(x.a||x.err||'').replace(/\[\[\s*(L\d{2}-\d{5})\s*\]\]/g,(m,id)=>ref(id))+'\n\n'});
  return o+(fn.length?'---\n\n'+fn.join('\n')+'\n':'')}
function cqTitle(t){return(t.turns[0]&&t.turns[0].q||'Consulta').replace(/\s+/g,' ').slice(0,90)}
function cqFname(t){return(cqTitle(t).replace(/[^\p{L}\p{N} ._-]+/gu,'').trim().slice(0,60)||'consulta')+'.md'}
/* compartir el .md con otras apps (diálogo del sistema). Si el navegador no admite compartir archivos .md, comparte el texto. */
/* Compartir: como nota (texto → Notion, Keep… crean una nota nueva con título y contenido) o como archivo .md (se adjunta) */
function cqShareMenu(t){const d=cqOverlay('<b>Compartir la consulta</b><div class="cqshm"><button class="btn" data-m="nota">📝 Como nota<small>Notion, Keep, correo… crean una nota nueva con el título y el texto (sin negritas)</small></button><button class="btn" data-m="cp">📋 Copiar con formato<small>luego, en Notion, crea una página y pega: conserva negritas, cursivas y títulos</small></button><button class="btn" data-m="arch">📄 Como archivo .md<small>se adjunta el archivo</small></button></div>');
  d.querySelector('[data-m="nota"]').onclick=()=>{d.close();cqShareNota(t)};d.querySelector('[data-m="arch"]').onclick=()=>{d.close();cqShare(t)};d.querySelector('[data-m="cp"]').onclick=()=>{d.close();cqCopy(t)}}
function cqNotaTxt(t){const md=cqToMd(t).replace(/^# .*\n\n/,'');
  return cqMdTxt(t.turns.length===1?md.replace(/^## .*\n\n/,''):md)}
async function cqShareNota(t){const tit=cqTitle(t),txt=cqNotaTxt(t);
  if(!navigator.share){await cqCopy(t);return}
  try{await navigator.share({title:tit,text:txt})}catch(e){if(e.name!=='AbortError')toast('No se pudo compartir')}}
async function cqShare(t){const md=cqToMd(t),n=cqFname(t),tit=cqTitle(t);
  if(!navigator.share){cqDownload(t);toast('Este navegador no permite compartir: se ha descargado el .md');return}
  const prueba=[new File([md],n,{type:'text/markdown'}),new File([md],n,{type:'text/plain'}),new File([md],n.replace(/\.md$/,'.md.txt'),{type:'text/plain'})];
  for(const f of prueba){if(navigator.canShare&&navigator.canShare({files:[f]})){try{await navigator.share({files:[f],title:tit});return}catch(e){if(e.name==='AbortError')return}}}
  try{await navigator.share({title:tit,text:md})}catch(e){if(e.name!=='AbortError'){cqDownload(t);toast('No se pudo compartir: se ha descargado el .md')}}}
function cqDownload(t){const b=new Blob([cqToMd(t)],{type:'text/markdown'});const a=document.createElement('a');a.href=URL.createObjectURL(b);
  a.download=cqFname(t);document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},500)}
/* Markdown → HTML sencillo (para copiar con formato) y → texto limpio (para compartir como nota) */
const CQ_SUP='⁰¹²³⁴⁵⁶⁷⁸⁹';function cqSup(n){return String(n).replace(/\d/g,d=>CQ_SUP[d])}
function cqInlineH(x){return esc(x).replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/(^|[^*])\*(?!\s)(.+?)\*(?!\*)/g,'$1<i>$2</i>').replace(/\[\^(\d+)\]/g,'<sup>$1</sup>')}
function cqMdHtml(md){const L=md.replace(/\r/g,'').split('\n');let h='',lista=null;const cierra=()=>{if(lista){h+='</'+lista+'>';lista=null}};
  for(const l of L){let m;
    if(m=/^(#{1,3})\s+(.*)$/.exec(l)){cierra();const n=m[1].length;h+=`<h${n}>${cqInlineH(m[2])}</h${n}>`}
    else if(/^\s*([-*•])\s+/.test(l)){if(lista!=='ul'){cierra();h+='<ul>';lista='ul'}h+='<li>'+cqInlineH(l.replace(/^\s*[-*•]\s+/,''))+'</li>'}
    else if(m=/^\s*(\d+)[.)]\s+(.*)$/.exec(l)){if(lista!=='ol'){cierra();h+='<ol>';lista='ol'}h+='<li>'+cqInlineH(m[2])+'</li>'}
    else if(/^\s*---+\s*$/.test(l)){cierra();h+='<hr>'}
    else if(m=/^\[\^(\d+)\]:\s*(.*)$/.exec(l)){cierra();h+=`<p><sup>${m[1]}</sup> ${cqInlineH(m[2])}</p>`}
    else if(m=/^>\s?(.*)$/.exec(l)){cierra();h+='<blockquote>'+cqInlineH(m[1])+'</blockquote>'}
    else if(l.trim()){cierra();h+='<p>'+cqInlineH(l)+'</p>'}
    else cierra()}
  cierra();return h}
function cqMdTxt(md){return md.replace(/\r/g,'').split('\n').map(l=>{let m;
    if(m=/^\[\^(\d+)\]:\s*(.*)$/.exec(l))l=cqSup(m[1])+' '+m[2];
    l=l.replace(/^#{1,6}\s+/,'').replace(/^\s*[-*]\s+/,'• ').replace(/^>\s?/,'').replace(/^\s*---+\s*$/,'');
    return l.replace(/\*\*(.+?)\*\*/g,'$1').replace(/(^|[^*])\*(?!\s)(.+?)\*(?!\*)/g,'$1$2').replace(/\[\^(\d+)\]/g,(x,n)=>cqSup(n))}).join('\n').replace(/\n{3,}/g,'\n\n').trim()}
async function cqCopy(t){const s=cqToMd(t);
  try{if(window.ClipboardItem&&navigator.clipboard.write){await navigator.clipboard.write([new ClipboardItem({'text/html':new Blob([cqMdHtml(s)],{type:'text/html'}),'text/plain':new Blob([s],{type:'text/plain'})})]);toast('Copiado con formato: pégalo en Notion, Word, correo…');return}}catch(e){}
  try{await navigator.clipboard.writeText(s)}catch(e){const ta=document.createElement('textarea');ta.value=s;document.body.appendChild(ta);ta.select();document.execCommand('copy');ta.remove()}toast('Copiado')}
function cqArchive(t){const A=cqArch();const i=A.findIndex(x=>x.id===t.id);t.arch=1;if(i>=0)A[i]=cqStrip(t);else A.unshift(cqStrip(t));LS.set('cq.arch',A);cqSave();toast('Consulta archivada')}
function cqDelete(id){if(!confirm('¿Eliminar esta consulta del archivo?'))return false;LS.set('cq.arch',cqArch().filter(x=>x.id!==id));if(CQcur&&CQcur.id===id){delete CQcur.arch;cqSave()}return true}

/* ---------- pantallas ---------- */
const cqMoney=c=>c?(c<.01?'< 0,01 $':c.toFixed(2).replace('.',',')+' $'):'';
function cqAnsHtml(t,i,src){let h=`<div class="cqa" id="cqa${i}">`;
  if(t.st&&t.st.length&&(t.run||!t.a))h+='<div class="cqst">'+t.st.map(s=>'<div>'+esc(s)+'</div>').join('')+'</div>';
  if(t.run&&t.live)h+='<div class="cqmd">'+cqMd(t.live,src)+'</div>';
  if(t.run&&!t.live)h+='<div class="cqdots"><span></span><span></span><span></span></div>';
  if(t.a)h+='<div class="cqmd">'+cqMd(t.a,src)+'</div>';
  if(t.err)h+=`<div class="cqerr">${esc(t.err)}</div>`;
  if(!t.run&&t.a)h+=`<div class="cqmeta">${t.st&&t.st.length?t.st.length+' búsquedas · ':''}${esc((CQ_MODELS.find(x=>x[0]===t.m)||[0,t.m||''])[1].replace(/ \(.*/,''))}${t.c?' · '+cqMoney(t.c):''}</div>`;
  return h+'</div>'}
function cqTurnHtml(t,i,src){return `<div class="cqq">${esc(t.q).replace(/\n/g,'<br>')}</div>`+cqAnsHtml(t,i,src)}
function cqPaintTurn(t){const i=CQcur?CQcur.turns.indexOf(t):-1;const e=document.getElementById('cqa'+i);if(!e)return;
  const near=window.innerHeight+window.scrollY>=document.body.scrollHeight-260;e.outerHTML=cqAnsHtml(t,i,CQcur.src);
  if(t.run&&near)window.scrollTo(0,document.body.scrollHeight)}
const CQ_SHARE_IC='<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-4px"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg>';
function cqActions(t,inArch){return `<div class="row cqact"><button class="btn" data-a="arch">${t.arch?'✓ Archivada':'🗄 Archivar'}</button><button class="btn" data-a="cp">📋 Copiar</button><button class="btn" data-a="sh" title="Compartir el archivo .md">${CQ_SHARE_IC} Compartir</button>${inArch||t.arch?'<button class="btn" data-a="del">🗑</button>':''}</div>`}
function cqBindActions(root,t,inArch){root.querySelectorAll('.cqact [data-a]').forEach(b=>b.onclick=()=>{const a=b.dataset.a;
  if(a==='arch'&&!t.arch){cqArchive(t);b.textContent='✓ Archivada'}else if(a==='md')cqDownload(t);else if(a==='cp')cqCopy(t);else if(a==='sh')cqShareMenu(t);
  else if(a==='del'&&cqDelete(t.id)){if(inArch)location.hash='#/cqa';else{delete t.arch;cqPaint()}}})}
const CQ_EJ=['Lc 3,4-7: contexto histórico','El hijo pródigo: ideas de exégesis','Compara Mt 5,3-12 con Lc 6,20-26','¿Qué significa «raza de víboras»?','Primera multiplicación de los panes: AT y paralelos'];
function cqPaint(){const M=$('#main');if(!/^#\/cq(\/|$)/.test(location.hash))return;const t=CQcur;
  let h='<div class="cqtop"><button class="btn" id="cqnew">＋ Nueva</button><a class="btn" href="#/cqa">🗄 Archivo ('+cqArch().length+')</a><button class="btn" id="cqaa" aria-label="Tamaño de letra y tema" title="Tamaño de letra y tema">Aa</button><a class="btn" href="#/cqs" aria-label="Ajustes de Consultas" title="Clave de la API y modelo">🔑</a></div>';
  if(!cqKey())h+='<div class="card cqkey"><b>Falta la clave de la API de Claude</b><p>Las consultas usan la API de Claude con tu propia clave. Configúrala una vez en <a href="#/cqs">⚙ Ajustes de Consultas</a>.</p></div>';
  if(!t||!t.turns.length)h+='<h2 class="hero">Consultas</h2><p class="sub">Pregunta qué dicen los autores sobre un pasaje del Evangelio: por su cita, por su nombre, por una expresión, o compara pasajes.</p><div class="cqej">'+CQ_EJ.map(x=>`<button class="chip">${esc(x)}</button>`).join('')+'</div>';
  else{h+='<div class="cqthr">'+t.turns.map((x,i)=>cqTurnHtml(x,i,t.src)).join('')+'</div>';if(!CQrun&&t.turns.some(x=>x.a))h+=cqActions(t,false)}
  h+=`<div class="cqin"><textarea id="cqq" rows="1" placeholder="${t&&t.turns.length?'Pregunta algo más sobre esto…':'Escribe tu consulta…'}"></textarea>${CQrun?'<button class="btn" id="cqstop" aria-label="Detener">■</button>':'<button class="btn" id="cqsend" aria-label="Enviar">↑</button>'}</div>`;
  M.innerHTML=h;
  const ta=$('#cqq');const grow=()=>{ta.style.height='auto';ta.style.height=Math.min(ta.scrollHeight,220)+'px'};ta.oninput=grow;ta.value=LS.get('cq.draft','');grow();ta.addEventListener('input',()=>LS.set('cq.draft',ta.value));
  const send=()=>{const q=ta.value.trim();if(!q||CQrun)return;LS.set('cq.draft','');cqAsk(q)};
  ta.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!('ontouchstart' in window)){e.preventDefault();send()}};
  if($('#cqsend'))$('#cqsend').onclick=send;if($('#cqstop'))$('#cqstop').onclick=()=>CQrun&&CQrun.ctrl.abort();
  $('#cqaa').onclick=()=>openSheet();
  $('#cqnew').onclick=()=>{if(CQrun)return;cqNew();cqPaint()};
  M.querySelectorAll('.cqej .chip').forEach(b=>b.onclick=()=>{ta.value=b.textContent;grow();ta.focus()});
  if(t)cqBindActions(M,t,false);
  const back=CQ_POS[location.hash];delete CQ_POS[location.hash];
  if(back!=null)setTimeout(()=>window.scrollTo(0,back),0);else if(t&&t.turns.length)setTimeout(()=>window.scrollTo(0,document.body.scrollHeight),0)}
const CQ_POS={};
document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a.cqb,a.cqc');if(a&&/^#\/cq/.test(location.hash))CQ_POS[location.hash]=window.scrollY},true);
async function renderCQ(){setHead('Consultas','#/');$('#fab').style.display='none';$('#main').innerHTML='<p class="mut" style="text-align:center">Cargando…</p>';
  try{await cqLoad()}catch(e){$('#main').innerHTML='<p class="cqerr">No se pudieron cargar los datos de Consultas: '+esc(e.message)+'</p>';return}cqPaint()}
async function renderCQA(id){setHead(id?'Consulta archivada':'Consultas archivadas','#/cq'+(id?'a':''));await cqLoad();const A=cqArch();const M=$('#main');
  if(!id){M.innerHTML='<h2 class="t">Consultas archivadas</h2>'+(A.length?A.map(t=>`<div class="cqai"><a href="#/cqa/${t.id}"><small>${new Date(t.f).toLocaleDateString('es-ES',{day:'numeric',month:'short',year:'numeric'})}${t.turns.length>1?' · '+t.turns.length+' preguntas':''}</small>${esc(cqTitle(t))}</a><button class="x" data-id="${t.id}" aria-label="Eliminar">🗑</button></div>`).join(''):'<p class="mut">Aún no has archivado ninguna consulta. Usa «🗄 Archivar» debajo de una respuesta.</p>');
    M.querySelectorAll('.cqai .x').forEach(b=>b.onclick=()=>{if(cqDelete(b.dataset.id))renderCQA()});return}
  const t=A.find(x=>x.id===id);if(!t){M.innerHTML='<p class="mut">No existe esa consulta.</p>';return}
  M.innerHTML='<div class="cqthr">'+t.turns.map((x,i)=>cqTurnHtml(x,'x'+i,t.src)).join('')+'</div>'+cqActions(t,true)+'<div class="row"><button class="btn" id="cqcont">💬 Seguir preguntando sobre esto</button></div>';
  {const bp=CQ_POS[location.hash];delete CQ_POS[location.hash];if(bp!=null)setTimeout(()=>window.scrollTo(0,bp),0)}
  cqBindActions(M,t,true);$('#cqcont').onclick=()=>{if(CQrun)return;CQcur=JSON.parse(JSON.stringify(t));cqSave();location.hash='#/cq'}}
async function renderCQT(id){const M=$('#main');M.innerHTML='<p class="mut" style="text-align:center">Cargando…</p>';
  await cqLoad();const m=/^(L\d+)-(\d+)$/.exec(id||'');const l=m&&CQ.lib[m[1]];if(!l){M.innerHTML='<p class="mut">Texto no encontrado.</p>';return}
  setHead(l.titulo,'#/cq',true);const S=CQ.cat.shard,n=+m[2],k=Math.floor(n/S);const sh=await cqShard(m[1],k);
  let h=`<div class="doc cqrd"><p class="cqbk"><b>${esc(l.titulo)}</b><br>${esc(l.autor)}</p>`;
  if(k>0)h+=`<p class="dnx"><a href="#/cqt/${m[1]}-${String(k*S-1).padStart(5,'0')}">‹ Texto anterior</a></p>`;
  let ps=null,pu=null;
  for(const c of sh){const sec=(c.sec||[]).join(' › ');if(sec!==ps){h+=`<h2>${esc((c.sec||[]).slice(-1)[0]||'')}</h2>`;if((c.sec||[]).length>1)h+=`<p class="cqsec">${esc(c.sec.slice(0,-1).join(' › '))}</p>`;ps=sec;pu=null}
    if(c.sub&&c.sub!==pu){h+=`<h3>${esc(c.sub)}</h3>`;pu=c.sub}
    h+=`<p id="q${c.id}"${c.id===id?' class="cqhere"':''}>${c.pag?`<span class="cqpg">p. ${c.pag}</span>`:''}${cqBibLinks(esc(c.t))}</p>`;
    if(c.notas&&c.notas.length)h+='<div class="cqn">'+c.notas.map(x=>'<p>'+cqBibLinks(esc(x))+'</p>').join('')+'</div>'}
  if(k<l.shards-1)h+=`<p class="dnx"><a href="#/cqt/${m[1]}-${String((k+1)*S).padStart(5,'0')}">Texto siguiente ›</a></p>`;
  M.innerHTML=h+'</div>';const p=document.getElementById('q'+id);if(p&&n%S){p.scrollIntoView({block:'start'});window.scrollBy(0,-70)}}
function renderCQS(){setHead('Ajustes de Consultas','#/cq');$('#fab').style.display='none';const M=$('#main');const k=cqKey(),mo=cqModel();
  M.innerHTML=`<h2 class="t">Ajustes de Consultas</h2>
  <div class="card cqset"><label>Clave de la API de Claude</label><div class="cqkrow"><input id="cqk" type="password" autocomplete="off" spellcheck="false" placeholder="sk-ant-…" value="${esc(k)}"><button class="btn" id="cqeye" aria-label="Mostrar">👁</button></div>
  <label>Modelo</label><select id="cqm">${CQ_MODELS.map(x=>`<option value="${x[0]}"${x[0]===mo?' selected':''}>${esc(x[1])}</option>`).join('')}</select>
  <div class="row"><button class="btn" id="cqsv">Guardar</button><button class="btn" id="cqtest">Probar la clave</button></div><p id="cqmsg" class="mut"></p>
  <p class="mut">La clave se guarda solo en este dispositivo (en el navegador) y se envía únicamente a la API de Claude (api.anthropic.com). Cada consulta cuesta unos céntimos con Sonnet; el coste aproximado aparece bajo cada respuesta.</p>
  <h3 class="thm">Pasar la clave a otro dispositivo</h3>
  <div class="row cqqrb">${k?'<button class="btn" id="cqqr">🔳 Mostrar QR de la clave</button>':''}${navigator.mediaDevices&&navigator.mediaDevices.getUserMedia?'<button class="btn" id="cqscan">📷 Escanear QR</button>':''}</div>
  <p class="mut">${k?'El QR se genera aquí mismo, sin conexión, y desaparece al cerrarlo o al minuto. ':''}En el otro dispositivo: abre Agenda → Consultas → ⚙ y pulsa «📷 Escanear QR»; si no aparece ese botón, escanéalo con la cámara, copia el texto y pégalo arriba.</p>
  ${k?'<button class="btn cqdel" id="cqdk">Borrar la clave de este dispositivo</button>':''}</div>
  <h3 class="thm">Cómo conseguir la clave</h3><ol class="cqhow"><li>Entra en <a href="https://platform.claude.com" target="_blank" rel="noopener">platform.claude.com</a> (Claude Console) e inicia sesión o crea una cuenta.</li><li>En <b>Billing</b> añade crédito (por ejemplo 5 $; se gasta por uso).</li><li>En <b>API keys</b> pulsa <b>Create key</b>, ponle un nombre (p. ej. «Agenda») y copia la clave (empieza por <code>sk-ant-</code>; solo se muestra una vez).</li><li>Pégala aquí arriba, pulsa <b>Guardar</b> y luego <b>Probar la clave</b>.</li><li>Opcional: en la Console puedes poner un límite de gasto mensual.</li></ol>`;
  $('#cqeye').onclick=()=>{const i=$('#cqk');i.type=i.type==='password'?'text':'password'};
  $('#cqsv').onclick=()=>{const v=$('#cqk').value.trim();if(v.startsWith('agenda1:')){toast(cqRecibe(v)||'Texto no válido');renderCQS();return}LS.set('cq.key',v);LS.set('cq.model',$('#cqm').value);toast('Guardado');renderCQS()};
  if($('#cqdk'))$('#cqdk').onclick=()=>{if(confirm('¿Borrar la clave de este dispositivo?')){LS.set('cq.key','');renderCQS()}};
  if($('#cqqr'))$('#cqqr').onclick=()=>cqShowQR(cqKey());
  if($('#cqscan'))$('#cqscan').onclick=cqScanQR;
  $('#cqtest').onclick=async()=>{LS.set('cq.key',$('#cqk').value.trim());LS.set('cq.model',$('#cqm').value);$('#cqmsg').textContent='Probando…';
    try{const r=await cqCall({model:$('#cqm').value,max_tokens:20,messages:[{role:'user',content:'Responde solo: OK'}]});$('#cqmsg').textContent='✓ La clave funciona ('+(r.content[0]&&r.content[0].text||'')+').'}catch(e){$('#cqmsg').textContent='✗ '+e.message}}}

/* ---------- pasar la clave por QR (sin conexión: se genera y se lee en el propio dispositivo) ---------- */
function cqOverlay(html){const d=document.createElement('div');d.className='cqov';d.innerHTML='<div class="cqovb">'+html+'<button class="btn" data-x>Cerrar</button></div>';document.body.appendChild(d);
  const close=()=>{if(d.onclose)d.onclose();d.remove();window.removeEventListener('hashchange',close)};d.querySelector('[data-x]').onclick=close;d.onclick=e=>{if(e.target===d)close()};window.addEventListener('hashchange',close);d.close=close;return d}
function cqPaquete(k){const g=LS.get('cq.gh',null);return g&&g.tok?'agenda1:'+btoa(JSON.stringify({k,t:g.tok,g:g.gist||'',u:g.user||''})):k}
function cqRecibe(txt){txt=(txt||'').trim();if(/^sk-ant-[\w-]{20,}$/.test(txt)){LS.set('cq.key',txt);return 'Clave guardada'}
  const m=/^agenda1:([A-Za-z0-9+/=]+)$/.exec(txt);if(!m)return null;try{const o=JSON.parse(atob(m[1]));if(o.k)LS.set('cq.key',o.k);if(o.t){LS.set('cq.gh',{tok:o.t,gist:o.g||undefined,user:o.u||undefined});if(typeof scSync==='function')setTimeout(()=>scSync(),300)}return o.t?'Clave y sincronización guardadas':'Clave guardada'}catch(e){return null}}
function cqShowQR(k){if(!k)return;const q=qrcode(0,'M');q.addData(cqPaquete(k));q.make();
  const d=cqOverlay('<b>'+(LS.get('cq.gh',null)?'Clave de la API y sincronización':'Clave de la API')+'</b><div class="cqqr">'+q.createSvgTag({cellSize:6,margin:4,scalable:true})+'</div><p>Escanéalo con el otro dispositivo. No hagas capturas de pantalla ni lo enseñes a nadie.</p><p class="cqqrt" id="cqqrt">Se cierra en 60 s</p>');
  let n=60;const t=setInterval(()=>{n--;const e=d.querySelector('#cqqrt');if(e)e.textContent='Se cierra en '+n+' s';if(n<=0)d.close()},1000);d.onclose=()=>clearInterval(t)}
async function cqScanQR(){let stream;const d=cqOverlay('<b>Escanear QR de la clave</b><video class="cqvid" playsinline muted></video><p id="cqscm">Apunta la cámara al QR que muestra el otro dispositivo.</p>');
  let stop=false;d.onclose=()=>{stop=true;if(stream)stream.getTracks().forEach(t=>t.stop())};
  try{stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:'environment'}});const v=d.querySelector('video');v.srcObject=stream;await v.play();
    let det;
    if('BarcodeDetector' in window){const bd=new BarcodeDetector({formats:['qr_code']});det=()=>bd.detect(v).catch(()=>[])}
    else{ // Safari (iPhone, iPad) no tiene BarcodeDetector: se lee el QR con jsQR
      if(!window.jsQR)await new Promise((ok,ko)=>{const sc=document.createElement('script');sc.src='lib/jsQR.min.js';sc.onload=ok;sc.onerror=()=>ko(new Error('no se pudo cargar el lector de QR'));document.head.appendChild(sc)});
      const cv=document.createElement('canvas'),cx=cv.getContext('2d',{willReadFrequently:true});
      det=async()=>{const w=v.videoWidth,h=v.videoHeight;if(!w||!h)return[];const k=Math.min(1,800/Math.max(w,h));cv.width=Math.round(w*k);cv.height=Math.round(h*k);cx.drawImage(v,0,0,cv.width,cv.height);
        const q=jsQR(cx.getImageData(0,0,cv.width,cv.height).data,cv.width,cv.height,{inversionAttempts:'dontInvert'});return q?[{rawValue:q.data}]:[]}}
    while(!stop){const r=await det();let ok=null;for(const x of r){ok=cqRecibe(x.rawValue);if(ok)break}
      if(ok){d.close();toast(ok);renderCQS();return}
      if(r.length)d.querySelector('#cqscm').textContent='Ese QR no es una clave de la API de Claude.';
      await new Promise(z=>setTimeout(z,250))}
  }catch(e){const m=d.querySelector('#cqscm');if(m)m.textContent='No se pudo usar la cámara: '+(e.message||e)}}
