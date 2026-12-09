"""Construye la tabla de pasajes (unidades sinópticas) y los índices versículo -> pasajes."""
import re, json, os, unicodedata
from citas import detectar, fmt, AB
from pasajes_def import P

def sin_tildes(s):
    s = unicodedata.normalize('NFD', s.lower())
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').replace('ñ', 'n')

def nverses(data_dir):
    """{libro: [nº versículos por capítulo]} para los 4 evangelios y Hechos (lo que haya)."""
    V = {}
    for b in range(46, 51):
        f = os.path.join(data_dir, 'b%d.json' % b)
        if not os.path.exists(f): continue
        d = json.load(open(f, encoding='utf-8'))
        V[b] = [max([int(x) for x in re.findall(r'data-v="(\d+)', c.get('h', ''))] or [0]) for c in d['ch']]
    return V

def versos(r, NV):
    """Conjunto de (b, c, v) de una cita."""
    b, c1, v1, c2, v2 = r
    out = set()
    nv = NV.get(b)
    for c in range(c1, c2 + 1):
        lo = v1 if c == c1 and v1 else 1
        if nv and c - 1 < len(nv): mx = nv[c - 1]
        else: mx = 60
        hi = v2 if c == c2 and v2 and v2 != 999 else mx
        hi = min(hi, mx) if nv else hi
        for v in range(lo, hi + 1): out.add((b, c, v))
    return out

def literal(pat):
    """Trozo de texto que tiene que aparecer sí o sí para que la regex case (para filtrar rápido)."""
    depth = 0; out = []; cur = ''
    i = 0
    while i < len(pat):
        ch = pat[i]
        if ch == '\\': out.append(cur); cur = ''; i += 2; continue
        if ch == '(':
            depth += 1; out.append(cur); cur = ''
        elif ch == ')':
            depth -= 1
            if i + 1 < len(pat) and pat[i + 1] in '?*': pass
        elif depth == 0 and ch == '|': return ''
        elif depth == 0 and (ch.isalpha() or ch == ' '): cur += ch
        elif depth == 0 and ch in '?*' and cur: cur = cur[:-1]; out.append(cur); cur = ''
        elif depth == 0: out.append(cur); cur = ''
        i += 1
    out.append(cur)
    best = max((x.strip() for x in out), key=len, default='')
    return best if len(best) >= 4 else ''

class R:
    __slots__ = ('lit', 'rx', 'pattern')
    def __init__(self, pat, tail=True):
        self.pattern = pat
        self.rx = re.compile(r'(?<![a-z])(?:' + pat + r')' + (r'(?![a-z])' if tail else ''))
        self.lit = literal(pat)
    def search(self, t):
        if self.lit and self.lit not in t: return None
        return self.rx.search(t)

def _re(lst):
    lst = [x.strip() for x in lst.split(';') if x.strip()]
    return [R(x) for x in lst], lst

