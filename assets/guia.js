/*
  Comportamiento común de todas las páginas: menú, tema claro/oscuro, índice de la página,
  páginas leídas, casillas, videos, la fase del plan según tu fecha de inicio y lo que toca hoy.
  Todo lo que se guarda queda en este navegador (localStorage), con claves "guia-entrenamiento:...".
*/
(function () {
  "use strict";

  var raiz = document.documentElement.getAttribute("data-raiz") || ".";
  var PREFIJO = "guia-entrenamiento:";
  var DIA_MS = 24 * 60 * 60 * 1000;
  var FASES = {
    1: "Fase 1: aprender los movimientos",
    2: "Fase 2: construir la base",
    3: "Fase 3: progresar"
  };
  var SEMANAS_PRUEBA = [1, 4, 8, 12];

  /**
   * Inputs: clave (texto, sin el prefijo), porDefecto (lo que se devuelve si no hay nada guardado).
   * Return: el valor guardado, ya convertido desde JSON.
   * Qué hace: lee un dato de localStorage sin romperse si el navegador lo bloquea.
   */
  function leer(clave, porDefecto) {
    try {
      var valor = localStorage.getItem(PREFIJO + clave);
      return valor === null ? porDefecto : JSON.parse(valor);
    } catch (e) {
      return porDefecto;
    }
  }

  /**
   * Inputs: clave (texto, sin el prefijo), valor (cualquier dato que se pueda pasar a JSON).
   * Return: true si se pudo guardar, false si no.
   * Qué hace: guarda un dato en localStorage.
   */
  function guardar(clave, valor) {
    try {
      localStorage.setItem(PREFIJO + clave, JSON.stringify(valor));
      return true;
    } catch (e) {
      return false;
    }
  }

  /**
   * Inputs: texto.
   * Return: el texto con &, <, > y comillas convertidos en entidades HTML.
   * Qué hace: evita que un texto se interprete como HTML al insertarlo en la página.
   */
  function escapar(texto) {
    return String(texto).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  /**
   * Inputs: nada (usa la dirección de la página y data-raiz).
   * Return: la ruta de la página relativa a la raíz de la guía, por ejemplo "fuerza/rutina-a.html".
   * Qué hace: sirve para saber qué página marcar en el menú y cuál es la anterior y la siguiente.
   */
  function rutaActual() {
    var ruta = decodeURIComponent(location.pathname);
    var partes = ruta.split("/").filter(Boolean);
    var archivo = ruta.slice(-1) === "/" ? "index.html" : partes.pop();
    var profundidad = raiz === "." ? 0 : raiz.split("/").length;
    return partes.slice(partes.length - profundidad).concat([archivo]).join("/");
  }

  /**
   * Inputs: nada (usa window.GUIA, definido en paginas.js).
   * Return: lista plana de {ruta, titulo, modulo} en el orden de la guía.
   * Qué hace: aplana los módulos para recorrer las páginas en orden.
   */
  function todasLasPaginas() {
    var lista = [];
    (window.GUIA || []).forEach(function (m) {
      m.paginas.forEach(function (p) { lista.push({ ruta: p[0], titulo: p[1], modulo: m.modulo }); });
    });
    return lista;
  }

  /**
   * Inputs: actual (ruta de la página abierta), hecho (objeto ruta → true de las páginas leídas).
   * Return: nada.
   * Qué hace: arma el menú lateral con todos los módulos y marca la página actual y las leídas.
   */
  function construirMenu(actual, hecho) {
    var nav = document.getElementById("menu");
    if (!nav || !window.GUIA) return;
    var html = '<ul><li><a class="inicio-enlace" href="' + raiz + '/index.html"' +
      (actual === "index.html" ? ' aria-current="page"' : "") + ">Portada</a></li></ul>";
    window.GUIA.forEach(function (m) {
      html += "<h2>" + escapar(m.modulo) + "</h2><ul>";
      m.paginas.forEach(function (p) {
        html += '<li><a href="' + raiz + "/" + p[0] + '"' + (p[0] === actual ? ' aria-current="page"' : "") + ">" +
          "<span>" + escapar(p[1]) + "</span>" + (hecho[p[0]] ? '<span class="hecho" title="Leída">✓</span>' : "") + "</a></li>";
      });
      html += "</ul>";
    });
    nav.innerHTML = html;
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: desplaza el menú para que la página actual quede a la vista.
   */
  function centrarMenu() {
    var nav = document.getElementById("menu");
    var actual = nav && nav.querySelector('[aria-current="page"]');
    if (!actual) return;
    nav.scrollTop = Math.max(0, actual.offsetTop - nav.clientHeight / 2);
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: abre y cierra el menú en pantallas chicas (botón, velo oscuro y tecla Escape).
   */
  function prepararBotonMenu() {
    var boton = document.querySelector(".menu-boton");
    var nav = document.getElementById("menu");
    if (!boton || !nav) return;
    var velo = document.createElement("div");
    velo.className = "velo";
    velo.hidden = true;
    document.body.appendChild(velo);
    function abrir(si) {
      nav.classList.toggle("abierto", si);
      velo.hidden = !si;
      boton.setAttribute("aria-expanded", si ? "true" : "false");
      if (si) centrarMenu();
    }
    boton.addEventListener("click", function () { abrir(!nav.classList.contains("abierto")); });
    velo.addEventListener("click", function () { abrir(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") abrir(false); });
    nav.addEventListener("click", function (e) { if (e.target.closest("a")) abrir(false); });
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: el botón "Tema" alterna entre claro y oscuro y recuerda la elección.
   */
  function prepararTema() {
    var boton = document.querySelector(".tema-boton");
    if (!boton) return;
    boton.addEventListener("click", function () {
      var actual = document.documentElement.getAttribute("data-theme");
      if (!actual) actual = window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
      var nuevo = actual === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", nuevo);
      guardar("tema", nuevo);
    });
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: arma el índice plegable "En esta página" con los títulos h2 que tienen id.
   */
  function construirIndicePagina() {
    var destino = document.querySelector(".indice-pagina");
    var titulos = document.querySelectorAll("main h2[id]");
    if (!destino || titulos.length < 3) return;
    var html = "<details><summary>En esta página</summary><ol>";
    titulos.forEach(function (h) { html += '<li><a href="#' + h.id + '">' + escapar(h.textContent) + "</a></li>"; });
    destino.innerHTML = html + "</ol></details>";
  }

  /**
   * Inputs: actual (ruta de la página), hecho (objeto de páginas leídas).
   * Return: nada.
   * Qué hace: el botón del final marca o desmarca la página como leída y actualiza el menú.
   */
  function prepararMarcar(actual, hecho) {
    var boton = document.querySelector(".marcar");
    if (!boton) return;
    function pintar() {
      var si = !!hecho[actual];
      boton.setAttribute("aria-pressed", si ? "true" : "false");
      boton.textContent = si ? "Leída ✓ (toca para desmarcar)" : "Marcar como leída";
    }
    boton.addEventListener("click", function () {
      if (hecho[actual]) delete hecho[actual]; else hecho[actual] = true;
      guardar("hecho", hecho);
      pintar();
      construirMenu(actual, hecho);
    });
    pintar();
  }

  /**
   * Inputs: actual (ruta de la página).
   * Return: nada.
   * Qué hace: agrega al final los enlaces a la página anterior y a la siguiente según paginas.js.
   */
  function construirAnteriorSiguiente(actual) {
    var destino = document.querySelector(".anterior-siguiente");
    if (!destino) return;
    var lista = todasLasPaginas();
    var i = -1;
    lista.forEach(function (p, j) { if (p.ruta === actual) i = j; });
    var html = "";
    if (i > 0) {
      html += '<a class="ant" href="' + raiz + "/" + lista[i - 1].ruta + '"><span>Anterior</span>' + escapar(lista[i - 1].titulo) + "</a>";
    }
    var sig = i === -1 && actual === "index.html" ? lista[0] : lista[i + 1];
    if (sig) html += '<a class="sig" href="' + raiz + "/" + sig.ruta + '"><span>Siguiente</span>' + escapar(sig.titulo) + "</a>";
    destino.innerHTML = html;
  }

  /**
   * Inputs: hecho (objeto de páginas leídas).
   * Return: nada.
   * Qué hace: llena las barras de progreso (elementos con data-progreso) de la portada.
   */
  function pintarProgreso(hecho) {
    var lista = todasLasPaginas();
    document.querySelectorAll("[data-progreso]").forEach(function (el) {
      var modulo = el.getAttribute("data-progreso");
      var paginas = lista.filter(function (p) { return modulo === "todo" || p.modulo === modulo; });
      var listas = paginas.filter(function (p) { return hecho[p.ruta]; }).length;
      var barra = el.querySelector(".progreso span");
      var texto = el.querySelector(".progreso-texto");
      if (barra) barra.style.width = (paginas.length ? Math.round(100 * listas / paginas.length) : 0) + "%";
      if (texto) texto.textContent = listas + " de " + paginas.length + " páginas leídas";
    });
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: recuerda las casillas con data-check (listas que no se reinician).
   */
  function prepararChecks() {
    var marcados = leer("checks", {});
    document.querySelectorAll("input[type=checkbox][data-check]").forEach(function (caja) {
      var id = caja.getAttribute("data-check");
      caja.checked = !!marcados[id];
      caja.addEventListener("change", function () {
        if (caja.checked) marcados[id] = true; else delete marcados[id];
        guardar("checks", marcados);
      });
    });
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: a cada enlace de video (a.video con data-id) le pone la miniatura de YouTube.
   *           Al tocarlo, lo cambia por el reproductor; así la página no carga YouTube hasta
   *           que lo pides. Abierta como archivo local no se puede incrustar, y abre YouTube.
   */
  function prepararVideos() {
    document.querySelectorAll("a.video[data-id]").forEach(function (enlace) {
      var id = enlace.getAttribute("data-id");
      var miniatura = document.createElement("span");
      miniatura.className = "video-miniatura";
      miniatura.innerHTML = '<img src="https://i.ytimg.com/vi/' + encodeURIComponent(id) +
        '/hqdefault.jpg" alt="" loading="lazy" width="480" height="360"><span class="video-play"></span>';
      enlace.insertBefore(miniatura, enlace.firstChild);
      enlace.addEventListener("click", function (e) {
        if (location.protocol === "file:" || e.ctrlKey || e.metaKey || e.shiftKey || e.button !== 0) return;
        e.preventDefault();
        reproducir(enlace, id);
      });
    });
  }

  /**
   * Inputs: enlace (el a.video tocado), id (identificador del video en YouTube).
   * Return: nada.
   * Qué hace: reemplaza la tarjeta por el reproductor de YouTube (modo sin cookies) y deja un
   *           enlace para abrir el video en YouTube por si el reproductor no carga.
   */
  function reproducir(enlace, id) {
    var caja = document.createElement("div");
    caja.className = "video";
    var marco = document.createElement("div");
    marco.className = "video-marco";
    var iframe = document.createElement("iframe");
    iframe.src = "https://www.youtube-nocookie.com/embed/" + encodeURIComponent(id) + "?autoplay=1&rel=0";
    iframe.title = enlace.querySelector("strong") ? enlace.querySelector("strong").textContent : "Video";
    iframe.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
    iframe.referrerPolicy = "strict-origin-when-cross-origin";
    iframe.allowFullscreen = true;
    marco.appendChild(iframe);
    caja.appendChild(marco);
    var texto = enlace.querySelector(".video-texto").cloneNode(true);
    var abrir = document.createElement("span");
    abrir.innerHTML = '<a class="abrir" href="' + escapar(enlace.href) + '" target="_blank" rel="noopener">Abrir en YouTube</a>';
    texto.appendChild(abrir);
    caja.appendChild(texto);
    enlace.replaceWith(caja);
  }

  /**
   * Inputs: texto con una fecha "AAAA-MM-DD".
   * Return: un Date a las 00:00 hora local de ese día, o null si el texto no es una fecha.
   * Qué hace: evita el desfase de zona horaria que tiene new Date("AAAA-MM-DD").
   */
  function fechaLocal(texto) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(texto || "");
    return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null;
  }

  /**
   * Inputs: fecha (Date).
   * Return: texto "AAAA-MM-DD" de esa fecha en hora local.
   * Qué hace: es el formato que usan los campos de fecha y el que se guarda.
   */
  function textoFecha(fecha) {
    var dos = function (n) { return (n < 10 ? "0" : "") + n; };
    return fecha.getFullYear() + "-" + dos(fecha.getMonth() + 1) + "-" + dos(fecha.getDate());
  }

  /**
   * Inputs: nada.
   * Return: Date de hoy a las 00:00 hora local.
   * Qué hace: base para contar días completos.
   */
  function hoyLocal() {
    var ahora = new Date();
    return new Date(ahora.getFullYear(), ahora.getMonth(), ahora.getDate());
  }

  /**
   * Inputs: fecha (Date).
   * Return: Date del lunes de esa semana.
   * Qué hace: las semanas de la guía van de lunes a domingo.
   */
  function lunesDe(fecha) {
    var dia = (fecha.getDay() + 6) % 7;
    return new Date(fecha.getFullYear(), fecha.getMonth(), fecha.getDate() - dia);
  }

  /**
   * Inputs: inicio (Date de la fecha de inicio), hoy (Date).
   * Return: número de semana del plan (1 = la semana del inicio); 0 o menos si aún no empieza.
   * Qué hace: cuenta semanas de lunes a domingo; Math.round absorbe el cambio de hora.
   */
  function semanaDelPlan(inicio, hoy) {
    var dias = Math.round((lunesDe(hoy) - lunesDe(inicio)) / DIA_MS);
    if (hoy < inicio) return 0;
    return Math.floor(dias / 7) + 1;
  }

  /**
   * Inputs: semana (número de semana del plan).
   * Return: 1, 2 o 3.
   * Qué hace: semanas 1-2 son la fase 1, 3-6 la fase 2 y de la 7 en adelante la fase 3.
   */
  function faseDeSemana(semana) {
    if (semana <= 2) return 1;
    if (semana <= 6) return 2;
    return 3;
  }

  /**
   * Inputs: nada (lee la fecha de inicio guardada).
   * Return: {semana, fase, inicio} o null si no hay fecha de inicio.
   * Qué hace: calcula en qué semana y fase del plan estás hoy.
   */
  function estadoPlan() {
    var inicio = fechaLocal(leer("inicio", ""));
    if (!inicio) return null;
    var semana = semanaDelPlan(inicio, hoyLocal());
    return { semana: semana, fase: semana < 1 ? 1 : faseDeSemana(semana), inicio: inicio };
  }

  /**
   * Inputs: texto con una fecha "AAAA-MM-DD".
   * Return: número de semana del plan en esa fecha, o null si no hay fecha de inicio.
   * Qué hace: sirve para anotar en qué semana se hizo cada prueba del registro.
   */
  function semanaDeFecha(texto) {
    var inicio = fechaLocal(leer("inicio", ""));
    var fecha = fechaLocal(texto);
    if (!inicio || !fecha) return null;
    return semanaDelPlan(inicio, fecha);
  }

  /**
   * Inputs: estado (resultado de estadoPlan, o null).
   * Return: HTML con una frase que dice en qué semana y fase vas.
   * Qué hace: arma el texto de la caja "Hoy" y del plan.
   */
  function textoEstado(estado) {
    var plan = raiz + "/inicio/plan-semanal.html#fecha";
    if (!estado) {
      return 'Aún no eliges tu fecha de inicio. <a href="' + plan + '">Elígela en el plan</a> y cada ejercicio te mostrará la dosis de tu fase.';
    }
    if (estado.semana < 1) {
      return "Empiezas el " + estado.inicio.toLocaleDateString("es-CL", { weekday: "long", day: "numeric", month: "long" }) +
        '. Mientras, lee <a href="' + raiz + '/inicio/antes-de-empezar.html">Antes de empezar</a>.';
    }
    if (estado.semana > 12) {
      return "Vas en la semana " + estado.semana + ": ya terminaste las 12 semanas del plan. Sigue con la fase 3 subiendo de nivel, " +
        'o <a href="' + plan + '">cambia la fecha de inicio</a> para repetir el ciclo con variantes más difíciles.';
    }
    var texto = "<strong>Semana " + estado.semana + " de 12</strong> · " + FASES[estado.fase] + ".";
    if (SEMANAS_PRUEBA.indexOf(estado.semana) !== -1) {
      texto += ' Esta semana tocan las <a href="' + raiz + '/herramientas/registro.html">pruebas de avance</a>.';
    }
    return texto;
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: resalta todo lo que tenga data-fase igual a tu fase (dosis, tarjetas, filas)
   *           y escribe la semana actual donde haya un elemento data-semana-actual.
   */
  function pintarFase() {
    var estado = estadoPlan();
    document.querySelectorAll("[data-fase]").forEach(function (el) {
      el.classList.toggle("actual", !!estado && String(estado.fase) === el.getAttribute("data-fase"));
    });
    document.querySelectorAll("[data-semana-actual]").forEach(function (el) {
      el.innerHTML = textoEstado(estado);
    });
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: conecta el campo de fecha de inicio del plan: lo llena con lo guardado y,
   *           al cambiarlo, guarda la fecha y vuelve a pintar la fase.
   */
  function prepararFechaInicio() {
    var campo = document.getElementById("fecha-inicio");
    if (!campo) return;
    campo.value = leer("inicio", "");
    campo.addEventListener("change", function () {
      guardar("inicio", fechaLocal(campo.value) ? campo.value : "");
      pintarFase();
    });
    var botonHoy = document.getElementById("empezar-hoy");
    if (botonHoy) {
      botonHoy.addEventListener("click", function () {
        campo.value = textoFecha(lunesDe(hoyLocal()));
        guardar("inicio", campo.value);
        pintarFase();
      });
    }
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: resalta el día de hoy en la semana (.dia con data-dia, 1 = lunes ... 7 = domingo)
   *           y copia lo que toca hoy en la caja con data-hoy.
   */
  function marcarHoy() {
    var numero = String(((new Date()).getDay() + 6) % 7 + 1);
    var tarjeta = null;
    document.querySelectorAll(".dia[data-dia]").forEach(function (dia) {
      var es = dia.getAttribute("data-dia") === numero;
      dia.classList.toggle("hoy", es);
      if (es && !tarjeta) tarjeta = dia;
    });
    document.querySelectorAll("[data-hoy]").forEach(function (caja) {
      if (!tarjeta) return;
      var nombre = tarjeta.querySelector("h3").textContent.toLowerCase();
      var lista = tarjeta.querySelector("ul").cloneNode(true);
      caja.innerHTML = "<h2>Hoy, " + escapar(nombre) + "</h2>";
      caja.appendChild(lista);
    });
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: las casillas con data-semana-check se guardan junto al lunes de la semana;
   *           cuando empieza una semana nueva, se desmarcan solas. Además cuenta cuántas llevas.
   */
  function prepararSemanaChecks() {
    var cajas = document.querySelectorAll("input[type=checkbox][data-semana-check]");
    if (!cajas.length) return;
    var lunes = textoFecha(lunesDe(hoyLocal()));
    var datos = leer("semana", { lunes: lunes, marcados: {} });
    if (datos.lunes !== lunes) datos = { lunes: lunes, marcados: {} };
    function contar() {
      var hechas = Object.keys(datos.marcados).length;
      document.querySelectorAll("[data-semana-cuenta]").forEach(function (el) {
        el.textContent = hechas + " de " + cajas.length + " hechas esta semana";
      });
    }
    cajas.forEach(function (caja) {
      var id = caja.getAttribute("data-semana-check");
      caja.checked = !!datos.marcados[id];
      caja.addEventListener("change", function () {
        if (caja.checked) datos.marcados[id] = true; else delete datos.marcados[id];
        guardar("semana", datos);
        contar();
      });
    });
    contar();
  }

  window.Guia = { leer: leer, guardar: guardar, escapar: escapar, estadoPlan: estadoPlan, textoFecha: textoFecha, hoyLocal: hoyLocal, semanaDeFecha: semanaDeFecha };

  var actual = rutaActual();
  var hecho = leer("hecho", {});
  construirMenu(actual, hecho);
  centrarMenu();
  prepararBotonMenu();
  prepararTema();
  construirIndicePagina();
  prepararMarcar(actual, hecho);
  construirAnteriorSiguiente(actual);
  pintarProgreso(hecho);
  prepararChecks();
  prepararVideos();
  prepararFechaInicio();
  pintarFase();
  marcarHoy();
  prepararSemanaChecks();
})();
