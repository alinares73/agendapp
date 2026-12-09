"""Divide los párrafos extraídos en chunks y los etiqueta: citas, pasajes evangélicos, AT, categorías."""
import re
from citas import detectar, fmt, NT0
from pasajes import sin_tildes, unidades_de_cita, R

# ------------------------------------------------------------------ chunks
SENT = re.compile(r'(?<=[.!?»”])\s+(?=[«“¿¡(]?[A-ZÁÉÍÓÚÑ])')

def _split_long(t, maxl=2000, target=1100):
    if len(t) <= maxl: return [t]
    parts, cur = [], ''
    for s in SENT.split(t):
        if cur and len(cur) + len(s) > target:
            parts.append(cur); cur = s
        else:
            cur = (cur + ' ' + s) if cur else s
    if cur:
        if parts and len(cur) < 300: parts[-1] += ' ' + cur
        else: parts.append(cur)
    out = []
    for p in parts:  # frases larguísimas (OCR sin puntos)
        while len(p) > maxl * 1.5:
            k = p.rfind(' ', 0, target); k = k if k > 0 else target
            out.append(p[:k]); p = p[k:].strip()
        out.append(p)
    return out

PURE_REF = re.compile(r'^[\s(«]*(?:cf\.\s*)?[^\s].{0,60}$')

def es_ref_sola(t):
    """'Lc 10,25-37', 'Salmo 42', '(Mt 5,1-12)': línea que es solo una cita."""
    if len(t) > 70: return None
    rs = detectar(t)
    if not rs: return None
    rest = t
    for r in rs: rest = rest.replace(r['txt'], ' ')
    rest = re.sub(r'[\s()\[\].,;:«»\-–—cfyCf]+', '', rest)
    if len(rest) <= 3: return rs
    return None

def chunks(paras, minlen=380):
    out = []
    sub = None; buf = []; secc = None
    def flush():
        nonlocal buf
        if not buf: return
        t = ' '.join(p['t'] for p in buf)
        notas = [n for p in buf for n in p['notas']]
        pag = next((p['pag'] for p in buf if p['pag']), None)
        for piece in _split_long(t):
            out.append({'sec': list(secc or []), 'sub': sub, 't': piece, 'notas': notas if piece is not None else [], 'pag': pag})
            notas = []
        buf = []
    for p in paras:
        sec = tuple(p['sec'])
        if sec != secc:
            flush(); secc = sec; sub = None
        if p['h']:
            flush()
            sub = p['t'][:160]
            continue
        rs = es_ref_sola(p['t'])
        if rs:
            flush()
            out.append({'sec': list(secc or []), 'sub': sub, 't': p['t'], 'notas': [], 'pag': p['pag'], 'refline': 1})
            continue
        buf.append(p)
        if sum(len(x['t']) for x in buf) >= minlen: flush()
    flush()
    return out

