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
            ult = None
            for m in PR.finditer(s):
                o = re.search(r'data-o="(\d+)"', m.group(2)) or re.search(r'id="o(\d+)"', m.group(2))
                h = re.sub(r'<a class="img\s*" href="([^"]+)">', r'<a href="\1" class="img">', m.group(3))
                if o: ult = int(o.group(1)); P.append((ult, m.group(2), h))
                elif ult is not None and 'data-o' not in s[:2000]: P.append((ult, m.group(2), h))   # Misal: sin data-o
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

    def alterno(self, t, prof=40):
        """Rótulo por el contenido de la página: letra de un índice alfabético o primera entrada."""
        j = bisect.bisect_left(self.O, t)
        for k in range(j, min(j + prof, len(self.P))):
            if not self.T[k] or self.is_imgbar(k) or self.head(k) or self.T[k].startswith('Índice general'): continue
            ls = [l[3] for l in self.links(k) if l[3]]
            if not self.is_nav(k) or not ls: return None
            if len(ls) >= 2 and all(len(x) <= 4 for x in ls):
                ini = {x[0].upper() for x in ls}
                return ls[0][0].upper() if len(ini) == 1 and ls[0][0].isalpha() else None
            if any(x.isdigit() for x in ls[:2]): return None
            if len(ls) == 1 and len(ls[0]) <= 4: return ls[0][0].upper() if ls[0][0].isalpha() else None
            return f'{ls[0]} – {ls[-1]}' if len(ls) >= 2 else ls[0]
        return None

    def rotulo(self, t, prof=30):
        if t == 0: return 'Inicio'
        j = bisect.bisect_left(self.O, t); got = []; skipped = 0
        for k in range(j, min(j + prof, len(self.P))):
            if not self.T[k] or 'ÿ' in self.T[k] or re.fullmatch(r'[\d\s.,;:«»()\-–]*', self.T[k]): continue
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

MAYUS = ['Dios', 'Iglesia', 'Espíritu Santo', 'Jesucristo', 'Cristo', 'Jesús', 'Padre', 'Hijo', 'María', 'Señor', 'Poncio Pilato',
         'Virgen', 'Santísima Trinidad', 'Evangelio', 'Antiguo Testamento', 'Sagrada Escritura', 'Escrituras', 'Israel', 'Amén', 'Credo', 'Ley']
def frase(t):
    """«Art. 1: LA REVELACIÓN DE DIOS» → «Art. 1: La revelación de Dios»."""
    m = re.match(r'^((?:Art\.|Párrafo)\s*\d+:?\s*|C\.\s*\d+º:?\s*)?(.*)$', t)
    pre, cuerpo = m.group(1) or '', m.group(2)
    letras = [c for c in cuerpo if c.isalpha()]
    if not letras or sum(c.isupper() for c in letras) < 0.8 * len(letras): return t
    c = cuerpo.lower(); i = next(j for j, ch in enumerate(c) if ch.isalpha()); c = c[:i] + c[i].upper() + c[i + 1:]
    for w in MAYUS: c = re.sub(r'\b' + re.escape(w.lower()) + r'\b', w, c)
    c = c.replace('espiritu santo', 'Espíritu Santo').replace(' unico ', ' único ')
    return pre + c

