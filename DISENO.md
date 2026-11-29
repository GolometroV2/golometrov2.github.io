# Especificación de diseño: Golómetro «Marcador»

Guía para los agentes y para quien toque `index.html`. Describe la web tal como está desde el lavado de imagen del 29/11/2026: PR #39, rama `claude/rediseno-ux`, copia de prueba en `previa.html`.

Las reglas de gusto están en `.ux-profile.md`: estilo Stripe, lo que está prohibido, nivel AA, tono e iconos. Este documento dice **cómo está construido** cada elemento. Si algo de aquí choca con `.ux-profile.md`, manda el perfil.

## 1. Qué es y para quién

Una liga de Mister Fantasy de siete amigos. Casi todos la miran **desde el móvil, con una mano**, varias veces al día. Lo que buscan:

- quién va ganando;
- cómo va la jornada en directo;
- a quién poner de capitán;
- qué fichar.

Los dos últimos son solo para el dueño, con PIN.

Por eso cada pestaña resuelve **una sola tarea** en la primera pantalla, y todo lo demás se abre desde «Más».

## 2. Estructura

### Patrón de cada pestaña (guía `page-patterns`)

| Pestaña | Patrón | Pantalla principal | Lo que va en «Más» (hojas) |
|---|---|---|---|
| Clasificación | 4 · Resumen (Dashboard) | Estado de la jornada, selector «En directo · J# / General», tabla y Tu jornada | El partido en 3D, Previa, Quiniela, Crónica, Podio, ¿Quién ganará la liga?, Evolución, Cara a cara, Comparador, Capitanes, Cómo juega cada uno, Récords y premios |
| Equipos | 1 · Lista (List / Index) | Selector de manager y tabla de valor de plantilla | Valor de las plantillas, Cómo es cada manager, Fichajes |
| Capitán (PIN) | 2 · Ficha (Detail / Record) | Jornada, aviso plegable, selector de manager y tu capitán | Tu once recomendado, Otras opciones, Capitanes previstos, Cuándo juegan, Rivales, ¿Cuánto fiarse? |
| Mercado (PIN) | 10 · Bandeja (Inbox) | Saldo, Tu jugada de hoy y Libres de hoy | Tu plantilla, Mesa de operaciones, Tus rivales y cómo se puja |

### Hojas laterales (guía `surfaces`)

- **Configuración:** `HOJAS` en `index.html` define cada entrada con estos campos:
  - `k`: dirección `#k`;
  - `sel` o `txt` (+ `tag`): cómo encontrar el bloque;
  - `t`: título;
  - `d`: descripción;
  - `ic`: icono;
  - `op`: solo si el bloque no está oculto;
  - `pt`: atajo al partido en 3D.
- **El bloque se mueve, no se copia.** El bloque se sigue pintando con su función de siempre dentro de la pestaña, pero escondido (`.en-biblio`). `hojaAbrir` lo **mueve** a la hoja y `hojaCerrar` lo devuelve. Por eso todo lo que lo actualiza por su `id` sigue funcionando.
- **Repintado con la hoja abierta:** si la pestaña se repinta, el `MutationObserver` lleva el bloque nuevo a la hoja.
- **Para añadir una herramienta nueva:**
  1. Pintarla como un bloque más de la pestaña (con `id`, o como grupo `htmlGrupo`).
  2. Añadir su entrada a `HOJAS`.
  - **Nunca** como tarjeta suelta en la pantalla principal.

## 3. Tokens

Están definidos en `:root`, en el bloque «Marcador». No se escriben valores sueltos: se usan las variables.

### Color

