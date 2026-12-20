"""Convierte la app «Diario» generada por actualizador_meditacion/generar.py en la app «Agenda»:
nombre, botones de la portada y pantalla de Consultas (con la API de Claude).

generar.py lo llama al final; también se puede ejecutar solo:  python agenda.py   (parchea ../index.html, ../sw.js y el manifest)
"""
import os, re, sys, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

AQUI = os.path.dirname(os.path.abspath(__file__))
APP = os.path.normpath(os.path.join(AQUI, '..'))
MARCA, FIN = '/*agenda-consultas*/', '/*fin-agenda-consultas*/'
CMARCA, CFIN = '/*agenda-css*/', '/*fin-agenda-css*/'

def version_consultas(app=APP):
    h = hashlib.md5()
    for f in ('catalogo.json', 'indice_pasajes.json', 'indice_citas.json'):
        p = os.path.join(app, 'consultas', f)
        if os.path.exists(p): h.update(open(p, 'rb').read())
    return h.hexdigest()[:10]

def _rep(src, old, new):
    if src.count(old) != 1:
        sys.exit('agenda.py: no encuentro en index.html (%d veces):\n   %s' % (src.count(old), old[:120]))
    return src.replace(old, new)

def _rep1(src, old, new, done):
    """Cambia old por new; si ya está cambiado (aparece «done»), no hace nada."""
    if done in src: return src
    return _rep(src, old, new)

