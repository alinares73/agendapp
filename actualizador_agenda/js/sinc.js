/* ---------- Consultas archivadas: sincronización entre dispositivos con un gist secreto de GitHub ----------
   El token (permiso solo «gist») se guarda en este dispositivo y solo se envía a api.github.com.
   En el gist: agenda-consultas-001.json, -002…  (listas de consultas, < 900 KB cada una)
               agenda-borradas.json               ({id: fecha de borrado})                                   */
const SC_DESC = 'Agenda · consultas archivadas (no borrar)', SC_MAX = 900000;
function scCfg(){ return LS.get('cq.gh', null) }
function scDel(){ return LS.get('cq.del', {}) }
let SC_EST = LS.get('cq.ghest', ''), SC_RUN = null, SC_TM = 0;
function scEstado(t){ SC_EST = t; LS.set('cq.ghest', t); const e = document.getElementById('scest'); if(e) e.textContent = t }
async function scApi(path, opt){
  const c = scCfg(); opt = opt || {};
  const r = await fetch('https://api.github.com' + path, Object.assign({}, opt, {headers: Object.assign({'Authorization': 'Bearer ' + c.tok, 'Accept': 'application/vnd.github+json'}, opt.body ? {'Content-Type': 'application/json'} : {})}));
  if(r.status === 401) throw new Error('GitHub no acepta el token (¿caducado o revocado?)');
  if(!r.ok) throw new Error('GitHub respondió ' + r.status);
  return r.status === 204 ? null : r.json();
}
async function scBuscaGist(){
  const c = scCfg(); if(c.gist) return c.gist;
  for(let p = 1; p <= 5; p++){
    const L = await scApi('/gists?per_page=100&page=' + p);
    const g = L.find(x => x.description === SC_DESC); if(g){ c.gist = g.id; LS.set('cq.gh', c); return g.id }
    if(L.length < 100) break;
  }
  const g = await scApi('/gists', {method: 'POST', body: JSON.stringify({description: SC_DESC, public: false, files: {'agenda-borradas.json': {content: '{}'}}})});
  c.gist = g.id; LS.set('cq.gh', c); return g.id;
}
async function scLeeFich(f){ if(!f.truncated) return f.content; const r = await fetch(f.raw_url); if(!r.ok) throw new Error('No se pudo leer ' + f.filename); return r.text() }
function scTiempo(x){ return x.u || Date.parse(x.f) || 0 }
async function scSync(silencio){
  if(!scCfg() || !scCfg().tok) return;
  if(SC_RUN) return SC_RUN;
  SC_RUN = (async () => {
    try{
      if(!silencio) scEstado('Sincronizando…');
      const id = await scBuscaGist();
      let g;
      try{ g = await scApi('/gists/' + id) }catch(e){ if(/404/.test(e.message)){ const c = scCfg(); delete c.gist; LS.set('cq.gh', c); g = await scApi('/gists/' + await scBuscaGist()) } else throw e }
      const files = g.files || {};
      // remoto
      const R = new Map(); let rdel = {};
      for(const [n, f] of Object.entries(files)){
        if(n === 'agenda-borradas.json') rdel = JSON.parse(await scLeeFich(f) || '{}');
        else if(/^agenda-consultas-\d+\.json$/.test(n)) for(const x of JSON.parse(await scLeeFich(f) || '[]')) if(!R.has(x.id) || scTiempo(x) > scTiempo(R.get(x.id))) R.set(x.id, x);
      }
      // juntar con lo de este dispositivo
      const del = Object.assign({}, rdel); for(const [k, v] of Object.entries(scDel())) if(!(del[k] >= v)) del[k] = v;
      const M = new Map(R);
      for(const x of cqArch()) if(!M.has(x.id) || scTiempo(x) > scTiempo(M.get(x.id))) M.set(x.id, x);
      const todas = [...M.values()].filter(x => !(del[x.id] >= scTiempo(x))).sort((a, b) => String(b.f).localeCompare(String(a.f)) || String(b.id).localeCompare(String(a.id)));
      LS.set('cq.arch', todas); LS.set('cq.del', del);
      if(CQcur && CQcur.arch && !todas.some(x => x.id === CQcur.id)){ delete CQcur.arch; LS.set('cq.cur', CQcur) }
      // escribir en el gist solo lo que cambia
      const nuevos = {}; let lote = [], tam = 2, k = 1;
      const cierra = () => { nuevos['agenda-consultas-' + String(k++).padStart(3, '0') + '.json'] = JSON.stringify(lote); lote = []; tam = 2 };
      for(const x of [...todas].reverse()){ const s = JSON.stringify(x).length + 1; if(lote.length && tam + s > SC_MAX) cierra(); lote.push(x); tam += s }
      if(lote.length) cierra();
      nuevos['agenda-borradas.json'] = JSON.stringify(del);
      const cambios = {};
      for(const [n, c] of Object.entries(nuevos)){ const f = files[n]; const ant = f ? (f.truncated ? null : f.content) : undefined; if(ant !== c) cambios[n] = {content: c} }
      for(const n of Object.keys(files)) if(/^agenda-consultas-\d+\.json$/.test(n) && !(n in nuevos)) cambios[n] = null;
      if(Object.keys(cambios).length) await scApi('/gists/' + g.id, {method: 'PATCH', body: JSON.stringify({files: cambios})});
      scEstado('✓ Sincronizado · ' + new Date().toLocaleString('es-ES', {day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'}) + ' · ' + todas.length + ' consultas');
      if(location.hash === '#/cqa') { const y = window.scrollY; renderCQA().then(() => window.scrollTo(0, y)) }
    }catch(e){ scEstado('✗ No se pudo sincronizar: ' + (e.message || e)) }
    finally{ SC_RUN = null }
  })();
  return SC_RUN;
}
function scPronto(){ clearTimeout(SC_TM); if(scCfg()) SC_TM = setTimeout(() => scSync(true), 1500) }
/* enganches: archivar, guardar y borrar marcan la fecha y sincronizan */
{
  const _strip = cqStrip; cqStrip = function(t){ const o = _strip(t); o.u = Date.now(); return o };
  const _arch = cqArchive; cqArchive = function(t){ _arch(t); scPronto() };
  const _save = cqSave; cqSave = function(){ _save(); if(CQcur && CQcur.arch) scPronto() };
  const _del = cqDelete; cqDelete = function(id){ const ok = _del(id); if(ok){ const d = scDel(); d[id] = Date.now(); LS.set('cq.del', d); scPronto() } return ok };
  const _lista = renderCQA; renderCQA = async function(id){
    await _lista(id);
    if(!id && location.hash === '#/cqa'){
      const M = $('#main'), p = document.createElement('p'); p.className = 'mut scbar';
      if(scCfg()){ p.innerHTML = `<span id="scest">${esc(SC_EST || '')}</span> <button class="btn" id="scya">⟳</button>`; M.querySelector('h2').after(p); $('#scya').onclick = () => scSync() }
      else { p.innerHTML = 'Solo en este dispositivo. <a href="#/cqs">Sincronizar con el móvil, la tableta…</a>'; M.querySelector('h2').after(p) }
    }
  };
  let ult = 0; const auto = () => { if(scCfg() && /^#\/cq/.test(location.hash) && Date.now() - ult > 60000){ ult = Date.now(); scSync(true) } };
  window.addEventListener('hashchange', auto); document.addEventListener('visibilitychange', () => { if(!document.hidden) auto() }); setTimeout(auto, 1500);
}
/* ajustes: conectar con GitHub */
function scAjustes(){
  const c = scCfg();
  return `<h3 class="thm">Consultas archivadas en todos tus dispositivos</h3>
  <div class="card cqset">${c ? `<p>✓ Conectado con GitHub${c.user ? ' como <b>' + esc(c.user) + '</b>' : ''}.</p><p class="mut" id="scest">${esc(SC_EST || '')}</p>
    <div class="row"><button class="btn" id="scya">⟳ Sincronizar ahora</button>${c.gist ? `<a class="btn" href="https://gist.github.com/${esc(c.gist)}" target="_blank" rel="noopener">Ver en GitHub</a>` : ''}</div>
    <button class="btn cqdel" id="scno">Desconectar este dispositivo</button>`
  : `<p class="mut">Las consultas archivadas se guardan en un <b>gist secreto</b> de tu cuenta de GitHub y aparecen en el PC, el móvil y la tableta.</p>
    <label>Token de GitHub (permiso «gist»)</label><div class="cqkrow"><input id="sctok" type="password" autocomplete="off" spellcheck="false" placeholder="ghp_…"><button class="btn" id="scok">Conectar</button></div>
    <ol class="cqhow"><li>Abre <a href="https://github.com/settings/tokens/new?scopes=gist&description=Agenda%20consultas" target="_blank" rel="noopener">este enlace de GitHub</a> (ya viene marcado solo el permiso <b>gist</b>).</li><li>En <b>Expiration</b> elige <b>No expiration</b> (o la fecha más larga).</li><li>Pulsa <b>Generate token</b>, copia el token (empieza por <code>ghp_</code>) y pégalo aquí.</li><li>En los demás dispositivos no hace falta repetirlo: usa «Mostrar QR» de arriba; el QR lleva la clave y el token.</li></ol>`}
  <p class="mut">El token se guarda solo en este dispositivo y se envía únicamente a GitHub; con él no se puede tocar nada de tu cuenta salvo los gists.</p></div>`;
}
function scBind(){
  if($('#scok')) $('#scok').onclick = async () => {
    const tok = $('#sctok').value.trim(); if(!tok) return;
    LS.set('cq.gh', {tok}); scEstado('Comprobando…');
    try{ const u = await scApi('/user'); const c = scCfg(); c.user = u.login; LS.set('cq.gh', c); renderCQS(); await scSync(); }
    catch(e){ LS.set('cq.gh', null); toast(e.message); renderCQS() }
  };
  if($('#scya')) $('#scya').onclick = () => scSync();
  if($('#scno')) $('#scno').onclick = () => { if(confirm('¿Desconectar este dispositivo de GitHub? Las consultas siguen guardadas aquí y en GitHub.')){ LS.set('cq.gh', null); scEstado(''); renderCQS() } };
}
{
  const _set = renderCQS; renderCQS = function(){ _set(); const M = $('#main'), d = document.createElement('div'); d.innerHTML = scAjustes(); const h = [...M.querySelectorAll('h3.thm')].find(x => /Cómo conseguir/.test(x.textContent)); M.insertBefore(d, h || null); scBind() };
}