def construir(data_dir, perico_biblia=None):
    NV = nverses(data_dir)
    U = []
    for (pid, tit, citas, alias, kw, kw2, at, grupo) in P:
        rs = [(r['b'], r['c1'], r['v1'], r['c2'], r['v2']) for r in detectar(citas)]
        assert rs, pid
        vs = set()
        for r in rs: vs |= versos(r, NV)
        atr = [(r['b'], r['c1'], r['v1'], r['c2'], r['v2']) for r in detectar(at)] if at else []
        U.append({'id': pid, 'titulo': tit, 'citas': [fmt(dict(zip('b c1 v1 c2 v2'.split(), r))) for r in rs], 'rangos': rs,
                  'alias': [a.strip() for a in alias.split(';') if a.strip()], 'kw': kw, 'kw2': kw2,
                  'at': [fmt(dict(zip('b c1 v1 c2 v2'.split(), r))) for r in atr], 'at_rangos': atr, 'grupo': grupo, 'vs': vs, 'origen': 'sinopsis'})
        U[-1]['n_alias'] = len(U[-1]['alias'])
    # perícopas de la Biblia de la app no cubiertas por la sinopsis
    if perico_biblia:
        cov = set()
        for u in U: cov |= u['vs']
        for p in perico_biblia:
            if p['b'] > 49: continue
            r = (p['b'], p['c1'], p['v1'], p['c2'], p['v2'])
            vs = versos(r, NV)
            if not vs: continue
            if len(vs & cov) / len(vs) >= 0.5: continue
            pid = '%s-%d-%d' % (AB[p['b']].lower(), p['c1'], p['v1'])
            t = re.sub(r'\s*\(.*?\)\s*$', '', p['t']).strip()
            t = t[:1] + t[1:].lower() if t.isupper() else t
            U.append({'id': pid, 'titulo': t, 'citas': [fmt(dict(zip('b c1 v1 c2 v2'.split(), r)))], 'rangos': [r], 'alias': [], 'kw': '', 'kw2': '',
                      'at': [], 'at_rangos': [], 'grupo': 'Otros pasajes', 'vs': vs, 'origen': 'biblia'})
    # títulos de la Biblia (CEE) como alias de cada unidad
    if perico_biblia:
        for u in U:
            for p in perico_biblia:
                r = (p['b'], p['c1'], p['v1'], p['c2'], p['v2'])
                vs = versos(r, NV)
                if vs and len(vs & u['vs']) / len(vs) >= 0.6:
                    t = re.sub(r'\s*\(.*?\)\s*$', '', p['t']).strip()
                    if t.isupper(): t = t[:1] + t[1:].lower()
                    if t != u['titulo'] and t not in u['alias']: u['alias'].append(t)
    for u in U:
        u['kw_re'], _ = _re(u['kw'])
        u['kw2_re'], u['kw2_l'] = _re(u['kw2'])
        # el título y los alias también sirven como claves fuertes (si son lo bastante específicos)
        for a in ([u['titulo']] + u['alias'][:u.get('n_alias', len(u['alias']))]) if u['origen'] == 'sinopsis' else []:
            a2 = sin_tildes(re.sub(r'[«»“”"\(\)¿?¡!:]', '', a)).strip()
            if len(a2) >= 14 and len(a2.split()) >= 3:
                u['kw_re'].append(R(re.escape(a2)))
    by_verse = {}
    for i, u in enumerate(U):
        for k in u['vs']: by_verse.setdefault(k, []).append(i)
    return U, by_verse, NV

def unidades_de_cita(r, U, by_verse, NV):
    """Pasajes que toca una cita, con un peso: 3 si la cita cae dentro del pasaje, menos si es muy amplia."""
    vs = versos(r, NV)
    if not vs: return []
    cnt = {}
    for k in vs:
        for i in by_verse.get(k, ()): cnt[i] = cnt.get(i, 0) + 1
    out = []
    for i, n in cnt.items():
        fr_cita = n / len(vs)              # parte de la cita que cae en el pasaje
        fr_uni = n / max(1, len(U[i]['vs']))  # parte del pasaje citada
        if fr_cita >= 0.5 or fr_uni >= 0.5: w = 3.0
        elif fr_cita >= 0.2 or fr_uni >= 0.25: w = 2.0
        else: w = 1.0
        out.append((i, w))
    return out

def perico_biblia(data_dir):
    """Títulos de perícopas (h3/h4) de los evangelios en la Biblia de la app, con su rango de versículos."""
    peri = []
    for b in (46, 47, 48, 49):
        f = os.path.join(data_dir, 'b%d.json' % b)
        if not os.path.exists(f): continue
        d = json.load(open(f, encoding='utf-8'))
        cur = None
        for ci, ch in enumerate(d['ch'], 1):
            for m in re.finditer(r'<h(\d)>(.*?)</h\d>|data-v="(\d+)"', ch['h']):
                if m.group(1):
                    cur = {'b': b, 't': re.sub('<[^>]+>', '', m.group(2)), 'c1': ci, 'v1': None, 'c2': ci, 'v2': None}
                    peri.append(cur)
                elif cur is not None:
                    v = int(m.group(3))
                    if cur['v1'] is None: cur['c1'] = ci; cur['v1'] = v
                    cur['c2'] = ci; cur['v2'] = v
    return [p for p in peri if p['v1'] is not None]
