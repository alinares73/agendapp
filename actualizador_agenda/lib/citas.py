"""Reconocimiento de citas bíblicas en español (abreviaturas y nombres completos).

detectar(texto, ocr=False) -> lista de dicts {b, c1, v1, c2, v2, txt, pos}
  b: id de libro de la app (0 Gn ... 46 Mt, 47 Mc, 48 Lc, 49 Jn ... 72 Ap)
  v1/v2 = 0 / 999 cuando la cita es de capítulo entero.
"""
import re, unicodedata

AB = ['Gn', 'Ex', 'Lv', 'Nm', 'Dt', 'Jos', 'Jue', 'Rt', '1S', '2S', '1R', '2R', '1Cro', '2Cro', 'Esd', 'Ne', 'Tb', 'Jdt', 'Est', '1M', '2M',
      'Jb', 'Sal', 'Ct', 'Lm', 'Pr', 'Qo', 'Sb', 'Si', 'Is', 'Jr', 'Ba', 'Ez', 'Dn', 'Os', 'Jl', 'Am', 'Ab', 'Jon', 'Mi', 'Na', 'Hab', 'So',
      'Ag', 'Za', 'Ml', 'Mt', 'Mc', 'Lc', 'Jn', 'Hch', 'Rm', '1Co', '2Co', 'Ga', 'Ef', 'Flp', 'Col', '1Ts', '2Ts', '1Tm', '2Tm', 'Tt', 'Flm',
      'Hb', 'St', '1P', '2P', '1Jn', '2Jn', '3Jn', 'Jds', 'Ap']
NT0 = 46  # primer libro del NT

def _n(s):
    s = unicodedata.normalize('NFD', s)
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower().replace(' ', '').replace('.', '')

# formas -> id.  (forma normalizada sin tildes, sin espacios ni puntos, en minúsculas)
_F = {}
def _add(i, *forms):
    for f in forms: _F[_n(f)] = i

_add(0, 'Gn', 'Gen', 'Génesis'); _add(1, 'Ex', 'Exo', 'Éxodo', 'Exod'); _add(2, 'Lv', 'Lev', 'Levítico'); _add(3, 'Nm', 'Num', 'Números', 'Nu')
_add(4, 'Dt', 'Deut', 'Deuteronomio'); _add(5, 'Jos', 'Josué'); _add(6, 'Jue', 'Jc', 'Jueces'); _add(7, 'Rt', 'Rut')
for k, nm in ((8, '1'), (9, '2')):
    _add(k, nm + 'S', nm + 'Sm', nm + 'Sam', nm + 'Samuel', nm + 'Re' if False else nm + 'Sa')
for k, nm in ((10, '1'), (11, '2')):
    _add(k, nm + 'R', nm + 'Re', nm + 'Rey', nm + 'Reyes', nm + 'Rg')
for k, nm in ((12, '1'), (13, '2')):
    _add(k, nm + 'Cr', nm + 'Cro', nm + 'Crón', nm + 'Crónicas', nm + 'Par')
