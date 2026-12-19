"""Navegación de los libros enlazados: rótulos de los enlaces-imagen e índice de cada libro.

En los .pdb de Almudi muchos enlaces eran imágenes (botones de años, meses, partes…); al convertirlos
quedan como enlaces con las primeras letras del destino («Benedicto XVI Ca»). Aquí se calcula para cada
destino un rótulo legible y se construye el índice del libro siguiendo esos botones desde el principio.
Escribe docs/<libro>/nav.json: {"l": {destino: rótulo}, "t": [[destino, rótulo, [hijos…]], …]}.
"""
import os, re, json, glob, bisect, html, hashlib

PR = re.compile(r'<(p|h\d)([^>]*)>(.*?)</\1>', re.S)
A_ANY = re.compile(r'<a href="#/d/([^/"]+)/(\d+)"( class="img")?>(.*?)</a>', re.S)
SEP = re.compile(r'[\s•·|,;:\-–—/()\[\]]+')
MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre setiembre octubre noviembre diciembre'.split()

def txt(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()

def norm(s):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn').strip(' .:')

class Libro:
    def __init__(self, d, doc, titulo=''):
        self.doc = doc; P = []
        fs = sorted(glob.glob(os.path.join(d, '*.html')), key=lambda f: int(os.path.basename(f).split('.')[0]))
        for f in fs:
            s = open(f, encoding='utf-8').read()
            for m in PR.finditer(s):
                o = re.search(r'data-o="(\d+)"', m.group(2))
                if o: P.append((int(o.group(1)), m.group(2), m.group(3)))
        P.sort(key=lambda x: x[0])
        self.P = P; self.O = [p[0] for p in P]
        self.T = [txt(p[2]) for p in P]
        tits = {norm(titulo)} if titulo else set()
        for k in range(min(8, len(P))):
            if self.head(k): tits.add(norm(self.T[k])); break
        self.tits = {t for t in tits if t}

    def links(self, k):
        return [(d, int(o), bool(img), txt(t)) for d, o, img, t in A_ANY.findall(self.P[k][2])]
    def resto(self, k):
        return SEP.sub('', txt(re.sub(r'<a [^>]*>.*?</a>', '', self.P[k][2], flags=re.S)))
    def is_nav(self, k):
        h = self.P[k][2]
        if '<a ' not in h: return False
        r = self.resto(k)
        return len(r) <= 2 or (h.count('<a ') >= 2 and len(r) <= 24)
    def is_entrada(self, k):
        """Línea de un índice: «22  La Cátedra de San Pedro (Salmo 144)» (un enlace que es casi todo el texto)."""
        L = self.links(k)
        if len(L) != 1 or L[0][0] != self.doc or L[0][2]: return False
        return len(L[0][3]) >= 0.5 * len(self.T[k]) and re.search(r'[^\W\d_]{3}', L[0][3]) is not None
    def is_switch(self, k):
        """Menú con el elemento actual sin enlace («Ángelus • Catequesis • Discursos», «1 2 Cap. 3 4»)."""
        return self.P[k][2].count('<a ') >= 2 and 2 < len(self.resto(k)) <= 24
    def is_imgbar(self, k):
        return self.is_nav(k) and all(l[2] for l in self.links(k)) and self.links(k)
    def head(self, k):
        a, h, t = self.P[k][1], self.P[k][2], self.T[k]
        if not t or len(t) > 140 or self.is_nav(k): return False
        if 'font-size' in h or 'text-align:center' in a: return True
        hb = re.sub(r'<(b|strong)>(.*?)</\1>', '', h, flags=re.S)
        return h.strip().startswith(('<b', '<strong')) and not txt(hb)

    def is_menu(self, k):
        partes = [x.strip() for x in re.split(r'[•·|]', self.T[k])]
        return len(partes) >= 3 and all(0 < len(x) <= 28 for x in partes)

    def rango(self, k):
        """«primero – último» de un párrafo-menú con muchos enlaces (índices alfabéticos)."""
        ls = [l[3] for l in self.links(k) if l[3]]
        if len(ls) >= 3 and sum(len(x) for x in ls) / len(ls) >= 5 and not any(x.isdigit() for x in ls[:3]):
            return f'{ls[0]} – {ls[-1]}'
        return None

    def rotulo(self, t, prof=30):
        if t == 0: return 'Inicio'
        j = bisect.bisect_left(self.O, t); got = []; skipped = 0
        for k in range(j, min(j + prof, len(self.P))):
            if not self.T[k] or re.fullmatch(r'[\d\s.,;:«»()\-–]*', self.T[k]): continue
            if self.is_nav(k):
                if got: break
                if skipped == 0 and not self.is_imgbar(k):
                    r = self.rango(k)
                    if r: return r
                skipped += 1; continue
            if self.is_menu(k): continue
            if self.head(k):
                if re.fullmatch(r'[\d\s.,;:«»()\-–]*', self.T[k]): continue
                n = norm(self.T[k])
                if n in self.tits or any(n == norm(g) for g in got): continue
                got.append(self.T[k])
                if len(got) >= 2: break
                continue
            if not got:
                c = txt(re.sub(r'<a [^>]*class="img">.*?</a>', '', self.P[k][2], flags=re.S)).strip(' -–—·•')
                if c: got.append(c[:70] + ('…' if len(c) > 70 else ''))
            break
        s = ' · '.join(got)
        return s[:110] or None

    def ixkids(self, t, lim=60):
        """Destinos (del mismo libro) de los botones y menús que hay al principio de la sección t.
        Se para al llegar a otra sección (párrafo con ancla) o al texto; omite las flechas anterior/siguiente."""
        j = bisect.bisect_left(self.O, t); out = []; seen = set(); body = 0
        k = j; fin = min(j + lim, len(self.P))
        while k < fin:
            if k > j and 'id="o' in self.P[k][1] and self.P[k][0] != t: break
            if self.is_imgbar(k):
                b = k
                while b < fin and self.is_imgbar(b) and not (b > k and 'id="o' in self.P[b][1]): b += 1
                L = [l for q in range(k, b) for l in self.links(q)]
                if not (len(L) <= 2 and any(l[1] < t for l in L)):
                    for d, o, img, lab in L:
                        if d == self.doc and o not in seen: seen.add(o); out.append((o, img, lab, False))
                k = b; continue
            if self.is_nav(k):
                sw = self.is_switch(k)
                for d, o, img, lab in self.links(k):
                    if d == self.doc and o not in seen: seen.add(o); out.append((o, img, lab, sw))
            elif self.is_entrada(k):
                d, o, img, lab = self.links(k)[0]
                if o not in seen: seen.add(o); out.append((o, img, lab, False))
            elif self.T[k] and not self.head(k):
                body += 1
                if body > 3: break
            k += 1
        return out

def construir(d, doc, titulo='', maxnodos=4000, maxprof=4):
    L = Libro(d, doc, titulo)
    if not L.P: return None
    lab = {}
    def rot(o, img, texto):
        if o not in lab:
            r = L.rotulo(o)
            lab[o] = r or texto
        return lab[o] if img or not texto or len(texto) < 3 else texto
    # rótulos de todos los enlaces-imagen del libro (también los que apuntan a otros libros se dejan como están)
    for k in range(len(L.P)):
        if 'class="img"' in L.P[k][2]:
            for dd, o, img, t in L.links(k):
                if img and dd == doc: rot(o, True, t)
    # índice: recorrido en anchura desde el principio del libro siguiendo los menús de cada sección
    raiz = [0, 'Inicio', []]; visto = {0}; cola = [(raiz, None, 0, 0)]; n = 0
    while cola and n < maxnodos:
        nodo, padre, t, prof = cola.pop(0)
        if prof >= maxprof: continue
        for o, img, texto, sw in L.ixkids(t):
            if o in visto or o == t: continue
            visto.add(o); n += 1
            dest, dprof = (padre, prof - 1) if (sw and padre is not None) else (nodo, prof)
            hijo = [o, rot(o, img, texto), []]; dest[2].append(hijo)
            cola.append((hijo, dest, o, dprof + 1))
    def ordena(n):
        n[2].sort(key=lambda x: x[0]); [ordena(h) for h in n[2]]
    def resuelve(n):
        # nodo que apunta a una línea de un índice interno: ir directamente al texto
        for h in n[2]:
            k = bisect.bisect_left(L.O, h[0])
            if k < len(L.P) and L.P[k][0] == h[0] and L.is_entrada(k): h[0] = L.links(k)[0][1]
            resuelve(h)
        vis = {}; nuevo = []
        for h in n[2]:
            if h[0] in vis: vis[h[0]][2].extend(h[2]); continue
            vis[h[0]] = h; nuevo.append(h)
        n[2] = nuevo
    ordena(raiz)
    resuelve(raiz)
    anyos(raiz[2])
    return {'l': {str(k): v for k, v in lab.items() if v}, 't': raiz[2]}

ANYO = re.compile(r'\b(1[89]\d\d|20\d\d)\b')
def anyos(nodos):
    """En listas como «Ángelus · Catequesis 2013 · Discursos · Homilías · Ángelus · Catequesis 2014…»
    añade el año a los rótulos que no lo llevan (el del vecino más próximo; en empate, el anterior)."""
    ys = [ANYO.search(n[1]) for n in nodos]
    if sum(1 for y in ys if y) >= 2 and any(not y for y in ys):
        for i, n in enumerate(nodos):
            if ys[i]: continue
            best = None
            for dist in range(1, 4):
                for j in (i - dist, i + dist):
                    if 0 <= j < len(nodos) and ys[j]: best = ys[j].group(1); break
                if best: break
            if best: n[1] = f'{n[1]} {best}'
    for n in nodos: anyos(n[2])

def hashes(app):
    res = {}
    for doc in os.listdir(os.path.join(app, 'docs')):
        p = os.path.join(app, 'docs', doc, 'nav.json')
        if os.path.exists(p): res[doc] = hashlib.md5(open(p, 'rb').read()).hexdigest()[:8]
    return res

def todos(app, cat_docs, solo=None):
    res = {}
    for doc in sorted(os.listdir(os.path.join(app, 'docs'))):
        d = os.path.join(app, 'docs', doc)
        if not os.path.isdir(d) or doc not in cat_docs or (solo and doc not in solo): continue
        nav = construir(d, doc, cat_docs[doc].get('title', ''))
        p = os.path.join(d, 'nav.json')
        if not nav or not (nav['t'] or nav['l']):
            if os.path.exists(p): os.remove(p)
            continue
        b = json.dumps(nav, ensure_ascii=False, separators=(',', ':'))
        p = os.path.join(d, 'nav.json')
        if not os.path.exists(p) or open(p, encoding='utf-8').read() != b:
            open(p, 'w', encoding='utf-8').write(b)
        res[doc] = hashlib.md5(b.encode()).hexdigest()[:8]
    return res

if __name__ == '__main__':
    import sys
    app = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    src = open(os.path.join(app, 'index.html'), encoding='utf-8').read()
    C = json.loads(re.search(r'const CAT=(\{.*?\});\n', src, re.S).group(1))
    r = todos(app, C['docs'], sys.argv[1:] or None); print(len(r), 'libros')
