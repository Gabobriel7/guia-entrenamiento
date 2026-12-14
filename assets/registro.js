/*
  Registro de las pruebas de avance. Cada prueba se guarda en este navegador (clave
  "guia-entrenamiento:registro") y se puede descargar como CSV para abrirla en Excel o Sheets.
  Necesita guia.js cargado antes (usa window.Guia).
*/
(function () {
  "use strict";

  var formulario = document.getElementById("form-registro");
  if (!formulario || !window.Guia) return;
  var G = window.Guia;
  var COLUMNAS = [
    ["fecha", "Fecha"], ["semana", "Semana"], ["flexiones", "Flexiones"], ["variante", "Variante"],
    ["plancha", "Plancha (s)"], ["burpees", "Burpees en 1 min"], ["nuca", "Nuca en la pared"],
    ["hueco", "Hueco lumbar"], ["lumbar", "Molestia lumbar (0-10)"], ["cuello", "Molestia cuello (0-10)"], ["notas", "Notas"]
  ];

  /**
   * Inputs: nada.
   * Return: lista de pruebas guardadas, ordenada de la más antigua a la más nueva.
   * Qué hace: lee el registro y lo ordena por fecha.
   */
  function cargar() {
    var lista = G.leer("registro", []);
    return lista.slice().sort(function (a, b) { return a.fecha < b.fecha ? -1 : a.fecha > b.fecha ? 1 : a.id - b.id; });
  }

  /**
   * Inputs: id del campo.
   * Return: el valor del campo como texto, sin espacios sobrantes.
   * Qué hace: atajo para leer el formulario.
   */
  function valor(id) {
    var campo = document.getElementById(id);
    return campo ? String(campo.value).trim() : "";
  }

  /**
   * Inputs: lista (pruebas ordenadas), clave (campo numérico), unidad (texto para mostrar).
   * Return: texto "primera → última" o "" si no hay al menos dos datos.
   * Qué hace: muestra cuánto cambió una prueba desde la primera vez.
   */
  function cambio(lista, clave, unidad) {
    var con = lista.filter(function (p) { return p[clave] !== "" && p[clave] !== undefined; });
    if (con.length < 2) return "";
    return con[0][clave] + unidad + " → " + con[con.length - 1][clave] + unidad;
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: dibuja la tabla de pruebas y el resumen de avance.
   */
  function pintar() {
    var lista = cargar();
    var cuerpo = document.getElementById("tabla-registro");
    var resumenEl = document.getElementById("resumen-registro");
    if (!lista.length) {
      cuerpo.innerHTML = '<tr><td colspan="8" class="vacio">Todavía no hay pruebas guardadas.</td></tr>';
      resumenEl.textContent = "";
      return;
    }
    var html = "";
    lista.slice().reverse().forEach(function (p) {
      html += "<tr><td>" + G.escapar(p.fecha) + "</td><td>" + G.escapar(p.semana || "—") + "</td>" +
        "<td>" + G.escapar(p.flexiones || "—") + (p.variante ? " <span class=\"suave\">(" + G.escapar(p.variante) + ")</span>" : "") + "</td>" +
        "<td>" + G.escapar(p.plancha ? p.plancha + " s" : "—") + "</td>" +
        "<td>" + G.escapar(p.burpees || "—") + "</td>" +
        "<td>" + G.escapar([p.nuca, p.hueco].filter(Boolean).join(" · ") || "—") + "</td>" +
        "<td>" + G.escapar((p.lumbar !== "" ? p.lumbar : "—") + " / " + (p.cuello !== "" ? p.cuello : "—")) +
        (p.notas ? "<br><span class=\"suave chico\">" + G.escapar(p.notas) + "</span>" : "") + "</td>" +
        '<td><button type="button" class="borrar" data-borrar="' + p.id + '">Borrar</button></td></tr>';
    });
    cuerpo.innerHTML = html;
    var partes = [];
    var f = cambio(lista, "flexiones", "");
    var pl = cambio(lista, "plancha", " s");
    var b = cambio(lista, "burpees", "");
    if (f) partes.push("flexiones " + f);
    if (pl) partes.push("plancha " + pl);
    if (b) partes.push("burpees " + b);
    resumenEl.textContent = partes.length ? "Desde tu primera prueba: " + partes.join(" · ") + "." : "";
  }

  /**
   * Inputs: e (evento de envío del formulario).
   * Return: nada.
   * Qué hace: valida y guarda una prueba nueva, y limpia los campos.
   */
  function guardarPrueba(e) {
    e.preventDefault();
    var fecha = valor("r-fecha");
    if (!/^\d{4}-\d{2}-\d{2}$/.test(fecha)) {
      alert("Pon la fecha de la prueba.");
      return;
    }
    var prueba = {
      id: Date.now(),
      fecha: fecha,
      semana: G.semanaDeFecha(fecha) || "",
      flexiones: valor("r-flexiones"),
      variante: valor("r-variante"),
      plancha: valor("r-plancha"),
      burpees: valor("r-burpees"),
      nuca: valor("r-nuca"),
      hueco: valor("r-hueco"),
      lumbar: valor("r-lumbar"),
      cuello: valor("r-cuello"),
      notas: valor("r-notas")
    };
    var lista = G.leer("registro", []);
    lista.push(prueba);
    if (!G.guardar("registro", lista)) {
      alert("Este navegador no deja guardar datos (¿modo incógnito?). Anota tus resultados en otro lado.");
      return;
    }
    formulario.reset();
    document.getElementById("r-fecha").value = G.textoFecha(G.hoyLocal());
    pintar();
  }

  /**
   * Inputs: id de la prueba a borrar.
   * Return: nada.
   * Qué hace: borra una prueba después de confirmar.
   */
  function borrar(id) {
    if (!confirm("¿Borrar esta prueba?")) return;
    G.guardar("registro", G.leer("registro", []).filter(function (p) { return String(p.id) !== String(id); }));
    pintar();
  }

  /**
   * Inputs: texto (valor de una celda).
   * Return: el texto listo para CSV (entre comillas si tiene ; comillas o saltos de línea).
   * Qué hace: evita que una nota con punto y coma desarme las columnas.
   */
  function celda(texto) {
    var t = String(texto === undefined ? "" : texto);
    return /[;"\n]/.test(t) ? '"' + t.replace(/"/g, '""') + '"' : t;
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: descarga el registro como CSV separado por punto y coma (lo que espera Excel en
   *           español) y con BOM, para que los tildes se vean bien al abrirlo.
   */
  function exportar() {
    var lista = cargar();
    var filas = [COLUMNAS.map(function (c) { return c[1]; }).join(";")];
    lista.forEach(function (p) {
      filas.push(COLUMNAS.map(function (c) { return celda(p[c[0]]); }).join(";"));
    });
    var blob = new Blob(["﻿" + filas.join("\r\n")], { type: "text/csv;charset=utf-8" });
    var enlace = document.createElement("a");
    enlace.href = URL.createObjectURL(blob);
    enlace.download = "registro-entrenamiento.csv";
    document.body.appendChild(enlace);
    enlace.click();
    setTimeout(function () { URL.revokeObjectURL(enlace.href); enlace.remove(); }, 1000);
  }

  document.getElementById("r-fecha").value = G.textoFecha(G.hoyLocal());
  formulario.addEventListener("submit", guardarPrueba);
  document.getElementById("tabla-registro").addEventListener("click", function (e) {
    var boton = e.target.closest("[data-borrar]");
    if (boton) borrar(boton.getAttribute("data-borrar"));
  });
  document.getElementById("exportar-registro").addEventListener("click", exportar);
  pintar();
})();
