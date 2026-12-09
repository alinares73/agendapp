"""Extracción de párrafos de los documentos (ePub y PDF).

extraer(path) -> lista de párrafos: {sec: [títulos...], t: texto, notas: [texto...], pag: nº de página (PDF) | None, h: 1 si es título}
"""
import re, os, html, posixpath, zipfile, subprocess
from urllib.parse import unquote
from bs4 import BeautifulSoup, NavigableString, Tag
import warnings
warnings.filterwarnings('ignore')

BLOCK = {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'blockquote', 'dd', 'dt', 'pre', 'td', 'div', 'section', 'aside', 'article',
         'figcaption', 'table', 'tr', 'ul', 'ol', 'dl', 'body', 'header', 'footer', 'nav'}
HEAD = {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}
NOTE_TXT = re.compile(r'^\s*[\[\(]?\s*(\d{1,3}|[*†]+|[ivxl]{1,5})\s*[\]\)]?\s*\.?\s*$', re.I)

def ws(s):
    s = s.replace('\xa0', ' ').replace('​', '').replace('­', '')
    return re.sub(r'\s+', ' ', s).strip()

# ------------------------------------------------------------------ ePub
def _opf(z):
    names = z.namelist()
    cont = z.read('META-INF/container.xml').decode('utf-8', 'replace')
    opf = re.search(r'full-path="([^"]+)"', cont).group(1)
    o = z.read(opf).decode('utf-8', 'replace')
    base = posixpath.dirname(opf)
    man, props = {}, {}
    for it in re.findall(r'<(?:\w+:)?item\b[^>]*>', o):
        i = re.search(r'\bid="([^"]+)"', it); h = re.search(r'\bhref="([^"]+)"', it)
        if i and h:
            man[i.group(1)] = posixpath.normpath(posixpath.join(base, unquote(html.unescape(h.group(1)))))
            pr = re.search(r'\bproperties="([^"]+)"', it)
            if pr: props[i.group(1)] = pr.group(1)
    spine = [man[i] for i in re.findall(r'<(?:\w+:)?itemref\b[^>]*idref="([^"]+)"', o) if i in man]
    toc = []
    ncxid = re.search(r'<(?:\w+:)?spine[^>]*toc="([^"]+)"', o)
    ncx = man.get(ncxid.group(1)) if ncxid else next((v for v in man.values() if v.endswith('.ncx')), None)
    navf = next((man[k] for k, v in props.items() if 'nav' in v.split()), None)
    if ncx and ncx in names:
        s = z.read(ncx).decode('utf-8', 'replace'); stack = []
        for m in re.finditer(r'(<navPoint\b[^>]*>)|(</navPoint>)|<text>(.*?)</text>|<content\s+src="([^"]*)"', s, re.S):
            if m.group(1): stack.append(None)
            elif m.group(2): stack and stack.pop()
            elif m.group(3) is not None and stack: stack[-1] = ws(html.unescape(re.sub(r'<[^>]+>', '', m.group(3))))
            elif m.group(4) and stack:
                src = unquote(html.unescape(m.group(4))); f, _, frag = src.partition('#')
                toc.append((posixpath.normpath(posixpath.join(posixpath.dirname(ncx), f)), frag, len(stack) - 1, stack[-1]))
    elif navf and navf in names:
        soup = BeautifulSoup(z.read(navf), 'lxml')
        nav = soup.find('nav') or soup
        def walk(ol, d):
            for li in ol.find_all('li', recursive=False):
                a = li.find('a')
                if a and a.get('href'):
                    f, _, frag = unquote(a['href']).partition('#')
                    toc.append((posixpath.normpath(posixpath.join(posixpath.dirname(navf), f)), frag, d, ws(a.get_text(' '))))
                sub = li.find(['ol', 'ul'])
                if sub: walk(sub, d + 1)
        o1 = nav.find(['ol', 'ul'])
        if o1: walk(o1, 0)
    return spine, toc

def _is_noteref(a):
    if not a.get('href') or '#' not in a['href']: return False
    t = a.get_text('').strip()
    if (a.get('epub:type') or '').find('noteref') >= 0: return True
    if NOTE_TXT.match(t): return True
    if a.find_parent('sup') is not None and len(t) <= 4: return True
    if a.find('sup') is not None and len(t) <= 4: return True
    return False