ROMANO = re.compile(r'^(?:[IVX]+\b|Resumen\b)')
def indice_catecismo(L):
    """Índice del Catecismo sacado del «Índice general» del libro: partes, secciones, capítulos, artículos,
    párrafos y apartados, cada uno con su número del Catecismo, del Compendio y de YouCat."""
    ini = L.links(bisect.bisect_left(L.O, 38))   # «Índice general • Compendio • YouCat • Temático…»
    otros = [[o, t] for dd, o, img, t in ini if dd == L.doc and o]
    comp = next((o for o, t in otros if t.startswith('Compendio')), None)
    yc = next((o for o, t in otros if t.startswith('YouCat')), None)
    # páginas del índice detallado (primer enlace de cada línea del índice general)
    pags = []
    k = bisect.bisect_left(L.O, 38) + 1
    while k < len(L.P) and L.P[k][0] < (comp or 10**9):
        ls = L.links(k)
        if ls and ls[0][1] not in pags and ls[0][1] > 1000000: pags.append(ls[0][1])
        k += 1
    # zonas del libro: texto del Catecismo, del Compendio y de YouCat (por los números de la primera línea)
    k0 = next(k for k in range(len(L.P)) if L.P[k][0] >= pags[0])
    def tipo(o, n):
        return None
    pre = []
    for k in range(bisect.bisect_left(L.O, 38) + 1, len(L.P)):
        if L.P[k][0] >= (comp or 0): break
        ls = L.links(k)
        if ls and not re.search(r'\(', L.T[k]) and ls[0][1] < 1000000: pre.append([ls[0][1], ls[0][3], []])
    # límites de las tres obras: el Compendio empieza en su n.º 1 y YouCat en su n.º 1
    lin = next(k for k in range(k0, len(L.P)) if '•' in L.T[k] and len(L.links(k)) >= 3)
    nums0 = sorted(o for dd, o, img, t in L.links(lin)[1:])
    limC, limY = nums0[1], nums0[2]          # inicio del texto del Compendio y de YouCat
    def numeros(k):
        r = [None, None, None]
        for dd, o, img, t in L.links(k)[(0 if '(' in L.T[k].split(' (')[0] else 0):]:
            m = re.match(r'\s*(\d+)', t)
            if not m: continue
            i = 2 if o >= limY else 1 if o >= limC else 0
            if r[i] is None: r[i] = [int(m.group(1)), o]
        return r
    partes = []; nodo = {}
    ORD = ['Primera', 'Segunda', 'Tercera', 'Cuarta']
    def hijo(padre, n): padre[2].append(n); return n
    for p0 in pags:
        k = bisect.bisect_left(L.O, p0); k += 1; npar = 0
        parte = sec = cap = art = par = None
        while k < len(L.P):
            if k > bisect.bisect_left(L.O, p0) + 1 and 'id="o' in L.P[k][1] and L.P[k][0] in pags: break
            h, t = L.P[k][2], L.T[k]
            if t.startswith('Catecismo de la Iglesia') and k > bisect.bisect_left(L.O, p0) + 2: break
            if t.startswith('Índice general') or (p0 < limC <= L.P[k][0]) or any(q > p0 and L.P[k][0] >= q for q in pags): break
            k += 1
            if not t or 'class="img"' in h or 'class="mk"' in h or '(' not in t and '1.08em' not in h: continue
            num = numeros(k - 1); ls = L.links(k - 1)
            o = num[0][1] if num[0] else (ls[0][1] if ls else None)
            if o is None: continue
            tit = frase(re.sub(r'\s*\(\s*[\d\s•)]*\)?\s*$', '', t).strip()).replace('C. ', 'Cap. ', 1)
            n = [o, tit, [], num]
            if '1.08em' in h:
                npar += 1
                if npar == 1:
                    nm = norm(tit)
                    parte = next((x for x in partes if norm(x[1]).endswith(nm)), None)
                    if not parte:
                        parte = [o, f'{ORD[len(partes)]} parte: {tit}' if len(partes) < 4 else tit, [], num]; partes.append(parte)
                    elif any(num) and not any(parte[3]): parte[3] = num
                    sec = cap = art = par = None; continue
                sec = hijo(parte, [o, f'{ORD[len(parte[2])]} sección: {tit}', [], num]); cap = art = par = None; continue
            dest = parte if sec is None else sec
            if t.startswith('C. '): cap = hijo(dest, n); art = par = None
            elif t.startswith('Art.'): art = hijo(cap or dest, n); par = None
            elif t.startswith('Párrafo'): par = hijo(art or cap or dest, n)
            elif ROMANO.match(t): hijo(par or art or cap or dest, n)
            else: art = hijo(cap or dest, n); par = None
    for pt in partes:
        if not any(pt[3]) and pt[2]: pt[3] = pt[2][0][3]
    # Apéndice
    ap = next((p for p in pags if 'Apéndice' in L.rotulo(p) or 'Apéndice' in ' '.join(L.T[bisect.bisect_left(L.O, p):bisect.bisect_left(L.O, p) + 4])), None)
    arbol = pre + partes
    if ap:
        j = bisect.bisect_left(L.O, ap); hs = []
        for k in range(j, j + 8):
            ls = L.links(k)
            if len(ls) == 1 and not ls[0][2] and ls[0][1] > ap and ls[0][3] not in [h[1] for h in hs]: hs.append([ls[0][1], ls[0][3], [], [None, None, None]])
        arbol.append([ap, 'Apéndice', hs, [None, None, None]])
    # índices del Compendio y de YouCat (sacados de sus índices del libro), con los mismos números
    finY = min(pags)                                   # tras YouCat empiezan las páginas del índice detallado
    finY = next((p for p in sorted(pags) if p > limY), finY)
    def todos(t):
        for x in t: yield x; yield from todos(x[2])
    cec = list(todos(arbol))
    porC = {x[3][1][0]: x[3] for x in cec if len(x) > 3 and x[3][1]}
    porY = {x[3][2][0]: x[3] for x in cec if len(x) > 3 and x[3][2]}
    def pregunta(t, cual):
        # primera pregunta del Compendio («2. ¿…?» con sus números del Catecismo) o de YouCat («3 ¿…?» y [27-30])
        j = bisect.bisect_left(L.O, t)
        for k in range(j, min(j + 40, len(L.P))):
            m = re.match(r'^(\d+)\s*(\.)?\s*¿', L.T[k])
            if not m: continue
            n = int(m.group(1)); c = None
            for q in range(k, min(k + 3, len(L.P))):
                ls = [l for l in L.links(q) if l[1] < limC and re.match(r'\d', l[3])]
                if ls: c = [int(re.match(r'\d+', ls[0][3]).group(0)), ls[0][1]]; break
            return [n, L.P[k][0]], c
        return None, None
    TOP = re.compile(r'^(Prólogo|Definiciones|Citas|Índice temático|Abreviaturas|Siglas|Apéndice|Oraciones comunes|Fórmulas)', re.I)
    def nivel(t):
        tl = t.lower().lstrip('• ')
        if TOP.match(tl): return 0
        if re.match(r'^(parte \d|primera parte|segunda parte|tercera parte|cuarta parte)', tl): return 0
        if 'sección' in tl[:20]: return 1
        if tl.startswith('capítulo'): return 2
        return 3
    def sub(a, b, cual, extra=()):
        raiz = [None, '', []]; pila = [(-1, raiz)]
        lineas = [k for k in range(bisect.bisect_left(L.O, a), bisect.bisect_left(L.O, b))] + list(extra)
        for k in lineas:
            ls = L.links(k)
            if len(ls) != 1 or ls[0][2] or not L.T[k] or L.T[k].startswith('Índice general'): continue
            o = ls[0][1]; tit = frase(L.T[k].lstrip('• ').strip())
            tit = re.sub(r'^(PRIMERA|SEGUNDA|TERCERA|CUARTA) SECCIÓN\.', lambda m: m.group(1).capitalize() + ' sección:', tit)
            tit = re.sub(r'^CAPÍTULO (\w+)\.', lambda m: 'Capítulo ' + m.group(1).lower() + ':', tit)
            tit = re.sub(r'^EL (\w+) MANDAMIENTO:', lambda m: 'El ' + m.group(1).lower() + ' mandamiento:', tit)
            nv = nivel(tit)
            num = [None, None, None]
            if not TOP.match(tit):
                q, c = pregunta(o, cual)
                if q:
                    if cual == 1: num = [c, q, None]; x = porC.get(q[0]); num[2] = x[2] if x else None
                    else: num = [c, None, q]; x = porY.get(q[0]); num[1] = x[1] if x else None
                    if x and x[0]: num[0] = x[0]
            while pila[-1][0] >= nv: pila.pop()
            n = [o, tit, [], num]; pila[-1][1][2].append(n); pila.append((nv, n))
        lo, hi = (limC, limY) if cual == 1 else (limY, finY)
        def arregla(ns):
            for n in ns:
                arregla(n[2])
                if n[2] and (not lo <= n[0] < hi or not TOP.match(n[1]) and nivel(n[1]) == 0):
                    if not lo <= n[0] < hi: n[0] = n[2][0][0]
                    n[3] = n[2][0][3]
        arregla(raiz[2])
        return raiz[2]
    ap = [k for k in range(bisect.bisect_left(L.O, 1539), bisect.bisect_left(L.O, 1597))]
    subs = [{'id': 'comp', 'title': 'Compendio', 't': sub(1597, 6082, 1, ap), 'r': [[limC, limY]]},
            {'id': 'yc', 'title': 'YouCat', 't': sub(6094, 9280, 2), 'r': [[limY, finY]]}]
    x = [x for x in otros if 'ndice general' not in x[1]]
    for e in x:
        for sb in subs:
            if e[1] == sb['title']: e.append(sb['id'])
    return {'t': arbol, 'x': x, 'r': [[min(x[0] for x in pre) if pre else 0, limC]], 'n': ['Catecismo', 'Compendio', 'YouCat'],
            'sub': subs, 'ir': {'0': '', str(comp): 'comp', str(yc): 'yc'}}

DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
CONECT = {'y', 'e', 'de', 'del', 'la', 'las', 'los', 'el', 'a', 'en'}
PROPIOS = ['Dios', 'Señor', 'Jesucristo', 'Cristo', 'Jesús', 'María', 'Iglesia', 'Pascua', 'Adviento', 'Navidad', 'Cuaresma', 'Virgen María', 'Santísima Virgen',
           'Pentecostés', 'Espíritu Santo', 'Santísima Trinidad', 'Sagrada Familia', 'Epifanía', 'Ramos', 'Ceniza', 'Octava', 'Corazón',
           'Cuerpo', 'Sangre', 'Rey', 'Madre', 'Asunción', 'Inmaculada', 'Concepción', 'Natividad', 'Anunciación', 'Ascensión',
           'Transfiguración', 'Presentación', 'Visitación', 'Santa Cruz', 'Todos los Santos', 'Fieles Difuntos', 'Pasión', 'Resurrección',
           'Vigilia', 'Triduo', 'Jueves Santo', 'Viernes Santo', 'Sábado Santo', 'Domingo de Ramos', 'Dedicación', 'Letrán', 'Opus Dei', 'Josemaría']
def titulo_misal(t):
    """«JUEVES. SAN FRANCISCO JAVIER, presbítero» → «Jueves. San Francisco Javier, presbítero»."""
    t = re.sub(r'^\+\s*', '', t.strip())
    out = []; nombre = False
    for w in re.split(r'(\s+)', t):
        if not w.strip(): out.append(w); continue
        core = re.sub(r'[^\w]', '', w)
        if re.fullmatch(r'[IVXL]+', core) and core != 'L' or core in ('I',):
            out.append(w); continue
        if core and core.isupper() and len(core) > 1 or core in ('Y', 'E', 'A', 'O'):
            lw = w.lower()
            if nombre and core.lower() not in CONECT: lw = lw[:1].upper() + lw[1:] if lw[:1].isalpha() else lw[:2] + lw[2:]
            if core.lower() in ('san', 'santa', 'santo', 'santos', 'santas', 'beato', 'beata', 'beatos', 'nuestra'): nombre = True
            out.append(lw)
        else: out.append(w)
        if w.endswith((',', '.', ':', ';')): nombre = False
    r = ''.join(out)
    for w in PROPIOS: r = re.sub(r'\b' + re.escape(w) + r'\b', w, r, flags=re.I)
    r = re.sub(r'^(\w+\.\s+)(\w)', lambda m: m.group(1) + m.group(2).upper(), r)
    return r[:1].upper() + r[1:]

