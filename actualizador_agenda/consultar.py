"""Consulta de prueba: python consultar.py <carpeta consultas> "Lc 9,10-17" | "multiplicación de los panes" [categoria] [n]"""
import sys, os, json, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
from citas import detectar, fmt
from pasajes import sin_tildes

D = sys.argv[1]; Q = sys.argv[2]; CAT = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != '-' else None
N = int(sys.argv[4]) if len(sys.argv) > 4 else 12
D = D if os.path.exists(os.path.join(D, 'catalogo.json')) else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'consultas')
cat = json.load(open(os.path.join(D, 'catalogo.json'), encoding='utf-8'))
ip = json.load(open(os.path.join(D, 'indice_pasajes.json'), encoding='utf-8'))
lib = {l['id']: l for l in cat['libros']}
_ch = {}
def chunk(cid):
    l, n = cid.split('-'); k = int(n) // cat['shard']
    if (l, k) not in _ch: _ch[(l, k)] = {c['id']: c for c in json.load(open(os.path.join(D, 'c', '%s-%d.json' % (l, k)), encoding='utf-8'))}
    return _ch[(l, k)][cid]

def resolver(q):
    rs = detectar(q)
    out = []
    if rs:
        for r in rs:
            for p in cat['pasajes']:
                for (b, c1, v1, c2, v2) in p['rangos']:
                    if b != r['b']: continue
                    a = (c1, v1); z = (c2, v2); qa = (r['c1'], r['v1'] or 1); qz = (r['c2'], r['v2'])
                    if not (z < qa or qz < a): out.append(p); break
        return list({p['id']: p for p in out}.values())
    qn = sin_tildes(q); words = [w for w in re.findall(r'[a-z]{4,}', qn)]
    best = []
    for p in cat['pasajes']:
        names = [p['titulo']] + p['alias']
        sc = max(sum(1 for w in words if w in sin_tildes(n)) / max(1, len(words)) for n in names)
        if 'primera' in qn and p['id'].endswith('-2'): sc -= .5
        best.append((sc, p))
    best.sort(key=lambda x: -x[0])
    return [p for s, p in best[:3] if s >= best[0][0] - 1e-9 and s > 0.5][:2]

for p in resolver(Q):
    print('=' * 100); print(p['titulo'], '|', '; '.join(p['citas']), '|', p['n'], 'textos')
    print('AT (sinopsis):', ', '.join(p['at']))
    print('AT citado por los autores en estos textos:', ', '.join('%s (%d libros, %d textos)' % (r, nl, len(ids)) for r, nl, ids in p['at_autores'][:15]))
    L = ip.get(p['id'], [])
    if CAT: L = [x for x in L if CAT in x[3]]
    print('-- %d textos%s' % (len(L), ' de ' + CAT if CAT else ''))
    for cid, w, how, cats in L[:N]:
        c = chunk(cid); l = lib[cid.split('-')[0]]
        print('\n[%s %s] %s — %s | %s | %s %s' % (cid, w, l['autor'], l['titulo'][:40], ' > '.join((c['sec'] + [c['sub'] or ''])[-2:])[:80], how, cats))
        print('   ', c['t'][:400].replace('\n', ' '))