| Token | Oscuro | Claro | Uso |
|---|---|---|---|
| `--bg` | `#0f1311` | `#f3f5f3` | Fondo de la página (L0, 60 %) |
| `--panel` | `#161b18` | `#ffffff` | Tarjetas, tabla, «Más», cabecera, barra inferior (L1) |
| `--panel2` | `#1f2521` | `#eef2ef` | Controles, pastillas, hover de filas (L2) |
| `--line` | `#ffffff17` | `#1018141a` | Todos los bordes y separadores (1 px) |
| `--txt` | `#eef1ee` | `#111a15` | Texto principal (15,3:1 / 17,8:1) |
| `--mut` | `#9ba69f` | `#56635b` | Texto secundario (6,9:1 / 6,3:1) |
| `--acc` | `#2fbf71` | `#0f7b45` | Único acento: botón activo, barra, pestaña activa (10 %) |
| `--accTxt` | `#06140c` | `#ffffff` | Texto encima de `--acc` (7,9:1 / 5,3:1) |
| `--accFg` | `#55d690` | `#0b6e3d` | Acento usado como texto o icono (9,5:1 / 6,3:1) |
| `--pos` / `--posBg` | `#55d690` | `#0b7a40` | Subidas, cifras positivas |
| `--red` / `--redBg` | `#ff7a6b` | `#c3362b` | Bajadas, en directo, errores |

- No se usa amarillo como acento. Los colores de medalla, de posición (`--pt`, `--df`…) y de puntos de Mister (`mp-*`) son **datos**, no acento.

### Tipografía

| Rol | Fuente | Tamaño / peso | Dónde |
|---|---|---|---|
| Título de página | Archivo (`--f-body`) | 30 px / 700, interlineado 1,1, tracking −0,6 px | `.pag-t` (nombre de la pestaña) |
| Subtítulo de liga | Archivo | 13 px / 600, `--mut` | `#titulo` |
| Título de bloque | Archivo | 17 px / 650 | `.gh h2`, cabecera de hoja |
| Texto | Archivo | 15 px / 400, interlineado 1,5 | `body` |
| Secundario y notas | Archivo | 13 px, nunca menos de 12 px | `small`, `.note`, `.mas-l small` |
| Cifras | Barlow Condensed (`--f-disp`) | 700, `tabular-nums`; 26 px en tablas, 23 px a ≤400 px | `.pts b`, KPI, pujas |

- Las fuentes están guardadas en `fuentes/` (`archivo.woff2`, `barlow-condensed-700/800.woff2`, licencia OFL) y no se cargan de internet.
- Pesos permitidos: 400, 600/650 y 700/800 (este último solo en cifras).

### Forma y espacio

| Token | Valor | Uso |
|---|---|---|
| `--r-l` | 14 px | Tarjetas, tabla, «Más» |
| `--r-m` | 12 px | Bloques interiores |
| `--r-s` | 8 px | Chapas, celdas |
| Pastillas | 999 px | Pastillas, segmentados, pestañas de grupo |
| Relleno de tarjeta | 16 px | `.card` |
| Margen lateral | 16 px | `main`, `.head` |
| Ancho máximo | 680 px | `main`, cabecera y barra inferior centradas |
| `--navh` | 64 px | Altura de la barra inferior (el `main` la reserva abajo) |

### Movimiento

| Token | Valor | Uso |
|---|---|---|
| `--motion-100` | 100 ms | Pulsación, foco |
| `--motion-150` | 150 ms | Salidas, hover |
| `--motion-200` | 200 ms | Entrada de la hoja, cambios de estado |
| `--motion-300` | 300 ms | Animaciones de datos (podio, campo 3D, balón) |
| `--ease-out` | `cubic-bezier(.16,1,.3,1)` | Entradas |
| `--ease-in` | `cubic-bezier(.7,0,.84,0)` | Salidas |

- Solo se animan `transform` y `opacity`.
- Las excepciones están en `.ux-profile.md`.

## 4. Componentes