_add(14, 'Esd', 'Esdras'); _add(15, 'Ne', 'Neh', 'Nehemías'); _add(16, 'Tb', 'Tob', 'Tobías'); _add(17, 'Jdt', 'Judit')
_add(18, 'Est', 'Ester'); _add(19, '1M', '1Mac', '1Macabeos'); _add(20, '2M', '2Mac', '2Macabeos')
_add(21, 'Jb', 'Job'); _add(22, 'Sal', 'Salmo', 'Salmos', 'Ps', 'Sl'); _add(23, 'Ct', 'Cant', 'Cantar', 'Cantares', 'Cnt')
_add(24, 'Lm', 'Lam', 'Lamentaciones'); _add(25, 'Pr', 'Prov', 'Proverbios', 'Prv'); _add(26, 'Qo', 'Qoh', 'Ecl', 'Eclesiastés', 'Qohelet')
_add(27, 'Sb', 'Sab', 'Sabiduría'); _add(28, 'Si', 'Sir', 'Eclo', 'Eclesiástico', 'Sirácida', 'Ecli')
_add(29, 'Is', 'Isa', 'Isaías'); _add(30, 'Jr', 'Jer', 'Jeremías'); _add(31, 'Ba', 'Bar', 'Baruc'); _add(32, 'Ez', 'Ezeq', 'Ezequiel')
_add(33, 'Dn', 'Dan', 'Daniel'); _add(34, 'Os', 'Oseas'); _add(35, 'Jl', 'Joel'); _add(36, 'Am', 'Amós'); _add(37, 'Ab', 'Abd', 'Abdías')
_add(38, 'Jon', 'Jonás'); _add(39, 'Mi', 'Miq', 'Miqueas'); _add(40, 'Na', 'Nah', 'Nahún', 'Nahúm'); _add(41, 'Hab', 'Ha', 'Habacuc')
_add(42, 'So', 'Sof', 'Sofonías'); _add(43, 'Ag', 'Ageo'); _add(44, 'Za', 'Zac', 'Zacarías'); _add(45, 'Ml', 'Mal', 'Malaquías')
_add(46, 'Mt', 'Mat', 'Mateo'); _add(47, 'Mc', 'Mr', 'Marc', 'Marcos'); _add(48, 'Lc', 'Luc', 'Lucas'); _add(49, 'Jn', 'Jua', 'Juan', 'Io')
_add(50, 'Hch', 'Hech', 'Hechos', 'Act'); _add(51, 'Rm', 'Rom', 'Ro', 'Romanos')
for k, nm in ((52, '1'), (53, '2')):
    _add(k, nm + 'Co', nm + 'Cor', nm + 'Corintios')
_add(54, 'Ga', 'Gal', 'Gálatas', 'Gál'); _add(55, 'Ef', 'Efe', 'Efesios'); _add(56, 'Flp', 'Fil', 'Filipenses', 'Filp')
_add(57, 'Col', 'Colosenses')
for k, nm in ((58, '1'), (59, '2')):
    _add(k, nm + 'Ts', nm + 'Tes', nm + 'Tesalonicenses', nm + 'Tess')
for k, nm in ((60, '1'), (61, '2')):
    _add(k, nm + 'Tm', nm + 'Tim', nm + 'Timoteo')
_add(62, 'Tt', 'Tit', 'Tito'); _add(63, 'Flm', 'Filem', 'Filemón', 'Flmn'); _add(64, 'Hb', 'Heb', 'Hebreos'); _add(65, 'St', 'Sant', 'Santiago', 'Stgo')
for k, nm in ((66, '1'), (67, '2')):
    _add(k, nm + 'P', nm + 'Pe', nm + 'Pd', nm + 'Pedro', nm + 'Ped')
for k, nm in ((68, '1'), (69, '2'), (70, '3')):
    _add(k, nm + 'Jn', nm + 'Juan', nm + 'Jua')
_add(71, 'Jds', 'Jud', 'Judas'); _add(72, 'Ap', 'Apoc', 'Apocalipsis')
# ordinales escritos: "1.ª Corintios", "I Cor", "Primera carta a los Corintios" (este último no)
ROMAN = {'I': '1', 'II': '2', 'III': '3'}

