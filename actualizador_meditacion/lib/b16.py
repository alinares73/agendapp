"""Magisterio de Benedicto XVI: libro a partir de documentos.jsonl (textos de vatican.va extraídos).
Un documento detrás de otro, en orden cronológico, agrupados por años; cada año empieza con su índice por tipos.
Las citas bíblicas (Jn 3, 16; 1 Co 13, 4-7...) se enlazan con la Biblia de la app."""
import re, json, html, hashlib, unicodedata
from collections import OrderedDict

DOC = 'B16M'
TITULO = 'Magisterio de Benedicto XVI'
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
# orden de los tipos en el índice de cada año (y nombre en plural)
TIPOS = OrderedDict([('Encíclica', 'Encíclicas'), ('Exhortación apostólica', 'Exhortaciones apostólicas'),
    ('Constitución apostólica', 'Constituciones apostólicas'), ('Carta apostólica', 'Cartas apostólicas'),
    ('Motu proprio', 'Motu proprio'), ('Bula', 'Bulas'), ('Homilía', 'Homilías'), ('Audiencia general', 'Audiencias generales'),
    ('Ángelus / Regina Caeli', 'Ángelus y Regina Caeli'), ('Discurso', 'Discursos'), ('Mensaje', 'Mensajes'),
    ('Carta', 'Cartas'), ('Oración', 'Oraciones'), ('Testamento espiritual', 'Testamento espiritual')])