def indice_misal(L, lab):
    """Misal diario: calendario (cada día de la portada con su fecha), índice por meses y otras secciones."""
    import datetime
    anio = None; mes = None; dia = 0; dias = []; meses = []; front_fin = None
    for k in range(len(L.P)):
        o, a, h = L.P[k]; t = L.T[k]
        if t.startswith('Oraciones') and not L.links(k): front_fin = o; break
        m = re.search(r'font-size:1\.08em">\s*(\d{4})\s*<', h)
        if m: anio = int(m.group(1))
        mb = re.fullmatch(r'<b>(\w+)</b>', h.strip())
        if mb and mb.group(1).lower() in MESES:
            mes = MESES.index(mb.group(1).lower()) + 1 - (1 if MESES.index(mb.group(1).lower()) > 8 else 0); dia = 0
            meses.append([o if 'id="o' in a else None, anio, mes, []]); continue
        if mes and anio and 'class="img"' in h:
            for dd, to, img, tx in L.links(k):
                if not img: continue
                dia += 1
                try: f = datetime.date(anio, mes, dia)
                except ValueError: continue
                tit = titulo_misal(lab.get(to) or tx)
                meses[-1][3].append([to, f.isoformat(), tit, 1 if (lab.get(to) or tx).lstrip().startswith('+') else 0])
    # comprobar con el día de la semana de cada título
    malos = 0
    for mm in meses:
        for to, f, tit, r in mm[3]:
            w = tit.split('.')[0].split(' ')[0].lower().strip(',')
            if w in DIAS and DIAS.index(w) != datetime.date.fromisoformat(f).weekday(): malos += 1
    NOM = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
    DS = ['lun', 'mar', 'mié', 'jue', 'vie', 'sáb', 'dom']
    t = []; f = {}
    for mo, an, me, ds in meses:
        if not ds: continue
        hijos = []
        for to, fe, tit, r in ds:
            dt = datetime.date.fromisoformat(fe)
            f[str(to)] = [fe, tit, r]
            hijos.append([to, f'{DS[dt.weekday()]} {dt.day} · {tit}', []])
        t.append([ds[0][0], f'{NOM[me - 1].capitalize()} {an}', hijos])
    # otras secciones: tiempos litúrgicos, santos, oraciones…
    x = []; ir = {'0': ''}
    for mo, an, me, ds in meses:
        if mo is not None: ir[str(mo)] = f'{an}-{me:02d}'
    for k in range(len(L.P)):
        o = L.P[k][0]
        if o > 100000: break
        if 'T ordinario' in L.T[k] and 'Adviento' in L.T[k] and not any(e[1] == 'Tiempo ordinario' for e in x):
            x.insert(0, [o, 'Tiempo ordinario'])
            for dd, to, img, tx in L.links(k):
                tx = {'S Sta.': 'Semana Santa'}.get(tx.strip(), tx.strip())
                if dd == L.doc and tx: x.insert(len([e for e in x if len(e) == 2]), [to, tx])
        if front_fin and o == front_fin and L.links(k) and not L.is_imgbar(k) and len(L.links(k)) == 1:
            x.append([L.links(k)[0][1], L.links(k)[0][3].strip(), 'o'])
    vis = set(); xx = []
    for e in x:
        if e[0] in vis: continue
        vis.add(e[0]); xx.append(e)
    return {'t': t, 'f': f, 'malos': malos, 'x': xx, 'ir': ir}

