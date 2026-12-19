/* ---- Libros enlazados: índice de cada libro, botones legibles y flechas anterior/siguiente ----
   docs/<LIBRO>/nav.json (lo genera actualizador_agenda/navlibros.py):
     l: {destino: rótulo}  rótulos legibles para los enlaces que en el original eran imágenes
     t: [[destino, rótulo, [hijos…]], …]  índice del libro */
const LBN = new Map();
const LB_SIN = ['Comentarios', 'NotasSE', 'NotasSEbac', 'ElYo', 'Misal2026', 'MedOD', 'MAL', 'SCE', 'Valtorta', 'B16M'];
function lbTiene(doc){ return DOCS[doc] && DOCS[doc].nv && !LB_SIN.includes(doc) }
function lbNav(doc){
  if(!lbTiene(doc)) return Promise.resolve(null);
  if(!LBN.has(doc)) LBN.set(doc, fetch('docs/' + doc + '/nav.json?v=' + DOCS[doc].nv).then(r => r.ok ? r.json() : null).then(n => {
    if(!n) return null;
    // cada índice (el del libro y los secundarios, p. ej. Compendio y YouCat): lista plana con profundidad y padre
    const prep = A => { const F = [], P = new Map(); A.R = [];
      (function rec(ts, d, par, sib){ ts.forEach((t, i) => { const e = {o: t[0], l: t[1], d, par, i, sib, k: [], nu: t[3]}; F.push(e); sib.push(e); if(!P.has(t[0]) || P.get(t[0]).d > d) P.set(t[0], e); rec(t[2], d + 1, e, e.k) }) })(A.t, 0, null, A.R);
      F.sort((a, b) => a.o - b.o || a.d - b.d); A.F = F; A.P = P; return A };
    prep(n); n.id = ''; (n.sub || []).forEach(prep);
    return n;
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
function lbNom(x){ return /^\d{4}$/.test(x.l) && x.par ? x.par.l + ' ' + x.l : x.l }
function lbEnRango(n, o){ return !n.r || n.r.some(([a, b]) => o >= a && o < b) }
/* hermano anterior/siguiente en el índice; al llegar al borde, el primo (último o primer hijo del hermano del padre) */
function lbSalta(e, dir){
  const j = e.i + dir;
  if(j >= 0 && j < e.sib.length) return e.sib[j];
  if(!e.par) return null;
  let p = lbSalta(e.par, dir); if(!p) return null;
  while(p.d < e.d && p.k.length) p = dir < 0 ? p.k[p.k.length - 1] : p.k[0];
  return p;
}
/* índice que corresponde a la posición o (el del libro, o el del Compendio, YouCat…) */
function lbArbol(n, o){ return (n.sub || []).find(a => lbEnRango(a, o)) || (lbEnRango(n, o) ? n : null) }
function lbIxH(doc, A){ return '#/ix/' + doc + (A && A.id ? '/' + A.id : '') }
function lbVecinos(n, e){
  if(!e) return {sig: n.R[0]};
  return {ant: lbSalta(e, -1), sig: lbSalta(e, 1)};
}
async function lbDoc(doc, k){
  const hix = $('#hix'); if(hix) hix.style.display = 'none';
  if(!lbTiene(doc)) return;
  const hs = location.hash, n = await lbNav(doc);
  if(!n || location.hash !== hs) return;
  { const m = /^#\/d\/[^/]+\/(\d+)$/.exec(hs); if(m && n.ir && m[1] in n.ir){ location.replace('#/ix/' + doc + (n.ir[m[1]] ? '/' + n.ir[m[1]] : '')); return } }
  const dx = $('#dx'); if(!dx) return;
  // Misal: la fecha de cada día, encima de su título
  if(n.f) for(const q of dx.querySelectorAll('p[id^="o"]')){
    const d = n.f[q.id.slice(1)]; if(!d) continue;
    const f = new Date(d[0] + 'T12:00:00'), div = document.createElement('div'); div.className = 'lbfecha' + (d[2] ? ' sol' : '');
    div.innerHTML = `<b>${f.toLocaleDateString('es-ES', {weekday: 'long'})}</b> ${f.toLocaleDateString('es-ES', {day: 'numeric', month: 'long', year: 'numeric'})}`;
    q.before(div);
  }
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
    const A0 = lbArbol(n, pos) || n, aqui = lbEn(A0, pos), sec = aqui ? aqui.o : -1;
    const vis = new Set(); const items = [];
    for(const q of grupo) for(const a of q.querySelectorAll('a.img')){
      const m = /#\/d\/([^/]+)\/(\d+)/.exec(a.getAttribute('href') || ''); if(!m) continue;
      const dd = m[1], o = +m[2], key = dd + '/' + o;
      if(vis.has(key)) continue; vis.add(key);
      let lab = dd === doc ? n.l[o] : null;
      if(!lab && dd !== doc && DOCS[dd]) lab = dTitle(dd);
      if(!lab) lab = a.textContent.trim();
      let cls = '', pre = '', post = '';
      if(dd === doc && o === 0){ lab = 'Inicio'; pre = '⌂ ' }
      else if(dd === doc && n.f && n.f[o]){
        const f = new Date(n.f[o][0] + 'T12:00:00'), act = n.f[ultSec];
        lab = f.toLocaleDateString('es-ES', {weekday: 'short', day: 'numeric', month: 'short'}).replace(/\./g, '');
        if(act){ if(n.f[o][0] < act[0]) pre = '‹ '; else if(n.f[o][0] > act[0]) post = ' ›' }
      }
      else if(dd === doc && n.ir && String(o) in n.ir){ lab = '📅 ' + (n.l[o] || 'Calendario') }
      else if(dd === doc && (o === sec || o === ultSec)) cls = ' cur';
      else if(dd === doc && aqui){
        const t = A0.P.get(o);
        if(t && t.par === aqui.par && t.d === aqui.d){ if(o < sec) pre = '‹ '; else post = ' ›' }
        else if(!t && o < sec) pre = '‹ ';
      }
      items.push({h: a.getAttribute('href'), lab, cls, pre, post});
    }
    if(items.filter(x => x.pre === '‹ ' || x.post).length > 2) items.forEach(x => { if(x.pre === '‹ ') x.pre = ''; x.post = '' });
    if(doc === 'CatenaAurea' && items.length === 1 && !items[0].cls && items[0].lab !== 'Inicio') items[0].pre = '‹ ';
    const dias = items.filter(x => lbCorto(x.lab).dia).length >= 3;
    const div = document.createElement('div'); div.className = 'lbbar';
    div.innerHTML = items.map(x => {
      const c = lbCorto(x.lab);
      if(dias && c.dia) return `<a class="lbc lbd${x.cls}" href="${x.h}" title="${esc(x.lab)}">${c.dia}</a>`;
      if(x.lab.length === 1) return `<a class="lbc lbd${x.cls}" href="${x.h}">${esc(x.lab)}</a>`;
      return `<a class="lbc${x.cls}" href="${x.h}" title="${esc(x.lab)}">${esc(x.pre)}${esc(c.t || x.lab)}${esc(x.post)}</a>`;
    }).join('');
    p.textContent = ''; p.classList.add('lbp'); p.append(div); grupo.slice(1).forEach(q => q.classList.add('lbhid'));
    i = j;
  }
  // enlaces-imagen sueltos dentro del texto: su nombre legible
  for(const a of dx.querySelectorAll('a.img')){
    const m = /#\/d\/([^/]+)\/(\d+)/.exec(a.getAttribute('href') || ''); if(!m) continue;
    const lab = m[1] === doc ? (+m[2] === 0 ? '⌂ Inicio' : n.l[m[2]]) : (DOCS[m[1]] ? dTitle(m[1]) : null);
    if(lab){ a.textContent = lab + (doc === 'CatenaAurea' && m[1] === doc ? ' ›' : ''); a.title = lab }
  }
  // 2) barra inferior: anterior · índice · siguiente
  if(n.F.length < 2) return;
  const top = () => { const h = (document.querySelector('header') || {}).offsetHeight || 56; let o = 0; for(const q of dx.querySelectorAll('p[data-o], p[id^="o"]')){ const r = q.getBoundingClientRect(); if(!r.height && !q.classList.contains('lbp')) continue; if(r.top <= h + 90) o = +(q.dataset.o || q.id.slice(1)); else break } return o };
  let last = null;
  const pinta = () => {
    if(location.hash !== hs && !location.hash.startsWith('#/dp/' + doc + '/')) return;
    const pos = top(), A = lbArbol(n, pos);
    if(!A){ if(last !== 'fuera'){ last = 'fuera'; bar(`<span class="btn lbnv ant" disabled></span><a class="btn lbix" href="#/ix/${doc}" title="Índice">☰</a><span class="btn lbnv sig" disabled></span>`); hix.onclick = () => { location.hash = '#/ix/' + doc } } return }
    const e = lbEn(A, pos); if(e === last && $('#bar').innerHTML) return; last = e;
    const ixh = n.f && e && n.f[e.o] ? '#/ix/' + doc + '/' + n.f[e.o][0].slice(0, 7) : lbIxH(doc, A);
    if(hix) hix.onclick = () => { location.hash = ixh };
    if(e){ const u = LS.get('lbu', {}); u[doc + (A.id ? ':' + A.id : '')] = {o: e.o, l: lbNom(e)}; LS.set('lbu', u) }
    const v = lbVecinos(A, e), btn = (x, flecha, cls) => x ? `<a class="btn lbnv ${cls}" href="#/d/${doc}/${x.o}" title="${esc(lbNom(x))}"><span class="lbar">${flecha}</span><small>${esc(lbNom(x))}</small></a>` : `<span class="btn lbnv ${cls}" disabled></span>`;
    bar(btn(v.ant, '‹', 'ant') + `<a class="btn lbix" href="${ixh}" title="Índice">☰</a>` + btn(v.sig, '›', 'sig'));
  };
  pinta();
  let tm = 0; window.onscroll = () => { if(!tm) tm = setTimeout(() => { tm = 0; pinta() }, 150) };
}
/* pantalla de índice de un libro: #/ix/LIBRO */
const LB_IC = [['angelus','🔔'],['regina','🔔'],['catequesis','📖'],['discurso','🎤'],['homilia','⛪'],['mensaje','✉️'],['carta','✉️'],['enciclica','📜'],['escrito','📜'],['tema','🏷️'],['ultimo','🆕'],['joven','🙋'],['sacerdote','✝️'],['liturgia','🕯️'],['oracion','🙏'],['santa marta','🏠'],['varios','🗂️']];
function lbIcono(l){ const x = l.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); const m = LB_IC.find(([k]) => x.includes(k)); return m ? m[1] : '📁' }
async function renderIX(doc, sid){
  const M = $('#main'); if(!DOCS[doc]) return notFound();
  setHead(dTitle(doc), '#/docs', 'doc');
  M.innerHTML = '<p class="mut" style="text-align:center">Cargando…</p>';
  const hs = location.hash, n = await lbNav(doc); if(location.hash !== hs) return;
  if(!n || !n.t.length){ location.replace('#/dp/' + doc + '/0'); return }
  if(n.f) return lbMisalIX(doc, sid, n);
  const A = sid && (n.sub || []).find(a => a.id === sid) || n;
  if(A !== n) setHead(A.title, '#/ix/' + doc, 'doc');
  const ul = LS.get('lbu', {})[doc + (A.id ? ':' + A.id : '')];
  const href = o => `#/d/${doc}/${o}`;
  const pills = nu => nu && nu.some(Boolean) ? `<span class="ixn">${nu.map((x, i) => x ? `<a class="ixp c${i}" href="${href(x[1])}" title="${esc((n.n || [])[i] || '')} ${x[0]}">${x[0]}</a>` : `<span class="ixp c${i} vac"></span>`).join('')}</span>` : '';
  const esAnios = h => h.length >= 2 && h.every(x => /^\d{4}$/.test(x[1]));
  const nodo = (t, d) => {
    const [o, l, h, nu] = t;
    if(d === 0 && esAnios(h)) return `<details class="ixtipo"><summary><span class="ixic">${lbIcono(l)}</span><span class="ixtl">${esc(l)}<small>${h[0][1]}–${h[h.length - 1][1]}</small></span></summary><div class="ixyrs">${h.map((y, i) => `<button class="ixy" data-i="${i}">${y[1]}</button>`).join('')}</div><div class="ixmes"></div></details>`;
    if(!h.length) return `<div class="ixi"><a href="${href(o)}">${esc(l)}</a>${pills(nu)}</div>`;
    return `<details class="ixg"${d === 0 && A.t.length <= 3 ? ' open' : ''}><summary><span>${esc(l)}${pills(nu)}</span><a class="ixgo" href="${href(o)}" title="Abrir">›</a></summary><div class="ixh">${h.map(x => nodo(x, d + 1)).join('')}</div></details>`;
  };
  const total = A.F.length;
  const otros = (A === n ? [] : [[0, dTitle(doc).replace(/ de la Iglesia Católica$/, ''), '']]).concat((n.x || []).filter(x => x[2] !== A.id || A === n && false));
  M.innerHTML = `<h2 class="t ixt">${esc(A === n ? dTitle(doc) : A.title)}</h2>
    <div class="row ixrow">${A === n ? `<a class="btn" href="#/dp/${doc}/0">📖 Portada</a>` : ''}${ul ? `<a class="btn" href="${href(ul.o)}">↻ Seguir: <small>${esc(ul.l)}</small></a>` : ''}<a class="btn" href="#/dsearch/${doc}">🔍 Buscar</a></div>
    ${otros.length ? `<div class="ixx">${otros.map(([o, l, id]) => `<a href="${id !== undefined ? lbIxH(doc, {id}) : href(o)}">${esc(l)}</a>`).join('')}</div>` : ''}
    ${total > 12 ? '<input id="ixq" class="si" type="search" placeholder="Buscar en el índice" autocomplete="off">' : ''}
    ${n.n ? `<div class="ixleg">Números: ${n.n.map((x, i) => `<span class="ixp c${i}">${esc(x)}</span>`).join(' ')}</div>` : ''}
    <div id="ixr" class="ixl"></div><div id="ixt" class="ixl">${A.t.map(t => nodo(t, 0)).join('')}</div>`;
  // años de un tipo (Ángelus, Catequesis…): al pulsar un año, sus meses
  M.querySelectorAll('.ixtipo').forEach((dt, ti) => {
    const t = A.t[[...M.querySelectorAll('#ixt > *')].indexOf(dt)], panel = dt.querySelector('.ixmes');
    dt.querySelectorAll('.ixy').forEach(b => b.onclick = () => {
      const y = t[2][+b.dataset.i], on = b.classList.contains('on');
      dt.querySelectorAll('.ixy').forEach(x => x.classList.remove('on'));
      if(on){ panel.innerHTML = ''; return }
      b.classList.add('on');
      panel.innerHTML = `<div class="ixmh">${esc(t[1])} ${y[1]}<a href="${href(y[0])}">Abrir ›</a></div>` + (y[2].length ? `<div class="ixms">${y[2].map(m => { const c = lbCorto(m[1]); return `<a href="${href(m[0])}" title="${esc(m[1])}">${esc(c.t || m[1])}</a>` }).join('')}</div>` : '');
    });
  });
  const q = $('#ixq');
  if(q){
    const nrm = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    const ruta = e => { const r = []; for(let p = e.par; p; p = p.par) r.unshift(p.l); return r.join(' › ') };
    let tm; q.oninput = () => { clearTimeout(tm); tm = setTimeout(() => {
      const v = nrm(q.value.trim()), r = $('#ixr'), t = $('#ixt');
      if(v.length < 2){ r.innerHTML = ''; t.style.display = ''; return }
      const ws = v.split(/\s+/), res = A.F.filter(e => { const s = nrm(e.l + ' ' + ruta(e) + (e.nu ? ' ' + e.nu.filter(Boolean).map(x => x[0]).join(' ') : '')); return ws.every(w => s.includes(w)) }).slice(0, 200);
      t.style.display = 'none';
      r.innerHTML = res.length ? res.map(e => `<div class="ixi"><a href="${href(e.o)}">${esc(e.l)}${e.par ? `<small>${esc(ruta(e))}</small>` : ''}</a>${pills(e.nu)}</div>`).join('') : '<p class="mut">Nada en el índice. Prueba con 🔍 Buscar (busca en todo el texto).</p>';
    }, 200) };
  }
}
/* Misal: calendario de cada mes */
const LB_TIEMPO = [[/adviento/i, 'mor'], [/cuaresma|ceniza/i, 'mor'], [/ramos|semana santa|jueves santo|viernes santo|s[áa]bado santo/i, 'roj'], [/pentecost/i, 'roj'], [/pascua/i, 'bla'], [/natividad|navidad|epifan|sagrada familia|madre de dios|bautismo del se/i, 'bla'], [/tiempo ordinario/i, 'ver']];
function lbMisalIX(doc, sid, n){
  const M = $('#main');
  if(!n.dias){ let t = 'ver'; n.dias = []; for(const m of n.t) for(const d of m[2]){ const f = n.f[d[0]]; const x = LB_TIEMPO.find(([re]) => re.test(f[1])); if(x) t = x[1]; n.dias.push({o: d[0], f: f[0], tit: f[1], sol: f[2], t}) } }
  const D = n.dias, hoy = new Date(), iso = x => x.getFullYear() + '-' + String(x.getMonth() + 1).padStart(2, '0') + '-' + String(x.getDate()).padStart(2, '0'), hoyS = iso(hoy);
  const meses = [...new Set(D.map(d => d.f.slice(0, 7)))];
  let mes = sid && meses.includes(sid) ? sid : (meses.includes(hoyS.slice(0, 7)) ? hoyS.slice(0, 7) : meses[0]);
  const NOM = ['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'];
  const dh = D.find(d => d.f === hoyS);
  const otros = (n.x || []).filter(x => !x[2]), ora = (n.x || []).filter(x => x[2]);
  const pinta = () => {
    const ds = D.filter(d => d.f.startsWith(mes)), [y, m] = mes.split('-').map(Number), i = meses.indexOf(mes);
    const hueco = (new Date(y, m - 1, 1).getDay() + 6) % 7;
    M.innerHTML = `<h2 class="t ixt">${esc(dTitle(doc))}</h2>
      ${dh ? `<a class="cont mshoy" href="#/d/${doc}/${dh.o}"><small>Hoy · ${new Date(dh.f + 'T12:00:00').toLocaleDateString('es-ES', {weekday: 'long', day: 'numeric', month: 'long'})}</small><b>${esc(dh.tit)}</b></a>` : ''}
      <div class="msnav"><button class="btn" id="msa" ${i ? '' : 'disabled'}>‹</button><b>${NOM[m - 1].replace(/^./, c => c.toUpperCase())} ${y}</b><button class="btn" id="mss" ${i < meses.length - 1 ? '' : 'disabled'}>›</button></div>
      <div class="msgrid">${['L','M','X','J','V','S','D'].map(x => `<span class="msh">${x}</span>`).join('')}${'<span></span>'.repeat(hueco)}${ds.map(d => `<a class="msd t-${d.t}${d.sol ? ' sol' : ''}${d.f === hoyS ? ' hoy' : ''}" href="#/d/${doc}/${d.o}" title="${esc(d.tit)}">${+d.f.slice(8)}</a>`).join('')}</div>
      <div class="msley"><span class="t-mor">Adviento · Cuaresma</span><span class="t-bla">Navidad · Pascua</span><span class="t-roj">Semana Santa · Pentecostés</span><span class="t-ver">T. ordinario</span></div>
      <div class="ixl msl">${ds.map(d => { const f = new Date(d.f + 'T12:00:00'); return `<a class="msi t-${d.t}${d.sol ? ' sol' : ''}${d.f === hoyS ? ' hoy' : ''}" href="#/d/${doc}/${d.o}"><span class="msn"><b>${f.getDate()}</b><small>${f.toLocaleDateString('es-ES', {weekday: 'short'}).replace('.', '')}</small></span><span>${esc(d.tit)}</span></a>` }).join('')}</div>
      ${otros.length ? `<h3 class="thm">Tiempos y santos</h3><div class="ixx">${otros.map(([o, l]) => `<a href="#/d/${doc}/${o}">${esc(l)}</a>`).join('')}</div>` : ''}
      ${ora.length ? `<h3 class="thm">Oraciones</h3><div class="ixx">${ora.map(([o, l]) => `<a href="#/d/${doc}/${o}">${esc(l)}</a>`).join('')}</div>` : ''}
      <div class="row ixrow"><a class="btn" href="#/dp/${doc}/0">📖 Portada</a><a class="btn" href="#/dsearch/${doc}">🔍 Buscar</a></div>`;
    const ir = j => { mes = meses[j]; history.replaceState(null, '', '#/ix/' + doc + '/' + mes); NAV[NAV.length - 1] = location.hash; pinta() };
    $('#msa').onclick = () => i && ir(i - 1); $('#mss').onclick = () => i < meses.length - 1 && ir(i + 1);
  };
  pinta();
}
/* recordar por dónde va el lector en cada libro (para «Seguir») */
window.addEventListener('hashchange', () => {
  const m = /^#\/d\/([^/]+)\/(\d+)/.exec(location.hash); if(!m || !lbTiene(m[1])) return;
  lbNav(m[1]).then(n => { if(!n) return; const A = lbArbol(n, +m[2]); if(!A) return; const e = lbEn(A, +m[2]); if(!e) return; const u = LS.get('lbu', {}); u[m[1] + (A.id ? ':' + A.id : '')] = {o: e.o, l: lbNom(e)}; LS.set('lbu', u) });
});
/* en la pantalla de Libros, cada libro abre su índice */
const _lbRenderDocs = renderDocs;
renderDocs = function(){ _lbRenderDocs.apply(this, arguments);
  document.querySelectorAll('#main a.btn[href^="#/dp/"]').forEach(a => { const m = /^#\/dp\/([^/]+)\/0$/.exec(a.getAttribute('href')); if(m && lbTiene(m[1]) && DOCS[m[1]].ni) a.setAttribute('href', '#/ix/' + m[1]) });
};