# ------------------------------------------------------------------ categorías
CATS = {
 'historico': ('Contexto histórico y judío', r'judaismo;judio(s)? de (la|aquella) epoca;contexto (original )?judio;antiguos? judios?;judaismo antiguo;para los judios;~judios?;~judias?;boda judia;los rabinos;segun la costumbre;la ley de moises;~en israel;en (los )?tiempos? de jesus;~en (la|aquella) epoca;~costumbres?;~fariseos;saduceos;esenios;zelotes;qumran;rabin;rabinic;talmud;mishna;misna;targum;midras;flavio josefo;josefo;filon;~herodes;~pilato;~romanos;imperio romano;procurador;sanedrin;sumo sacerdote;templo de jerusalen;peregrin;pascua judia;fiesta judia;fiesta de (las tiendas|los tabernaculos|la dedicacion);arqueolog;historicamente;historicidad;historiador;datos historicos;contexto historico;geografi;~galilea;~judea;samaritanos?;denarios?;~calendario;cronolog;siglo i;primer siglo;~sinagoga;~escribas;~publicanos;levirato;pureza ritual;impureza;ley judia;tradicion judia;expectativa mesianica;esperanza mesianica;apocaliptica judia;caifas;~anas;~cesarea;diaspora;helenis'),
 'exegesis': ('Exégesis del texto', r'exeges;exeget;texto griego;en griego;griego;hebreo;arameo;la palabra griega;~el termino;literalmente;traducc;el evangelista;evangelistas;(mateo|marcos|lucas|juan) (subraya|presenta|narra|relata|describe|cuenta|anota|nos dice|refiere|recoge|omite|añade|introduce);sinoptic;~paralelo;redaccion;tradicion (sinoptica|evangelica|oral);~estructura;quiasmo;versiculos?;vv\\.;~el relato;~la narracion;~el pasaje;~la escena;~la parabola;cuarto evangelio;~evangelio de (juan|mateo|marcos|lucas);critica (historica|textual|literaria);historico-critic;genero literario;~alusion;~evoca;clave de lectura;~simbolismo;~simbolo;~inclusion;~composicion;~formula;~expresion'),
 'teologia': ('Teología y doctrina', r'cristolog;trinidad;trinitari;~hijo de dios;encarnacion;logos;redencion;~salvacion;~gracia;pecado original;escatolog;~revelacion;divinidad;filiacion;kenosis;misterio pascual;eclesiolog;soteriolog;~sacrificio;expiacion;mesianidad;dogma;~concilio;~teolog;credo;naturaleza (divina|humana);consustancial;preexistencia;sacerdocio de cristo;mediador;justificacion;resurreccion de la carne;~vida eterna;~reino de dios'),
 'at': ('Antiguo Testamento y tipología', r'antiguo testamento;~profetas?;profecia;moises;abrahan;~david;elias;eliseo;isaias;jeremias;ezequiel;exodo;sinai;prefigur;tipolog;figura de;~cumplimiento;~se cumple;se cumplio;para que se cumpliera;~las escrituras;~la escritura;tora;~salmos?;~israel;~alianza;patriarcas;el pueblo elegido;nuevo moises;nuevo templo;nuevo exodo'),
 'liturgia': ('Liturgia y sacramentos', r'liturgi;eucarist;la misa;santa misa;sacrament;~celebracion;ano liturgico;~adviento;~cuaresma;~tiempo de pascua;~navidad;~homilia;~culto;~altar;plegaria eucaristica;misal;rito;~comunion;bautismo cristiano;confesion;penitencia;orden sagrado;~sacerdote;~presbiter'),
 'padres': ('Padres y tradición', r'san agustin;~agustin;origenes;crisostomo;ambrosio;jeronimo;san gregorio;gregorio magno;ireneo;cirilo;basilio;efren;leon magno;beda;tomas de aquino;santo tomas;san bernardo;padres de la iglesia;patristic;~los padres;santos padres;ignacio de antioquia;justino;tertuliano;cipriano;hilario;maximo el confesor;nacianceno;gregorio de nisa;~catecismo;tradicion de la iglesia;~edad media;~medieval;teresa de jesus;juan de la cruz;francisco de asis'),
 'espiritual': ('Aplicación espiritual', r'~nuestra vida;~nuestro corazon;cada uno de nosotros;queridos hermanos;queridos amigos;pidamos;~debemos;~hemos de;~oracion;~rezar;~orar;~conversion;seguir a (jesus|cristo);~seguimiento;~imitar;~santidad;~contempl;~meditar;~confianza;abandono;~humildad;hoy (tambien|nosotros);tambien nosotros;nos invita;vida cristiana;~caridad;~amor de dios'),
}
CAT_RE = {k: [(0.5 if x.startswith('~') else 1.0, R(x.lstrip('~'), tail=False)) for x in v[1].split(';')] for k, v in CATS.items()}

def categorias(tn, n_at):
    sc = {}
    for k, rs in CAT_RE.items():
        n = sum(w for w, r in rs if r.search(tn))
        if k == 'at': n += 1.5 * min(n_at, 3)
        if n: sc[k] = n
    cats = [k for k, n in sorted(sc.items(), key=lambda x: -x[1]) if n >= 1.5]
    return cats[:3], {k: round(v, 1) for k, v in sc.items()}

# ------------------------------------------------------------------ etiquetado
def _kw_hits(u, tn):
    spans = []
    for r in u['kw_re']:
        m = r.search(tn)
        if m and not any(a < m.end() and m.start() < b for a, b, _ in spans):
            spans.append((m.start(), m.end(), m.group(0)))
    weak = [w for w, r in zip(u['kw2_l'], u['kw2_re']) if r.search(tn)]
    return [x[2] for x in spans], weak