def construir(d, doc, titulo='', maxnodos=4000, maxprof=4):
    L = Libro(d, doc, titulo)
    if not L.P: return None
    lab = {}
    def rot(o, img, texto):
        if o not in lab:
            r = L.rotulo(o)
            lab[o] = r or texto
        if img or not texto or len(texto) < 3: return lab[o]
        r = lab[o] or ''
        return r if r and len(r) < 60 and norm(texto) in norm(r) else texto
    # rótulos de todos los enlaces-imagen del libro (también los que apuntan a otros libros se dejan como están)
    for k in range(len(L.P)):
        if 'class="img"' in L.P[k][2]:
            for dd, o, img, t in L.links(k):
                if img and dd == doc: rot(o, True, t)
    # filas de botones en las que todos dicen lo mismo («YouCat, YouCat…»): rótulo por el contenido (A, B, C…)
    k = 0
    while k < len(L.P):
        if not L.is_imgbar(k): k += 1; continue
        b = k
        while b < len(L.P) and L.is_imgbar(b): b += 1
        os_ = [o for q in range(k, b) for dd, o, img, t in L.links(q) if dd == doc and img]
        ls = [lab.get(o) for o in os_]
        if len(set(os_)) >= 3 and len(set(ls)) * 3 <= len(set(os_)):
            nuevos = {o: L.alterno(o) for o in set(os_)}
            vals = [v for v in nuevos.values() if v]
            if vals and len(set(vals)) >= 0.7 * len(nuevos):
                for o, a in nuevos.items():
                    if a: lab[o] = a
        k = b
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
    raiz[2] = por_tipos(raiz[2])
    res = {'l': {str(k): v for k, v in lab.items() if v}, 't': raiz[2]}
    if doc == 'Catecismo': res.update(indice_catecismo(L))
    if doc == 'Misal':
        x = [[o, l] for o, l, h in res['t'] if not re.match(r'^(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)$', l)][:0]
        res.update(indice_misal(L, lab))
        if res.pop('malos'): print('Misal: días con el día de la semana cambiado')
    return res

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

TIPO = re.compile(r'^(.+?)\s+((?:1[89]|20)\d\d)$')
def por_tipos(nodos):
    """«Ángelus 2013, Catequesis 2013, …, Ángelus 2014…» → Ángelus [2013, 2014…], Catequesis [2013…]…"""
    g = {}
    for n in nodos:
        m = TIPO.match(n[1])
        if m: g.setdefault(m.group(1), []).append(n)
    tipos = [t for t, v in g.items() if len(v) >= 2]
    if len(tipos) < 2: return nodos
    out = []; resto = []; hecho = set()
    for n in nodos:
        m = TIPO.match(n[1])
        if m and m.group(1) in tipos:
            t = m.group(1)
            if t in hecho: continue
            hecho.add(t)
            anos = sorted(g[t], key=lambda x: TIPO.match(x[1]).group(2))
            out.append([anos[0][0], t, [[a[0], TIPO.match(a[1]).group(2), a[2]] for a in anos]])
        else: resto.append(n)
    return out + resto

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
