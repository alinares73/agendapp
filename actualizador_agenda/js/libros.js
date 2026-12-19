/* ---- Libros enlazados: índice de cada libro, botones legibles y flechas anterior/siguiente ----
   docs/<LIBRO>/nav.json (lo genera actualizador_agenda/navlibros.py):
     l: {destino: rótulo}  rótulos legibles para los enlaces que en el original eran imágenes
     t: [[destino, rótulo, [hijos…]], …]  índice del libro */
const LBN = new Map();
const LB_SIN = ['Comentarios', 'NotasSE', 'NotasSEbac', 'ElYo', 'Misal', 'Misal2026', 'MedOD', 'MAL', 'SCE', 'Valtorta', 'B16M'];
function lbTiene(doc){ return DOCS[doc] && DOCS[doc].nv && !LB_SIN.includes(doc) }
function lbNav(doc){
  if(!lbTiene(doc)) return Promise.resolve(null);
  if(!LBN.has(doc)) LBN.set(doc, fetch('docs/' + doc + '/nav.json?v=' + DOCS[doc].nv).then(r => r.ok ? r.json() : null).then(n => {
    if(!n) return null;
    // lista plana (orden de lectura) con profundidad y padre
    const F = [], P = new Map();
    (function rec(ts, d, par){ for(const t of ts){ const e = {o: t[0], l: t[1], d, par, h: t[2]}; F.push(e); P.set(t[0], e); rec(t[2], d + 1, e) } })(n.t, 0, null);
    F.sort((a, b) => a.o - b.o || b.d - a.d);
    n.F = F; n.P = P; return n;
  }).catch(() => { LBN.delete(doc); return null }));
  return LBN.get(doc);
}
const LB_MES = ['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'];
const LB_DIA = {lunes: 'L', martes: 'M', 'miércoles': 'X', miercoles: 'X', jueves: 'J', viernes: 'V', 'sábado': 'S', sabado: 'S', domingo: 'D'};
function lbCorto(l){
  const m = /^(\S+)/.exec(l.toLowerCase()), w = m ? m[1].replace(/[.,:;]$/, '') : '';
  if(LB_DIA[w]) return {dia: LB_DIA[w]};
  if(LB_MES.includes(w) && l.length <= 16) return {t: l.charAt(0).toUpperCase() + l.slice(1, 3) + l.slice(w.length)};
  return {t: l};
}
/* nodo del índice en el que está la posición o (el más profundo que empiece antes) */
function lbEn(n, o){ let c = null; for(const e of n.F){ if(e.o <= o) c = e; else break } return c }
function lbVecinos(n, e){
  if(!e) return {sig: n.F.find(x => x.d === 0)};
  const L = n.F.filter(x => x.d === e.d), i = L.indexOf(e);
  return {ant: L[i - 1], sig: L[i + 1]};
}
async function lbDoc(doc, k){
  const hix = $('#hix'); if(hix) hix.style.display = 'none';
  if(!lbTiene(doc)) return;
  const hs = location.hash, n = await lbNav(doc);
  if(!n || location.hash !== hs) return;
  const dx = $('#dx'); if(!dx) return;
  if(n.t.length && hix){ hix.style.display = ''; hix.onclick = () => { location.hash = '#/ix/' + doc } }
  // 1) barras de botones-imagen → fila de botones con su nombre
  const ps = [...dx.querySelectorAll('p')];
  const esImg = p => { const a = [...p.querySelectorAll('a[href]')]; if(!a.length || !a.every(x => x.classList.contains('img'))) return false; let r = p.textContent; for(const x of a) r = r.replace(x.textContent, ''); return !r.replace(/[\s•·|]/g, '') };
  let i = 0, ultSec = null;
  while(i < ps.length){
    const p = ps[i];
    if(p.id && /^o\d+$/.test(p.id)) ultSec = +p.id.slice(1);
    if(!esImg(p)){ i++; continue }
    const grupo = [p]; let j = i + 1;
    while(j < ps.length && esImg(ps[j]) && !(ps[j].id && /^o\d+$/.test(ps[j].id))) grupo.push(ps[j++]);
    const pos = +p.dataset.o || ultSec || 0;
    const aqui = lbEn(n, pos), sec = aqui ? aqui.o : -1;
    const vis = new Set(); const items = [];
    for(const q of grupo) for(const a of q.querySelectorAll('a.img')){
      const m = /#\/d\/([^/]+)\/(\d+)/.exec(a.getAttribute('href') || ''); if(!m) continue;
      const dd = m[1], o = +m[2], key = dd + '/' + o;
      if(vis.has(key)) continue; vis.add(key);
      let lab = dd === doc ? n.l[o] : null;
      if(!lab && dd !== doc) lab = dTitle(dd);
      if(!lab) lab = a.textContent.trim();
      let cls = '', pre = '', post = '';
      if(dd === doc && o === 0){ lab = 'Inicio'; pre = '⌂ ' }
      else if(dd === doc && o === sec) cls = ' cur';
      else if(dd === doc && aqui){
        const t = n.P.get(o);
        if(t && t.par === aqui.par && t.d === aqui.d){ if(o < sec) pre = '‹ '; else post = ' ›' }
        else if(!t && o < sec) pre = '‹ ';
      }
      items.push({h: a.getAttribute('href'), lab, cls, pre, post});
    }
    if(doc === 'CatenaAurea' && items.length === 1 && !items[0].cls && items[0].lab !== 'Inicio') items[0].pre = '‹ ';
    const dias = items.filter(x => lbCorto(x.lab).dia).length >= 3;
    const div = document.createElement('div'); div.className = 'lbbar';
    div.innerHTML = items.map(x => {
      const c = lbCorto(x.lab);
      if(dias && c.dia) return `<a class="lbc lbd${x.cls}" href="${x.h}" title="${esc(x.lab)}">${c.dia}</a>`;
      return `<a class="lbc${x.cls}" href="${x.h}" title="${esc(x.lab)}">${esc(x.pre)}${esc(c.t)}${esc(x.post)}</a>`;
    }).join('');
    p.textContent = ''; p.classList.add('lbp'); p.append(div); grupo.slice(1).forEach(q => q.classList.add('lbhid'));
    i = j;
  }
  // enlaces-imagen sueltos dentro del texto: su nombre legible
  for(const a of dx.querySelectorAll('a.img')){
    const m = /#\/d\/([^/]+)\/(\d+)/.exec(a.getAttribute('href') || ''); if(!m) continue;
    const lab = m[1] === doc ? (+m[2] === 0 ? '⌂ Inicio' : n.l[m[2]]) : dTitle(m[1]);
    if(lab){ a.textContent = lab + (doc === 'CatenaAurea' && m[1] === doc ? ' ›' : ''); a.title = lab }
  }
  // 2) barra inferior: anterior · índice · siguiente
  if(n.F.length < 2) return;
  const top = () => { const h = (document.querySelector('header') || {}).offsetHeight || 56; let o = 0; for(const q of dx.querySelectorAll('p[data-o]')){ const r = q.getBoundingClientRect(); if(!r.height) continue; if(r.top <= h + 90) o = +q.dataset.o; else break } return o };
  let last = null;
  const pinta = () => {
    if(location.hash !== hs && !location.hash.startsWith('#/dp/' + doc + '/')) return;
    const e = lbEn(n, top()); if(e === last && $('#bar').innerHTML) return; last = e;
    if(e){ const u = LS.get('lbu', {}); u[doc] = {o: e.o, l: e.l}; LS.set('lbu', u) }
    const v = lbVecinos(n, e), btn = (x, flecha, cls) => x ? `<a class="btn lbnv ${cls}" href="#/d/${doc}/${x.o}" title="${esc(x.l)}"><span class="lbar">${flecha}</span><small>${esc(x.l)}</small></a>` : `<span class="btn lbnv ${cls}" disabled></span>`;
    bar(btn(v.ant, '‹', 'ant') + `<a class="btn lbix" href="#/ix/${doc}" title="Índice">☰</a>` + btn(v.sig, '›', 'sig'));
  };
  pinta();
  let tm = 0; window.onscroll = () => { if(!tm) tm = setTimeout(() => { tm = 0; pinta() }, 150) };
}
/* pantalla de índice de un libro: #/ix/LIBRO */
async function renderIX(doc){
  const M = $('#main'); if(!DOCS[doc]) return notFound();
  setHead(dTitle(doc), '#/docs', 'doc');
  M.innerHTML = '<p class="mut" style="text-align:center">Cargando…</p>';
  const hs = location.hash, n = await lbNav(doc); if(location.hash !== hs) return;
  if(!n || !n.t.length){ location.replace('#/dp/' + doc + '/0'); return }
  const ul = LS.get('lbu', {})[doc];
  const nodo = (t, d) => {
    const [o, l, h] = t;
    if(!h.length) return `<a class="ixi" href="#/d/${doc}/${o}">${esc(l)}</a>`;
    return `<details class="ixg"${d === 0 && n.t.length <= 3 ? ' open' : ''}><summary><span>${esc(l)}</span><a class="ixgo" href="#/d/${doc}/${o}" title="Abrir">›</a></summary><div class="ixh">${h.map(x => nodo(x, d + 1)).join('')}</div></details>`;
  };
  const total = n.F.length;
  M.innerHTML = `<h2 class="t ixt">${esc(dTitle(doc))}</h2>
    <div class="row ixrow"><a class="btn" href="#/dp/${doc}/0">📖 Portada</a>${ul ? `<a class="btn" href="#/d/${doc}/${ul.o}">↻ Seguir: <small>${esc(ul.l)}</small></a>` : ''}<a class="btn" href="#/dsearch/${doc}">🔍 Buscar</a></div>
    ${total > 12 ? '<input id="ixq" class="si" type="search" placeholder="Buscar en el índice" autocomplete="off">' : ''}
    <div id="ixr" class="ixl"></div><div id="ixt" class="ixl">${n.t.map(t => nodo(t, 0)).join('')}</div>`;
  const q = $('#ixq');
  if(q){
    const nrm = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    let tm; q.oninput = () => { clearTimeout(tm); tm = setTimeout(() => {
      const v = nrm(q.value.trim()), r = $('#ixr'), t = $('#ixt');
      if(v.length < 2){ r.innerHTML = ''; t.style.display = ''; return }
      const ws = v.split(/\s+/), res = n.F.filter(e => { const s = nrm(e.l + ' ' + (e.par ? e.par.l : '')); return ws.every(w => s.includes(w)) }).slice(0, 200);
      t.style.display = 'none';
      r.innerHTML = res.length ? res.map(e => `<a class="ixi" href="#/d/${doc}/${e.o}">${esc(e.l)}${e.par ? `<small>${esc(e.par.l)}</small>` : ''}</a>`).join('') : '<p class="mut">Nada en el índice. Prueba con 🔍 Buscar (busca en todo el texto).</p>';
    }, 200) };
  }
}
/* recordar por dónde va el lector en cada libro (para «Seguir») */
window.addEventListener('hashchange', () => {
  const m = /^#\/d\/([^/]+)\/(\d+)/.exec(location.hash); if(!m || !lbTiene(m[1])) return;
  lbNav(m[1]).then(n => { if(!n) return; const e = lbEn(n, +m[2]); if(!e) return; const u = LS.get('lbu', {}); u[m[1]] = {o: e.o, l: e.l}; LS.set('lbu', u) });
});
/* en la pantalla de Libros, cada libro abre su índice */
const _lbRenderDocs = renderDocs;
renderDocs = function(){ _lbRenderDocs.apply(this, arguments);
  document.querySelectorAll('#main a.btn[href^="#/dp/"]').forEach(a => { const m = /^#\/dp\/([^/]+)\/0$/.exec(a.getAttribute('href')); if(m && lbTiene(m[1]) && DOCS[m[1]].ni) a.setAttribute('href', '#/ix/' + m[1]) });
};