def parchear_index(src, cqv=None):
    cqv = cqv or version_consultas()
    js = MARCA + '\n' + open(os.path.join(AQUI, 'js', 'qrcode.min.js'), encoding='utf-8').read() + '\n' + open(os.path.join(AQUI, 'js', 'consultas.js'), encoding='utf-8').read().replace('__CQV__', cqv) + '\n' + open(os.path.join(AQUI, 'js', 'sinc.js'), encoding='utf-8').read() + '\n' + open(os.path.join(AQUI, 'js', 'marcadores.js'), encoding='utf-8').read() + '\n' + open(os.path.join(AQUI, 'js', 'libros.js'), encoding='utf-8').read() + '\n' + FIN
    css = CMARCA + open(os.path.join(AQUI, 'js', 'consultas.css'), encoding='utf-8').read() + open(os.path.join(AQUI, 'js', 'marcadores.css'), encoding='utf-8').read() + open(os.path.join(AQUI, 'js', 'libros.css'), encoding='utf-8').read() + CFIN
    # nombre
    src = re.sub(r'<title>[^<]*</title>', '<title>Agenda</title>', src, count=1)
    src = re.sub(r'<h1 id="ht">[^<]*</h1>', '<h1 id="ht">Agenda</h1>', src, count=1)
    src = src.replace("setHead('Diario',iso===today?'':'#/')", "setHead('Agenda',iso===today?'':'#/')")
    src = src.replace('<meta name="description" content="Diario con meditación diaria">', '<meta name="description" content="Agenda: liturgia, meditación y consultas sobre el Evangelio">')
    # portada: Sagrada Escritura y Meditación diaria en una línea; Consultas al final, a lo ancho
    src = _rep1(src, """'<div class="row one"><a class="btn" href="#/biblia">📖 Sagrada Escritura</a></div><div class="row one med"><a class="btn" href="#/med/'+iso+'">🙏 Meditación diaria</a></div><div class="row two"><a class="btn" href="#/docs">📚 Libros</a><a class="btn" href="#/elyyo">🕊️ Él y yo</a></div>'""",
                """'<div class="row two"><a class="btn" href="#/biblia">📖 Sagrada Escritura</a><a class="btn" href="#/med/'+iso+'">🙏 Meditación diaria</a></div><div class="row two"><a class="btn" href="#/docs">📚 Libros</a><a class="btn" href="#/elyyo">🕊️ Él y yo</a></div><div class="row one cqh"><a class="btn" href="#/cq">💬 Consultas</a></div>'""", 'href="#/cq">💬 Consultas')
    # rutas
    src = _rep1(src, "  else if(k==='docs'){setHead('Libros','#/','doc');renderDocs()}",
               "  else if(k==='docs'){setHead('Libros','#/','doc');renderDocs()}\n  else if(k==='cq'){renderCQ()}\n  else if(k==='cqa'){renderCQA(h[1])}\n  else if(k==='cqt'){renderCQT(h[1])}\n  else if(k==='cqs'){renderCQS()}", "else if(k==='cq'){renderCQ()}")
    # «←» desde la Biblia o desde un texto abierto en Consultas vuelve a la consulta (y no al índice del libro)
    src = _rep1(src, "if(useNav&&NAV.length>1&&/^(#\\/d|#\\/$)/.test(NAV[NAV.length-2]||''))goBack(backHash);",
               "if(useNav&&NAV.length>1&&/^(#\\/d|#\\/$|#\\/cq)/.test(NAV[NAV.length-2]||''))goBack(backHash);", "|#\\/cq)/.test(NAV")
    # libro Oraciones (docs/Oraciones, generado con oraciones.py) y sus marcadores
    src = catalogo(src)
    src = _rep1(src, '<button id="hstar" aria-label="Puntos marcados" style="display:none">★</button>',
                '<button id="hstar" aria-label="Puntos marcados" style="display:none">★</button><button id="hobm" aria-label="Marcar esta oración" style="display:none">☆</button>', 'id="hobm"')
    src = _rep1(src, "$('#hstar').style.display=doc==='ElYo'?'':'none';", "$('#hstar').style.display=doc==='ElYo'?'':'none';mkDoc(doc,k);", 'mkDoc(doc,k);')
    src = _rep1(src, "$('#hstar').style.display='none';bar(null);", "$('#hstar').style.display='none';if($('#hobm'))$('#hobm').style.display='none';window.onscroll=null;bar(null);", "$('#hobm').style.display='none';window.onscroll=null;")
    src = _rep1(src, "  else if(k==='cq'){renderCQ()}", "  else if(k==='obm'){renderMK()}\n  else if(k==='cq'){renderCQ()}", "k==='obm'")
    # libros enlazados: índice (#/ix/LIBRO), botones legibles y flechas (js/libros.js, docs/*/nav.json)
    src = _rep1(src, '<button id="hobm" aria-label="Marcar esta oración" style="display:none">☆</button>',
                '<button id="hobm" aria-label="Marcar esta oración" style="display:none">☆</button><button id="hix" aria-label="Índice del libro" title="Índice del libro" style="display:none">☰</button>', 'id="hix"')
    src = _rep1(src, "mkDoc(doc,k);", "mkDoc(doc,k);lbDoc(doc,k);", 'lbDoc(doc,k);')
    src = _rep1(src, "window.onscroll=null;bar(null);", "window.onscroll=null;if($('#hix'))$('#hix').style.display='none';bar(null);", "$('#hix').style.display='none'")
    src = _rep1(src, "  else if(k==='obm'){renderMK()}", "  else if(k==='obm'){renderMK()}\n  else if(k==='ix'){await renderIX(h[1],h[2])}", "k==='ix'")
    src = src.replace("else if(k==='ix'){await renderIX(h[1])}", "else if(k==='ix'){await renderIX(h[1],h[2])}")
    # código y estilos de Consultas
    if MARCA in src:
        a, b = src.index(MARCA), src.index(FIN) + len(FIN); src = src[:a] + js + src[b:]
    else: src = _rep(src, '\nfunction renderDocs(){', '\n' + js + '\nfunction renderDocs(){')
    if CMARCA in src:
        a, b = src.index(CMARCA), src.index(CFIN) + len(CFIN); src = src[:a] + css + src[b:]
    elif CSS_VIEJO_INI in src:   # primera versión, sin marcas
        a = src.index(CSS_VIEJO_INI); b = src.index('</style>', a); src = src[:a] + css + src[b:]
    else: src = _rep(src, '</style>', css + '</style>')
    return src