# nombres completos: exigen capítulo + versículo (o "Salmo N"), para no confundir "Juan" o "Pedro" con personas
FULL = {_n(x) for x in ['Génesis', 'Éxodo', 'Levítico', 'Números', 'Deuteronomio', 'Josué', 'Jueces', 'Rut', 'Samuel', 'Reyes', 'Crónicas',
        'Esdras', 'Nehemías', 'Tobías', 'Judit', 'Ester', 'Macabeos', 'Job', 'Salmo', 'Salmos', 'Cantar', 'Cantares', 'Lamentaciones', 'Proverbios',
        'Eclesiastés', 'Sabiduría', 'Eclesiástico', 'Sirácida', 'Isaías', 'Jeremías', 'Baruc', 'Ezequiel', 'Daniel', 'Oseas', 'Joel', 'Amós',
        'Abdías', 'Jonás', 'Miqueas', 'Nahún', 'Nahúm', 'Habacuc', 'Sofonías', 'Ageo', 'Zacarías', 'Malaquías', 'Mateo', 'Marcos', 'Lucas',
        'Juan', 'Hechos', 'Romanos', 'Corintios', 'Gálatas', 'Efesios', 'Filipenses', 'Colosenses', 'Tesalonicenses', 'Timoteo', 'Tito',
        'Filemón', 'Hebreos', 'Santiago', 'Pedro', 'Judas', 'Apocalipsis', 'Qohelet']}
# abreviaturas que también son palabras corrientes o nombres: exigen "c,v"
STRICT = {_n(x) for x in ['Si', 'So', 'Mi', 'Os', 'Am', 'Ag', 'Ab', 'Ha', 'Ro', 'Re', 'Pr', 'Est', 'Col', 'Act', 'Ne', 'Na', 'Io', 'Jon', 'Job',
          'Rut', 'Tito', 'Jud', 'Dan', 'Mal', 'Mat', 'Sl', 'Ps', 'Par', 'Ba', 'Sant', 'Bar', 'Rg', 'Tim', 'Num', 'Le']}
CASE_OK = set()  # (no usado)

_names = sorted({k for k in _F}, key=len, reverse=True)
# patrón de libro: ordinal opcional + nombre (con tildes y punto opcional)
_ACC = {'a': '[aá]', 'e': '[eé]', 'i': '[ií]', 'o': '[oó]', 'u': '[uú]'}
def _pat(name):
    out = ''
    for ch in name:
        if ch.isdigit(): continue
        if ch.lower() in _ACC: out += _ACC[ch.lower()]
        else: out += ch
    return out
_base = sorted({re.sub(r'^\d', '', k) for k in _names if re.sub(r'^\d', '', k)} | {'le'}, key=len, reverse=True)
BOOK = r'(?:(?P<ord>[123]|I{1,3}(?=\s))\s?(?:\.?\s?[ªa]\.?)?\s?)?(?P<name>(?i:' + '|'.join(_pat(b) for b in _base) + r'))\.?'
NUM1 = r'(?P<c>\d{1,3})(?:\s?[,:]\s?(?P<v>\d{1,3})[a-d]?(?:\s?(?:ss?\.?|s\.s\.|sig\.?))?)?' \
      r'(?:\s?[-–—]\s?(?P<v2>\d{1,3})[a-d]?)?'
NUM = r'(?P<c>\d{1,3})(?:\s?[,:]\s?(?P<v>\d{1,3})[a-d]?(?:\s?(?:ss?\.?|s\.s\.|sig\.?))?)?' \
      r'(?:\s?[-–—]\s?(?:(?P<c2>\d{1,3})\s?[,:]\s?)?(?P<v2>\d{1,3})[a-d]?)?'
RX = re.compile(r'(?<![\w])' + BOOK + r'\s?(?:cap(?:ítulo|\.)?\s?)?' + NUM + r'(?![\d])')
RX1 = re.compile(r'(?<![\w])' + BOOK + r'\s?(?:cap(?:ítulo|\.)?\s?)?' + NUM1 + r'(?![\d])')
# continuaciones tras la cita: "; 6, 1-5" ó ". 12" (versículo suelto) ó ", 22-24"
CONT = re.compile(r'\s?(?P<sep>[;.]|,)\s?(?:y\s)?(?P<c>\d{1,3})(?:\s?[,:]\s?(?P<v>\d{1,3})[a-d]?(?:\s?ss?\.?)?)?'
                  r'(?:\s?[-–—]\s?(?:(?P<c2>\d{1,3})\s?[,:]\s?)?(?P<v2>\d{1,3})[a-d]?)?(?![\d\w])')
