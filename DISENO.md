# Especificación de diseño: Golómetro «Marcador» con estilo HeroUI

> 10/12/2026: la estructura del «Marcador» se mantiene y el aspecto pasa al lenguaje visual de **HeroUI v3**, hecho en CSS propio (sin React ni librerías). Valores tomados de `@heroui/styles` (`themes/default/variables.css` y `components/*.css`); el acento azul de HeroUI es verde aquí. Capa en `index.html`, bloque «Estilo HeroUI», al final de `<style>`.

> **Rediseño total, fase 1 (10/12; sin LED desde el 11/12):** el capitán recomendado y la jugada del día (`.ch`) son cromos: franja verde de 6 px, foto de 104 px con halo, nombre y cifras en Barlow Condensed 800, cifras en casillas `--panel2` (la primera en `--accFg`). «Tu jornada» usa iconos de línea (`tujIco`) en círculos `--accBg`.

> **«Videomarcador» (10/12) retirado el 11/12** por decisión del dueño («la tipografía tipo LED es una auténtica basura cutre»): **no vuelvas a usar letras LED ni de matriz de puntos**, texturas de puntos ni brillos de LED. Cifras y títulos siguen en Barlow Condensed (`--f-num`). Del Videomarcador solo queda la cuenta de los puntos del líder al abrir (`mkEncender`, con un fundido de 300 ms).

> **«Retransmisión» (10/12/2026, encima de lo anterior):** la liga como una retransmisión de noche.
> - **Navegación:** tres destinos en una isla flotante: **Liga** (`clas`), **Managers** (`eq`) y **Mi equipo** (con PIN; junta Capitán y Mercado con el selector `#miSeg`, y la barra recuerda el último en `MI_ULT`).
> - **«El marcador»** (`htmlMarcadorLiga`, en `#mkTop`): abre la Liga con el líder, sus puntos en letra condensada de 84-124 px, su ventaja y del 2.º al 4.º.
> - **Color de cada manager** (`--c` = `col(i)`): franja de 4 px a la izquierda y velo plano del 7 % (14 % el líder) en las filas de Liga y Managers.
> - **Letra:** Barlow Condensed (`--f-num`, `fuentes/`) para títulos de pestaña (52-76 px), títulos de bloque y cifras grandes; texto en la del sistema.
> - **Fondo:** único resplandor verde arriba de la página (los focos del estadio); ningún otro degradado.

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
| `--bg` | `oklch(12% .005 285.8)` | `oklch(.9702 0 0)` | Fondo de la página |
| `--panel` | `oklch(.2103 .0059 285.89)` | `oklch(1 0 0)` | Superficies (Card de HeroUI): tarjetas, tabla, «Más», barra inferior |
| `--panel2` | `oklch(.257 .0037 286.14)` | `oklch(.9524 .0013 286.37)` | Superficie dentro de una tarjeta |
| `--line` / `--sep` | `oklch(28% / 25% …)` | `oklch(90% / 92% …)` | Separadores de lista (las superficies no llevan borde: anillo `--sh-surface`) |
| `--txt` | `oklch(.9911 0 0)` | `oklch(.2103 .0059 285.89)` | Texto principal (17,3:1 / 17,7:1 sobre `--panel`) |
| `--mut` | `oklch(70.5% .015 286)` | `oklch(.50 .0138 285.94)` | Texto secundario (6,8:1 / 6,0:1 sobre `--panel`; 5,3:1 sobre `--panel2` en claro) |
| `--acc` | `oklch(.72 .17 152)` | `oklch(.52 .14 152)` | Único acento: botón principal, barra de progreso, líder |
| `--accTxt` | `oklch(.2103 …)` | `oklch(.9911 0 0)` | Texto encima de `--acc` (7,7:1 / 5,0:1) |
| `--accFg` / `--accBg` | `oklch(.80 .15 152)` / acento al 14 % | `oklch(.46 .13 152)` / acento al 12 % | Acento como texto o icono; fondo suave de chips, pestaña activa de la barra y líder (5,2:1 mínimo) |
| `--pos` / `--posBg` | = `--accFg` / `--accBg` | = `--accFg` / `--accBg` | Subidas, cifras positivas |
| `--red` / `--redBg` | `oklch(.72 .17 25)` | `oklch(.55 .2 25)` | Bajadas, saldos negativos, en directo (≥ 4,7:1) |
| `--fill` / `--fill-h` | texto al 9 % / 12 % | texto al 4,5 % / 7 % | Carril de pestañas, botones secundarios, hover |
| `--segment` | `oklch(.3964 .01 285.93)` | blanco | Pestaña elegida dentro del carril |
| `--sh-surface` | anillo blanco 10 % + 1 px de sombra | anillo negro 5 % + 1 px de sombra | Contorno de toda superficie (sustituye al borde) |
| `--sh-overlay` | anillo interior + sombra de 28 px | tres sombras suaves | Hojas laterales |

