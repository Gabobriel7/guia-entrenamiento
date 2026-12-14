/*
  Temporizador de la guía: rounds de box, intervalos, EMOM y descanso entre series.
  El tiempo se calcula con la hora del sistema (no contando ticks), así no se atrasa aunque el
  navegador frene la página. Los pitidos usan Web Audio y la pantalla se mantiene encendida
  con Wake Lock cuando el navegador lo permite.
*/
(function () {
  "use strict";

  var raizT = document.getElementById("temporizador");
  if (!raizT) return;

  var PREPARACION = 5;
  var el = {
    fase: document.getElementById("t-fase"),
    reloj: document.getElementById("t-reloj"),
    siguiente: document.getElementById("t-siguiente"),
    barra: document.getElementById("t-barra"),
    pantalla: raizT.querySelector(".pantalla"),
    iniciar: document.getElementById("t-iniciar"),
    reiniciar: document.getElementById("t-reiniciar"),
    sonido: document.getElementById("t-sonido")
  };
  var estado = { modo: "box", fases: [], indice: -1, finEn: 0, restanteMs: 0, corriendo: false, pausado: false, ultimoPitido: null, avisoDado: false };
  var reloj = null;
  var audio = null;
  var bloqueoPantalla = null;

  /**
   * Inputs: segundos (número).
   * Return: texto "m:ss".
   * Qué hace: formatea el tiempo para mostrarlo.
   */
  function formato(segundos) {
    var s = Math.max(0, Math.ceil(segundos));
    var m = Math.floor(s / 60);
    var r = s % 60;
    return m + ":" + (r < 10 ? "0" : "") + r;
  }

  /**
   * Inputs: id (del campo), minimo, maximo, porDefecto.
   * Return: el número del campo, acotado entre minimo y maximo.
   * Qué hace: lee un campo numérico sin romperse si está vacío o fuera de rango.
   */
  function numero(id, minimo, maximo, porDefecto) {
    var campo = document.getElementById(id);
    var n = campo ? parseInt(campo.value, 10) : NaN;
    if (isNaN(n)) n = porDefecto;
    return Math.min(maximo, Math.max(minimo, n));
  }

  /**
   * Inputs: nada (lee el modo y los ajustes de la página).
   * Return: lista de fases {nombre, segundos, tipo, aviso} lista para correr.
   * Qué hace: traduce los ajustes de cada modo a una secuencia de fases.
   */
  function armarFases() {
    var fases = [];
    var i;
    if (estado.modo === "box") {
      var rounds = numero("box-rounds", 1, 15, 3);
      var largo = numero("box-round", 30, 600, 120);
      var pausa = numero("box-descanso", 0, 300, 60);
      var aviso = document.getElementById("box-aviso").checked;
      fases.push({ nombre: "Prepárate", segundos: PREPARACION, tipo: "prep" });
      for (i = 1; i <= rounds; i++) {
        fases.push({ nombre: "Round " + i + " de " + rounds, segundos: largo, tipo: "trabajo", aviso: aviso });
        if (i < rounds && pausa > 0) fases.push({ nombre: "Descanso", segundos: pausa, tipo: "descanso" });
      }
    } else if (estado.modo === "intervalos") {
      var trabajo = numero("int-trabajo", 5, 600, 30);
      var descanso = numero("int-descanso", 0, 600, 30);
      var rondas = numero("int-rondas", 1, 50, 6);
      fases.push({ nombre: "Prepárate", segundos: PREPARACION, tipo: "prep" });
      for (i = 1; i <= rondas; i++) {
        fases.push({ nombre: "Trabajo " + i + " de " + rondas, segundos: trabajo, tipo: "trabajo" });
        if (i < rondas && descanso > 0) fases.push({ nombre: "Descanso", segundos: descanso, tipo: "descanso" });
      }
    } else if (estado.modo === "emom") {
      var minutos = numero("emom-minutos", 1, 30, 5);
      fases.push({ nombre: "Prepárate", segundos: PREPARACION, tipo: "prep" });
      for (i = 1; i <= minutos; i++) {
        fases.push({ nombre: "Minuto " + i + " de " + minutos, segundos: 60, tipo: "trabajo" });
      }
    } else {
      fases.push({ nombre: "Descanso", segundos: numero("desc-segundos", 5, 600, 90), tipo: "descanso" });
    }
    return fases;
  }

  /**
   * Inputs: fases (lista de armarFases).
   * Return: texto que resume la secuencia y su duración total.
   * Qué hace: es lo que se ve bajo el reloj antes de empezar.
   */
  function resumen(fases) {
    var total = fases.reduce(function (s, f) { return s + f.segundos; }, 0);
    var trabajo = fases.filter(function (f) { return f.tipo === "trabajo"; });
    if (estado.modo === "box") {
      return trabajo.length + " rounds de " + formato(trabajo[0].segundos) + " · total " + formato(total);
    }
    if (estado.modo === "intervalos") {
      return trabajo.length + " intervalos de " + formato(trabajo[0].segundos) + " · total " + formato(total);
    }
    if (estado.modo === "emom") {
      return "Al inicio de cada minuto haces tus repeticiones y descansas lo que sobre · total " + formato(total);
    }
    return "Toca un tiempo para empezar al tiro, o elige otro y toca Iniciar";
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: deja el temporizador detenido y muestra el resumen de los ajustes actuales.
   */
  function reiniciar() {
    detenerReloj();
    soltarPantalla();
    estado.fases = armarFases();
    estado.indice = -1;
    estado.corriendo = false;
    estado.pausado = false;
    var primera = estado.fases[0].tipo === "prep" && estado.fases[1] ? estado.fases[1] : estado.fases[0];
    el.fase.textContent = "Listo para empezar";
    el.reloj.textContent = formato(primera.segundos);
    el.siguiente.textContent = resumen(estado.fases);
    el.barra.style.width = "0%";
    el.pantalla.className = "pantalla";
    el.iniciar.textContent = "Iniciar";
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: crea el contexto de audio; los navegadores solo lo permiten después de un toque.
   */
  function prepararAudio() {
    if (audio) {
      if (audio.state === "suspended") audio.resume();
      return;
    }
    var Contexto = window.AudioContext || window.webkitAudioContext;
    if (Contexto) audio = new Contexto();
  }

  /**
   * Inputs: frecuencia (Hz), duracion (segundos), retraso (segundos desde ahora).
   * Return: nada.
   * Qué hace: hace sonar un pitido corto con subida y bajada suave de volumen.
   */
  function pitido(frecuencia, duracion, retraso) {
    if (!audio || !el.sonido.checked) return;
    var t = audio.currentTime + (retraso || 0);
    var osc = audio.createOscillator();
    var vol = audio.createGain();
    osc.type = "sine";
    osc.frequency.value = frecuencia;
    vol.gain.setValueAtTime(0.0001, t);
    vol.gain.exponentialRampToValueAtTime(0.5, t + 0.015);
    vol.gain.exponentialRampToValueAtTime(0.0001, t + duracion);
    osc.connect(vol);
    vol.connect(audio.destination);
    osc.start(t);
    osc.stop(t + duracion + 0.05);
  }

  /**
   * Inputs: tipo ("trabajo", "descanso", "aviso", "cuenta" o "fin").
   * Return: nada.
   * Qué hace: cada momento tiene su sonido, para entrenar sin mirar la pantalla.
   */
  function sonar(tipo) {
    if (tipo === "trabajo") { pitido(880, 0.25); pitido(880, 0.35, 0.3); }
    else if (tipo === "descanso") { pitido(440, 0.5); }
    else if (tipo === "aviso") { pitido(1250, 0.08); pitido(1250, 0.08, 0.15); pitido(1250, 0.08, 0.3); }
    else if (tipo === "cuenta") { pitido(660, 0.12); }
    else if (tipo === "fin") { pitido(880, 0.3); pitido(660, 0.3, 0.35); pitido(990, 0.6, 0.7); }
    if (navigator.vibrate && (tipo === "trabajo" || tipo === "descanso" || tipo === "fin")) navigator.vibrate(tipo === "fin" ? [200, 100, 200] : 200);
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: pide al navegador que no apague la pantalla mientras corre el temporizador.
   */
  function mantenerPantalla() {
    if (!("wakeLock" in navigator) || bloqueoPantalla) return;
    navigator.wakeLock.request("screen").then(function (b) {
      bloqueoPantalla = b;
      b.addEventListener("release", function () { bloqueoPantalla = null; });
    }).catch(function () { bloqueoPantalla = null; });
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: devuelve el control de la pantalla al sistema.
   */
  function soltarPantalla() {
    if (bloqueoPantalla) bloqueoPantalla.release();
    bloqueoPantalla = null;
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: detiene la actualización periódica del reloj.
   */
  function detenerReloj() {
    if (reloj) clearInterval(reloj);
    reloj = null;
  }

  /**
   * Inputs: desde (momento, en ms de performance.now(), en que empieza la fase).
   * Return: nada.
   * Qué hace: pasa a la fase siguiente, o termina si no quedan.
   */
  function siguienteFase(desde) {
    estado.indice += 1;
    if (estado.indice >= estado.fases.length) {
      terminar();
      return;
    }
    var fase = estado.fases[estado.indice];
    estado.finEn = desde + fase.segundos * 1000;
    estado.ultimoPitido = null;
    estado.avisoDado = false;
    el.pantalla.className = "pantalla " + fase.tipo;
    el.fase.textContent = fase.nombre;
    var despues = estado.fases[estado.indice + 1];
    el.siguiente.textContent = despues ? "Después: " + despues.nombre.toLowerCase() + " (" + formato(despues.segundos) + ")" : "Es la última";
    if (fase.tipo !== "prep") sonar(fase.tipo);
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: se llama varias veces por segundo; actualiza el reloj, la barra y los pitidos,
   *           y cambia de fase cuando se acaba el tiempo (aunque haya pasado más de una).
   */
  function tic() {
    var ahora = performance.now();
    while (estado.corriendo && ahora >= estado.finEn) {
      siguienteFase(estado.finEn);
    }
    if (!estado.corriendo) return;
    var fase = estado.fases[estado.indice];
    var restante = (estado.finEn - ahora) / 1000;
    var entero = Math.ceil(restante);
    el.reloj.textContent = formato(restante);
    el.barra.style.width = (100 * (1 - restante / fase.segundos)).toFixed(1) + "%";
    if (fase.aviso && !estado.avisoDado && restante <= 10 && fase.segundos > 20) {
      estado.avisoDado = true;
      sonar("aviso");
    }
    if (entero <= 3 && entero >= 1 && estado.ultimoPitido !== entero) {
      estado.ultimoPitido = entero;
      sonar("cuenta");
    }
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: termina la secuencia y muestra el cierre.
   */
  function terminar() {
    estado.corriendo = false;
    detenerReloj();
    soltarPantalla();
    sonar("fin");
    el.pantalla.className = "pantalla fin";
    el.fase.textContent = "¡Listo!";
    el.reloj.textContent = "0:00";
    el.barra.style.width = "100%";
    el.siguiente.textContent = estado.modo === "descanso" ? "A la siguiente serie" : "Buen trabajo. Toca Reiniciar para repetir";
    el.iniciar.textContent = "Iniciar";
    estado.indice = -1;
  }

  /**
   * Inputs: nada.
   * Return: nada.
   * Qué hace: el botón principal inicia, pausa o sigue según el estado.
   */
  function alternar() {
    prepararAudio();
    if (estado.corriendo) {
      estado.corriendo = false;
      estado.pausado = true;
      estado.restanteMs = estado.finEn - performance.now();
      detenerReloj();
      soltarPantalla();
      el.iniciar.textContent = "Seguir";
      return;
    }
    if (estado.pausado) {
      estado.finEn = performance.now() + estado.restanteMs;
      estado.pausado = false;
    } else {
      estado.fases = armarFases();
      estado.indice = -1;
      siguienteFase(performance.now());
    }
    estado.corriendo = true;
    el.iniciar.textContent = "Pausa";
    mantenerPantalla();
    detenerReloj();
    reloj = setInterval(tic, 100);
    tic();
  }

  /**
   * Inputs: modo ("box", "intervalos", "emom" o "descanso").
   * Return: nada.
   * Qué hace: cambia de modo, muestra sus ajustes y deja el temporizador listo.
   */
  function elegirModo(modo) {
    estado.modo = modo;
    raizT.querySelectorAll("[data-modo]").forEach(function (b) {
      b.setAttribute("aria-pressed", b.getAttribute("data-modo") === modo ? "true" : "false");
    });
    raizT.querySelectorAll("[data-ajustes]").forEach(function (a) {
      a.hidden = a.getAttribute("data-ajustes") !== modo;
    });
    reiniciar();
  }

  raizT.querySelectorAll("[data-modo]").forEach(function (b) {
    b.addEventListener("click", function () { elegirModo(b.getAttribute("data-modo")); });
  });
  raizT.querySelectorAll("[data-segundos]").forEach(function (b) {
    b.addEventListener("click", function () {
      document.getElementById("desc-segundos").value = b.getAttribute("data-segundos");
      reiniciar();
      alternar();
    });
  });
  raizT.querySelectorAll("[data-ajustes] input, [data-ajustes] select").forEach(function (c) {
    c.addEventListener("change", function () { if (!estado.corriendo && !estado.pausado) reiniciar(); });
  });
  el.iniciar.addEventListener("click", alternar);
  el.reiniciar.addEventListener("click", reiniciar);
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "visible" && estado.corriendo) mantenerPantalla();
  });

  var pedido = /[?&]modo=(box|intervalos|emom|descanso)/.exec(location.search);
  elegirModo(pedido ? pedido[1] : "box");
})();