def _blocks(body):
    """Bloques hoja (sin bloques dentro) en orden de documento."""
    out = []
    def rec(el):
        kids = [c for c in el.children if isinstance(c, Tag)]
        has_block = any(c.name in BLOCK for c in el.find_all(True))
        if el.name in BLOCK and not has_block:
            out.append(el); return
        # texto suelto mezclado con bloques: se trata como bloque propio
        buf = []
        for c in el.children:
            if isinstance(c, Tag) and (c.name in BLOCK or c.find(BLOCK)):
                if buf and ws(''.join(x if isinstance(x, str) else x.get_text('') for x in buf)):
                    out.append(buf)
                buf = []
                rec(c)
            else:
                buf.append(c)
        if buf and ws(''.join(x if isinstance(x, str) else x.get_text('') for x in buf)):
            out.append(buf)
    rec(body)
    return out

def _text(b, notemark):
    """Texto de un bloque; las llamadas a nota se sustituyen por ⁽n⁾."""
    def tx(node):
        if isinstance(node, NavigableString):
            return str(node)
        if node.name in ('script', 'style'): return ''
        if node.name == 'br': return ' '
        if node.name == 'a' and id(node) in notemark:
            return ' ⁽%s⁾ ' % notemark[id(node)]
        if node.name == 'img': return ''
        return ''.join(tx(c) for c in node.children)
    if isinstance(b, list): return ws(''.join(tx(x) for x in b))
    return ws(tx(b))

def _desde(tgt, targets, maxl=1500):
    """Texto desde el ancla de la nota hasta la siguiente nota."""
    out = []; n = 0
    for el in tgt.next_elements:
        if isinstance(el, Tag):
            i = el.get('id') or el.get('name')
            if i and i in targets and el is not tgt: break
            continue
        t = str(el); out.append(t); n += len(t)
        if n > maxl: break
    return ws(''.join(out))[:maxl]

def extraer_epub(path):
    z = zipfile.ZipFile(path)
    names = set(z.namelist())
    spine, toc = _opf(z)
    soups = {}
    for f in spine:
        zp = f if f in names else unquote(f)
        if zp not in names: continue
        soups[f] = BeautifulSoup(z.read(zp), 'lxml')
    # orden de lectura de cada elemento (las notas van después de su llamada)
    order = {}; k = 0
    for f in spine:
        if f in soups:
            for el in soups[f].find_all(True):
                order[id(el)] = k; k += 1
    # ids de todos los elementos
    ids = {}
    for f, s in soups.items():
        for el in s.find_all(attrs={'id': True}): ids[(f, el['id'])] = el
        for el in s.find_all('a', attrs={'name': True}): ids.setdefault((f, el['name']), el)
    # llamadas a nota y cuerpos de nota
    targets = set(); tcount = {}
    for f, s_ in soups.items():
        for a in s_.find_all('a', href=True):
            if _is_noteref(a):
                ff, _, frag = unquote(a['href']).partition('#')
                tf = posixpath.normpath(posixpath.join(posixpath.dirname(f), ff)) if ff else f
                if frag: targets.add(frag); tcount[(tf, frag)] = tcount.get((tf, frag), 0) + 1
    notebody = {}   # id(bloque nota) -> texto
    noteblocks = set()
    calls = {}      # id(a) -> (num, texto nota)
    def block_of(el):
        b = el
        while b is not None and b.name not in ('p', 'li', 'div', 'aside', 'dd', 'section', 'td', 'blockquote', 'body'):
            b = b.parent
        return b
    for f, s in soups.items():
        for a in s.find_all('a', href=True):
            if not _is_noteref(a): continue
            href = unquote(a['href']); ff, _, frag = href.partition('#')
            tf = posixpath.normpath(posixpath.join(posixpath.dirname(f), ff)) if ff else f
            if tcount.get((tf, frag), 0) > 2: continue  # enlaces rotos: todas las llamadas al mismo sitio
            tgt = ids.get((tf, frag))
            if tgt is None: continue
            if order.get(id(tgt), 0) < order.get(id(a), 0): continue  # enlace de vuelta
            nb = block_of(tgt)
            if nb is None or nb.name == 'body': continue
            # el destino no puede ser el mismo bloque del texto (enlaces de vuelta)
            if a in nb.descendants and nb.name not in ('aside',):
                continue
            # si el bloque destino es enorme (un div con todo), coger desde el destino hasta el siguiente ancla
            txt = ws(nb.get_text(' '))
            if len(txt) > 1500:
                txt = _desde(tgt, targets)
            txt = re.sub(r'^\s*[\[\(]?\d{1,3}[\]\)]?\.?\s*', '', txt)
            num = ws(a.get_text('')).strip('[]() .') or '*'
            calls[id(a)] = (num, txt)
            noteblocks.add(id(nb))
            for d in nb.find_all(True): noteblocks.add(id(d))
    notemark = {k: v[0] for k, v in calls.items()}
    # índice por archivo
    tocby = {}
    for (f, frag, d, lab) in toc:
        tocby.setdefault(f, []).append((frag, d, lab))
    paras = []
    trail = []  # títulos (del índice) en curso
    for f in spine:
        s = soups.get(f)
        if s is None: continue
        body = s.body or s
        entries = tocby.get(f, [])
        frags = {}
        for frag, d, lab in entries:
            frags.setdefault(frag, []).append((d, lab))
        def set_trail(d, lab):
            nonlocal trail
            if not lab: return
            trail = trail[:d] + [None] * max(0, d - len(trail)) + [lab]
            trail = trail[:d + 1]
        for d, lab in frags.get('', []): set_trail(d, lab)
        for b in _blocks(body):
            els = b if isinstance(b, list) else [b]
            # ¿empieza aquí una entrada del índice?
            for el in els:
                if not isinstance(el, Tag): continue
                cands = ([el] + el.find_all(attrs={'id': True})) if el.get('id') else el.find_all(attrs={'id': True})
                for c in cands:
                    for d, lab in frags.get(c.get('id'), []): set_trail(d, lab)
            if not isinstance(b, list) and (id(b) in noteblocks): continue
            if isinstance(b, list) and any(isinstance(x, Tag) and id(x) in noteblocks for x in b): continue
            t = _text(b, notemark)
            if not t: continue
            notas = []
            for el in els:
                if isinstance(el, Tag):
                    for a in ([el] if el.name == 'a' else []) + el.find_all('a', href=True):
                        if id(a) in calls: notas.append(calls[id(a)][1])
            name = b.name if not isinstance(b, list) else 'txt'
            ish = name in HEAD or (len(t) < 90 and not re.search(r'[.;:,]\s*$', t) and _looks_heading(b))
            paras.append({'sec': [x for x in trail if x], 't': t, 'notas': notas, 'pag': None, 'h': 1 if ish else 0})
    return paras