- No se usa amarillo como acento. Los colores de medalla, de posición (`--pt`, `--df`…) y de puntos de Mister (`mp-*`) son **datos**, no acento.

### Tipografía

| Rol | Fuente | Tamaño / peso | Dónde |
|---|---|---|---|
| Título de página | Sistema (`--f-body`: system-ui) | 32 px / 700, tracking −0,03 em | `.pag-t` (nombre de la pestaña) |
| Subtítulo de liga | Sistema | 13 px / 600, `--mut` | `#titulo` |
| Título de bloque | Sistema | 17 px / 650 | `.gh h2`, cabecera de hoja |
| Texto | Sistema | 15 px / 400, interlineado 1,5 | `body` |
| Secundario y notas | Sistema | 13 px, nunca menos de 12 px | `small`, `.note`, `.mas-l small` |
| Cifras | Sistema (`--f-disp` = `--f-body`) | 700, `tabular-nums`, tracking −0,01 em; 26 px en tablas | `.pts b`, KPI, pujas |

- Las fuentes están guardadas en `fuentes/` (`archivo.woff2`, `barlow-condensed-700/800.woff2`, licencia OFL) y no se cargan de internet.
- Pesos permitidos: 400, 600/650 y 700/800 (este último solo en cifras).

### Forma y espacio

| Token | Valor | Uso |
|---|---|---|
| `--r-l` | 24 px | Tarjetas, tabla, «Más», hojas en escritorio (Card de HeroUI) |
| `--r-m` | 16 px | Elementos sueltos medianos |
| Dentro de una tarjeta | 8 px | Radio concéntrico: 24 − 16 de relleno |
| `--r-s` | 12 px | Chapas, celdas |
| Píldoras | 999 px (`--r-pill`) | Botones, chips, pestañas, cinta «Ahora», indicador de la barra inferior |
| Carril de pestañas | 20 px, relleno de 4 px | `.g-tabs`, `.seg`, `.tabla-sel` |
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

#### Movimiento premium (30/12, skill `movimiento-ui` y open-ui; módulo `movimiento()` al final del script)

| Efecto | Dónde | Cómo |
|---|---|---|
| Marca que se desliza | `#nav`, `.mi-seg`, `.g-tabs`, `.seg`, `.tabla-sel`, `.tabs.ord` | Un `span.marca` detrás de los botones hace de fondo del elegido (`.con-marca`). Muelle sin rebote (rigidez 500, freno 40 → ~275 ms, curva `linear()`), solo `transform`: ancho y alto ya son los del destino y la escala sale del tamaño de antes. Al tocar, la marca sale en ese instante y la pestaña se pinta dos fotogramas después (cuenta el último toque). Si el selector se redibuja a mitad, sigue con retraso negativo. Referencia open-ui 1601041007 |
| Cifras que ruedan | Marcador (`mk|<id>`) y puntos de la clasificación (`rk|vista|orden|id`), atributos `data-rueda` y `data-v` | Solo si el valor cambia respecto al último pintado con la misma clave (directo, recargas). Una columna por cifra que cambia, 600 ms, `cubic-bezier(.23,1,.32,1)`; el valor final queda en `.rd-sr` para lectores de pantalla. En el marcador, un «+N» sube y se desvanece en 1,5 s. Referencia 1788546003 |
| Clasificación que se recoloca | `#app ul.rank` | FLIP: cada fila viene desde donde estaba cuando cambia el orden o se abre un detalle, con el mismo muelle. Referencia 1182241089 |
| Entrada escalonada | Al cambiar de pestaña (`.tab-entra`, `.entra-sola` en `#mkTop`) | Los 14 primeros bloques suben 12 px y aparecen en 300 ms, 32 ms uno tras otro; se quita a los 900 ms. Sustituye al fundido de View Transitions |
| Desplegables | Todos los `details` | `interpolate-size` y transición de `::details-content` (200 ms). En navegadores sin soporte se abren de golpe |
| Pulsar | `button`, `[role=button]`, `summary`, `.pill` | Escala .97 con la propiedad `scale` (se suma a la transformación que ya tengan); no en historias, TV, partido 3D ni estudio |