CSS_VIEJO_INI = '.row.one.cqh{margin-top:12px}'

def meta_oraciones():
    p = os.path.join(AQUI, 'oraciones', 'meta.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) and os.path.isdir(os.path.join(APP, 'docs', 'Oraciones')) else None

# Padres de la Iglesia: el índice enlaza a los libros aparte de Agustín, Cirilo, Crisóstomo, Orígenes y
# Andrés de Creta, pero el actualizador del Diario resuelve esos enlaces a «JP2/0» (Juan Pablo II).
PADRES_LIBROS = {'agustin': 'PAgustin', 'cirilo de jerusalen': 'PCirilo', 'juan crisostomo': 'PCrisostomo',
                 'origenes': 'POrigenes', 'homilias marianas': 'PCreta', 'andres de creta': 'PCreta'}
PADRES_APARTE = sorted(set(PADRES_LIBROS.values()))

def _sin_tildes(t):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn')

def arreglar_padres(app=APP):
    """Corrige en docs/Padres los enlaces a los libros aparte. Devuelve la versión (huella) de docs/Padres."""
    d = os.path.join(app, 'docs', 'Padres')
    if not os.path.isdir(d): return None
    h = hashlib.md5(); n = 0
    fs = sorted((f for f in os.listdir(d) if f.endswith('.html')), key=lambda f: int(f.split('.')[0]))
    for f in fs:
        p = os.path.join(d, f); s = open(p, encoding='utf-8').read()
        def rep(m):
            nonlocal n
            dest = PADRES_LIBROS.get(_sin_tildes(re.sub(r'<[^>]+>', '', m.group(2))).strip())
            if not dest: return m.group(0)
            n += 1; return '<a href="#/d/%s/0">%s</a>' % (dest, m.group(2))
        o = re.sub(r'<a href="#/d/JP2/0">()(.*?)</a>', rep, s)
        if o != s: open(p, 'w', encoding='utf-8', newline='').write(o)
        h.update(o.encode('utf-8'))
    return h.hexdigest()[:8]

def catalogo(src):
    """Ajustes al catálogo de libros (CAT.docs): Oraciones y versión de Padres."""
    mm = re.search(r'const CAT=(\{.*?\});\n', src, re.S)
    C = json.loads(mm.group(1))
    m = meta_oraciones()
    if m: C['docs']['Oraciones'] = m
    vp = arreglar_padres()
    if vp and 'Padres' in C['docs']: C['docs']['Padres']['v'] = vp
    import navlibros
    for doc, nv in navlibros.todos(APP, C['docs']).items():
        C['docs'][doc]['nv'] = nv
        if json.load(open(os.path.join(APP, 'docs', doc, 'nav.json'), encoding='utf-8'))['t']: C['docs'][doc]['ni'] = 1
    return src[:mm.start(1)] + json.dumps(C, ensure_ascii=False, separators=(',', ':')) + src[mm.end(1):]

def libro_oraciones(src):
    """Añade el libro Oraciones al catálogo de libros (CAT.docs) del index.html."""
    m = meta_oraciones()
    if not m: return src
    mm = re.search(r'const CAT=(\{.*?\});\n', src, re.S)
    C = json.loads(mm.group(1)); C['docs']['Oraciones'] = m
    return src[:mm.start(1)] + json.dumps(C, ensure_ascii=False, separators=(',', ':')) + src[mm.end(1):]

def sw_oraciones(txt):
    m = meta_oraciones(); d = re.search(r"const DOCV=(\{.*?\});", txt)
    if not d: return txt
    v = json.loads(d.group(1))
    if m: v['Oraciones'] = m['v']
    vp = arreglar_padres()
    if vp and 'Padres' in v: v['Padres'] = vp
    return txt[:d.start(1)] + json.dumps(v, ensure_ascii=False) + txt[d.end(1):]

def sw_nav(txt):
    """Versiones de docs/*/nav.json en el service worker (para no borrarlos de la caché)."""
    import navlibros
    navv = "const NAVV=%s;" % json.dumps(navlibros.hashes(APP), ensure_ascii=False, sort_keys=True)
    if 'const NAVV=' in txt: txt = re.sub(r"const NAVV=\{.*?\};", lambda m: navv, txt, count=1)
    else: txt = re.sub(r"(const DOCV=\{.*?\};)", lambda m: m.group(1) + "\n" + navv, txt, count=1)
    if 'NAVV[m[1]]' not in txt:
        txt = txt.replace("if(m&&DOCV[m[1]]&&u.searchParams.get('v')===DOCV[m[1]])ok=true;",
                          "if(m&&DOCV[m[1]]&&u.searchParams.get('v')===DOCV[m[1]])ok=true;\n    if(m&&/\\/nav\\.json$/.test(u.pathname)&&u.searchParams.get('v')===NAVV[m[1]])ok=true;")
    return txt

def parchear_sw(txt, cqv=None):
    cqv = cqv or version_consultas()
    txt = sw_oraciones(txt)
    txt = sw_nav(txt)
    txt = re.sub(r"const CACHE='[^']*';", "const CACHE='agenda';\nconst CQV='%s';" % cqv, txt, count=1)
    txt = txt.replace("k.startsWith('diariomed')", "k.startsWith('agenda')")
    txt = txt.replace("const isData=u=>/\\/(data|docs)\\//.test(u.pathname);", "const isData=u=>/\\/(data|docs|consultas)\\//.test(u.pathname);")
    txt = txt.replace("if(m&&DOCV[m[1]]&&u.searchParams.get('v')===DOCV[m[1]])ok=true;",
                      "if(m&&DOCV[m[1]]&&u.searchParams.get('v')===DOCV[m[1]])ok=true;\n    if(/\\/consultas\\//.test(u.pathname)&&u.searchParams.get('v')===CQV)ok=true;")
    txt = re.sub(r"const BUILD='([^']*)';", lambda m: "const BUILD='a%s';" % hashlib.md5((m.group(1) + cqv + open(os.path.join(AQUI, 'js', 'consultas.js'), 'rb').read().decode('utf-8', 'replace') + open(os.path.join(AQUI, 'js', 'consultas.css'), 'rb').read().decode('utf-8', 'replace')).encode()).hexdigest()[:10], txt, count=1)
    return txt.replace('/* Generado por actualizador_meditacion/generar.py - no editar a mano */', '/* Generado por actualizador_meditacion/generar.py + actualizador_agenda/agenda.py - no editar a mano */')

def parchear_manifest(txt):
    m = json.loads(txt); m.update(name='Agenda', short_name='Agenda')
    return json.dumps(m, ensure_ascii=False)

if __name__ == '__main__':
    cqv = version_consultas()
    p = os.path.join(APP, 'index.html'); s = open(p, encoding='utf-8').read()
    o = parchear_index(s, cqv)
    if o != s: open(p, 'w', encoding='utf-8', newline='').write(o)
    p = os.path.join(APP, 'sw.js'); s = open(p, encoding='utf-8').read()
    if "const CACHE='agenda'" in s:   # ya parcheado: nueva versión de los datos y del código
        s = sw_nav(sw_oraciones(s))
        s = re.sub(r"const CQV='[^']*';", "const CQV='%s';" % cqv, s)
        s = re.sub(r"const BUILD='[^']*';", "const BUILD='a%s';" % hashlib.md5(o.encode()).hexdigest()[:10], s)
        open(p, 'w', encoding='utf-8', newline='').write(s)
    else: open(p, 'w', encoding='utf-8', newline='').write(parchear_sw(s, cqv))
    p = os.path.join(APP, 'manifest.webmanifest'); s = parchear_manifest(open(p, encoding='utf-8').read())
    open(p, 'w', encoding='utf-8').write(s)
    print('Agenda: index.html, sw.js y manifest parcheados (consultas v=%s)' % cqv)