VV = re.compile(r'\b(?:vv?\.|vers(?:ículos?|\.))\s?(?P<v>\d{1,3})(?:\s?[-–]\s?(?P<v2>\d{1,3}))?')

MAXCH = [50, 40, 27, 36, 34, 24, 21, 4, 31, 24, 22, 25, 29, 36, 10, 13, 14, 16, 10, 16, 15, 42, 150, 8, 5, 31, 12, 19, 51, 66, 52, 6, 48, 14,
         14, 4, 9, 1, 4, 7, 3, 3, 3, 2, 14, 3, 28, 16, 24, 21, 28, 16, 16, 13, 6, 6, 4, 4, 5, 3, 6, 4, 3, 1, 13, 5, 5, 3, 5, 1, 1, 1, 22]

def libro(ordn, name):
    o = ROMAN.get(ordn, ordn) if ordn else ''
    k = _n((o or '') + name)
    if k in _F: return _F[k], k
    k2 = _n(name)
    if not o and k2 in _F: return _F[k2], k2
    return None, k

def _mk(b, c, v, c2, v2):
    c = int(c)
    if v is None:  # capítulo entero (o rango de capítulos "Mt 5-7")
        if v2 is not None and c2 is None:
            return (b, c, 0, int(v2), 999)
        return (b, c, 0, c, 999)
    v = int(v)
    if v2 is None: return (b, c, v, c, v)
    if c2 is not None: return (b, c, v, int(c2), int(v2))
    v2 = int(v2)
    return (b, c, v, c, v2 if v2 >= v else v)

def _ok(r):
    b, c1, v1, c2, v2 = r
    return 1 <= c1 <= MAXCH[b] and c2 <= MAXCH[b] + 1 and (c2, v2) >= (c1, v1)

def normaliza(t):
    t = t.replace('\xa0', ' ').replace(' ', ' ').replace(' ', ' ')
    return re.sub(r'[ \t]+', ' ', t)

BARE = re.compile(r'(?:\(\s?(?:cf\.\s?|v(?:er|éase)\.?\s?)?|(?<=cf\. )|(?<=; ))(\d{1,2})\s?[,:]\s?(\d{1,3})(?:\s?[-–]\s?(\d{1,3}))?(?:\s?ss?\.?)?(?=\s?[\);,.])')
EVNOM = re.compile(r'(?:Mateo|Marcos|Lucas|Juan)\s?$')
EVID = {'mateo': 46, 'marcos': 47, 'lucas': 48, 'juan': 49}

