/* ===================== Marcadores en libros (de momento: Oraciones) ===================== */
const MK_DOCS=['Oraciones'];
function mkList(){return LS.get('obm',[])}
function mkTitleOf(p){ // título de la oración: el párrafo anterior que es solo un título (mejor si va en letra grande)
  const isT=e=>e&&e.tagName==='P'&&e.children.length===1&&/^(B|STRONG)$/.test(e.firstElementChild.tagName)&&e.textContent.trim().length>=3&&e.textContent.trim()===e.firstElementChild.textContent.trim()&&!e.querySelector('a');
  const big=e=>/^H[1-6]$/.test(e.tagName)||(isT(e)&&[...e.querySelectorAll('span[style*="font-size"]')].some(x=>parseFloat(x.style.fontSize)>=1.1));
  let e=p,plain=null;for(let i=0;e&&i<600;i++){if(big(e))return e;if(!plain&&isT(e))plain=e;e=e.previousElementSibling}return plain}
function mkTopPar(){const ps=document.querySelectorAll('#dx p[data-o]');for(const p of ps){const r=p.getBoundingClientRect();if(r.bottom>80&&p.textContent.trim())return p}return null}
function mkCur(doc){const p=mkTopPar();if(!p)return null;const h=mkTitleOf(p)||p;return{d:doc,o:+(h.dataset.o||p.dataset.o),t:(h.textContent.trim()||p.textContent.trim()).replace(/\s+/g,' ').slice(0,90)}}
function mkIsOn(c){return c&&mkList().some(x=>x.d===c.d&&x.o===c.o)}
let mkTimer=null;
function mkRefresh(doc){const b=$('#hobm');if(!b)return;const on=mkIsOn(mkCur(doc));b.textContent=on?'★':'☆';b.classList.toggle('on',on);b.title=on?'Quitar el marcador de esta oración':'Marcar esta oración'}
function mkDoc(doc,k){const b=$('#hobm');if(!b)return;if(!MK_DOCS.includes(doc)){b.style.display='none';return}
  b.style.display='';b.onclick=()=>{const c=mkCur(doc);if(!c)return;let L=mkList();const i=L.findIndex(x=>x.d===c.d&&x.o===c.o);
    if(i>=0){L.splice(i,1);toast('Marcador quitado')}else{L.unshift(Object.assign(c,{f:Date.now()}));toast('★ '+c.t)}LS.set('obm',L);mkRefresh(doc)};
  window.onscroll=()=>{clearTimeout(mkTimer);mkTimer=setTimeout(()=>{if(location.hash.startsWith('#/d/'+doc)||location.hash.startsWith('#/dp/'+doc))mkRefresh(doc)},150)};
  setTimeout(()=>mkRefresh(doc),300);
  if(k===0){const L=mkList().filter(x=>x.d===doc);const dx=$('#dx');if(dx)dx.insertAdjacentHTML('afterbegin',mkBox(L,doc))}}
function mkBox(L,doc){return `<div class="mkbox"><b>★ Mis oraciones marcadas</b>${L.length?L.map(x=>`<a href="#/d/${x.d}/${x.o}">${esc(x.t)}</a>`).join(''):'<span class="mut">Aún no hay ninguna. Mientras lees una oración, pulsa ☆ arriba a la derecha.</span>'}${L.length?`<a class="mkall" href="#/obm">Ordenar o quitar…</a>`:''}</div>`}
function renderMK(){setHead('Mis oraciones marcadas','#/docs','doc');const M=$('#main');const L=mkList();
  M.innerHTML='<h2 class="t">★ Mis oraciones marcadas</h2>'+(L.length?'<div class="mkl">'+L.map((x,i)=>`<div class="mki"><a href="#/d/${x.d}/${x.o}">${esc(x.t)}<small>${esc(dTitle(x.d))}</small></a><span><button class="btn" data-u="${i}" aria-label="Subir">↑</button><button class="btn" data-x="${i}" aria-label="Quitar">✕</button></span></div>`).join('')+'</div>':'<p class="mut">Aún no has marcado ninguna oración. Abre el libro Oraciones y, mientras lees una, pulsa ☆ arriba a la derecha.</p>')+'<div class="row"><a class="btn" href="#/dp/Oraciones/0">🙏 Abrir Oraciones</a></div>';
  M.querySelectorAll('[data-x]').forEach(b=>b.onclick=()=>{const L=mkList();L.splice(+b.dataset.x,1);LS.set('obm',L);renderMK()});
  M.querySelectorAll('[data-u]').forEach(b=>b.onclick=()=>{const i=+b.dataset.u;if(!i)return;const L=mkList();[L[i-1],L[i]]=[L[i],L[i-1]];LS.set('obm',L);renderMK()})}
{const _rd=renderDocs;renderDocs=function(){_rd();
  // los Padres con libro propio (Agustín, Cirilo, Crisóstomo, Orígenes, Andrés de Creta) se abren desde «Padres de la Iglesia»
  // libros sin botón propio (siguen abriéndose desde sus enlaces): los Padres con libro aparte (desde «Padres de la Iglesia»),
  // el Misal 2026, las Notas de la Sagrada Escritura y los Comentarios (desde la Biblia y la portada)
  ['PAgustin','PCirilo','PCrisostomo','POrigenes','PCreta','Misal2026','NotasSE','NotasSEbac','Comentarios'].forEach(d=>{const a=$('#main').querySelector('.grid a[href="#/dp/'+d+'/0"]');if(a)a.remove()});
  if(!DOCS.Oraciones)return;const n=mkList().length;
  $('#main').querySelector('h2.t').insertAdjacentHTML('afterend',`<div class="row mkrow"><a class="btn" href="#/dp/Oraciones/0">🙏 Oraciones</a><a class="btn" href="#/obm">★ Marcadas${n?' ('+n+')':''}</a></div>`)}}