No se animan elementos que no estén a la vista ni con la pestaña del navegador en segundo plano. Con «reducir movimiento», todo se coloca al momento.

## 4. Componentes

| Componente | Clase / función | Medidas | Notas |
|---|---|---|---|
| Cabecera | `.nav` | Fondo de la página, sin línea | Escudo de 28 px y «Golómetro V2»; acciones: modo TV, buscar y actualizar |
| Botón de icono | `.acciones button` | 44 × 44 px, píldora, fondo `--fill` (hover `--fill-h`) | Botón secundario de HeroUI; «Actualizar» lleva texto |
| Cinta «Ahora» | `.cinta` | 36 px, píldora, `--panel` con `--sh-surface`, dentro de los márgenes (16 px) | Etiqueta como chip verde suave; se para al pasar el dedo y sin animación con movimiento reducido |
| Título de página | `.head` → `.pag-t` + `#titulo` | Relleno 20/16/8 px | El texto cambia en `ir()` (`PAG_T`) |
| Estado de jornada | `.av-j.vivo` | Línea, punto de 10 px en `--red` con halo de 4 px | El punto late cada 2 s (excepción documentada) |
| Selector de tabla | `.seg.tabla-sel` | Dos botones de 44 px de alto | «En directo · J#» / «General»; estado en `TABLA` y clase `body.tabla-vivo` |
| Tabla de clasificación | `ul.rank` | Superficie de 24 px; filas de 60 px con separador `--sep` | Líder con fondo `--accBg` y cifra en `--accFg` |
| Lista «Más» | `nav.mas` → `.mas-l` | Marco L1; filas de 60 px; icono de 36 px en `--panel2` | Fila con título de 15/600, descripción de 13 px y chevron; abre la hoja con `data-hoja="sec:k"` |
| Hoja lateral | `#hoja`, `.hoja-cab`, `.hoja-cuerpo` | `min(100%, 560px)`, pantalla completa en el móvil y a la derecha en escritorio | Cabecera L1 con botón «Volver» de 44 px y título de 17/650; fondo `#0008` (`#0005` en claro) |
| Tarjeta | `.card` | `--panel`, sin borde, `--sh-surface`, radio de 24 px, relleno de 16 px | Dentro de una tarjeta: `--panel2`, sin sombra, radio de 8 px |
| Pestañas / segmentado | `.g-tabs [role=tab]`, `.seg button`, `.tabla-sel button` | Carril `--fill` de 20 px con 4 px de relleno; segmentos en píldora de 36 px (44 px en táctil) | Elegido: `--segment` con sombra suave y texto `--txt`; resto `--mut` |
| Chip / filtro | `.pill`, `.jsel-t`, `.tabs .tab` | Píldora `--fill`, 36 px (44 px en táctil) | Elegido: `--accBg` y texto `--accFg` (Chip de HeroUI) |
| Botón | general | Píldora; encoge al 97 % al pulsar (sin movimiento reducido: no) | Principal en `--acc` con `--accTxt` |
| Aviso | `.aviso` | Superficie con `--sh-surface`, radio de 24 px | Versión plegable `.aviso-d` (resumen de 44 px con candado y chevron) |
| Barra inferior | `#nav` | 64 px, `--panel`, separador y sombra arriba | Iconos de 24 px; activo en `--accFg` con píldora `--accBg` de 56 × 30 px detrás del icono |
| Iconos | `ICO`, `ico(nombre, clase)` | 24 × 24, trazo 1,8, `currentColor` | Al añadir uno, mismo estilo; nada de emojis como icono |

## 5. Estados e interacciones

| Elemento | Estado | Comportamiento |
|---|---|---|
| Fila de tabla o de «Más» | Hover | Fondo `--fill` (solo con puntero que hace hover) |
| Cualquier control | Foco con teclado | `:focus-visible`: contorno de 2 px en `--acc`, desplazado 2 px (−2 px dentro de pestañas y filas) |
| Pestaña / chip | Activo | Pestaña: segmento `--segment` con sombra; chip: `--accBg` y `--accFg`; `aria-pressed` / `aria-selected` |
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
