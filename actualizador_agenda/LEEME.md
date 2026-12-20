# Agenda — consultas sobre los documentos

Esta carpeta prepara los datos de la función **Consultas** de la app Agenda: lee los libros de
`../documentos` (ePub y PDF), los divide en fragmentos (*chunks*) y enlaza cada fragmento con los
pasajes del Evangelio de los que habla, sus paralelos y el Antiguo Testamento.

## Cómo
En VSCode, abre esta carpeta y en el terminal:

    pip install beautifulsoup4 lxml pypdf
    python procesar.py

Lee `../documentos` y la Biblia de la app (`../data`), y escribe en `../consultas`.
La extracción de cada libro se guarda en `.cache` (por contenido): al añadir un libro nuevo solo se
lee ese; el etiquetado se rehace siempre (unos 3 minutos).

Prueba rápida desde el terminal:

    python consultar.py ../consultas "Lc 9,10-17"
    python consultar.py ../consultas "primera multiplicación de los panes" exegesis 10

(categoría opcional: historico, exegesis, teologia, at, liturgia, padres, espiritual; luego nº de resultados)

## Qué genera (`../consultas`)
- `catalogo.json`: libros, categorías y **pasajes** (203): título, citas de los paralelos
  (Mt/Mc/Lc/Jn), alias para buscar por nombre, trasfondo del AT (tabla clásica) y el AT y NT que
  **los autores citan** al comentar ese pasaje (con nº de libros y fragmentos).
- `chunks/Lxx.json`: los fragmentos de cada libro. Cada uno lleva:
  `sec` (capítulo/sección), `sub` (subtítulo), `t` (texto), `notas` (notas a pie unidas a su llamada),
  `pag` (página, en PDF), `refs` (citas bíblicas: «t» en el texto, «n» en nota),
  `pas` (pasajes: [id, peso, cómo]), `cats` (categorías) y `_sc` (puntuación de cada categoría).
  `dup` = el mismo texto ya está en otro libro (p. ej. homilías repetidas en *Magisterio* y *El año litúrgico*).
- `indice_pasajes.json`: pasaje → fragmentos ordenados por peso.
- `indice_citas.json`: libro → capítulo → fragmentos que citan ese capítulo (con versículos), para
  consultar cualquier cita, también del AT o de las cartas.

## Cómo se enlaza un fragmento con un pasaje
- **cita** (peso 3): cita explícita (Lc 3,4-7; Juan 6, 35; «Lucas (1,31)»; «(6,35)» en los libros sobre Juan…).
  Una cita muy amplia («Jn 6») pesa menos.
- **clave** (1–2): expresiones propias del pasaje («cinco panes», «Talitha qum», «hijo pródigo»…).
- **seccion** (0,8–1,2): el capítulo o la homilía trata de ese pasaje (por su título, por una línea-cita
  como «Lc 10,25-37», o porque varios fragmentos de la sección lo citan).
Se suma algo si hay varias citas o claves del mismo pasaje.

## Archivos
- `lib/pasajes_def.py`: **la sinopsis** (se puede ampliar o corregir a mano): id, título, citas de los
  paralelos, alias, claves, trasfondo AT y grupo. Los versículos de los evangelios que no cubre toman el
  título de la Biblia de la app.
- `lib/citas.py`: reconocimiento de citas en español. `lib/extraer.py`: lectura de ePub/PDF.
  `lib/etiquetar.py`: fragmentos, enlaces y categorías.

## Notas
- Los PDF son escaneados con OCR: el texto tiene erratas (más en *Gloria*) y los párrafos se cortan por
  tamaño; las notas a pie quedan dentro del texto.
- Los fragmentos contienen el texto completo de los libros: no conviene publicarlos en un repositorio público.

## Pantalla «Consultas» de la app (API de Claude)
- El código está en `js/consultas.js` y `js/consultas.css`; `agenda.py` lo mete en el `index.html`
  (y pone el nombre «Agenda», los botones de la portada y la caché propia en `sw.js`).
- `actualizador_meditacion/generar.py` llama a `agenda.py` al final, así que basta con ejecutar
  `python generar.py` como siempre. Si solo cambias las consultas (o este código), sin regenerar todo:

      python procesar.py      (si hay libros nuevos)
      python agenda.py