| Componente | Clase / función | Medidas | Notas |
|---|---|---|---|
| Cabecera | `.nav` | L1, borde inferior de 1 px | Escudo de 28 px y «Golómetro V2»; acciones: modo TV, buscar y actualizar |
| Botón de icono | `.acciones button` | 44 × 44 px, radio de 10 px, borde `--line` | «Actualizar» lleva texto («hace 2 h»), ancho automático y relleno de 12 px |
| Cinta «Ahora» | `.cinta` | 34 px de alto, `--panel2` | Etiqueta en `--acc` y resaltados en `--txt`; se para al pasar el dedo y sin animaciones |
| Título de página | `.head` → `.pag-t` + `#titulo` | Relleno 20/16/8 px | El texto cambia en `ir()` (`PAG_T`) |
| Estado de jornada | `.av-j.vivo` | Línea, punto de 10 px en `--red` con halo de 4 px | El punto late cada 2 s (excepción documentada) |
| Selector de tabla | `.seg.tabla-sel` | Dos botones de 44 px de alto | «En directo · J#» / «General»; estado en `TABLA` y clase `body.tabla-vivo` |
| Tabla de clasificación | `ul.rank` | Marco L1 de 14 px; filas de 60 px como mínimo con separador | Líder con fondo `--accBg` y cifra en `--accFg`; pulsar despliega el detalle (`.det`) |
| Lista «Más» | `nav.mas` → `.mas-l` | Marco L1; filas de 60 px; icono de 36 px en `--panel2` | Fila con título de 15/600, descripción de 13 px y chevron; abre la hoja con `data-hoja="sec:k"` |
| Hoja lateral | `#hoja`, `.hoja-cab`, `.hoja-cuerpo` | `min(100%, 560px)`, pantalla completa en el móvil y a la derecha en escritorio | Cabecera L1 con botón «Volver» de 44 px y título de 17/650; fondo `#0008` (`#0005` en claro) |
| Tarjeta | `.card` | L1, borde de 1 px, radio de 14 px, relleno de 16 px | Sin sombra ni degradado; **nunca tarjeta dentro de tarjeta** |
| Pastilla / segmentado | `.pill`, `.seg button`, `.g-tabs [role=tab]`, `.jsel-*` | L2, radio de 999 px | Activo: `--acc` con `--accTxt` |
| Aviso | `.aviso` | `--panel2`, filo izquierdo de 3 px en `--acc`, 14 px | Versión plegable `.aviso-d` (resumen de 44 px con candado y chevron) |
| Barra inferior | `#nav` | 64 px, L1, borde superior | Iconos de línea de 24 px (`ico()`) y etiqueta de 12/600; activo en `--accFg` con barra superior de 3 px |
| Iconos | `ICO`, `ico(nombre, clase)` | 24 × 24, trazo 1,8, `currentColor` | Al añadir uno, mismo estilo; nada de emojis como icono |

## 5. Estados e interacciones

| Elemento | Estado | Comportamiento |
|---|---|---|
| Fila de tabla o de «Más» | Hover | Fondo `--panel2` (sin mover nada) |
| Cualquier control | Foco con teclado | `:focus-visible`: contorno de 2 px en `--acc`, desplazado 2 px (−2 px dentro de pestañas y filas) |
| Pastilla o pestaña | Activa | Fondo `--acc` y texto `--accTxt`; `aria-pressed` / `aria-selected` |
| Fila de «Más» | Pulsar | Abre la hoja, `history.pushState` con `#k` y el foco va a «Volver» |
| Hoja | Cerrar | «Volver», Escape, el botón atrás del móvil o tocar el fondo. El bloque vuelve a la pestaña y el foco a la fila que la abrió |
| Hoja | Repintado | El bloque nuevo sustituye al viejo dentro de la hoja; la lista «Más» no se rehace si no cambia (`_firma`) |
| Pestañas de grupo | Teclado | ← → Inicio Fin, foco itinerante (`tabIndex` 0 / −1) |
| Selector de tabla | Pulsar | Cambia `TABLA` y se repinta el aviso; la general se esconde o aparece por CSS |
| Aviso de jornada empezada | Pulsar | Se despliega el detalle; el chevron gira 90° (200 ms) |