def detectar(texto, ocr=False, defecto=None):
    t = normaliza(texto)
    out = []
    last = None
    for m in RX.finditer(t):
        if m.group('c2') is not None:
            c, c2 = int(m.group('c')), int(m.group('c2'))
            if not (c < c2 <= c + 6):
                m = RX1.match(t, m.start()) or m
        name = m.group('name'); ordn = m.group('ord')
        b, k = libro(ordn, name)
        if b is None and ocr and name in ('Le',):
            b, k = 48, 'lc'
        if b is None: continue
        raw = name
        # mayúscula inicial obligatoria (evita "os 3", "is 2")
        if not raw[0].isupper(): continue
        isfull = k.lstrip('123') in FULL and len(k.lstrip('123')) > 3
        hasv = m.group('v') is not None
        if isfull and not hasv and b != 22: continue
        if (k in STRICT or k.lstrip('123') in STRICT) and not hasv: continue
        if not isfull and len(raw) > 1 and raw.isupper() and len(raw) > 3: continue
        r = _mk(b, m.group('c'), m.group('v'), m.groupdict().get('c2'), m.group('v2'))
        if not _ok(r): continue
        out.append({'b': b, 'c1': r[1], 'v1': r[2], 'c2': r[3], 'v2': r[4], 'txt': m.group(0), 'pos': m.start()})
        last = r
        # continuaciones
        p = m.end()
        while True:
            mc = CONT.match(t, p)
            if not mc: break
            sep = mc.group('sep')
            c, v, c2, v2 = mc.group('c'), mc.group('v'), mc.group('c2'), mc.group('v2')
            if sep == '.' and v is None and v2 is None:
                break  # "Mt 5,3. 12 discípulos" -> no arriesgar
            if sep in ',.' and v is None:
                # ", 22-24" o ", 7" tras "c,v": versículos del mismo capítulo
                if last[2] == 0: break
                rr = (b, last[3], int(c), last[3], int(v2) if v2 else int(c))
                if rr[4] < rr[2]: break
            elif sep == ';' and v is None and last[2] != 0 and False:
                break
            else:
                rr = _mk(b, c, v, c2, v2)
            if not _ok(rr): break
            out.append({'b': b, 'c1': rr[1], 'v1': rr[2], 'c2': rr[3], 'v2': rr[4], 'txt': mc.group(0).strip(' ;,.'), 'pos': mc.start()})
            last = rr
            p = mc.end()
    # citas sin libro: "(6,35)", "Lucas (1,31)", "cf. 6,1-5"
    spans = [(o['pos'], o['pos'] + len(o['txt'])) for o in out]
    for m in BARE.finditer(t):
        if any(a - 2 <= m.start(1) < b + 2 for a, b in spans): continue
        pre = t[max(0, m.start() - 12):m.start()]
        mm = EVNOM.search(pre)
        if mm: b = EVID[_n(mm.group(0).strip())]
        else:
            prev = [o for o in out if o['pos'] < m.start() and m.start() - o['pos'] < 600]
            b = prev[-1]['b'] if prev else defecto
        if b is None: continue
        rr = _mk(b, m.group(1), m.group(2), None, m.group(3))
        if not _ok(rr): continue
        out.append({'b': b, 'c1': rr[1], 'v1': rr[2], 'c2': rr[3], 'v2': rr[4], 'txt': m.group(0), 'pos': m.start(), 'impl': 1})
    out.sort(key=lambda o: o['pos'])
    # "v. 12" / "vv. 3-5" referidos a la última cita del párrafo
    if out:
        for m in VV.finditer(t):
            prev = [o for o in out if o['pos'] < m.start()]
            if not prev: continue
            o = prev[-1]
            v = int(m.group('v')); v2 = int(m.group('v2') or v)
            out.append({'b': o['b'], 'c1': o['c2'], 'v1': v, 'c2': o['c2'], 'v2': max(v, v2), 'txt': m.group(0), 'pos': m.start(), 'impl': 1})
    return out

def fmt(r):
    b, c1, v1, c2, v2 = r['b'], r['c1'], r['v1'], r['c2'], r['v2']
    s = AB[b] + ' ' + str(c1)
    if v1 == 0:
        return s + ('' if c2 == c1 else '-%d' % c2)
    s += ',%d' % v1
    if c2 != c1: s += '-%d,%d' % (c2, v2)
    elif v2 != v1: s += '-%d' % v2
    return s

if __name__ == '__main__':
    for s in ['cf. Lc 3, 4-7; 9,10-17 y Mt 14,13ss.', 'en Jn 6:1-15 y Juan 6, 35', '(Hechos 9, 11 )', 'Is 8, 23; 9, 1', 'Mt 4, 15s',
              'Sal 22 y el Salmo 110', '1 Cor 11, 23-26', '1Co 15,3-5', 'Ap 21–22', 'Mt 5-7', 'Os digo 3', 'Jn 13,1-17,26', 'Mc 6,30-44. 45',
              'el v. 12 y vv. 14-16 de Mc 6, 30', 'Lc 24, 13-35, 27', 'II Sam 7, 14', 'Si 24, 3', 'Si 3 personas', 'Le 9, 12', 'Éx 16, 4']:
        print(s, '->', [fmt(r) for r in detectar(s, ocr=True)])