def nrm(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')

# ---------------------------------------------------------------- citas bíblicas
ALIAS = {'gen': 'Gn', 'ex': 'Ex', 'lev': 'Lv', 'num': 'Nm', 'deut': 'Dt', 'jue': 'Jue', 'rut': 'Rt',
    'sam': 'S', 'rey': 'R', 're': 'R', 'cro': 'Cro', 'cr': 'Cro', 'neh': 'Ne', 'tob': 'Tb', 'jdt': 'Jdt', 'mac': 'M',
    'job': 'Jb', 'ps': 'Sal', 'salmo': 'Sal', 'cant': 'Ct', 'cnt': 'Ct', 'lam': 'Lm', 'prov': 'Pr', 'ecl': 'Qo', 'sab': 'Sb',
    'eclo': 'Si', 'sir': 'Si', 'jer': 'Jr', 'bar': 'Ba', 'dan': 'Dn', 'abd': 'Ab', 'miq': 'Mi', 'nah': 'Na', 'sof': 'So',
    'zac': 'Za', 'zc': 'Za', 'mal': 'Ml', 'ha': 'Hab', 'rom': 'Rm', 'cor': 'Co', 'gal': 'Ga', 'ep': 'Ef', 'fil': 'Flp',
    'tes': 'Ts', 'tim': 'Tm', 'tit': 'Tt', 'heb': 'Hb', 'sant': 'St', 'pe': 'P', 'jud': 'Jds', 'apoc': 'Ap'}

def mapa_libros(books):
    """{abreviatura normalizada: índice} a partir de CAT.books de la app."""
    M = {}
    for i, b in enumerate(books):
        M[nrm(b['ab'])] = i
    def add(num, ab, i):
        M[(num or '') + nrm(ab)] = i
    for k, ab in ALIAS.items():
        for num in ('', '1', '2', '3'):
            t = num + nrm(ab)
            if t in M: M.setdefault(num + k, M[t])
    return M

RX = re.compile(r'(?<![\wÀ-ÿ])((?:[123] ?)?[A-ZÁÉÍÓÚ][a-záéíóúñ]{0,4})\.? (\d{1,3}), ?(\d{1,3})((?:[a-d]?(?: ?[-–.] ?\d{1,3}[a-d]?)*))'
                r'((?:; ?\d{1,3}, ?\d{1,3}(?:[a-d]?(?: ?[-–.] ?\d{1,3}[a-d]?)*))*)')
RXC = re.compile(r'(; ?)(\d{1,3}), ?(\d{1,3})((?:[a-d]?(?: ?[-–.] ?\d{1,3}[a-d]?)*))')

class Enlazador:
    def __init__(self, books):
        self.B = books; self.M = mapa_libros(books); self.n = 0
    def cap(self, b, c):
        ch = self.B[b]['ch']
        if b == 22 or ch[0]['t'].startswith('Salmo'):
            for i, x in enumerate(ch):
                if re.match(r'^Salmo %d(\D|$)' % c, x['t']): return i
            return None
        i = c - 1 + (1 if ch[0]['t'] == 'Introducción' else 0)
        return i if 0 <= i < len(ch) else None
    def link(self, b, c, v, txt):
        ci = self.cap(b, c)
        if ci is None: return txt
        self.n += 1
        return '<a href="#/r/%d/%d/%d">%s</a>' % (b, ci, v, txt)
    def __call__(self, t):
        def rep(m):
            tok = nrm(m.group(1).replace(' ', ''))
            b = self.M.get(tok)
            if b is None: return m.group(0)
            c, v = int(m.group(2)), int(m.group(3))
            head = m.group(0)[:len(m.group(0)) - len(m.group(5))]
            out = self.link(b, c, v, head)
            if out == head: return m.group(0)
            rest = RXC.sub(lambda k: k.group(1) + self.link(b, int(k.group(2)), int(k.group(3)), k.group(0)[len(k.group(1)):]), m.group(5))
            return out + rest
        # no tocar el interior de etiquetas
        parts = re.split(r'(<[^>]+>)', t)
        return ''.join(p if p.startswith('<') else RX.sub(rep, p) for p in parts)

# ---------------------------------------------------------------- documentos
def fecha_larga(f):
    if not f: return ''
    import datetime
    d = datetime.date.fromisoformat(f)
    return '%s %d de %s de %d' % (DIAS[d.weekday()], d.day, MESES[d.month - 1], d.year)

def titulo_corto(d):
    t = d['titulo'].strip()
    t = re.sub(r'\s*\((\d{1,2}|\d{1,2}-\d{1,2}) de [a-z]+ de \d{4}\)\s*$', '', t)
    t = re.sub(r'^\d{1,2} de [a-z]+ de \d{4}\s*[:,.-]?\s*', '', t)
    return t or d['tipo']

FIN = re.compile(r'[.:;,!?»)\]…"]$')

def bloques(texto):
    for b in re.split(r'\n\s*\n', texto.strip()):
        b = b.strip()
        if b: yield b

# ---------------------------------------------------------------- índice por tipo de documento
CATEQUESIS = [('2005-04-27', 'Los Salmos y cánticos de las Vísperas'), ('2006-03-15', 'Los Apóstoles y los primeros discípulos'),
    ('2007-03-07', 'Los Padres de la Iglesia'), ('2008-07-02', 'San Pablo'),
    ('2009-02-11', 'Escritores y santos de la Edad Media'), ('2011-05-04', 'La escuela de la oración'), ('2012-10-17', 'El Año de la fe')]
JORNADAS = [(r'jornada mundial de la paz', 'Jornada Mundial de la Paz'), (r'enfermo', 'Jornada Mundial del Enfermo'),
    (r'jornada mundial de la juventud|jornada mundial de los jovenes|^xx+v?i* jornada mundial de la juventud', 'Jornada Mundial de la Juventud'),
    (r'vocaciones', 'Jornada Mundial de Oración por las Vocaciones'), (r'misiones|misionera', 'Jornada Mundial de las Misiones'),
    (r'comunicaciones sociales', 'Jornada Mundial de las Comunicaciones Sociales'),
    (r'emigrante|migrante|refugiado', 'Jornada Mundial del Emigrante y del Refugiado'), (r'cuaresma', 'Cuaresma'),
    (r'urbi et orbi', 'Mensajes «Urbi et Orbi» (Navidad y Pascua)'), (r'alimentacion|\bfao\b', 'Jornada Mundial de la Alimentación (FAO)'),
    (r'vida consagrada', 'Jornada de la Vida Consagrada')]

def fcorta(f, ano=True):
    if not f: return ''
    return '%d-%s%s' % (int(f[8:]), MESES[int(f[5:7]) - 1][:3], ('-' + f[:4]) if ano else '')

def tema(d):
    """Título sin la parte repetida («Audiencia general del 4 de enero de 2006: ...»)."""
    t = titulo_corto(d)
    t = re.sub(r'^(Audiencia general|Ángelus|Angelus|Regina [Cc]a?e?æ?li)( del?)?,? \d{1,2} de [a-z]+ de \d{4}\s*[:,.-]?\s*', '', t)
    return t

def indice_tipos(D):
    """D: lista (n, doc) en orden cronológico. Devuelve secciones [(id, título, nota, compacto, [(subtítulo, [(n, etiqueta)])])]."""
    por = OrderedDict()
    for n, d in D: por.setdefault(d['tipo'], []).append((n, d))
    S = []
    def por_ano(L, lab=lambda d: '%s · %s' % (fcorta(d['fecha'], False), titulo_corto(d)) if d['fecha'] else titulo_corto(d)):
        g = OrderedDict()
        for n, d in L: g.setdefault((d['fecha'] or '')[:4] or 'Sin fecha', []).append((n, lab(d)))
        return list(g.items())
    full = lambda d: '%s · %s' % (titulo_corto(d), fcorta(d['fecha'])) if d['fecha'] else titulo_corto(d)
    for t, tit in (('Encíclica', 'Encíclicas'), ('Exhortación apostólica', 'Exhortaciones apostólicas')):
        if t in por: S.append(('t_' + nrm(t)[:6], tit, '', False, [('', [(n, full(d)) for n, d in por[t]])]))
    L = [x for t in ('Constitución apostólica', 'Bula', 'Carta apostólica', 'Motu proprio') for x in por.get(t, [])]
    L.sort(key=lambda x: (x[1]['fecha'] or '9999'))
    if L:
        beat = [x for x in L if 'catalogo de los beatos' in nrm(x[1]['titulo'])]
        otros = [x for x in L if x not in beat]
        S.append(('t_cartasap', 'Constituciones, bulas, cartas apostólicas y motu proprio', '', False,
                  [('', [(n, full(d)) for n, d in otros])] + ([('Beatificaciones (cartas apostólicas)', [(n, full(d)) for n, d in beat])] if beat else [])))
    if 'Audiencia general' in por:
        g = OrderedDict((c[1], []) for c in CATEQUESIS)
        for n, d in por['Audiencia general']:
            serie = None
            for f0, nom in CATEQUESIS:
                if d['fecha'] and d['fecha'] >= f0: serie = nom
            g.setdefault(serie or 'Otras audiencias', []).append((n, '%s · %s' % (fcorta(d['fecha']), tema(d) or 'Audiencia general')))
        S.append(('t_catequesis', 'Catequesis de las audiencias generales', 'Por ciclos de catequesis; entre medias aparecen también las audiencias sobre viajes, fiestas y otros temas.', False, [(k, v) for k, v in g.items() if v]))
    if 'Homilía' in por:
        S.append(('t_homilias', 'Homilías', '', False, por_ano(por['Homilía'])))
    if 'Ángelus / Regina Caeli' in por:
        S.append(('t_angelus', 'Ángelus y Regina Caeli', '', True, por_ano(por['Ángelus / Regina Caeli'], lambda d: fcorta(d['fecha'], False) or titulo_corto(d))))
    if 'Discurso' in por:
        viajes = OrderedDict(); lim = []; emb = []; resto = []
        for n, d in por['Discurso']:
            t = titulo_corto(d); nt = nrm(t)
            if re.match(r'(viaje apostolico|visita pastoral|visita apostolica|peregrinacion)', nt) and ':' in t:
                a, b = t.split(':', 1); viajes.setdefault(a.strip(), []).append((n, '%s · %s' % (fcorta(d['fecha']), b.strip())))
            elif 'ad limina' in nt: lim.append((n, d))
            elif re.search(r'embajador|cuerpo diplomatico', nt): emb.append((n, d))
            else: resto.append((n, d))
        S.append(('t_viajes', 'Discursos en viajes apostólicos y visitas pastorales', 'Agrupados por viaje, en orden cronológico.', False, list(viajes.items())))
        if lim: S.append(('t_limina', 'Discursos a los obispos en visita «ad limina»', '', False, por_ano(lim)))
        if emb: S.append(('t_embajadores', 'Discursos a embajadores y al Cuerpo diplomático', '', False, por_ano(emb)))
        S.append(('t_discursos', 'Otros discursos', '', False, por_ano(resto)))
    if 'Mensaje' in por:
        g = OrderedDict((j[1], []) for j in JORNADAS); resto = []
        for n, d in por['Mensaje']:
            nt = nrm(titulo_corto(d) + ' ' + ' '.join(d.get('encabezado') or []))
            for rx, nom in JORNADAS:
                if re.search(rx, nt): g[nom].append((n, '%s · %s' % ((d['fecha'] or '')[:4], titulo_corto(d)))); break
            else: resto.append((n, d))
        S.append(('t_mensajes', 'Mensajes', 'Primero las jornadas y mensajes que se repiten cada año; después, los demás por años.', False,
                  [(k, v) for k, v in g.items() if v] + [('Otros mensajes · ' + y, v) for y, v in por_ano(resto)]))
    if 'Carta' in por:
        S.append(('t_cartas', 'Cartas', 'Cada carta con su destinatario; por años.', False, por_ano(por['Carta'])))
    for t, tit in (('Oración', 'Oraciones'), ('Testamento espiritual', 'Testamento espiritual')):
        if t in por: S.append(('t_' + nrm(t)[:6], tit, '', False, [('', [(n, full(d)) for n, d in por[t]])]))
    return S

def construir(path, books, chunk_kb=260):
    D = [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]
    D.sort(key=lambda d: (d['fecha'] or '9999', d['id']))
    E = Enlazador(books)
    idx = 1; docs = []
    for n, d in enumerate(D):
        uid = 'b%d' % n
        off = idx; idx += 1
        h = ['<h2 id="o%d" data-o="%d">%s</h2>' % (off, off, html.escape(titulo_corto(d)))]
        sub = [d['tipo']] + ([fecha_larga(d['fecha'])] if d['fecha'] else [])
        enc = [x.strip() for x in (d.get('encabezado') or [])]
        enc = [x for x in enc if x and not re.fullmatch(r'BENEDICTO XVI|PAPA BENEDICTO XVI', x)]
        o = idx; idx += 1
        h.append('<p class="sm" data-o="%d" style="text-align:center">%s%s</p>' % (o, ' · '.join(html.escape(x) for x in sub),
                 ('<br><br>' + '<br>'.join(html.escape(x).replace('\n', '<br>') for x in enc)) if enc else ''))
        notas = {}
        for x in d.get('notas') or []:
            m = re.match(r'\s*\[(\d+)\]\s*(.*)$', x, re.S)
            if m: notas[m.group(1)] = m.group(2).strip()
        usadas = []
        for b in bloques(d['texto']):
            o = idx; idx += 1
            t = html.escape(b, quote=False)
            if notas:
                def call(m):
                    k = m.group(1)
                    if k not in notas: return m.group(0)
                    if k not in usadas: usadas.append(k)
                    return '<a class="fn" data-f="%s_%s">%s</a>' % (uid, k, k)
                t = re.sub(r'\[(\d+)\]', call, t)
            t = E(t).replace('\n', '<br>')
            plain = re.sub(r'<[^>]+>', '', t)
            if re.fullmatch(r'(BENEDICTUS|BENEDICTO)( PP?\.)*( ?P\.P\.)? XVI\.?|BENEDICTO XVI', plain.strip()):
                h.append('<p class="sm" data-o="%d" style="text-align:right">%s</p>' % (o, t))
            elif len(plain) < 140 and not FIN.search(plain) and plain.upper() == plain and re.search(r'[A-ZÁÉÍÓÚ]', plain):
                h.append('<h3 data-o="%d">%s</h3>' % (o, t))
            elif len(plain) < 110 and not FIN.search(plain) and '<br>' not in t and not re.match(r'^\d', plain):
                h.append('<p data-o="%d"><b>%s</b></p>' % (o, t))
            else:
                h.append('<p data-o="%d">%s</p>' % (o, t))
        if notas:
            o = idx; idx += 1; h.append('<h4 class="fnh" data-o="%d">Notas</h4>' % o)
            for k in sorted(notas, key=int):
                o = idx; idx += 1
                h.append('<p class="fnn" id="n%s_%s" data-o="%d"><b>%s.</b> %s</p>' % (uid, k, o, k, E(html.escape(notas[k], quote=False))))
        if d.get('url'):
            o = idx; idx += 1
            h.append('<p class="sm" data-o="%d" style="text-align:right"><a href="%s" target="_blank" rel="noopener">Texto original en vatican.va ↗</a></p>' % (o, html.escape(d['url'])))
        docs.append({'o': off, 't': titulo_corto(d), 'tipo': d['tipo'], 'f': d['fecha'], 'y': (d['fecha'] or '')[:4] or 'Sin fecha', 'h': '\n'.join(h)})
    # años: cabecera con índice por tipos, antes de los documentos de cada año
    anos = OrderedDict()
    for x in docs: anos.setdefault(x['y'], []).append(x)
    piezas = []; yoff = {}; toff = {}
    base = idx
    for y, L in anos.items():
        o = base; base += 1; yoff[y] = o
        hy = ['<h2 id="o%d" data-o="%d" style="text-align:center">%s</h2>' % (o, o, y)]
        tipos = sorted(set(x['tipo'] for x in L), key=lambda t: list(TIPOS).index(t) if t in TIPOS else 99)
        o2 = base; base += 1
        hy.append('<p class="toc" data-o="%d">%s</p>' % (o2, ' · '.join('<a href="#/d/%s/%d">%s (%d)</a>' % (DOC, 0, TIPOS.get(t, t), 0) for t in tipos)))
        for t in tipos:
            o3 = base; base += 1; toff[(y, t)] = o3
            hy.append('<h3 id="o%d" data-o="%d">%s</h3>' % (o3, o3, html.escape(TIPOS.get(t, t))))
            for x in L:
                if x['tipo'] != t: continue
                fx = ('%d-%s · ' % (int(x['f'][8:]), MESES[int(x['f'][5:7]) - 1][:3])) if x['f'] else ''
                o4 = base; base += 1
                hy.append('<p class="toc" data-o="%d"><a href="#/d/%s/%d">%s%s</a></p>' % (o4, DOC, x['o'], fx, html.escape(x['t'])))
        hy[1] = '<p class="toc" data-o="%d">%s</p>' % (o2, ' · '.join('<a href="#/d/%s/%d">%s (%d)</a>' % (DOC, toff[(y, t)], TIPOS.get(t, t), sum(1 for x in L if x['tipo'] == t)) for t in tipos))
        piezas.append(('\n'.join(hy), L))
    # los desplazamientos de las cabeceras de año van después de los de los documentos (no hace falta orden numérico dentro
    # del trozo, pero sí entre trozos): se renumeran los documentos para que todo sea creciente
    return _ensamblar(piezas, docs, yoff, toff, chunk_kb, E.n)

def _ensamblar(piezas, docs, yoff, toff, chunk_kb, nref):
    # renumerar todo en orden de lectura: cabecera de año, documentos del año...
    mapa = {}; nuevo = [1]
    def renum(h):
        def r(m):
            o = int(m.group(2))
            if o not in mapa: mapa[o] = nuevo[0]; nuevo[0] += 1
            return m.group(1) + str(mapa[o])
        return re.sub(r'(data-o=")(\d+)', r, h)
    bloques_ = []
    for hy, L in piezas:
        bloques_.append(renum(hy))
        for x in L: bloques_.append(renum(x['h']))
    fix = lambda h: re.sub(r'(id="o|#/d/%s/)(\d+)' % DOC, lambda m: m.group(1) + str(mapa.get(int(m.group(2)), int(m.group(2)))), h)
    bloques_ = [fix(b) for b in bloques_]
    nd = len(docs)
    toc = ['<p data-o="0" style="text-align:center"><b><span style="font-size:1.3em">%s</span></b></p>' % TITULO,
           '<p style="text-align:center" class="sm">Discursos, homilías, audiencias, Ángelus, mensajes, cartas y documentos del pontificado (2005-2013) · %d textos · fuente: vatican.va</p>' % nd,
           '<p class="sm" style="text-align:center">Busca con 🔍 en todo el libro · selecciona un texto para resaltarlo</p>', '<h2>Índice por años</h2>']
    anos = list(yoff)
    for y in anos:
        L = [x for x in docs if x['y'] == y]
        tipos = sorted(set(x['tipo'] for x in L), key=lambda t: list(TIPOS).index(t) if t in TIPOS else 99)
        toc.append('<h3><a href="#/d/%s/%d">%s</a> <span class="sm">(%d)</span></h3>' % (DOC, mapa[yoff[y]], y, len(L)))
        toc.append('<p class="toc">%s</p>' % ' · '.join('<a href="#/d/%s/%d">%s (%d)</a>' % (DOC, mapa[toff[(y, t)]], TIPOS.get(t, t), sum(1 for x in L if x['tipo'] == t)) for t in tipos))
    # documentos principales, a mano
    imp = [x for x in docs if x['tipo'] in ('Encíclica', 'Exhortación apostólica', 'Testamento espiritual')]
    if imp:
        toc.append('<h2>Encíclicas y exhortaciones</h2>')
        for x in imp: toc.append('<p class="toc"><a href="#/d/%s/%d">%s</a> <span class="sm">%s</span></p>' % (DOC, mapa[x['o']], html.escape(x['t']), (x['f'] or '')[:4]))
    chunks = ['\n'.join(toc)]; starts = [0]; cur = []; ln = 0; cs = None
    for b in bloques_:
        if cur and ln + len(b) > chunk_kb * 1024:
            chunks.append('\n'.join(cur)); starts.append(cs); cur = []; ln = 0
        if not cur: cs = int(re.search(r'data-o="(\d+)"', b).group(1))
        cur.append(b); ln += len(b)
    if cur: chunks.append('\n'.join(cur)); starts.append(cs)
    N = len(chunks)
    for k in range(1, N):
        chunks[k] += '\n<p class="toc dnx"><a href="#/dp/%s/0">☰ Índice</a>%s</p>' % (DOC, (' · <a href="#/dp/%s/%d">Seguir leyendo →</a>' % (DOC, k + 1)) if k + 1 < N else '')
    meta = {'title': TITULO, 'starts': starts, 'x': {}, 'v': hashlib.md5(''.join(chunks).encode()).hexdigest()[:8],
            'kb': sum(len(c.encode()) for c in chunks) // 1024}
    return chunks, meta, {'docs': nd, 'refs': nref}