def etiquetar(cks, U, BV, NV, ocr=False, defecto=None):
    # 1) citas y pasajes por chunk
    for c in cks:
        tn = sin_tildes(c['t'])
        c['_tn'] = tn
        refs = detectar(c['t'], ocr=ocr, defecto=defecto)
        nrefs = []
        for n in c['notas']:
            nrefs += detectar(n, ocr=ocr, defecto=defecto)
        R = [(r['b'], r['c1'], r['v1'], r['c2'], r['v2'], 't') for r in refs] + [(r['b'], r['c1'], r['v1'], r['c2'], r['v2'], 'n') for r in nrefs]
        # sin duplicados
        seen = set(); RR = []
        for r in R:
            if r[:5] in seen: continue
            seen.add(r[:5]); RR.append(r)
        c['refs'] = RR
        ud = {}; ncit = {}
        for r in RR:
            if r[0] < NT0 or r[0] > 50: continue
            for i, w in unidades_de_cita(r[:5], U, BV, NV):
                w = w if r[5] == 't' else w * 0.8
                if w >= 2: ncit[i] = ncit.get(i, 0) + 1
                if w > ud.get(i, (0, ''))[0]: ud[i] = (w, 'cita')
        nkw = {}
        for i, u in enumerate(U):
            if not u['kw_re'] and not u['kw2_re']: continue
            s, wk = _kw_hits(u, tn)
            if s:
                nkw[i] = len(s)
                w = 2.0 if len(s) >= 2 else (1.5 if max(len(x.split()) for x in s) >= 4 else 1.0)
                if w > ud.get(i, (0, ''))[0]: ud[i] = (w, 'clave')
            elif len(set(wk)) >= 3:
                if 0.8 > ud.get(i, (0, ''))[0]: ud[i] = (0.8, 'clave')
            c.setdefault('_weak', {})[i] = len(set(wk))
        # bonificaciones: varias citas del mismo pasaje, varias claves
        for i, (w, how) in list(ud.items()):
            b = 0.5 * min(3, max(0, ncit.get(i, 0) - 1)) + 0.3 * min(3, max(0, nkw.get(i, 0) - (1 if how == 'clave' else 0)))
            ud[i] = (round(w + b, 1), how)
        c['_ud'] = ud
    # 2) contexto de sección: títulos (sec + sub) y líneas que son solo una cita
    groups = {}
    for k, c in enumerate(cks):
        groups.setdefault((tuple(c['sec']), c['sub']), []).append(k)
    tit_cache = {}
    def units_of_title(t):
        if t in tit_cache: return tit_cache[t]
        res = {}
        for r in detectar(t, ocr=ocr, defecto=None):
            if NT0 <= r['b'] <= 50:
                for i, w in unidades_de_cita((r['b'], r['c1'], r['v1'], r['c2'], r['v2']), U, BV, NV):
                    if w >= 2: res[i] = max(res.get(i, 0), w)
        tn = sin_tildes(t)
        for i, u in enumerate(U):
            s, _ = _kw_hits(u, tn)
            if s: res[i] = max(res.get(i, 0), 2.5)
        tit_cache[t] = res
        return res
    for (sec, sub), idx in groups.items():
        ctx = {}
        for t in ([sec[-1]] if sec else []) + ([sub] if sub else []):
            for i, w in units_of_title(t).items(): ctx[i] = max(ctx.get(i, 0), w)
        # líneas-cita dentro del grupo (p. ej. «Lc 10,25-37» tras el texto bíblico)
        reflines = [k for k in idx if cks[k].get('refline')]
        for k in reflines:
            for r in cks[k]['refs']:
                if NT0 <= r[0] <= 50:
                    for i, w in unidades_de_cita(r[:5], U, BV, NV):
                        if w >= 2: ctx[i] = max(ctx.get(i, 0), 2.5)
            for k2 in idx:  # el texto bíblico va antes de su cita
                if k2 < k and not cks[k2].get('refline'): cks[k2]['tipo'] = 'biblia'
        # concentración: un pasaje citado explícitamente en buena parte del grupo
        if 3 <= len(idx) <= 80:
            cnt = {}
            for k in idx:
                for i, (w, how) in cks[k]['_ud'].items():
                    if how == 'cita' and w >= 2: cnt[i] = cnt.get(i, 0) + 1
            for i, n in cnt.items():
                if n >= 3 and n / len(idx) >= 0.25: ctx[i] = max(ctx.get(i, 0), 1.5)
        if not ctx: continue
        for k in idx:
            c = cks[k]
            for i, w in ctx.items():
                w2 = 1.2 if w >= 2.5 else 0.8
                if c.get('_weak', {}).get(i, 0) >= 1: w2 += 0.4
                cur = c['_ud'].get(i)
                if cur: c['_ud'][i] = (round(cur[0] + 0.5, 1), cur[1])
                else: c['_ud'][i] = (round(w2, 1), 'seccion')
    # 3) resultado
    for c in cks:
        at = [r for r in c['refs'] if r[0] < NT0]
        c['cats'], c['_sc'] = categorias(c['_tn'], len(at))
        c['pas'] = sorted([[U[i]['id'], w, how] for i, (w, how) in c['_ud'].items()], key=lambda x: -x[1])
        c['_rn'] = [list(r) for r in c['refs']]
        c['refs'] = [[fmt(dict(zip('b c1 v1 c2 v2'.split(), r[:5]))), r[5]] for r in c['refs']]
        for k in ('_tn', '_ud', '_weak'): c.pop(k, None)
    return cks

# ------------------------------------------------------------------ duplicados entre libros
def _frases(t):
    t = sin_tildes(t)
    out = set()
    for f in re.split(r'[.!?;:]\s+', t):
        f = re.sub(r'[^a-z]+', '', f)
        if len(f) >= 60: out.add(hash(f))
    return out

class Dedup:
    """Marca como duplicado el chunk cuyas frases ya aparecieron (≥70 %) en un chunk de un libro procesado antes."""
    def __init__(self):
        self.seen = {}
    def marcar(self, cks):
        nd = 0
        for c in cks:
            fs = _frases(c['t'])
            if len(fs) >= 2:
                hits = {}
                for h in fs:
                    o = self.seen.get(h)
                    if o: hits[o] = hits.get(o, 0) + 1
                if hits:
                    best, n = max(hits.items(), key=lambda x: x[1])
                    if n / len(fs) >= 0.7 and best.split('-')[0] != c['id'].split('-')[0]:
                        c['dup'] = best; nd += 1; continue
            for h in fs: self.seen.setdefault(h, c['id'])
        return nd