- En la app: ⚙ (arriba a la derecha en Consultas) para pegar la clave de la API y elegir el modelo.
- Claude usa estas herramientas sobre `../consultas`: buscar_pasaje, textos_de_pasaje (por categoría),
  textos_de_cita, buscar_texto (texto completo; la primera vez descarga todos los libros, unos 50 MB)
  y leer_contexto. Las citas textuales llevan [[id]] y enlazan con el texto en su libro (#/cqt/id).
- Las consultas archivadas se guardan en el propio navegador (localStorage), no en la carpeta.

## Libro «Oraciones» y sus marcadores
- `docs/Oraciones` sale de `Oraciones.pdb` (en `Diario app/actualizador/pdb`) con `python oraciones.py`:
  usa el actualizador del Diario (sin tocarlo) para conservar los enlaces a la Biblia y a los demás libros.
  Solo hace falta repetirlo si cambia Oraciones.pdb; luego `python agenda.py` (o `generar.py`).
- `agenda.py` lo añade al catálogo de libros y a la caché (`oraciones/meta.json`).
- Marcadores: en el libro, ☆ arriba a la derecha marca la oración que se está leyendo; la lista está al
  principio del libro, en Libros → «★ Marcadas» y en `#/obm`. Se guardan en el navegador (clave `obm`).
  Código: `js/marcadores.js` y `js/marcadores.css`.

## Libros enlazados: índice, botones y flechas

`navlibros.py` (lo llama `agenda.py`, y por tanto `generar.py`) recorre cada libro de `docs/` y escribe
`docs/<LIBRO>/nav.json` con:

- `l`: el nombre legible de cada destino de los enlaces que en el pdb original eran imágenes o iconos
  (se sacan de los títulos de la página de destino);
- `t`: el índice del libro (árbol de secciones), sacado de los menús y listas de enlaces de cada sección.

En la app (`js/libros.js` y `js/libros.css`):

- en «Libros», cada libro abre su **índice** (`#/ix/LIBRO`): secciones plegables, buscador en el índice,
  «Seguir» (donde se dejó de leer), «Portada» y «Buscar» en el texto;
- dentro del libro, las filas de iconos se convierten en **botones con nombre** (meses abreviados,
  días de la semana como L M X J V S D, la sección actual resaltada, ‹ anterior y siguiente ›);
- barra inferior con **‹ anterior · ☰ índice · siguiente ›** según la sección en la que se está leyendo,
  y botón ☰ en la cabecera.

Casos especiales:

- libros con secciones «Tipo Año» (Papa Francisco, León XIV, Benedicto XVI): el índice se agrupa por tipo
  (Ángelus, Catequesis, Discursos, Homilías…) con tarjetas; al abrir una salen los años y, al tocar un año, sus meses;
- Catecismo: un único índice (partes, secciones, capítulos, artículos, párrafos y apartados) sacado del «Índice general»
  del libro, con los números del Catecismo, del Compendio y de YouCat de cada parte (cada número enlaza a su texto);
  el Compendio y YouCat tienen su propio índice con el mismo diseño (`#/ix/Catecismo/comp` y `#/ix/Catecismo/yc`),
  sacado de sus índices del libro; los enlaces a las páginas de índice originales llevan a estos índices.

- Misal diario: el índice es un calendario (`#/ix/Misal/AAAA-MM`): «Hoy», cuadrícula del mes con el color del tiempo
  litúrgico (domingos y solemnidades en negrita), lista de los días con su título, tiempos, santos y oraciones.
  La fecha de cada día sale de su posición en el calendario de la portada del Misal (se comprueba con el día de la
  semana del título). En cada día se muestra la fecha encima del título y los botones dicen «‹ sáb 27 mar», «lun 29 mar ›».

Para rehacer solo los índices: `python actualizador_agenda/agenda.py` (o `python actualizador_agenda/navlibros.py B16 Fco`).

## Consultas archivadas en todos los dispositivos (GitHub)

`js/sinc.js`: con un token de GitHub de permiso «gist» (Consultas → ⚙), las consultas archivadas se guardan en un
gist secreto («Agenda · consultas archivadas (no borrar)») en archivos `agenda-consultas-NNN.json` (< 900 KB cada uno)
y las borradas en `agenda-borradas.json`. Se sincroniza al abrir Consultas, al archivar o borrar y con ⟳.
Al juntar gana la versión más reciente de cada consulta y lo borrado en un dispositivo se borra en los demás.
El QR de Ajustes lleva la clave de la API y el token juntos (`agenda1:` + base64) para configurar otro dispositivo.

`lib/jsQR.min.js` (jsQR 1.4.0, Apache 2.0, licencia en `lib/jsQR-LICENSE.txt`): lector de QR para Safari (iPhone/iPad), que no tiene BarcodeDetector; se carga solo al pulsar «Escanear QR».
