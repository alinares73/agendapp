"""Genera el libro «Oraciones» de la app Agenda (docs/Oraciones y oraciones/meta.json)
a partir de Oraciones.pdb, con sus enlaces a la Biblia y a los demás libros.

Usa el actualizador de la app Diario (carpeta «Diario app/actualizador», sin modificarla):
lo copia a una carpeta temporal, le añade «Oraciones» a la lista de libros, lo ejecuta y se
queda solo con ese libro. Tarda unos minutos (lee los .pdb de Almudi).

    python oraciones.py                          (rutas por defecto)
    python oraciones.py --diario "C:/.../Diario app"
Después: python agenda.py  (o generar.py), commit y push.
"""
import os, sys, json, re, shutil, tempfile, subprocess, argparse
AQUI = os.path.dirname(os.path.abspath(__file__)); APP = os.path.normpath(os.path.join(AQUI, '..'))
ap = argparse.ArgumentParser(); ap.add_argument('--diario', default=os.path.join(APP, '..', 'Diario app')); a = ap.parse_args()
ACT = os.path.join(a.diario, 'actualizador')
cfg = json.load(open(os.path.join(ACT, 'config.json'), encoding='utf-8'))
PDB = cfg.get('pdb', 'pdb'); PDB = PDB if os.path.isabs(PDB) else os.path.join(ACT, PDB)
if not os.path.exists(os.path.join(PDB, 'Oraciones.pdb')): sys.exit('No encuentro Oraciones.pdb en ' + PDB)
tmp = tempfile.mkdtemp(prefix='agenda_oraciones_')
try:
    for d in ('src', 'plantillas'): shutil.copytree(os.path.join(ACT, d), os.path.join(tmp, d))
    s = open(os.path.join(ACT, 'actualizar.py'), encoding='utf-8').read()
    s, n = re.subn(r"(APP_DOCS=\[[^\]]*)\]", r"\1,'Oraciones']", s, count=1)
    if not n: sys.exit('No encuentro APP_DOCS en actualizar.py')
    open(os.path.join(tmp, 'actualizar.py'), 'w', encoding='utf-8').write(s)
    trabajo = os.path.join(AQUI, '.cache', 'oraciones'); os.makedirs(trabajo, exist_ok=True)
    out = os.path.join(tmp, 'app')
    r = subprocess.run([sys.executable, os.path.join(tmp, 'actualizar.py'), '--pdb', PDB, '--destino', out, '--trabajo', trabajo])
    if r.returncode: sys.exit('El actualizador del Diario ha fallado.')
    src = open(os.path.join(out, 'index.html'), encoding='utf-8').read()
    meta = json.loads(re.search(r'const CAT=(\{.*?\});\n', src, re.S).group(1))['docs']['Oraciones']
    dst = os.path.join(APP, 'docs', 'Oraciones')
    if os.path.isdir(dst): shutil.rmtree(dst)
    shutil.copytree(os.path.join(out, 'docs', 'Oraciones'), dst)
    os.makedirs(os.path.join(AQUI, 'oraciones'), exist_ok=True)
    json.dump(meta, open(os.path.join(AQUI, 'oraciones', 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('Oraciones: %d trozos, %d KB (versión %s). Ahora: python agenda.py' % (len(meta['starts']), meta['kb'], meta['v']))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
