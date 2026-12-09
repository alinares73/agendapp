"""Procesa los documentos de la carpeta 'documentos': extrae, divide en chunks, etiqueta y genera los índices de consulta."""
import sys, os, json, glob, re, time, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
from extraer import extraer
from etiquetar import chunks, etiquetar, CATS, Dedup
from pasajes import construir
from citas import AB

AQUI = os.path.dirname(os.path.abspath(__file__))
DOCS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, '..', 'documentos')
DATA = sys.argv[2] if len(sys.argv) > 2 else os.path.join(AQUI, '..', 'data')
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(AQUI, '..', 'consultas')
CACHE = os.path.join(AQUI, '.cache'); os.makedirs(CACHE, exist_ok=True)
os.makedirs(os.path.join(OUT, 'c'), exist_ok=True)
SHARD = 400   # fragmentos por archivo (la app solo descarga el trozo que necesita)
NOMBRES = json.load(open(os.path.join(AQUI, 'libros.json'), encoding='utf-8'))
def nombre(base):
    for k, v in NOMBRES.items():
        if base.replace('_', ':').startswith(k.replace('_', ':')): return v
    tit, _, aut = base.rpartition(' - ')
    return [tit.replace('_', ':'), aut, aut.split(',')[0].split()[-1] if aut else '']
JOANICOS = ('El evangelio y las cartas de Ju', 'El Cuarto Evangelio', 'La vida de Jesus segun Juan')

from pasajes import perico_biblia
PB = perico_biblia(DATA)
U, BV, NV = construir(DATA, PB)
files = sorted(f for f in glob.glob(os.path.join(DOCS, '*')) if f.lower().endswith(('.epub', '.pdf')))
# orden de prioridad para los duplicados: ePub antes que PDF; las colecciones grandes (Magisterio) al final
def prio(f):
    b = os.path.basename(f)
    return (f.lower().endswith('.pdf'), b.startswith('Magisterio'), b)
orden = sorted(files, key=prio)
ids = {f: 'L%02d' % n for n, f in enumerate(files, 1)}
DD = Dedup()
libros = []; idx_pas = {}; idx_ref = {}; at_por_pas = {}; nt_por_pas = {}
total = 0
for f in orden:
    t0 = time.time()
    base = os.path.basename(f).rsplit('.', 1)[0]
    tit, aut, corto = nombre(base)
    lid = ids[f]
    h = hashlib.md5(open(f, 'rb').read()).hexdigest()[:10]
    cf = os.path.join(CACHE, h + '.json')
    if os.path.exists(cf): paras = json.load(open(cf, encoding='utf-8'))
    else:
        paras = extraer(f); json.dump(paras, open(cf, 'w', encoding='utf-8'), ensure_ascii=False)
    cks = chunks(paras)
    pdf = f.lower().endswith('.pdf')
    defecto = 49 if any(base.startswith(j) for j in JOANICOS) else None
    etiquetar(cks, U, BV, NV, ocr=pdf, defecto=defecto)
    for i, c in enumerate(cks): c['id'] = '%s-%05d' % (lid, i)
    ndup = DD.marcar(cks)
    for i, c in enumerate(cks):
        for r in c['_rn'] if c.get('dup') else []:
            pass
        if c.get('dup'):
            c.pop('_rn', None); continue
        for pid, w, how in c['pas']:
            idx_pas.setdefault(pid, []).append([c['id'], w, how, c['cats']])
            if w >= 2 and not re.search(r'\bLecturas?\s*:', c['t']):
                for r in c['_rn']:
                    if r[0] < 46: at_por_pas.setdefault(pid, {}).setdefault(tuple(r[:5]), set()).add(c['id'])
                    elif r[0] >= 50: nt_por_pas.setdefault(pid, {}).setdefault(tuple(r[:5]), set()).add(c['id'])
        for r in c['_rn']:
            b, c1, v1, c2, v2, src = r
            for ch in range(c1, min(c2, c1 + 3) + 1):
                idx_ref.setdefault(str(b), {}).setdefault(str(ch), []).append([c['id'], v1 if ch == c1 else 1, v2 if ch == c2 else 999, src])
        c.pop('_rn', None)
    for f0 in glob.glob(os.path.join(OUT, 'c', lid + '-*.json')): os.remove(f0)
    for k in range(0, len(cks), SHARD):
        json.dump(cks[k:k + SHARD], open(os.path.join(OUT, 'c', '%s-%d.json' % (lid, k // SHARD)), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    libros.append({'id': lid, 'titulo': tit, 'autor': aut, 'corto': corto, 'shards': (len(cks) + SHARD - 1) // SHARD, 'archivo': os.path.basename(f), 'formato': 'pdf' if pdf else 'epub', 'chunks': len(cks),
                   'con_pasaje': sum(1 for c in cks if c['pas']), 'con_cita': sum(1 for c in cks if c['refs']), 'duplicados': ndup})
    total += len(cks)
    print('%s %-50s %6d chunks %5d con pasaje %5d con cita %5d dup  %.0fs' % (lid, base[:50], len(cks), libros[-1]['con_pasaje'], libros[-1]['con_cita'], ndup, time.time() - t0), flush=True)

from citas import fmt
def F(r): return fmt(dict(zip('b c1 v1 c2 v2'.split(), r)))
pas = []
for u in U:
    L = idx_pas.get(u['id'], [])
    L.sort(key=lambda x: (-x[1], x[0]))
    nlib = lambda x: (-len({i.split('-')[0] for i in x[1]}), -len(x[1]))
    ats = sorted(at_por_pas.get(u['id'], {}).items(), key=nlib)
    nts = sorted(nt_por_pas.get(u['id'], {}).items(), key=nlib)
    pas.append({'id': u['id'], 'titulo': u['titulo'], 'grupo': u['grupo'], 'citas': u['citas'], 'alias': u['alias'], 'at': u['at'],
                'at_autores': [[F(r), len({i.split('-')[0] for i in ids}), sorted(ids)[:30]] for r, ids in ats[:40]],
                'nt_autores': [[F(r), len({i.split('-')[0] for i in ids}), sorted(ids)[:30]] for r, ids in nts[:40]],
                'rangos': [list(r) for r in u['rangos']], 'n': len(L)})
    idx_pas[u['id']] = L
libros.sort(key=lambda l: l['id'])
json.dump({'shard': SHARD, 'libros': libros, 'categorias': {k: v[0] for k, v in CATS.items()}, 'abrev': AB, 'pasajes': pas},
          open(os.path.join(OUT, 'catalogo.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(idx_pas, open(os.path.join(OUT, 'indice_pasajes.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(idx_ref, open(os.path.join(OUT, 'indice_citas.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('TOTAL', total, 'chunks;', sum(1 for p in pas if p['n']), 'pasajes con textos')
