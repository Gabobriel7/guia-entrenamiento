# Guía de entrenamiento

Guía de 12 semanas que combina boxeo, fuerza con el propio peso y corrección de la postura de
escritorio. Hay boxeo dos tardes por semana y dos rutinas cortas en casa (flexiones, sentadillas,
burpees y compañía, partiendo de a poco). Además, diez minutos diarios para la pelvis en
anteversión ("trasero de pato"), la zona lumbar y la cabeza adelantada. Cada ejercicio trae una
figura de referencia, la dosis de cada fase y videos de técnica.

**Léela aquí:** https://gabobriel7.github.io/guia-entrenamiento/

## Qué hay en este repositorio

```
guia-entrenamiento/
├── index.html               portada: qué toca hoy y la semana en un vistazo
├── inicio/                  antes de empezar; la semana y las tres fases
├── fuerza/                  rutina A, rutina B, burpees y cardio
├── postura/                 entender tu postura, cuello y hombros, pelvis y lumbar, rutina diaria
├── box/                     técnica básica, sombra y combinaciones
├── herramientas/            temporizador de rounds e intervalos, registro de avance
├── recursos.html            glosario, fuentes y videos
├── assets/
│   ├── estilo.css           estilos, con tema claro y oscuro
│   ├── paginas.js           lista de páginas: arma el menú y los enlaces anterior/siguiente
│   ├── guia.js              lo común a todas las páginas: menú, tema, fecha de inicio, fases, videos
│   ├── temporizador.js      el temporizador
│   ├── registro.js          el registro de avance
│   └── img/                 figuras SVG, cada una con su versión para celular (-movil)
└── scripts/
    └── dibujar_figuras.py   genera todas las figuras de assets/img/
```

## Lo que la página hace por ti

- **Fecha de inicio** (en *Tu semana y las fases*): con ella la guía calcula en qué semana y fase
  vas, y en cada ejercicio resalta la dosis que te toca.
- **Portada**: muestra qué toca hoy y en qué semana vas.
- **Checklist semanal**: se reinicia sola cada lunes.
- **Temporizador**: rounds de box con aviso a 10 segundos del final, intervalos, EMOM y descanso
  entre series, con pitidos para no tener que mirar la pantalla.
- **Registro de avance**: anotas las pruebas de las semanas 1, 4, 8 y 12 y las descargas en CSV.
- **Tema claro u oscuro**, y un botón para marcar cada página como leída.

Todo se guarda en el `localStorage` del navegador. No hay cuentas ni servidor, y tus datos no
salen de tu equipo. Si cambias de navegador o de celular empiezas de cero, así que conviene
descargar el registro en CSV de vez en cuando.

## Verla en tu computador

```bash
git clone https://github.com/Gabobriel7/guia-entrenamiento.git
cd guia-entrenamiento
python3 -m http.server 8000
```

Luego abre http://localhost:8000. También funciona abriendo `index.html` con doble clic, pero así
los videos se abren en YouTube en vez de dentro de la página. El motivo es que YouTube no
reproduce videos incrustados en una página abierta como archivo local.

## Cómo editarla

**El texto de una página.** Es HTML escrito a mano: edita el archivo y recarga el navegador. Si
agregas una página nueva, súmala a `assets/paginas.js` para que aparezca en el menú y en los
enlaces anterior/siguiente.

**Números y rangos.** Los rangos se escriben `6–&#8288;10` y las series `2&nbsp;×&nbsp;8`. El
`&#8288;` (unión de palabras) y el `&nbsp;` (espacio que no se corta) evitan que un "6–10" quede
partido en dos líneas en el celular.

**Videos.** Cada video es un enlace normal a YouTube, con el id del video en `data-id`:

```html
<a class="video" data-id="QVvY6liKWVg" href="https://www.youtube.com/watch?v=QVvY6liKWVg"
   target="_blank" rel="noopener"><span class="video-texto"><strong>Título</strong><span>Canal · 6:19</span></span></a>
```

`guia.js` le pone la miniatura y, al tocarlo, lo reproduce dentro de la página desde
`youtube-nocookie.com`. Si el JavaScript fallara, el enlace igual abre el video en YouTube.

**Dosis por fase.** Cualquier elemento con `data-fase="1"`, `"2"` o `"3"` se resalta cuando estás
en esa fase.

**Figuras.** Son monitos de palitos generados con Python, usando solo la biblioteca estándar.
Cada postura se describe con ángulos en `scripts/dibujar_figuras.py`. Para corregir una, cambia
sus ángulos y vuelve a generarla:

```bash
python3 scripts/dibujar_figuras.py                       # todas las figuras
python3 scripts/dibujar_figuras.py flexiones remo        # solo las que contienen alguno de esos textos
python3 scripts/dibujar_figuras.py --catalogo catalogo   # además arma hojas para revisarlas juntas
```

La carpeta `catalogo/` está en `.gitignore`: sirve para revisar las figuras y no se publica.

## Fuentes

Las recomendaciones se basan en las directrices de la OMS sobre actividad física, en MedlinePlus,
en la guía de puestos de trabajo con computador de OSHA y en estudios publicados en PubMed. Los
enlaces están en [Glosario y fuentes](https://gabobriel7.github.io/guia-entrenamiento/recursos.html).
En diciembre de 2026 se revisó que todos los videos existan, permitan incrustarse y estén
disponibles en Chile.

## Aviso

Es material de autoestudio y no reemplaza a un kinesiólogo ni a un médico. Consulta si tienes:

- dolor que baja por la pierna o el brazo;
- hormigueo o pérdida de fuerza;
- un dolor que no mejora en algunas semanas.

Las señales de alerta están en
[Antes de empezar](https://gabobriel7.github.io/guia-entrenamiento/inicio/antes-de-empezar.html#alerta).