## 6. Responsive

| Ancho | Cambios |
|---|---|
| ≥ 700 px (ordenador) | Contenido centrado a 680 px; la hoja sale de lado (560 px) con el fondo oscurecido detrás |
| 375-699 px (móvil) | Una columna y la hoja a pantalla completa |
| ≤ 400 px | Menos hueco en la cabecera y cifras de 23 px en las tablas |
| ≤ 370 px | «Actualizar» se queda solo con el icono |

- Comprobar siempre a **360, 375, 390, 420 y 1280 px**: sin scroll horizontal de página y sin texto que se monte.

## 7. Casos límite

- **Nombres largos** («Julian FICHADO y GAFADO», «Mediocentro inofensivo 🧙‍♂️🪄»): hasta 2 líneas con corte por palabra y puntos suspensivos en la segunda (`.nm`). Nunca cortar una palabra a la mitad.
- **Cifras grandes** (123,13 M): en columna fija con `tabular-nums`; a ≤400 px bajan a 23 px.
- **Sin datos:** `vacioHTML(título, texto)`, con dibujo de línea monocromo (sin muñecos), qué falta y de dónde sale. Dentro del marco del bloque, nunca sustituyendo la página.
- **Cargando:**
  - si tarda más de 1 s, esqueleto `.esq` dentro del marco;
  - si tarda menos de 100 ms, nada;
  - `aria-busy` en el contenedor.
- **Datos atrasados:** aviso `.aviso` con la fecha («Los datos tienen más de un día…») y botón «Actualizar» con la antigüedad.
- **Sin PIN:** Capitán y Mercado muestran el bloqueo (`htmlBloqueo`). Las previsiones de Clasificación y Equipos van envueltas en `soloIA(...)` y no aparecen.
- **Bloque vacío u oculto:** con `op: 1` en `HOJAS`, la fila de «Más» no sale si el bloque está `hidden` (Previa, Quiniela).
- **Enlace directo** (`#previa`): se abre la hoja en cuanto la pestaña está pintada (4 s después de cargar como mucho).

## 8. Accesibilidad

- **Orden del foco:** cabecera → cinta → título → contenido principal → «Más» → barra inferior. Dentro de la hoja, el foco queda atrapado (Tab y Mayús+Tab dan la vuelta).
- **Roles:**
  - hoja: `role="dialog"`, `aria-modal="true"`, `aria-labelledby="hojaT"`;
  - grupos: `role="tablist"` / `tab` / `tabpanel` con `aria-controls`;
  - selector de tabla: `role="tablist"` con `aria-selected`;
  - «Más»: `<nav aria-label="Más de …">`;
  - aviso: `aria-live="polite"`.
- **Etiquetas:** los botones de icono llevan `aria-label` («Volver», «Buscar»…); los iconos SVG llevan `aria-hidden="true"`.
- **Botones:** 44 × 44 px como mínimo (nivel AA de `.ux-profile.md`).
- **Contraste:** todos los pares de tokens pasan AA en claro y oscuro (cifras en la tabla de color).
- **Movimiento:** `prefers-reduced-motion` para la cinta, los puntos de directo, los esqueletos y las animaciones de datos.

## 9. Cómo se comprueba antes de publicar

1. `node --check` del script de `index.html`.
2. Regresión: las 4 pestañas y **todas las hojas de «Más»** a 360, 390 y 420 px, con y sin PIN, claro y oscuro. Cero errores y sin scroll horizontal (ni en la página ni dentro de la hoja).
3. Capturas a 375 y 1280 px revisadas a ojo y `ux-audit`.
4. Mismos números que `main`: comparar el texto de cada pestaña, contando también los bloques que están en hojas. Las proyecciones «≈» varían entre cargas.