def _looks_heading(b):
    if isinstance(b, list): return False
    cl = ' '.join(b.get('class', [])).lower()
    if re.search(r'tit|head|cap|ladillo|sub|st\b|level|chapter', cl): return True
    kids = [c for c in b.children if not (isinstance(c, NavigableString) and not c.strip())]
    if len(kids) == 1 and isinstance(kids[0], Tag) and kids[0].name in ('b', 'strong'): return True
    return False

# ------------------------------------------------------------------ PDF
def extraer_pdf(path):
    try:
        out = subprocess.run(['pdftotext', '-enc', 'UTF-8', path, '-'], capture_output=True, check=True).stdout.decode('utf-8', 'replace')
        pages = out.split('\f')
    except (FileNotFoundError, subprocess.CalledProcessError):
        # sin poppler (Windows): pypdf  ->  pip install pypdf
        from pypdf import PdfReader
        pages = [(pg.extract_text() or '') for pg in PdfReader(path).pages]
    # cabeceras repetidas: primeras/últimas líneas frecuentes
    from collections import Counter
    def key(l): return re.sub(r'\d+', '#', l.strip().lower())
    cnt = Counter()
    for pg in pages:
        ls = [l for l in pg.split('\n') if l.strip()]
        for l in ls[:2] + ls[-2:]: cnt[key(l)] += 1
    rep = {k for k, n in cnt.items() if n >= max(5, len(pages) // 12) and len(k) < 80}
    paras = []
    buf = ''; bufpag = None
    def flush():
        nonlocal buf, bufpag
        t = ws(buf)
        if t: paras.append({'sec': [], 't': t, 'notas': [], 'pag': bufpag, 'h': 0})
        buf = ''; bufpag = None
    for pi, pg in enumerate(pages, 1):
        lines = pg.split('\n')
        clean = []
        for i, l in enumerate(lines):
            s = l.strip()
            if not s: clean.append(''); continue
            if re.fullmatch(r'[\divxlIVXL\-–. ]{1,8}', s): continue  # número de página
            if key(s) in rep: continue
            clean.append(s)
        for s in clean:
            if not s:
                # línea en blanco: fin de párrafo si el anterior acaba en punto
                if re.search(r'[.!?»:"”)]\s*$', buf) and len(buf) > 200: flush()
                continue
            if bufpag is None: bufpag = pi
            if buf.endswith('-') and re.match(r'[a-záéíóúñ]', s):
                buf = buf[:-1] + s
            else:
                buf = (buf + ' ' + s) if buf else s
            if len(buf) > 1800 and re.search(r'[.!?»]\s*$', buf): flush()
    flush()
    return paras

def extraer(path):
    if path.lower().endswith('.epub'): return extraer_epub(path)
    if path.lower().endswith('.pdf'): return extraer_pdf(path)
    raise ValueError(path)
