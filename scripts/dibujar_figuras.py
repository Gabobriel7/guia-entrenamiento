"""
Dibuja las figuras de la guía (monitos de palitos) como imágenes SVG en assets/img/.

Cada postura se describe con los ángulos de sus segmentos: tronco, cuello, brazos y piernas.
Con esos ángulos se calcula dónde queda cada articulación (cinemática directa: se parte de
la cadera y se avanza segmento por segmento), se apoya la figura en el suelo y se dibuja.
Así todas las imágenes comparten estilo y proporciones, y corregir una postura es cambiar
un par de números.

Ángulos en grados, como en matemáticas: 0 = derecha, 90 = arriba, 180 = izquierda,
270 = abajo. Las figuras de perfil miran hacia la derecha. En las de perfil, "c" es el
brazo o la pierna del lado que se ve (cerca) y "l" el del otro lado (lejos, más claro).
En las de frente, "c" es el lado derecho de la pantalla y "l" el izquierdo.

Uso, desde la carpeta del proyecto:
    python scripts/dibujar_figuras.py                       dibuja todas las imágenes
    python scripts/dibujar_figuras.py flexiones remo        solo las que contienen alguno de esos textos
    python scripts/dibujar_figuras.py --catalogo CARPETA    además arma hojas de revisión
"""
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = RAIZ / "assets" / "img"
ESCALA = 1.3

COLOR = {
    "cerca": "#34495e", "lejos": "#a6b2bf",
    "trabaja": "#e8590c", "trabaja_lejos": "#f5a874",
    "estira": "#2479c2", "estira_lejos": "#95c2e8",
    "guante": "#c62828", "guante_lejos": "#eba3a3",
    "suelo": "#b9c3cc", "colchoneta": "#cfe8e3",
    "objeto": "#e6e9ee", "objeto_borde": "#93a0ad", "madera": "#d9b98c",
    "flecha": "#0d6b61", "texto": "#46525e",
    "bien": "#1b6e3d", "mal": "#b42318",
    "panel": "#f6f7f9", "panel_borde": "#e1e5ea",
    "agua": "#6fb1e6", "mochila": "#5b7fa6", "toalla": "#f0c987",
}
LARGO = {"tronco": 50, "cuello": 8, "cabeza": 10.5, "brazo": 28, "antebrazo": 27,
         "muslo": 41, "pierna": 40, "pie": 13, "hombros": 15, "caderas": 9}
GROSOR = {"tronco": 15, "brazo": 8.5, "pierna": 10, "cuello": 7, "pie": 7}
TITULO, MARGEN, SEP = 24, 12, 10
LIMITE_MOVIL = 400

BASE = {
    "vista": "lado", "tronco": 90, "torax": None, "cuello": None, "cabeza": None,
    "brazo_c": (274, 278), "brazo_l": (268, 274),
    "pierna_c": (270, 270, 0), "pierna_l": (270, 270, 0),
    "escorzo": {}, "trabaja": (), "estira": (),
    "gluteo": True, "guantes": False, "cara": True, "pelvis": None,
}


def pol(o, ang, largo):
    """
    Inputs: o (punto x, y), ang (grados, 0 = derecha, 90 = arriba), largo (número).
    Return: el punto que queda a 'largo' de 'o' en la dirección 'ang'.
    Qué hace: trigonometría básica: coseno para avanzar en x y seno para avanzar en y.
    """
    r = math.radians(ang)
    return (o[0] + largo * math.cos(r), o[1] + largo * math.sin(r))


def mas(p, dx=0.0, dy=0.0):
    """
    Inputs: p (punto), dx y dy (desplazamientos).
    Return: el punto corrido.
    Qué hace: atajo para ubicar flechas y textos cerca de una articulación.
    """
    return (p[0] + dx, p[1] + dy)


def num(v):
    """
    Inputs: v (número).
    Return: texto con a lo más un decimal y sin ".0" al final.
    Qué hace: acorta los números del SVG para que los archivos pesen menos.
    """
    s = f"{v:.1f}"
    if s.endswith(".0"):
        s = s[:-2]
    return "0" if s == "-0" else s


def xy(p):
    """
    Inputs: p (punto con y hacia arriba).
    Return: texto "x,y" en coordenadas SVG.
    Qué hace: invierte el eje y, porque en SVG la y crece hacia abajo.
    """
    return f"{num(p[0])},{num(-p[1])}"


def forma(svg, xs, ys, margen=0.0):
    """
    Inputs: svg (texto del elemento), xs e ys (coordenadas que ocupa), margen (cuánto sobresale).
    Return: dict con el SVG y su caja (xmin, ymin, xmax, ymax).
    Qué hace: empaqueta una pieza de dibujo con el rectángulo que ocupa, para encuadrar los paneles.
    """
    return {"svg": svg, "caja": (min(xs) - margen, min(ys) - margen, max(xs) + margen, max(ys) + margen)}


def extras(opacidad=None, punteado=None):
    """
    Inputs: opacidad (0 a 1 o None), punteado (patrón como "5 4" o None).
    Return: atributos SVG opcionales como texto.
    Qué hace: evita repetir los mismos if en cada tipo de pieza.
    """
    texto = ""
    if punteado:
        texto += f' stroke-dasharray="{punteado}"'
    if opacidad is not None:
        texto += f' opacity="{opacidad}"'
    return texto


def control_por(a, m, b):
    """
    Inputs: a y b (extremos), m (punto por donde debe pasar la curva).
    Return: el punto de control de una curva cuadrática que pasa por m en su mitad.
    Qué hace: en una curva cuadrática el punto medio es (a + 2c + b) / 4; se despeja c.
    """
    return (2 * m[0] - (a[0] + b[0]) / 2, 2 * m[1] - (a[1] + b[1]) / 2)


def linea(puntos, color, grosor, curva=False, punteado=None, opacidad=None):
    """
    Inputs: puntos (lista), color, grosor, curva (con 3 puntos pasa suave por el del medio),
            punteado y opacidad opcionales.
    Return: pieza de dibujo (dict).
    Qué hace: dibuja un trazo de extremos redondeados, recto por tramos o curvo.
    """
    puntos = [tuple(p) for p in puntos]
    if curva and len(puntos) == 3:
        a, m, b = puntos
        d = f"M{xy(a)}Q{xy(control_por(a, m, b))} {xy(b)}"
    else:
        d = "M" + "L".join(xy(p) for p in puntos)
    svg = (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{num(grosor)}" '
           f'stroke-linecap="round" stroke-linejoin="round"{extras(opacidad, punteado)}/>')
    return forma(svg, [p[0] for p in puntos], [p[1] for p in puntos], grosor / 2)


def circulo(c, r, relleno, borde=None, grosor=0.0, opacidad=None, punteado=None):
    """
    Inputs: c (centro), r (radio), relleno, borde y grosor opcionales.
    Return: pieza de dibujo.
    Qué hace: dibuja un círculo.
    """
    trazo = f' stroke="{borde}" stroke-width="{num(grosor)}"' if borde else ""
    svg = (f'<circle cx="{num(c[0])}" cy="{num(-c[1])}" r="{num(r)}" fill="{relleno}"{trazo}'
           f'{extras(opacidad, punteado)}/>')
    return forma(svg, [c[0]], [c[1]], r + grosor / 2)


def elipse(c, rx, ry, ang, relleno, borde=None, grosor=0.0, opacidad=None):
    """
    Inputs: c (centro), rx y ry (radios), ang (giro en grados), relleno, borde opcional.
    Return: pieza de dibujo.
    Qué hace: dibuja una elipse girada; en SVG el giro va al revés porque la y está invertida.
    """
    trazo = f' stroke="{borde}" stroke-width="{num(grosor)}"' if borde else ""
    svg = (f'<ellipse cx="{num(c[0])}" cy="{num(-c[1])}" rx="{num(rx)}" ry="{num(ry)}" '
           f'transform="rotate({num(-ang)} {num(c[0])} {num(-c[1])})" fill="{relleno}"{trazo}{extras(opacidad)}/>')
    return forma(svg, [c[0]], [c[1]], max(rx, ry) + grosor / 2)


def poligono(puntos, relleno, borde=None, grosor=0.0, opacidad=None):
    """
    Inputs: puntos (lista), relleno, borde y grosor opcionales.
    Return: pieza de dibujo.
    Qué hace: dibuja un polígono cerrado con esquinas redondeadas por el trazo.
    """
    trazo = f' stroke="{borde}" stroke-width="{num(grosor)}" stroke-linejoin="round"' if borde else ""
    svg = f'<polygon points="{" ".join(xy(p) for p in puntos)}" fill="{relleno}"{trazo}{extras(opacidad)}/>'
    return forma(svg, [p[0] for p in puntos], [p[1] for p in puntos], grosor / 2)


def rect(x, y, ancho, alto, relleno, borde=None, grosor=1.2, radio=2.0):
    """
    Inputs: x, y (esquina inferior izquierda), ancho, alto, relleno, borde opcional, radio de esquinas.
    Return: pieza de dibujo.
    Qué hace: dibuja un rectángulo (muebles, paredes, colchoneta).
    """
    trazo = f' stroke="{borde}" stroke-width="{num(grosor)}"' if borde else ""
    svg = (f'<rect x="{num(x)}" y="{num(-(y + alto))}" width="{num(ancho)}" height="{num(alto)}" '
           f'rx="{num(radio)}" fill="{relleno}"{trazo}/>')
    return forma(svg, [x, x + ancho], [y, y + alto], grosor / 2)


def texto(p, contenido, tam=10.5, color=None, ancla="middle", peso=None):
    """
    Inputs: p (posición de la línea base), contenido, tamaño, color, ancla (start, middle, end), peso.
    Return: pieza de dibujo.
    Qué hace: escribe una etiqueta; su caja se estima con el largo del texto.
    """
    color = color or COLOR["texto"]
    ancho = 0.56 * tam * len(contenido)
    x0 = {"start": p[0], "middle": p[0] - ancho / 2, "end": p[0] - ancho}[ancla]
    grueso = f' font-weight="{peso}"' if peso else ""
    svg = (f'<text x="{num(p[0])}" y="{num(-p[1])}" font-size="{num(tam)}" fill="{color}" '
           f'text-anchor="{ancla}"{grueso}>{escape(contenido)}</text>')
    return forma(svg, [x0, x0 + ancho], [p[1] - 0.3 * tam, p[1] + 0.8 * tam])


def punta(fin, direccion, color, largo=8.5):
    """
    Inputs: fin (punto donde termina la flecha), direccion (ángulo hacia donde apunta), color, largo.
    Return: pieza de dibujo con la punta triangular.
    Qué hace: arma un triángulo que mira en la dirección de la flecha.
    """
    return poligono([fin, pol(fin, direccion + 180 - 28, largo), pol(fin, direccion + 180 + 28, largo)], color)


def flecha(puntos, color=None, grosor=2.6, doble=False, punteado=None, cabeza=8.5):
    """
    Inputs: puntos (2 para recta, 3 para curva que pasa por el del medio), color, grosor,
            doble (punta en ambos extremos), punteado, cabeza (largo de la punta).
    Return: lista de piezas (trazo y puntas).
    Qué hace: dibuja una flecha de movimiento; acorta el trazo para que la punta lo tape limpio.
    """
    color = color or COLOR["flecha"]
    if len(puntos) == 3:
        a, m, b = puntos
        c = control_por(a, m, b)
        dir_fin = math.degrees(math.atan2(b[1] - c[1], b[0] - c[0]))
        dir_ini = math.degrees(math.atan2(a[1] - c[1], a[0] - c[0]))
    else:
        a, b = puntos
        m = None
        dir_fin = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        dir_ini = dir_fin + 180
    b2 = pol(b, dir_fin + 180, cabeza * 0.59)
    a2 = pol(a, dir_ini + 180, cabeza * 0.59) if doble else a
    trazo = [a2, m, b2] if m else [a2, b2]
    piezas = [linea(trazo, color, grosor, curva=bool(m), punteado=punteado), punta(b, dir_fin, color, cabeza)]
    if doble:
        piezas.append(punta(a, dir_ini, color, cabeza))
    return piezas


def numero(c, valor, color=None, r=7.5):
    """
    Inputs: c (centro), valor (texto corto), color, r (radio).
    Return: lista de piezas: círculo con el número adentro.
    Qué hace: marca pasos o golpes con un número dentro de un círculo.
    """
    color = color or COLOR["flecha"]
    return [circulo(c, r, color), texto(mas(c, 0, -r * 0.42), str(valor), tam=r * 1.35, color="#ffffff", peso=700)]


def angulos(p):
    """
    Inputs: p (postura).
    Return: (tronco, torax, cuello, cabeza) ya resueltos.
    Qué hace: si torax, cuello o cabeza no se indican, siguen la dirección del segmento anterior.
    """
    t = p["tronco"]
    tx = p["torax"] if p["torax"] is not None else t
    cu = p["cuello"] if p["cuello"] is not None else tx
    ca = p["cabeza"] if p["cabeza"] is not None else cu
    return t, tx, cu, ca


def articulaciones(p):
    """
    Inputs: p (postura).
    Return: dict nombre → (x, y) de cada articulación, con la cadera en (0, 0).
    Qué hace: cinemática directa: parte de la cadera y avanza por cada segmento con su ángulo
              y su largo. El tronco tiene dos mitades (lumbar y torácica) para poder curvarlo.
    """
    t, tx, cu, ca = angulos(p)
    esc = p["escorzo"]
    lado = p["vista"] == "lado"
    J = {"cadera": (0.0, 0.0)}
    J["lumbar"] = pol(J["cadera"], t, LARGO["tronco"] / 2)
    J["hombro"] = pol(J["lumbar"], tx, LARGO["tronco"] / 2)
    J["nuca"] = pol(J["hombro"], cu, LARGO["cuello"])
    J["cabeza"] = pol(J["nuca"], ca, LARGO["cabeza"])
    if lado:
        J.update(hombro_c=J["hombro"], hombro_l=J["hombro"], cadera_c=J["cadera"], cadera_l=J["cadera"])
    else:
        J.update(hombro_c=pol(J["hombro"], tx - 90, LARGO["hombros"]),
                 hombro_l=pol(J["hombro"], tx + 90, LARGO["hombros"]),
                 cadera_c=pol(J["cadera"], t - 90, LARGO["caderas"]),
                 cadera_l=pol(J["cadera"], t + 90, LARGO["caderas"]))
    for s in "cl":
        a1, a2 = p["brazo_" + s]
        J["codo_" + s] = pol(J["hombro_" + s], a1, LARGO["brazo"] * esc.get("brazo_" + s, 1))
        J["mano_" + s] = pol(J["codo_" + s], a2, LARGO["antebrazo"] * esc.get("antebrazo_" + s, 1))
        l1, l2, l3 = p["pierna_" + s]
        J["rodilla_" + s] = pol(J["cadera_" + s], l1, LARGO["muslo"] * esc.get("muslo_" + s, 1))
        J["tobillo_" + s] = pol(J["rodilla_" + s], l2, LARGO["pierna"] * esc.get("pierna_" + s, 1))
        J["punta_" + s] = pol(J["tobillo_" + s], l3, LARGO["pie"] * esc.get("pie_" + s, 1 if lado else 0.5))
        J["talon_" + s] = pol(J["tobillo_" + s], l3 + 180, 3 if lado else 0)
    return J


def radio_de(p, nombre):
    """
    Inputs: p (postura), nombre (articulación).
    Return: medio grosor con que se dibuja esa articulación.
    Qué hace: permite saber dónde termina el dibujo y no solo dónde está el punto central.
    """
    if nombre == "cabeza":
        return LARGO["cabeza"]
    if nombre in ("cadera", "lumbar", "hombro"):
        return GROSOR["tronco"] / 2 if p["vista"] == "lado" else 5
    if nombre.startswith("mano"):
        return 7.5 if p["guantes"] else 4.6
    if nombre.startswith(("punta", "talon")):
        return GROSOR["pie"] / 2
    if nombre.startswith(("rodilla", "tobillo")):
        return GROSOR["pierna"] / 2
    if nombre.startswith("codo"):
        return GROSOR["brazo"] / 2
    return 4.5


def centro_gluteo(p, J):
    """
    Inputs: p (postura), J (articulaciones).
    Return: centro de la elipse del glúteo.
    Qué hace: lo ubica detrás de la cadera (atrás = tronco + 90 en figuras que miran a la derecha).
    """
    t = p["tronco"]
    return pol(pol(J["cadera"], t + 90, 5.5), t + 180, 2.5)


def resalte(p, nombre, lejos=False):
    """
    Inputs: p (postura), nombre (segmento), lejos (si está del lado que no se ve).
    Return: color de resalte, o None si ese segmento no se resalta.
    Qué hace: naranjo para el músculo que trabaja y azul para la zona que se estira.
    """
    if nombre in p["trabaja"]:
        return COLOR["trabaja_lejos" if lejos else "trabaja"]
    if nombre in p["estira"]:
        return COLOR["estira_lejos" if lejos else "estira"]
    return None


def dibujar_brazo(p, J, s, lejos=False):
    """
    Inputs: p (postura), J (articulaciones), s ("c" o "l"), lejos (si se pinta más claro).
    Return: lista de piezas del brazo.
    Qué hace: brazo y antebrazo en un solo trazo, resaltes encima y la mano (o el guante).
    """
    base = COLOR["lejos" if lejos else "cerca"]
    h, c, m = J["hombro_" + s], J["codo_" + s], J["mano_" + s]
    piezas = [linea([h, c, m], base, GROSOR["brazo"])]
    for seg, a, b in (("brazo_" + s, h, c), ("antebrazo_" + s, c, m)):
        color = resalte(p, seg, lejos)
        if color:
            piezas.append(linea([a, b], color, GROSOR["brazo"] - 1.5))
    if p["guantes"]:
        piezas.append(circulo(m, 7.5, COLOR["guante_lejos" if lejos else "guante"]))
    else:
        piezas.append(circulo(m, 4.6, base))
    return piezas


def dibujar_pierna(p, J, s, lejos=False):
    """
    Inputs: p (postura), J (articulaciones), s ("c" o "l"), lejos.
    Return: lista de piezas de la pierna.
    Qué hace: muslo y pierna en un trazo, el pie aparte y los resaltes encima.
    """
    base = COLOR["lejos" if lejos else "cerca"]
    ca, ro, to = J["cadera_" + s], J["rodilla_" + s], J["tobillo_" + s]
    piezas = [linea([ca, ro, to], base, GROSOR["pierna"])]
    if math.dist(J["talon_" + s], J["punta_" + s]) > 0.5:
        piezas.append(linea([J["talon_" + s], J["punta_" + s]], base, GROSOR["pie"]))
    for seg, a, b in (("muslo_" + s, ca, ro), ("pierna_" + s, ro, to)):
        color = resalte(p, seg, lejos)
        if color:
            piezas.append(linea([a, b], color, GROSOR["pierna"] - 1.5))
    return piezas


def dibujar_tronco_lado(p, J):
    """
    Inputs: p (postura), J (articulaciones).
    Return: lista de piezas: tronco curvo, bandas resaltadas, escápula y cuello.
    Qué hace: el tronco pasa por cadera, zona lumbar y hombro; las bandas van al frente
              (abdomen, pecho) o atrás (lumbar, espalda) según el músculo.
    """
    t, tx, cu, ca = angulos(p)
    piezas = [linea([J["cadera"], J["lumbar"], J["hombro"]], COLOR["cerca"], GROSOR["tronco"], curva=True)]
    bandas = {"abdomen": (-1, 0), "pecho": (-1, 1), "lumbar": (1, 0), "espalda": (1, 1)}
    for nombre, (sentido, mitad) in bandas.items():
        color = resalte(p, nombre)
        if not color:
            continue
        a, b = (J["cadera"], J["lumbar"]) if mitad == 0 else (J["lumbar"], J["hombro"])
        atras = (t if mitad == 0 else tx) + 90
        piezas.append(linea([pol(a, atras, 3.8 * sentido), pol(b, atras, 3.8 * sentido)], color, 6.5))
    color = resalte(p, "escapula")
    if color:
        piezas.append(elipse(pol(pol(J["lumbar"], tx, 15), tx + 90, 4.5), 7.5, 4.2, tx, color))
    piezas.append(linea([J["hombro"], J["nuca"]], resalte(p, "cuello") or COLOR["cerca"], GROSOR["cuello"]))
    return piezas


def dibujar_tronco_frente(p, J):
    """
    Inputs: p (postura), J (articulaciones).
    Return: lista de piezas: tronco (trapecio), resaltes y cuello.
    Qué hace: une hombros y caderas en un trapecio redondeado; en la vista desde arriba
              (boca abajo) las escápulas y glúteos se marcan con elipses.
    """
    t, tx, cu, ca = angulos(p)
    hl, hc, cc, cl = J["hombro_l"], J["hombro_c"], J["cadera_c"], J["cadera_l"]
    piezas = [poligono([hl, hc, cc, cl], COLOR["cerca"], COLOR["cerca"], 8)]
    medio_c = ((hc[0] + cc[0]) / 2, (hc[1] + cc[1]) / 2)
    medio_l = ((hl[0] + cl[0]) / 2, (hl[1] + cl[1]) / 2)
    for nombre, pts in (("abdomen", [medio_l, medio_c, cc, cl]), ("pecho", [hl, hc, medio_c, medio_l])):
        color = resalte(p, nombre)
        if color:
            piezas.append(poligono(pts, color, color, 3, opacidad=0.95))
    color = resalte(p, "costado")
    if color:
        a = (hc[0] + (cc[0] - hc[0]) * 0.3, hc[1] + (cc[1] - hc[1]) * 0.3)
        adentro = t + 90
        piezas.append(linea([pol(a, adentro, 3.5), pol(cc, adentro, 3.5)], color, 6.5))
    color = resalte(p, "escapulas")
    if color and p["vista"] == "arriba":
        for h, adentro in ((hc, tx + 90), (hl, tx - 90)):
            piezas.append(elipse(pol(pol(h, tx + 180, 10), adentro, 4), 6, 4.5, tx, color))
    color = resalte(p, "gluteos")
    if color:
        for c in (cc, cl):
            piezas.append(elipse(pol(c, t + 180, 2), 7, 5.5, t, color))
    piezas.append(linea([J["hombro"], J["nuca"]], resalte(p, "cuello") or COLOR["cerca"], GROSOR["cuello"]))
    return piezas


def dibujar_cabeza(p, J):
    """
    Inputs: p (postura), J (articulaciones).
    Return: lista de piezas: cabeza y, de perfil, nariz y ojo.
    Qué hace: la cara mira 90° "a la derecha" de la coronilla, así se sabe hacia dónde mira la figura.
    """
    c, r = J["cabeza"], LARGO["cabeza"]
    piezas = [circulo(c, r, COLOR["cerca"])]
    if p["vista"] == "lado" and p["cara"]:
        frente = angulos(p)[3] - 90
        nariz = [pol(c, frente + 14, r - 1.5), pol(c, frente - 8, r + 3.2), pol(c, frente - 26, r - 1.5)]
        piezas.append(poligono(nariz, COLOR["cerca"]))
        piezas.append(circulo(pol(c, frente + 24, r * 0.5), 1.5, "#ffffff"))
    return piezas


def recortar_bajo(puntos, nivel):
    """
    Inputs: puntos (polígono), nivel (altura).
    Return: la parte del polígono que queda bajo esa altura.
    Qué hace: algoritmo de Sutherland-Hodgman con un solo borde: recorre los lados y
              agrega los vértices de abajo y los cruces con la línea del nivel.
    """
    salida = []
    for i, a in enumerate(puntos):
        b = puntos[(i + 1) % len(puntos)]
        a_dentro, b_dentro = a[1] <= nivel, b[1] <= nivel
        if a_dentro:
            salida.append(a)
        if a_dentro != b_dentro:
            k = (nivel - a[1]) / (b[1] - a[1])
            salida.append((a[0] + k * (b[0] - a[0]), nivel))
    return salida


def balde(centro, ang):
    """
    Inputs: centro (cadera), ang (inclinación de la pelvis; negativo = hacia adelante en figuras que miran a la derecha).
    Return: lista de piezas: un balde con agua que representa la pelvis.
    Qué hace: gira un trapecio abierto; el agua queda siempre horizontal y, si el balde se
              inclina, se derrama por el borde más bajo.
    """
    local = [(-13, 8), (13, 8), (9, -8), (-9, -8)]
    r = math.radians(ang)
    pts = [(centro[0] + x * math.cos(r) - y * math.sin(r), centro[1] + x * math.sin(r) + y * math.cos(r))
           for x, y in local]
    nivel = min(pts[0][1], pts[1][1]) - (0.8 if abs(ang) > 5 else 3)
    agua = recortar_bajo(pts, nivel)
    piezas = [poligono(pts, "#ffffff", opacidad=0.92), poligono(agua, COLOR["agua"])]
    piezas.append(linea([pts[0], pts[3], pts[2], pts[1]], "#1f2d3a", 2.2))
    if abs(ang) > 5:
        borde = pts[1] if pts[1][1] < pts[0][1] else pts[0]
        lado = 1 if borde is pts[1] else -1
        for i, (dx, dy) in enumerate(((2, -5), (4, -11), (5.5, -17))):
            piezas.append(circulo(mas(borde, dx * lado, dy), 1.9 - i * 0.3, COLOR["agua"]))
    return piezas


def dibujar(p, J):
    """
    Inputs: p (postura), J (articulaciones ya ubicadas).
    Return: lista de piezas en el orden en que se pintan.
    Qué hace: pinta primero lo lejano y al final lo cercano, para que se tapen como en la realidad.
    """
    piezas = []
    if p["vista"] == "lado":
        piezas += dibujar_brazo(p, J, "l", lejos=True)
        piezas += dibujar_pierna(p, J, "l", lejos=True)
        if p["gluteo"]:
            color = resalte(p, "gluteo") or COLOR["cerca"]
            piezas.append(elipse(centro_gluteo(p, J), 9.5, 7.8, p["tronco"] + 90, color))
        piezas += dibujar_tronco_lado(p, J)
        piezas += dibujar_cabeza(p, J)
        piezas += dibujar_pierna(p, J, "c")
        piezas += dibujar_brazo(p, J, "c")
    else:
        if p["vista"] == "arriba":
            piezas += dibujar_brazo(p, J, "l") + dibujar_brazo(p, J, "c")
        piezas += dibujar_pierna(p, J, "l") + dibujar_pierna(p, J, "c")
        piezas += dibujar_tronco_frente(p, J)
        piezas += dibujar_cabeza(p, J)
        if p["vista"] == "frente":
            piezas += dibujar_brazo(p, J, "l") + dibujar_brazo(p, J, "c")
    if p["pelvis"] is not None:
        piezas += balde(J["cadera"], p["pelvis"])
    return piezas


def monito(dx=0.0, elevar=0.0, anclar=None, **cambios):
    """
    Inputs: dx (corrimiento horizontal), elevar (altura extra, para saltos),
            anclar (tupla (articulación, altura) para apoyar esa parte a esa altura),
            cambios (claves de postura que reemplazan las de BASE).
    Return: (piezas, J): lo que se dibuja y las articulaciones ya ubicadas.
    Qué hace: calcula las articulaciones, apoya la figura en el suelo (y = 0) usando su
              punto más bajo, y la dibuja.
    """
    p = dict(BASE)
    p.update(cambios)
    J = articulaciones(p)
    if anclar:
        nombre, altura = anclar
        dy = altura - (J[nombre][1] - radio_de(p, nombre))
    else:
        bajos = [J[k][1] - radio_de(p, k) for k in J if k != "nuca"]
        if p["gluteo"] and p["vista"] == "lado":
            bajos.append(centro_gluteo(p, J)[1] - 8.5)
        dy = -min(bajos)
    J = {k: (v[0] + dx, v[1] + dy + elevar) for k, v in J.items()}
    return dibujar(p, J), J


def panel(titulo, piezas, suelo=True, colchoneta=False, tono=None, recorte=None, zoom=1.0):
    """
    Inputs: titulo, piezas, suelo (dibuja la línea del suelo), colchoneta, tono ("bien", "mal" o None),
            recorte (caja que se muestra, para acercar), zoom (aumento).
    Return: dict con todo lo necesario para ubicarlo en la imagen.
    Qué hace: agrupa los datos de un cuadro de la imagen.
    """
    return {"titulo": titulo, "piezas": piezas, "suelo": suelo, "colchoneta": colchoneta,
            "tono": tono, "recorte": recorte, "zoom": zoom}


def caja_de(piezas):
    """
    Inputs: piezas (lista).
    Return: la caja (xmin, ymin, xmax, ymax) que las contiene a todas.
    Qué hace: une las cajas de cada pieza.
    """
    x0, y0, x1, y1 = zip(*(p["caja"] for p in piezas))
    return (min(x0), min(y0), max(x1), max(y1))


def preparar(pn):
    """
    Inputs: pn (panel).
    Return: (piezas con suelo y colchoneta agregados, caja a mostrar).
    Qué hace: agrega el suelo bajo la figura y calcula el encuadre.
    """
    piezas = list(pn["piezas"])
    x0, y0, x1, y1 = caja_de(piezas)
    fondo = []
    if pn["colchoneta"]:
        fondo.append(rect(x0 - 8, -4, (x1 - x0) + 16, 4, COLOR["colchoneta"], radio=2))
    if pn["suelo"]:
        base = -4 if pn["colchoneta"] else 0
        fondo.append(linea([(x0 - 16, base - 1), (x1 + 16, base - 1)], COLOR["suelo"], 2))
    piezas = fondo + piezas
    return piezas, pn["recorte"] or caja_de(piezas)


def ancho_titulo(pn):
    """
    Inputs: pn (panel).
    Return: ancho aproximado que necesita su título.
    Qué hace: estima el largo del texto en negrita de 12 px para que el título no se corte.
    """
    largo = len(pn["titulo"]) + (2 if pn["tono"] else 0)
    return largo * 12 * 0.6 + 22


def componer(nombre, preparados, paneles, columnas, alt):
    """
    Inputs: nombre, preparados (piezas y caja de cada panel), paneles, columnas, alt.
    Return: (svg completo, (ancho, alto), interior).
    Qué hace: ubica los paneles en una grilla: todos del mismo ancho y cada fila con el alto
              de su panel más alto. Dentro de cada cuadro centra el dibujo y lo apoya abajo.
    """
    tamanos = [((c[2] - c[0]) * pn["zoom"], (c[3] - c[1]) * pn["zoom"]) for (_, c), pn in zip(preparados, paneles)]
    ancho = max(max(w + 2 * MARGEN, ancho_titulo(pn)) for (w, _), pn in zip(tamanos, paneles))
    filas = math.ceil(len(paneles) / columnas)
    altos = [0.0] * filas
    for i, (_, h) in enumerate(tamanos):
        altos[i // columnas] = max(altos[i // columnas], h + 2 * MARGEN + TITULO)
    total_w = columnas * ancho + (columnas - 1) * SEP
    total_h = sum(altos) + (filas - 1) * SEP
    partes = []
    for i, ((piezas, caja), pn) in enumerate(zip(preparados, paneles)):
        fila = i // columnas
        ox = (i % columnas) * (ancho + SEP)
        oy = sum(altos[:fila]) + fila * SEP
        alto = altos[fila]
        z = pn["zoom"]
        x0, y0, x1, y1 = caja
        tx = ox + ancho / 2 - z * (x0 + x1) / 2
        ty = oy + alto - MARGEN + z * y0
        partes.append(f'<rect x="{num(ox)}" y="{num(oy)}" width="{num(ancho)}" height="{num(alto)}" rx="10" '
                      f'fill="{COLOR["panel"]}" stroke="{COLOR["panel_borde"]}"/>')
        color = {"bien": COLOR["bien"], "mal": COLOR["mal"]}.get(pn["tono"], COLOR["texto"])
        prefijo = {"bien": "✓ ", "mal": "✗ "}.get(pn["tono"], "")
        partes.append(f'<text x="{num(ox + 11)}" y="{num(oy + 18)}" font-size="12" font-weight="600" '
                      f'fill="{color}">{escape(prefijo + pn["titulo"])}</text>')
        recorte = ""
        if pn["recorte"]:
            cid = f"r-{nombre}-{i}"
            partes.append(f'<clipPath id="{cid}"><rect x="{num(x0)}" y="{num(-y1)}" width="{num(x1 - x0)}" '
                          f'height="{num(y1 - y0)}"/></clipPath>')
            recorte = f' clip-path="url(#{cid})"'
        escala = f" scale({num(z)})" if z != 1 else ""
        partes.append(f'<g transform="translate({num(tx)} {num(ty)}){escala}"{recorte}>'
                      + "".join(p["svg"] for p in piezas) + "</g>")
    interior = "".join(partes)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {num(total_w)} {num(total_h)}" '
           f'width="{num(total_w * ESCALA)}" height="{num(total_h * ESCALA)}" role="img" '
           f'aria-label="{escape(alt)}" font-family="system-ui, -apple-system, Segoe UI, Roboto, Noto Sans, '
           f'Ubuntu, sans-serif"><title>{escape(alt)}</title>{interior}</svg>\n')
    return svg, (total_w, total_h), interior, ancho


def imagen(nombre, paneles, columnas=None, alt=""):
    """
    Inputs: nombre (archivo sin extensión), paneles, columnas (por fila en pantalla ancha), alt (descripción).
    Return: lista de (nombre, svg, (ancho, alto), interior): la versión normal y, si hace falta,
            una versión para celular con menos columnas.
    Qué hace: compone la imagen; si es más ancha que un celular, la vuelve a componer con los
              cuadros apilados para que no se vean diminutos.
    """
    columnas = columnas or len(paneles)
    preparados = [preparar(pn) for pn in paneles]
    svg, tam, interior, ancho = componer(nombre, preparados, paneles, columnas, alt)
    salida = [(nombre, svg, tam, interior)]
    if tam[0] > LIMITE_MOVIL and columnas > 1:
        cols = 1
        for c in range(columnas - 1, 0, -1):
            if c * ancho + (c - 1) * SEP <= LIMITE_MOVIL:
                cols = c
                break
        svg_m, tam_m, interior_m, _ = componer(nombre + "-m", preparados, paneles, cols, alt)
        salida.append((nombre + "-movil", svg_m, tam_m, interior_m))
    return salida


# ---------------------------------------------------------------------------------------------
# Objetos y señales que acompañan a las figuras
# ---------------------------------------------------------------------------------------------

def pared(x, alto=200, grosor=9, hacia="izq"):
    """
    Inputs: x (cara de la pared que toca la figura), alto, grosor, hacia (lado donde está el muro).
    Return: lista con la pared.
    Qué hace: dibuja un muro vertical que parte del suelo.
    """
    x0 = x - grosor if hacia == "izq" else x
    return [rect(x0, 0, grosor, alto, COLOR["objeto"], COLOR["objeto_borde"], 1.2, 1.5)]


def banco(x0, x1, alto, respaldo=None, alto_respaldo=40):
    """
    Inputs: x0 y x1 (extremos del asiento), alto (altura del asiento), respaldo ("izq", "der" o None).
    Return: lista de piezas de una silla o banco simple.
    Qué hace: asiento, dos patas y, si se pide, respaldo.
    """
    piezas = [rect(x0 + 3, 0, 4, alto - 5, COLOR["madera"], COLOR["objeto_borde"], 1, 1),
              rect(x1 - 7, 0, 4, alto - 5, COLOR["madera"], COLOR["objeto_borde"], 1, 1),
              rect(x0, alto - 5, x1 - x0, 5, COLOR["madera"], COLOR["objeto_borde"], 1.2, 2)]
    if respaldo:
        xr = x0 if respaldo == "izq" else x1 - 5
        piezas.append(rect(xr, alto - 1, 5, alto_respaldo, COLOR["madera"], COLOR["objeto_borde"], 1.2, 2))
    return piezas


def silla_oficina(x_respaldo, alto_asiento, ancho=40, alto_respaldo=48, hacia="der"):
    """
    Inputs: x_respaldo (borde de atrás), alto_asiento, ancho del asiento, alto del respaldo,
            hacia (lado al que mira la silla).
    Return: lista de piezas.
    Qué hace: silla de escritorio vista de lado: asiento, respaldo, pilar y base con ruedas.
    """
    s = 1 if hacia == "der" else -1
    x_frente = x_respaldo + s * ancho
    xa, xb = min(x_respaldo, x_frente), max(x_respaldo, x_frente)
    centro = (xa + xb) / 2
    xr = x_respaldo - (6 if s == 1 else 0)
    return [rect(centro - 2.5, 6, 5, alto_asiento - 10, "#7d8a97"),
            linea([(centro - 22, 5), (centro + 22, 5)], "#7d8a97", 3.5),
            circulo((centro - 20, 2.5), 2.5, "#56636f"), circulo((centro + 20, 2.5), 2.5, "#56636f"),
            rect(xa, alto_asiento - 5, xb - xa, 6, "#6b7b8c", radio=3),
            rect(xr, alto_asiento + 2, 6, alto_respaldo, "#6b7b8c", radio=3)]


def escritorio(x0, x1, alto):
    """
    Inputs: x0 y x1 (extremos de la cubierta), alto.
    Return: lista de piezas.
    Qué hace: cubierta y una pata al fondo.
    """
    return [rect(x1 - 8, 0, 5, alto - 4, COLOR["madera"], COLOR["objeto_borde"], 1, 1),
            rect(x0, alto - 4, x1 - x0, 4.5, COLOR["madera"], COLOR["objeto_borde"], 1.2, 1.5)]


def mochila(mano):
    """
    Inputs: mano (punto donde se toma).
    Return: lista de piezas.
    Qué hace: una mochila colgando de la mano.
    """
    return [rect(mano[0] - 8, mano[1] - 25, 16, 20, COLOR["mochila"], "#3e5b7c", 1.4, 4),
            linea([mas(mano, -4, -6), mas(mano, 0, 1), mas(mano, 4, -6)], "#3e5b7c", 2)]


def plomada(x, y_tope, y_base=0):
    """
    Inputs: x, y_tope, y_base.
    Return: lista con una línea vertical punteada.
    Qué hace: la "línea de plomada" con que se compara la alineación de oreja, hombro, cadera y tobillo.
    """
    return [linea([(x, y_base), (x, y_tope)], COLOR["flecha"], 1.6, punteado="5 4")]


def marcas(puntos, color=None):
    """
    Inputs: puntos (lista), color.
    Return: lista de pequeños círculos.
    Qué hace: marca puntos de referencia (oreja, hombro, cadera...) sobre la figura.
    """
    color = color or COLOR["flecha"]
    return [circulo(p, 3.2, "#ffffff", color, 2) for p in puntos]


def etiqueta(p, contenido, desde=None, ancla="start", tam=9.5, color=None):
    """
    Inputs: p (posición del texto), contenido, desde (punto al que apunta una línea guía), ancla, tam, color.
    Return: lista de piezas.
    Qué hace: escribe una nota con una línea fina que la une a la parte del cuerpo que describe.
    """
    piezas = []
    if desde:
        piezas.append(linea([desde, mas(p, 0, 3)], "#8b96a1", 1))
    piezas.append(texto(p, contenido, tam=tam, ancla=ancla, color=color))
    return piezas


def huella(c, ang, color=None, opacidad=None):
    """
    Inputs: c (centro del pie), ang (hacia dónde apuntan los dedos), color, opacidad.
    Return: lista de piezas: planta y talón vistos desde arriba.
    Qué hace: dibuja la huella de un pie para los esquemas de desplazamiento.
    """
    color = color or COLOR["cerca"]
    return [elipse(pol(c, ang, 4), 8, 4.8, ang, color, opacidad=opacidad),
            elipse(pol(c, ang + 180, 6.5), 4.6, 4, ang, color, opacidad=opacidad)]


def giro(c, r, color=None):
    """
    Inputs: c (centro), r (radio), color.
    Return: lista de piezas: flecha circular.
    Qué hace: indica un movimiento en círculo (por ejemplo, círculos de brazos).
    """
    color = color or COLOR["flecha"]
    a, m, b = pol(c, 200, r), pol(c, 90, r), pol(c, -20, r)
    return flecha([a, m, b], color, 2)


# ---------------------------------------------------------------------------------------------
# Posturas que se repiten
# ---------------------------------------------------------------------------------------------

BRAZOS_ADELANTE = dict(brazo_c=(356, 0), brazo_l=(353, 358))
MANOS_CINTURA = dict(brazo_c=(225, 320), brazo_l=(221, 318))

FLEX_ARRIBA = dict(tronco=19, cuello=19, brazo_c=(270, 270), brazo_l=(268, 268),
                   pierna_c=(199, 199, 289), pierna_l=(199, 199, 289))
FLEX_ABAJO = dict(tronco=0, cuello=2, brazo_c=(148, 270), brazo_l=(146, 268),
                  pierna_c=(180, 180, 274), pierna_l=(180, 180, 274))
FLEX_PARED = dict(tronco=68, cuello=70, brazo_c=(4, 2), brazo_l=(2, 0),
                  pierna_c=(248, 248, 0), pierna_l=(248, 248, 0))
FLEX_INCLINADA = dict(tronco=40, cuello=40, brazo_c=(270, 270), brazo_l=(268, 268),
                      pierna_c=(220, 220, 310), pierna_l=(220, 220, 310))
FLEX_RODILLAS = dict(tronco=36, cuello=36, brazo_c=(270, 270), brazo_l=(268, 268),
                     pierna_c=(216, 180, 180), pierna_l=(216, 180, 180))

SENTADILLA_ABAJO = dict(tronco=48, torax=52, cuello=68, cabeza=80, brazo_c=(4, 2), brazo_l=(1, 0),
                        pierna_c=(352, 246, 0), pierna_l=(354, 248, 0))
REMO_ABAJO = dict(tronco=38, cuello=32, brazo_c=(272, 272), brazo_l=(270, 270),
                  pierna_c=(283, 261, 0), pierna_l=(281, 262, 0))
REMO_ARRIBA = dict(REMO_ABAJO, brazo_c=(206, 274), brazo_l=(204, 272))

PUENTE_ABAJO = dict(tronco=180, cuello=180, brazo_c=(0, 0), brazo_l=(358, 0),
                    pierna_c=(52, 318, 0), pierna_l=(50, 316, 0))
PUENTE_ARRIBA = dict(tronco=202, cuello=182, cabeza=180, brazo_c=(338, 0), brazo_l=(336, 0),
                     pierna_c=(22, 290, 0), pierna_l=(20, 288, 0))

PLANCHA = dict(tronco=7, cuello=7, brazo_c=(270, 0), brazo_l=(268, 2),
               pierna_c=(187, 187, 277), pierna_l=(187, 187, 277))
PLANCHA_CAIDA = dict(tronco=30, torax=14, cuello=12, brazo_c=(270, 0), brazo_l=(268, 2),
                     pierna_c=(176, 176, 266), pierna_l=(176, 176, 266))
PLANCHA_ALTA = dict(tronco=348, cuello=348, brazo_c=(270, 0), brazo_l=(268, 2),
                    pierna_c=(202, 202, 292), pierna_l=(202, 202, 292))

ZANCADA_ABAJO = dict(tronco=86, cuello=88, **MANOS_CINTURA,
                     pierna_c=(358, 268, 0), pierna_l=(244, 178, 300))
BULGARA = dict(tronco=80, cuello=84, **MANOS_CINTURA,
               pierna_c=(10, 268, 0), pierna_l=(226, 120, 175))
PMR_ARRIBA = dict(pierna_c=(270, 270, 0), pierna_l=(256, 218, 290))
PMR_ABAJO = dict(tronco=6, cuello=4, brazo_c=(272, 272), brazo_l=(270, 270),
                 pierna_c=(274, 266, 0), pierna_l=(186, 186, 276))

BURPEE_MANOS = dict(tronco=45, torax=40, cuello=25, brazo_c=(278, 274), brazo_l=(276, 272),
                    pierna_c=(25, 252, 0), pierna_l=(27, 254, 0))
SALTO = dict(brazo_c=(84, 88), brazo_l=(96, 92), pierna_c=(268, 272, 298), pierna_l=(272, 274, 302))
ESCALADOR = dict(FLEX_ARRIBA, pierna_c=(300, 172, 240))
ESCALADOR_2 = dict(FLEX_ARRIBA, pierna_l=(300, 172, 240))

FRENTE = dict(vista="frente", brazo_c=(282, 274), brazo_l=(258, 266),
              pierna_c=(272, 270, 0), pierna_l=(268, 270, 180))
TIJERA_ABIERTA = dict(vista="frente", brazo_c=(50, 70), brazo_l=(130, 110),
                      pierna_c=(290, 284, 0), pierna_l=(250, 256, 180))

CUADRUPEDIA = dict(tronco=16, cuello=16, brazo_c=(270, 270), brazo_l=(268, 268),
                   pierna_c=(270, 180, 180), pierna_l=(268, 180, 180))
GATO = dict(CUADRUPEDIA, tronco=40, torax=-6, cuello=300, cabeza=290)
CAMELLO = dict(CUADRUPEDIA, tronco=-2, torax=36, cuello=40, cabeza=30)
BIRD_DOG = dict(CUADRUPEDIA, brazo_l=(10, 8), pierna_c=(186, 186, 268),
                trabaja=("gluteo", "lumbar", "muslo_c"))

DEAD_BUG_MESA = dict(tronco=180, cuello=180, brazo_c=(88, 90), brazo_l=(92, 92),
                     pierna_c=(92, 0, 60), pierna_l=(90, 2, 62))
DEAD_BUG = dict(DEAD_BUG_MESA, brazo_l=(176, 180), pierna_c=(4, 4, 70))

SENTADO = dict(tronco=91, cuello=90, brazo_c=(286, 352), brazo_l=(284, 350),
               pierna_c=(0, 270, 0), pierna_l=(2, 272, 0))

GUARDIA = dict(guantes=True, tronco=84, torax=86, cuello=80, cabeza=84,
               brazo_c=(330, 80), brazo_l=(312, 100),
               pierna_c=(288, 268, 0), pierna_l=(246, 261, 345))
JAB = dict(GUARDIA, tronco=82, torax=82, brazo_c=(2, 0))
RECTO = dict(GUARDIA, tronco=78, torax=78, cuello=76, brazo_c=(322, 92), brazo_l=(2, 0),
             pierna_c=(291, 265, 0), pierna_l=(256, 262, 318))
UPPERCUT_CARGA = dict(GUARDIA, tronco=82, torax=78, brazo_l=(300, 72),
                      pierna_c=(302, 254, 0), pierna_l=(236, 266, 345))
UPPERCUT = dict(GUARDIA, tronco=86, torax=88, brazo_l=(304, 78),
                pierna_c=(289, 267, 0), pierna_l=(250, 262, 328))
GUARDIA_FRENTE = dict(vista="frente", guantes=True, cuello=92,
                      brazo_c=(262, 95), brazo_l=(278, 85), escorzo={"brazo_c": 0.75, "brazo_l": 0.75},
                      pierna_c=(280, 272, 0), pierna_l=(260, 268, 180))
GANCHO = dict(GUARDIA_FRENTE, tronco=93, brazo_c=(6, 165), escorzo={"brazo_c": 0.72, "brazo_l": 0.75})
ESQUIVA = dict(GUARDIA_FRENTE, tronco=78, torax=80, cuello=80,
               pierna_c=(292, 274, 0), pierna_l=(262, 266, 180), escorzo={"brazo_c": 0.75, "brazo_l": 0.75, "muslo_c": 0.85, "muslo_l": 0.85})
RODAR = dict(GUARDIA_FRENTE, tronco=97, torax=99, cuello=100,
             pierna_c=(305, 266, 0), pierna_l=(235, 274, 180),
             escorzo={"brazo_c": 0.75, "brazo_l": 0.75, "muslo_c": 0.7, "muslo_l": 0.7})


# ---------------------------------------------------------------------------------------------
# Las imágenes
# ---------------------------------------------------------------------------------------------

IMAGENES = []


def registrar(funcion):
    """
    Inputs: funcion (que arma una imagen).
    Return: la misma función.
    Qué hace: la agrega a la lista de imágenes que se dibujan.
    """
    IMAGENES.append(funcion)
    return funcion


@registrar
def img_flexiones():
    """Flexión: arriba con el cuerpo recto y abajo con el pecho cerca del suelo."""
    f1, j1 = monito(**FLEX_ARRIBA, trabaja=("pecho", "brazo_c"))
    f2, j2 = monito(**FLEX_ABAJO, trabaja=("pecho", "brazo_c"))
    guia = linea([pol(j1["tobillo_c"], 109, 13), pol(j1["nuca"], 109, 13)], COLOR["flecha"], 1.5, punteado="5 4")
    baja = flecha([mas(j1["hombro"], -4, 46), mas(j1["hombro"], -4, 24)])
    hueco = flecha([mas(j2["hombro"], -6, -7.5), mas(j2["hombro"], -6, -j2["hombro"][1] + 0.5)], grosor=1.6, doble=True)
    return imagen("flexiones", [
        panel("1 · Arriba", f1 + [guia] + baja + etiqueta(mas(j1["rodilla_c"], -16, 36), "cuerpo en línea recta", ancla="middle")),
        panel("2 · Abajo", f2 + hueco + etiqueta(mas(j2["lumbar"], 4, 30), "pecho a un puño del suelo", ancla="middle")),
    ], columnas=1, alt="Flexión: arriba con brazos estirados y cuerpo recto; abajo con el pecho a un puño del suelo")


@registrar
def img_flexiones_niveles():
    """Escalera de flexiones: de la pared a la flexión completa."""
    f1, j1 = monito(**FLEX_PARED)
    f2, j2 = monito(**FLEX_INCLINADA)
    f3, j3 = monito(**FLEX_RODILLAS)
    f4, j4 = monito(**FLEX_ARRIBA)
    muro = pared(j1["mano_c"][0] + 5, 150, hacia="der")
    silla = banco(j2["mano_c"][0] - 18, j2["mano_c"][0] + 14, j2["mano_c"][1] - 4.6)
    return imagen("flexiones-niveles", [
        panel("1 · En la pared", muro + f1),
        panel("2 · Manos en una silla", silla + f2),
        panel("3 · Rodillas en el suelo", f3, colchoneta=True),
        panel("4 · Completa", f4, colchoneta=True),
    ], columnas=2, alt="Cuatro niveles de flexión: en la pared, con las manos en una silla, con rodillas en el suelo y completa")


@registrar
def img_sentadilla():
    """Sentadilla: de pie, abajo y la versión más fácil hasta una silla."""
    f1, j1 = monito(**BRAZOS_ADELANTE)
    f2, j2 = monito(**SENTADILLA_ABAJO, trabaja=("muslo_c", "muslo_l", "gluteo"))
    f3, j3 = monito(**SENTADILLA_ABAJO)
    silla = banco(j3["cadera"][0] - 30, j3["cadera"][0] + 6, j3["cadera"][1] - 9, respaldo="izq")
    baja = flecha([mas(j2["cadera"], -26, 48), mas(j2["cadera"], -26, 10)])
    return imagen("sentadilla", [
        panel("1 · De pie", f1),
        panel("2 · Abajo", f2 + baja + etiqueta(mas(j2["cadera"], -26, 54), "cadera atrás y abajo", ancla="middle")),
        panel("Más fácil: hasta la silla", silla + f3),
    ], alt="Sentadilla: de pie con brazos al frente, abajo con la cadera atrás y muslos casi paralelos al suelo, y versión hasta tocar una silla")


@registrar
def img_remo_mochila():
    """Remo con mochila: inclinado con la espalda recta, tirar del codo hacia atrás."""
    f1, j1 = monito(**REMO_ABAJO)
    f2, j2 = monito(**REMO_ARRIBA, trabaja=("espalda", "escapula", "brazo_c"))
    return imagen("remo-mochila", [
        panel("1 · Brazos estirados", f1 + mochila(j1["mano_c"])),
        panel("2 · Codo hacia atrás", f2 + mochila(j2["mano_c"])
              + etiqueta(mas(j2["hombro"], 8, 26), "junta las escápulas", ancla="middle")),
    ], alt="Remo con mochila: inclinado con la espalda recta, la mochila cuelga y luego se lleva hacia la cadera tirando del codo")


@registrar
def img_puente():
    """Puente de glúteos: acostado y con la cadera arriba."""
    f1, j1 = monito(**PUENTE_ABAJO)
    f2, j2 = monito(**PUENTE_ARRIBA, trabaja=("gluteo", "muslo_c"))
    sube = flecha([mas(j1["cadera"], 0, 10), mas(j1["cadera"], 0, 34)])
    guia = linea([pol(j2["hombro"], 112, 14), pol(j2["rodilla_c"], 112, 14)], COLOR["flecha"], 1.5, punteado="5 4")
    return imagen("puente-gluteos", [
        panel("1 · Acostado, rodillas dobladas", f1 + sube, colchoneta=True),
        panel("2 · Cadera arriba, aprieta glúteos", f2 + [guia]
              + etiqueta(mas(j2["cadera"], -6, 40), "hombros, cadera y rodillas en línea", ancla="middle"),
              colchoneta=True),
    ], columnas=1, alt="Puente de glúteos: acostado boca arriba con rodillas dobladas y luego la cadera elevada en línea con hombros y rodillas")


@registrar
def img_plancha():
    """Plancha: bien y los dos errores típicos."""
    f1, j1 = monito(**PLANCHA, trabaja=("abdomen", "gluteo"))
    f2, j2 = monito(**PLANCHA_CAIDA)
    f3, j3 = monito(**PLANCHA_ALTA)
    guia = linea([pol(j1["tobillo_c"], 97, 13), pol(j1["nuca"], 97, 13)], COLOR["flecha"], 1.5, punteado="5 4")
    return imagen("plancha", [
        panel("Bien: recta de cabeza a talones", f1 + [guia], tono="bien", colchoneta=True),
        panel("Cadera caída (arquea la lumbar)", f2, tono="mal", colchoneta=True),
        panel("Cadera muy alta", f3, tono="mal", colchoneta=True),
    ], columnas=1, alt="Plancha correcta con el cuerpo recto, y dos errores: cadera caída y cadera muy alta")


@registrar
def img_zancada():
    """Zancada hacia atrás y sentadilla búlgara."""
    f1, j1 = monito(**MANOS_CINTURA)
    f2, j2 = monito(**ZANCADA_ABAJO, trabaja=("muslo_c", "gluteo"))
    f3, j3 = monito(**BULGARA, trabaja=("muslo_c", "gluteo"))
    atras = flecha([mas(j1["tobillo_c"], -8, 8), mas(j1["tobillo_c"], -46, 8)])
    asiento = banco(j3["tobillo_l"][0] - 26, j3["tobillo_l"][0] + 8, j3["tobillo_l"][1] - 3.5)
    return imagen("zancada", [
        panel("1 · De pie", f1 + atras + etiqueta(mas(j1["tobillo_c"], -44, 14), "paso atrás", ancla="middle")),
        panel("2 · Abajo", f2 + etiqueta(mas(j2["rodilla_l"], -40, 48), "rodilla cerca", ancla="middle")
              + etiqueta(mas(j2["rodilla_l"], -40, 37), "del suelo", ancla="middle")
              + [linea([mas(j2["rodilla_l"], -4, 5), mas(j2["rodilla_l"], -26, 32)], "#8b96a1", 1)]),
        panel("Fase 3: búlgara", asiento + f3),
    ], alt="Zancada hacia atrás: de pie, paso largo atrás bajando la rodilla trasera cerca del suelo; y sentadilla búlgara con el pie de atrás en una silla")


@registrar
def img_peso_muerto():
    """Peso muerto rumano a una pierna."""
    f1, j1 = monito(**PMR_ARRIBA)
    f2, j2 = monito(**PMR_ABAJO, trabaja=("gluteo", "muslo_c"))
    guia = linea([pol(j2["tobillo_l"], 96, 13), pol(j2["nuca"], 96, 13)], COLOR["flecha"], 1.5, punteado="5 4")
    return imagen("peso-muerto-una-pierna", [
        panel("1 · De pie en una pierna", f1),
        panel("2 · Bisagra: tronco y pierna en línea", f2 + [guia]),
    ], alt="Peso muerto rumano a una pierna: de pie en una pierna y luego inclinado con el tronco y la pierna libre formando una línea")


@registrar
def img_plancha_lateral():
    """Plancha lateral con rodillas y completa (vista de frente, el cuerpo de lado)."""
    rodillas = dict(vista="frente", tronco=19, torax=19, cuello=19, cara=False,
                    brazo_c=(270, 0), brazo_l=(104, 104), escorzo={"antebrazo_c": 0.45, "pierna_c": 0.3, "pierna_l": 0.3},
                    pierna_c=(207, 150, 150), pierna_l=(207, 150, 150), trabaja=("costado",))
    completa = dict(vista="frente", tronco=17, torax=17, cuello=17, cara=False,
                    brazo_c=(270, 0), brazo_l=(100, 100), escorzo={"antebrazo_c": 0.45},
                    pierna_c=(197, 197, 197), pierna_l=(197, 197, 197), trabaja=("costado",))
    f1, j1 = monito(**rodillas)
    f2, j2 = monito(**completa)
    guia = linea([pol(j2["tobillo_l"], 107, 12), pol(j2["nuca"], 107, 12)], COLOR["flecha"], 1.5, punteado="5 4")
    return imagen("plancha-lateral", [
        panel("Más fácil: en las rodillas", f1, colchoneta=True),
        panel("Completa: en los pies", f2 + [guia], colchoneta=True),
    ], columnas=1, alt="Plancha lateral: apoyado en el antebrazo y las rodillas, y versión completa apoyado en los pies con el cuerpo recto")


@registrar
def img_burpee():
    """Secuencia del burpee."""
    f1, j1 = monito()
    f2, j2 = monito(**BURPEE_MANOS)
    f3, j3 = monito(**FLEX_ARRIBA)
    f4, j4 = monito(**SALTO, elevar=14)
    lineas = [linea([mas(j4["tobillo_c"], -10, -8 - k * 5), mas(j4["tobillo_c"], 10, -8 - k * 5)], COLOR["suelo"], 2) for k in range(2)]
    pies = flecha([mas(j3["tobillo_c"], 52, 28), mas(j3["tobillo_c"], 6, 28)])
    return imagen("burpee", [
        panel("1 · De pie", f1),
        panel("2 · Manos al suelo", f2),
        panel("3 · Pies atrás: plancha", f3 + pies),
        panel("4 · Vuelve y sube (o salta)", f4 + lineas),
    ], columnas=2, alt="Burpee en cuatro pasos: de pie, agachado con manos en el suelo, pies atrás en plancha, y de vuelta arriba con salto opcional")


@registrar
def img_escaladores():
    """Escaladores: plancha alta llevando una rodilla al pecho y cambiando."""
    f1, j1 = monito(**ESCALADOR, trabaja=("abdomen",))
    f2, j2 = monito(**ESCALADOR_2, trabaja=("abdomen",))
    adelante = flecha([mas(j1["rodilla_c"], -26, -2), mas(j1["rodilla_c"], -4, 4)])
    return imagen("escaladores", [
        panel("1 · Rodilla al pecho", f1 + adelante, colchoneta=True),
        panel("2 · Cambia de pierna", f2, colchoneta=True),
    ], columnas=1, alt="Escaladores: en plancha alta, una rodilla va hacia el pecho y luego se cambia de pierna")


@registrar
def img_saltos_tijera():
    """Saltos de tijera, de frente."""
    f1, j1 = monito(**FRENTE)
    f2, j2 = monito(**TIJERA_ABIERTA)
    return imagen("saltos-tijera", [
        panel("1 · Pies juntos, brazos abajo", f1),
        panel("2 · Pies separados, brazos arriba", f2),
    ], alt="Saltos de tijera: pies juntos con brazos abajo y luego pies separados con brazos arriba")


@registrar
def img_cuerda():
    """Saltar la cuerda, de frente."""
    base = dict(vista="frente", brazo_c=(280, 320), brazo_l=(260, 220), pierna_c=(271, 270, 0), pierna_l=(269, 270, 180))
    f1, j1 = monito(**base)
    f2, j2 = monito(**dict(base, pierna_c=(271, 268, 300), pierna_l=(269, 272, 240)), elevar=7)
    arriba = linea([j1["mano_l"], mas(j1["cabeza"], 0, 42), j1["mano_c"]], "#5d4037", 2, curva=True)
    abajo = linea([j2["mano_l"], (j2["cabeza"][0], -6), j2["mano_c"]], "#5d4037", 2, curva=True)
    return imagen("saltar-cuerda", [
        panel("1 · La cuerda pasa por arriba", [arriba] + f1),
        panel("2 · Saltito: pasa bajo los pies", [abajo] + f2),
    ], alt="Saltar la cuerda: la cuerda gira desde las muñecas; pasa sobre la cabeza y luego bajo los pies con un salto pequeño")


@registrar
def img_calentamiento():
    """Secuencia del calentamiento."""
    trote = dict(brazo_c=(244, 330), brazo_l=(300, 40), pierna_c=(338, 258, 330), pierna_l=(270, 272, 0))
    circulos = dict(vista="frente", brazo_c=(0, 0), brazo_l=(180, 180), pierna_c=(272, 270, 0), pierna_l=(268, 270, 180))
    f1, j1 = monito(**trote, elevar=3)
    f2, j2 = monito(**circulos)
    f3, j3 = monito(**GATO)
    f4, j4 = monito(**BIRD_DOG)
    f5, j5 = monito(**SENTADILLA_ABAJO)
    f6, j6 = monito(**ZANCADA_ABAJO)
    return imagen("calentamiento", [
        panel("1 · Trote suave en el sitio", f1),
        panel("2 · Círculos de brazos", f2 + giro(j2["mano_c"], 9) + giro(j2["mano_l"], 9)),
        panel("3 · Gato-camello", f3, colchoneta=True),
        panel("4 · Bird dog", f4, colchoneta=True),
        panel("5 · Sentadillas lentas", f5),
        panel("6 · Zancadas atrás", f6),
    ], columnas=3, alt="Calentamiento en seis pasos: trote en el sitio, círculos de brazos, gato-camello, bird dog, sentadillas y zancadas")


@registrar
def img_retraccion_cervical():
    """Retracción cervical (mentón adentro), de pie y acostado."""
    mal = dict(SENTADO, cuello=46, cabeza=94)
    bien = dict(SENTADO, cuello=93, cabeza=84, trabaja=("cuello",))
    acostado = dict(PUENTE_ABAJO, cuello=172, cabeza=160, trabaja=("cuello",))
    f1, j1 = monito(**mal)
    f2, j2 = monito(**bien)
    f3, j3 = monito(**acostado)
    def ventana(j):
        return (j["hombro"][0] - 26, j["hombro"][1] - 34, j["hombro"][0] + 34, j["cabeza"][1] + 16)
    atras = flecha([mas(j2["cabeza"], 22, -3), mas(j2["cabeza"], 8, -3)], grosor=2.2)
    w3 = (j3["hombro"][0] - 36, -6, j3["hombro"][0] + 34, j3["hombro"][1] + 34)
    sube = flecha([mas(j3["cabeza"], 0, 13), mas(j3["cabeza"], 0, 25)], grosor=2.2)
    return imagen("retraccion-cervical", [
        panel("1 · Cabeza adelantada", f1 + plomada(j1["hombro"][0], j1["cabeza"][1] + 14, j1["hombro"][1] - 30),
              suelo=False, recorte=ventana(j1), zoom=2),
        panel("2 · Mentón adentro, cabeza atrás", f2 + atras + plomada(j2["hombro"][0], j2["cabeza"][1] + 14, j2["hombro"][1] - 30),
              suelo=False, recorte=ventana(j2), zoom=2),
        panel("Fase 2: acostado, despega 1-2 cm", f3 + sube, recorte=w3, zoom=2),
    ], alt="Retracción cervical: desde la cabeza adelantada, llevar el mentón hacia adentro y la cabeza hacia atrás; versión acostado despegando la cabeza")


@registrar
def img_angeles_pared():
    """Ángeles en la pared: de frente (W a Y) y de lado."""
    w = dict(vista="frente", brazo_c=(4, 88), brazo_l=(176, 92), pierna_c=(274, 270, 0), pierna_l=(266, 270, 180))
    y = dict(w, brazo_c=(50, 78), brazo_l=(130, 102))
    lado = dict(brazo_c=(170, 92), brazo_l=(170, 92), escorzo={"brazo_c": 0.25, "brazo_l": 0.25},
                pierna_c=(276, 266, 0), pierna_l=(276, 266, 0), gluteo=True)
    f1, j1 = monito(**w)
    f2, j2 = monito(**y)
    f3, j3 = monito(**lado)
    fondo = lambda j: [rect(j["cadera"][0] - 52, 0, 104, 205, COLOR["objeto"], COLOR["objeto_borde"], 1, 3)]
    sube_c = flecha([mas(j2["mano_c"], 10, -26), mas(j2["mano_c"], 10, -4)], grosor=2.2)
    sube_l = flecha([mas(j2["mano_l"], -10, -26), mas(j2["mano_l"], -10, -4)], grosor=2.2)
    x_pared = min(j3["cabeza"][0] - 10.5, centro_gluteo(dict(BASE, **lado), j3)[0] - 9.5) - 0.5
    toca = marcas([(x_pared, j3["cabeza"][1]), (x_pared, j3["hombro"][1] - 6), (x_pared, j3["cadera"][1])])
    return imagen("angeles-pared", [
        panel("1 · Brazos en W contra la pared", fondo(j1) + f1),
        panel("2 · Desliza hacia arriba", fondo(j2) + f2 + sube_c + sube_l),
        panel("De lado: 3 puntos tocan la pared", pared(x_pared, 205) + f3 + toca),
    ], alt="Ángeles en la pared: espalda contra la pared con los brazos en W, y deslizarlos hacia arriba sin despegarlos; vista de lado con cabeza, espalda y glúteos tocando la pared")


@registrar
def img_pectoral_puerta():
    """Estiramiento de pectoral en el marco de una puerta."""
    inicio = dict(brazo_c=(180, 90), brazo_l=(268, 274), pierna_c=(282, 268, 0), pierna_l=(262, 272, 0), estira=("pecho",))
    paso = dict(inicio, tronco=88, brazo_c=(188, 92), pierna_c=(296, 262, 0), pierna_l=(252, 274, 350))
    f1, j1 = monito(**inicio)
    f2, j2 = monito(**paso)
    marco = lambda j: [rect(j["codo_c"][0] - 13, 0, 9, 205, COLOR["madera"], COLOR["objeto_borde"], 1.2, 1)]
    adelante = flecha([mas(j2["hombro"], 10, 6), mas(j2["hombro"], 34, 6)])
    return imagen("pectoral-puerta", [
        panel("1 · Antebrazo en el marco", marco(j1) + f1),
        panel("2 · Paso adelante", marco(j2) + f2 + adelante),
    ], alt="Estiramiento de pectoral: antebrazo apoyado en el marco de una puerta con el codo a la altura del hombro y paso adelante hasta sentir el estiramiento en el pecho")


@registrar
def img_extension_toracica():
    """Extensión torácica sobre una toalla enrollada, y en silla."""
    piernas = dict(pierna_c=(52, 318, 0), pierna_l=(50, 316, 0))
    inicio = dict(tronco=162, torax=176, cuello=168, brazo_c=(120, 255), brazo_l=(118, 253), **piernas)
    extiende = dict(inicio, torax=198, cuello=200, brazo_c=(140, 282), brazo_l=(138, 280), estira=("pecho",))
    silla = dict(SENTADO, tronco=92, torax=110, cuello=106, brazo_c=(74, 200), brazo_l=(72, 198), estira=("pecho",))
    f1, j1 = monito(**inicio)
    f2, j2 = monito(**extiende)
    f3, j3 = monito(**silla)
    rollo = lambda j: [circulo((j["lumbar"][0] - 4, 7), 7, COLOR["toalla"], "#b48a4a", 1.4),
                       circulo((j["lumbar"][0] - 4, 7), 3, "none", "#b48a4a", 1.2)]
    asiento = silla_oficina(j3["cadera"][0] - 14, j3["cadera"][1] - 5.5, alto_respaldo=26)
    baja = flecha([mas(j2["cabeza"], 16, 20), mas(j2["cabeza"], -2, 20), mas(j2["cabeza"], -16, 10)], grosor=2.2)
    return imagen("extension-toracica", [
        panel("1 · Toalla bajo la espalda alta", rollo(j1) + f1, colchoneta=True),
        panel("2 · Déjate caer hacia atrás", rollo(j2) + f2 + baja, colchoneta=True),
        panel("En la oficina: sobre el respaldo", asiento + f3),
    ], alt="Extensión torácica: acostado con una toalla enrollada bajo la espalda alta, manos tras la cabeza, dejarse caer hacia atrás; versión sentado arqueando la espalda alta sobre el respaldo")


@registrar
def img_ytw():
    """Y-T-W boca abajo, visto desde arriba."""
    base = dict(vista="arriba", tronco=0, torax=0, cuello=0, cara=False,
                pierna_c=(182, 180, 180), pierna_l=(178, 180, 180), trabaja=("escapulas",))
    letras = {"Y": dict(brazo_c=(326, 326), brazo_l=(34, 34)),
              "T": dict(brazo_c=(270, 270), brazo_l=(90, 90)),
              "W": dict(brazo_c=(238, 304), brazo_l=(122, 56))}
    paneles = []
    for letra, brazos in letras.items():
        f, j = monito(**base, **brazos)
        cx, cy = j["cadera"]
        alfombra = rect(cx - 98, cy - 52, 172, 104, COLOR["colchoneta"], radio=6)
        paneles.append(panel(f"{letra} · " + {"Y": "brazos en Y", "T": "brazos en T", "W": "codos atrás, W"}[letra],
                             [alfombra] + f, suelo=False))
    return imagen("y-t-w", paneles, alt="Ejercicio Y, T, W boca abajo visto desde arriba: brazos en forma de Y, luego de T y luego de W, levantándolos un poco del suelo")


@registrar
def img_retroversion():
    """Retroversión pélvica acostado: de la curva natural a la espalda plana."""
    curva = dict(PUENTE_ABAJO, tronco=172, torax=189)
    plana = dict(PUENTE_ABAJO, tronco=180, torax=180, trabaja=("abdomen", "gluteo"))
    f1, j1 = monito(**curva)
    f2, j2 = monito(**plana)
    hueco = flecha([(j1["lumbar"][0], 0.5), (j1["lumbar"][0], j1["lumbar"][1] - 7)], grosor=1.2, doble=True, cabeza=3.6)
    rota = flecha([mas(j2["cadera"], 14, -4), mas(j2["cadera"], 20, 8), mas(j2["cadera"], 12, 19)], grosor=2.2)
    return imagen("retroversion-pelvica", [
        panel("1 · Curva natural (hay espacio)", f1 + hueco, colchoneta=True),
        panel("2 · Aplana la espalda baja", f2 + rota, colchoneta=True),
    ], columnas=1, alt="Retroversión pélvica: acostado con rodillas dobladas, desde la curva natural de la espalda baja hasta aplanarla contra el suelo girando la pelvis")


@registrar
def img_flexores_cadera():
    """Estiramiento de flexores de cadera con una rodilla en el suelo."""
    inicio = dict(tronco=90, pierna_c=(268, 180, 180), pierna_l=(358, 268, 0), **MANOS_CINTURA)
    avanza = dict(tronco=92, pierna_c=(252, 184, 182), pierna_l=(346, 256, 0), brazo_c=(94, 96), brazo_l=(268, 300),
                  estira=("muslo_c",), trabaja=("gluteo",))
    f1, j1 = monito(**inicio)
    f2, j2 = monito(**avanza)
    adelante = flecha([mas(j2["cadera"], -6, -2), mas(j2["cadera"], 18, -2)], grosor=2.2)
    return imagen("flexores-cadera", [
        panel("1 · Rodilla de atrás en el suelo", f1, colchoneta=True),
        panel("2 · Aprieta glúteo, cadera adelante", f2 + adelante, colchoneta=True),
    ], alt="Estiramiento de flexores de cadera: una rodilla en el suelo, apretar el glúteo de atrás y avanzar la cadera con el tronco recto, brazo del mismo lado arriba")


@registrar
def img_dead_bug():
    """Dead bug: posición de mesa y extensión de brazo y pierna opuestos."""
    f1, j1 = monito(**DEAD_BUG_MESA)
    f2, j2 = monito(**DEAD_BUG, trabaja=("abdomen",))
    return imagen("dead-bug", [
        panel("1 · Posición de mesa", f1, colchoneta=True),
        panel("2 · Estira brazo y pierna contrarios", f2, colchoneta=True),
    ], columnas=1, alt="Dead bug: acostado boca arriba con brazos al techo y piernas en 90 grados, luego estirar un brazo y la pierna contraria sin despegar la espalda baja")


@registrar
def img_bird_dog():
    """Bird dog en cuadrupedia."""
    f1, j1 = monito(**CUADRUPEDIA)
    f2, j2 = monito(**BIRD_DOG)
    guia = linea([pol(j2["tobillo_c"], 106, 14), pol(j2["mano_l"], 106, 14)], COLOR["flecha"], 1.5, punteado="5 4")
    return imagen("bird-dog", [
        panel("1 · En cuatro apoyos", f1, colchoneta=True),
        panel("2 · Estira brazo y pierna contrarios", f2 + [guia], colchoneta=True),
    ], columnas=1, alt="Bird dog: en cuatro apoyos, estirar un brazo adelante y la pierna contraria atrás formando una línea con la espalda")


@registrar
def img_gato_camello():
    """Gato-camello: espalda redonda y espalda arqueada."""
    f1, j1 = monito(**GATO)
    f2, j2 = monito(**CAMELLO)
    sube = flecha([mas(j1["lumbar"], 0, 14), mas(j1["lumbar"], 0, 32)], grosor=2.2)
    baja = flecha([mas(j2["lumbar"], 0, 30), mas(j2["lumbar"], 0, 12)], grosor=2.2)
    return imagen("gato-camello", [
        panel("1 · Gato: redondea la espalda", f1 + sube, colchoneta=True),
        panel("2 · Camello: arquea suave", f2 + baja, colchoneta=True),
    ], alt="Gato-camello: en cuatro apoyos, redondear la espalda hacia arriba y luego arquearla suavemente hacia abajo")


@registrar
def img_alivio_lumbar():
    """Postura del niño y rodillas al pecho."""
    nino = dict(tronco=-8, torax=-12, cuello=-30, cabeza=-36, brazo_c=(352, 0), brazo_l=(350, 358),
                pierna_c=(338, 180, 180), pierna_l=(340, 180, 180), estira=("lumbar", "espalda"))
    rodillas = dict(tronco=180, cuello=180, brazo_c=(48, 12), brazo_l=(46, 10),
                    pierna_c=(125, 330, 20), pierna_l=(123, 328, 18), estira=("lumbar",))
    f1, j1 = monito(**nino)
    f2, j2 = monito(**rodillas)
    return imagen("alivio-lumbar", [
        panel("Postura del niño", f1, colchoneta=True),
        panel("Rodillas al pecho", f2, colchoneta=True),
    ], alt="Dos posiciones de alivio lumbar: postura del niño sentado sobre los talones con brazos adelante, y acostado abrazando las rodillas contra el pecho")


@registrar
def img_curl_up():
    """Curl-up de McGill."""
    base = dict(tronco=180, cuello=180, brazo_c=(0, 0), brazo_l=(0, 0), escorzo={"brazo_c": 0.6, "antebrazo_c": 0.5, "brazo_l": 0.6, "antebrazo_l": 0.5},
                pierna_c=(52, 318, 0), pierna_l=(0, 0, 80))
    f1, j1 = monito(**base)
    f2, j2 = monito(**dict(base, torax=171, cuello=171, cabeza=171, trabaja=("abdomen",)))
    sube = flecha([mas(j2["hombro"], 0, 12), mas(j2["hombro"], 0, 26)], grosor=2.2)
    return imagen("curl-up", [
        panel("1 · Manos bajo la zona lumbar", f1, colchoneta=True),
        panel("2 · Despega apenas cabeza y hombros", f2 + sube, colchoneta=True),
    ], columnas=1, alt="Curl-up de McGill: acostado con una rodilla doblada y las manos bajo la zona lumbar, despegar apenas la cabeza y los hombros como un bloque")


@registrar
def img_pausa_activa():
    """Pausa activa en cuatro movimientos."""
    menton = dict(SENTADO, cuello=93, cabeza=84, trabaja=("cuello",))
    escapulas = dict(SENTADO, brazo_c=(250, 0), brazo_l=(248, 358), trabaja=("escapula",))
    respaldo = dict(SENTADO, tronco=92, torax=110, cuello=106, brazo_c=(74, 200), brazo_l=(72, 198))
    extension = dict(tronco=97, torax=106, cuello=102, brazo_c=(238, 300), brazo_l=(236, 298))
    f1, j1 = monito(**menton)
    f2, j2 = monito(**escapulas)
    f3, j3 = monito(**respaldo)
    f4, j4 = monito(**extension)
    def silla(j, alto=20):
        return silla_oficina(j["cadera"][0] - 14, j["cadera"][1] - 5.5, alto_respaldo=alto)
    atras1 = flecha([mas(j1["cabeza"], 22, -3), mas(j1["cabeza"], 8, -3)], grosor=2.2)
    atras2 = flecha([mas(j2["codo_c"], 2, -2), mas(j2["codo_c"], -16, -2)], grosor=2.2)
    return imagen("pausa-activa", [
        panel("1 · Mentón adentro", silla(j1) + f1 + atras1),
        panel("2 · Junta las escápulas", silla(j2) + f2 + atras2),
        panel("3 · Sobre el respaldo", silla(j3, 26) + f3),
        panel("4 · De pie, atrás suave", f4),
    ], columnas=4, alt="Pausa activa: mentón adentro, juntar escápulas, arquearse sobre el respaldo y de pie inclinarse hacia atrás con las manos en la cintura")


@registrar
def img_postura_pelvis():
    """Pelvis neutra y anteversión (trasero de pato), con la analogía del balde."""
    neutra = dict(tronco=88, torax=92, pelvis=0, brazo_c=(272, 276), brazo_l=(270, 274))
    pato = dict(tronco=66, torax=110, cuello=86, pelvis=-28, brazo_c=(268, 276), brazo_l=(266, 274),
                pierna_c=(264, 276, 0), pierna_l=(264, 276, 0))
    f1, j1 = monito(**neutra)
    f2, j2 = monito(**pato)
    x1 = j1["tobillo_c"][0] + 3
    x2 = j2["tobillo_c"][0] + 3
    ref1 = marcas([(j1["cabeza"][0] - 2, j1["cabeza"][1]), j1["hombro"], j1["cadera"], j1["rodilla_c"]])
    ref2 = marcas([(j2["cabeza"][0] - 2, j2["cabeza"][1]), j2["hombro"], j2["cadera"], j2["rodilla_c"]])
    c = j2["cadera"]
    cruz = [linea([mas(c, -24, 40), mas(c, 24, -22)], COLOR["mal"], 1.6, punteado="4 3"),
            linea([mas(c, 22, 40), mas(c, -26, -22)], "#7d8a97", 1.6, punteado="4 3")]
    notas = (etiqueta(mas(c, -26, 44), "lumbares tensos", ancla="end", color=COLOR["mal"])
             + etiqueta(mas(c, 26, -32), "flexores de cadera tensos", ancla="start", color=COLOR["mal"])
             + etiqueta(mas(c, 24, 44), "abdomen débil", ancla="start")
             + etiqueta(mas(c, -28, -32), "glúteos débiles", ancla="end"))
    return imagen("postura-pelvis", [
        panel("Pelvis neutra", plomada(x1, j1["cabeza"][1] + 18) + f1 + ref1, tono="bien"),
        panel("Anteversión: «trasero de pato»", plomada(x2, j2["cabeza"][1] + 18) + f2 + ref2 + cruz + notas, tono="mal"),
    ], alt="Comparación de pelvis neutra y en anteversión: el balde de la pelvis se inclina hacia adelante y derrama agua; flexores de cadera y lumbares tensos, glúteos y abdomen débiles")


@registrar
def img_postura_cabeza():
    """Cabeza alineada y cabeza adelantada con hombros redondeados."""
    alineada = dict(tronco=90, torax=91, cuello=90, cabeza=90)
    adelantada = dict(tronco=94, torax=74, cuello=52, cabeza=88, brazo_c=(280, 286), brazo_l=(278, 284))
    f1, j1 = monito(**alineada)
    f2, j2 = monito(**adelantada)
    def oreja(j):
        return (j["cabeza"][0] - 2, j["cabeza"][1])
    ref1 = marcas([oreja(j1), j1["hombro"]])
    ref2 = marcas([oreja(j2), j2["hombro"]])
    x1, x2 = j1["tobillo_c"][0] + 3, j2["tobillo_c"][0] + 3
    h = j2["hombro"]
    cruz = [linea([mas(h, -18, 30), mas(h, 22, -14)], COLOR["mal"], 1.6, punteado="4 3"),
            linea([mas(h, 22, 26), mas(h, -20, -16)], "#7d8a97", 1.6, punteado="4 3")]
    notas = (etiqueta(mas(h, -20, 34), "nuca tensa", ancla="end", color=COLOR["mal"])
             + etiqueta(mas(h, 24, -24), "pectorales tensos", ancla="start", color=COLOR["mal"])
             + etiqueta(mas(h, 24, 32), "cuello profundo débil", ancla="start")
             + etiqueta(mas(h, -22, -26), "espalda media débil", ancla="end"))
    return imagen("postura-cabeza", [
        panel("Oreja sobre el hombro", plomada(x1, j1["cabeza"][1] + 18) + f1 + ref1, tono="bien"),
        panel("Cabeza adelantada y hombros redondeados", plomada(x2, j2["cabeza"][1] + 18) + f2 + ref2 + cruz + notas, tono="mal"),
    ], alt="Comparación de cabeza alineada, con la oreja sobre el hombro, y cabeza adelantada con hombros redondeados; nuca y pectorales tensos, cuello profundo y espalda media débiles")


@registrar
def img_escritorio():
    """Cómo sentarse frente al computador: así no y así sí."""
    mal = dict(tronco=112, torax=70, cuello=46, cabeza=64, brazo_c=(312, 352), brazo_l=(310, 350),
               pierna_c=(350, 290, 0), pierna_l=(352, 292, 0))
    bien = dict(SENTADO, tronco=93, torax=91, cuello=90, cabeza=88, brazo_c=(268, 2), brazo_l=(266, 0))
    f1, j1 = monito(**mal)
    f2, j2 = monito(**bien)
    alto_mesa = j2["codo_c"][1] - 1
    piezas1 = silla_oficina(j1["cadera"][0] - 24, j1["cadera"][1] - 5.5, ancho=44) + escritorio(j1["hombro"][0] + 6, j1["hombro"][0] + 96, alto_mesa)
    base_nb = j1["hombro"][0] + 26
    notebook = [rect(base_nb, alto_mesa + 0.5, 30, 2.5, "#56636f", radio=1),
                linea([(base_nb + 30, alto_mesa + 2), pol((base_nb + 30, alto_mesa + 2), 106, 24)], "#56636f", 3)]
    vista1 = linea([mas(j1["cabeza"], 6, -2), (base_nb + 26, alto_mesa + 14)], COLOR["mal"], 1.4, punteado="4 3")
    piezas2 = silla_oficina(j2["cadera"][0] - 14, j2["cadera"][1] - 5.5) + escritorio(j2["hombro"][0] + 6, j2["hombro"][0] + 96, alto_mesa)
    xm = j2["hombro"][0] + 66
    ojo = j2["cabeza"][1] + 2
    monitor = [rect(xm - 9, alto_mesa + 0.5, 18, 2, "#56636f", radio=1),
               rect(xm - 1.5, alto_mesa + 2, 3, ojo - 34 - alto_mesa - 2, "#56636f", radio=1),
               rect(xm - 2.5, ojo - 34, 5, 36, "#3d4852", radio=1.5),
               rect(j2["mano_c"][0] - 10, alto_mesa + 0.5, 22, 2, "#7d8a97", radio=1)]
    vista2 = linea([mas(j2["cabeza"], 6, 1), (xm - 3, ojo - 6)], COLOR["bien"], 1.4, punteado="4 3")
    return imagen("escritorio", [
        panel("Así no", piezas1 + notebook + f1 + [vista1]
              + etiqueta(mas(j1["cabeza"], -8, 26), "pantalla baja: cuello doblado", ancla="middle"), tono="mal"),
        panel("Así sí", piezas2 + monitor + f2 + [vista2]
              + etiqueta(mas(j2["cabeza"], 20, 26), "ojos a la altura del borde superior", ancla="middle"), tono="bien"),
    ], alt="Postura frente al computador: mal, con el notebook bajo, la cabeza adelantada y la espalda sin apoyo; bien, con la pantalla a la altura de los ojos, espalda apoyada, codos a 90 grados y pies en el suelo")


@registrar
def img_test_pared():
    """Test de la pared."""
    bien = dict(tronco=89, torax=92, cuello=91, cabeza=90, pierna_c=(272, 268, 0), pierna_l=(272, 268, 0))
    senales = dict(tronco=74, torax=102, cuello=64, cabeza=88, pierna_c=(268, 276, 0), pierna_l=(268, 276, 0))
    paneles = []
    for titulo, tono, pose in (("Normal: cabe una mano plana", "bien", bien), ("Señales de alerta", "mal", senales)):
        f, j = monito(**pose)
        p = dict(BASE, **pose)
        gl = centro_gluteo(p, j)
        x_pared = min(gl[0] - 9.5, j["hombro"][0] - 7.5 - (0 if tono == "bien" else -1)) - 0.3
        hueco_l = flecha([(x_pared + 1, j["lumbar"][1]), (j["lumbar"][0] - 7.5, j["lumbar"][1])], grosor=1.6, doble=True)
        piezas = pared(x_pared, 205) + f + hueco_l
        if tono == "mal":
            piezas += flecha([(x_pared + 1, j["cabeza"][1]), (j["cabeza"][0] - 10.5, j["cabeza"][1])], COLOR["mal"], 1.6, doble=True)
            piezas += etiqueta(mas(j["cabeza"], 14, 14), "la nuca no llega", ancla="start", color=COLOR["mal"])
            piezas += etiqueta(mas(j["lumbar"], 12, -4), "más de una mano", ancla="start", color=COLOR["mal"])
        else:
            piezas += marcas([(x_pared, j["cabeza"][1]), (x_pared, j["hombro"][1] - 6), (x_pared, gl[1])])
        paneles.append(panel(titulo, piezas, tono=tono))
    return imagen("test-pared", paneles, alt="Test de la pared: de pie con talones, glúteos, espalda y nuca contra la pared; normal si cabe una mano plana en la zona lumbar; señales de alerta si la nuca no llega o cabe mucho más que una mano")


@registrar
def img_guardia():
    """Guardia de boxeo de perfil y de frente."""
    f1, j1 = monito(**GUARDIA)
    f2, j2 = monito(**GUARDIA_FRENTE)
    return imagen("guardia", [
        panel("De lado: pie izquierdo adelante", f1),
        panel("De frente: codos cerrados", f2),
    ], alt="Guardia de boxeo: de perfil con el pie izquierdo adelante, rodillas flexionadas y manos protegiendo la cara; de frente con codos cerrados y mentón abajo")


@registrar
def img_jab():
    """Jab: de la guardia al golpe con la mano de adelante."""
    f1, j1 = monito(**GUARDIA)
    f2, j2 = monito(**JAB)
    golpe = flecha([mas(j1["mano_c"], 10, 0), mas(j1["mano_c"], 40, 0)])
    return imagen("jab", [
        panel("1 · Guardia", f1 + golpe),
        panel("2 · Jab: recto y de vuelta", f2),
    ], alt="Jab: desde la guardia, la mano de adelante sale recta hasta estirar el brazo y vuelve por el mismo camino")


@registrar
def img_recto():
    """Recto (cross): golpe con la mano de atrás, girando el pie."""
    f1, j1 = monito(**GUARDIA)
    f2, j2 = monito(**RECTO)
    giro_pie = flecha([mas(j2["talon_l"], -10, 2), mas(j2["talon_l"], -12, 14), mas(j2["talon_l"], -2, 22)], grosor=2)
    return imagen("recto", [
        panel("1 · Guardia", f1),
        panel("2 · Recto: gira pie y cadera", f2 + giro_pie),
    ], alt="Recto o cross: desde la guardia, la mano de atrás sale recta mientras el pie de atrás gira sobre la punta y la cadera rota")


@registrar
def img_gancho():
    """Gancho de adelante, de frente."""
    f1, j1 = monito(**GUARDIA_FRENTE)
    f2, j2 = monito(**GANCHO)
    arco = flecha([mas(j2["codo_c"], 14, -8), mas(j2["codo_c"], 4, 14), mas(j2["mano_c"], -16, 10)], grosor=2.2)
    return imagen("gancho", [
        panel("1 · Guardia", f1),
        panel("2 · Gancho: codo arriba", f2 + arco),
    ], alt="Gancho: desde la guardia, el brazo de adelante se dobla en 90 grados con el codo a la altura del puño y gira con la cadera")


@registrar
def img_uppercut():
    """Uppercut con la mano de atrás."""
    f1, j1 = monito(**UPPERCUT_CARGA)
    f2, j2 = monito(**UPPERCUT)
    sube = flecha([mas(j1["mano_l"], 12, -20), mas(j1["mano_l"], 16, 2), mas(j1["mano_l"], 14, 24)], grosor=2.2)
    return imagen("uppercut", [
        panel("1 · Baja un poco con las piernas", f1 + sube),
        panel("2 · Sube el puño desde abajo", f2),
    ], alt="Uppercut: flexionar un poco las rodillas y subir el puño de atrás desde abajo, con la palma mirando hacia ti")


@registrar
def img_defensa():
    """Guardia, esquiva y rodar, de frente."""
    f1, j1 = monito(**GUARDIA_FRENTE)
    f2, j2 = monito(**ESQUIVA)
    f3, j3 = monito(**RODAR)
    centro = [linea([(j1["cabeza"][0], 0), (j1["cabeza"][0], j1["cabeza"][1] + 20)], COLOR["flecha"], 1.4, punteado="4 3")]
    centro2 = [linea([(j1["cabeza"][0], 0), (j1["cabeza"][0], j1["cabeza"][1] + 20)], COLOR["flecha"], 1.4, punteado="4 3")]
    u = flecha([mas(j3["cabeza"], -34, 18), mas(j3["cabeza"], 0, -10), mas(j3["cabeza"], 34, 18)], grosor=2.2)
    return imagen("defensa", [
        panel("1 · Guardia", f1 + centro),
        panel("2 · Esquiva", centro2 + f2),
        panel("3 · Rodar (en U)", f3 + u),
    ], alt="Defensa: guardia, esquiva sacando la cabeza de la línea central con un pequeño giro, y rodar bajando en forma de U con las rodillas")


@registrar
def img_sombra():
    """Sombra: moverse, golpear y defender."""
    f1, j1 = monito(**GUARDIA)
    f2, j2 = monito(**JAB)
    f3, j3 = monito(**ESQUIVA)
    mueve = flecha([mas(j1["tobillo_l"], -14, -10), mas(j1["tobillo_c"], 26, -10)], doble=True, grosor=2)
    return imagen("sombra", [
        panel("1 · Muévete en guardia", f1 + mueve),
        panel("2 · Golpea y vuelve", f2),
        panel("3 · Defiende", f3),
    ], alt="Boxeo de sombra: moverse en guardia, golpear y volver a la guardia, y defender con esquivas")


@registrar
def img_numeros_golpes():
    """Mapa de golpes con su número, desde arriba (1 a 4) y de lado (5 y 6)."""
    piezas = [circulo((0, 128), 13, "none", COLOR["texto"], 1.6, punteado="4 3"),
              texto((0, 148), "objetivo", tam=10)]
    piezas += [linea([(-20, 6), (17, -6)], COLOR["cerca"], 12), circulo((0, 0), 10.5, COLOR["cerca"])]
    izq, der = (-14, 30), (10, 16)
    piezas += [circulo(izq, 7.5, COLOR["guante"]), circulo(der, 7.5, COLOR["guante"])]
    piezas += flecha([mas(izq, 2, 10), (-4, 112)])
    piezas += flecha([mas(der, -1, 10), (3, 112)])
    piezas += flecha([mas(izq, -10, 4), (-52, 84), (-14, 122)])
    piezas += flecha([mas(der, 10, 2), (54, 80), (14, 122)])
    piezas += numero((-17, 62), 1) + numero((14, 62), 2) + numero((-50, 104), 3) + numero((50, 104), 4)
    piezas += etiqueta((-34, 4), "izq.", ancla="end") + etiqueta((32, -4), "der.", ancla="start")
    f2, j2 = monito(**GUARDIA)
    sub = (flecha([mas(j2["mano_c"], 8, -34), mas(j2["mano_c"], 18, -14), mas(j2["mano_c"], 20, 8)], grosor=2.2)
           + flecha([mas(j2["mano_l"], 22, -40), mas(j2["mano_l"], 30, -20), mas(j2["mano_l"], 32, 4)], grosor=2.2)
           + numero(mas(j2["mano_c"], 34, -16), 5) + numero(mas(j2["mano_l"], 46, -28), 6))
    return imagen("numeros-golpes", [
        panel("Desde arriba: 1, 2, 3 y 4", piezas, suelo=False),
        panel("De lado: 5 y 6 uppercuts", f2 + sub),
    ], alt="Mapa de golpes para guardia diestra: 1 jab con la izquierda, 2 recto con la derecha, 3 gancho de izquierda, 4 gancho de derecha, 5 uppercut de izquierda y 6 uppercut de derecha")


@registrar
def img_desplazamientos():
    """Desplazamientos: postura de los pies y el orden en que se mueven."""
    izq, der = ((-9, 18), 84), ((15, -16), 48)
    def pies(dx=0, dy=0, fantasma=False):
        op = 0.25 if fantasma else None
        return (huella(mas(izq[0], dx, dy), izq[1], opacidad=op) + huella(mas(der[0], dx, dy), der[1], opacidad=op))
    def marco(extra):
        return [circulo((3, 0), 1, "none")] + extra
    adelante = pies(fantasma=True) + pies(0, 22) + flecha([mas(izq[0], -16, 2), mas(izq[0], -16, 22)], grosor=2) \
        + numero(mas(izq[0], -28, 12), 1, r=6) + flecha([mas(der[0], 16, 2), mas(der[0], 16, 22)], grosor=2) + numero(mas(der[0], 28, 12), 2, r=6)
    atras = pies(fantasma=True) + pies(0, -22) + flecha([mas(der[0], 16, -2), mas(der[0], 16, -22)], grosor=2) \
        + numero(mas(der[0], 28, -12), 1, r=6) + flecha([mas(izq[0], -16, -2), mas(izq[0], -16, -22)], grosor=2) + numero(mas(izq[0], -28, -12), 2, r=6)
    lados = pies(fantasma=True) + pies(-24, 0) + flecha([mas(izq[0], -8, 16), mas(izq[0], -30, 16)], grosor=2) \
        + numero(mas(izq[0], -19, 28), 1, r=6) + flecha([mas(der[0], -8, -16), mas(der[0], -30, -16)], grosor=2) + numero(mas(der[0], -19, -28), 2, r=6)
    postura = pies() + etiqueta((-9, 34), "izq. adelante", ancla="middle", tam=7.5) + etiqueta((15, -34), "der. atrás", ancla="middle", tam=7.5)
    return imagen("desplazamientos", [
        panel("Postura", marco(postura), suelo=False, zoom=1.6),
        panel("Adelante", marco(adelante), suelo=False, zoom=1.6),
        panel("Atrás", marco(atras), suelo=False, zoom=1.6),
        panel("Al lado", marco(lados), suelo=False, zoom=1.6),
    ], columnas=4, alt="Desplazamientos vistos desde arriba: postura de los pies y el orden para moverse adelante, atrás y a los lados sin cruzar los pies")


@registrar
def img_postura_diaria():
    """Resumen visual de la rutina diaria de postura."""
    f1, j1 = monito(**dict(SENTADO, cuello=93, cabeza=84, trabaja=("cuello",)))
    silla1 = silla_oficina(j1["cadera"][0] - 14, j1["cadera"][1] - 5.5, alto_respaldo=20)
    piernas = dict(pierna_c=(52, 318, 0), pierna_l=(50, 316, 0))
    f2, j2 = monito(**dict(tronco=162, torax=198, cuello=200, brazo_c=(140, 282), brazo_l=(138, 280), **piernas))
    rollo = [circulo((j2["lumbar"][0] - 4, 7), 7, COLOR["toalla"], "#b48a4a", 1.4)]
    f3, j3 = monito(**dict(vista="frente", brazo_c=(50, 78), brazo_l=(130, 102), pierna_c=(274, 270, 0), pierna_l=(266, 270, 180)))
    fondo3 = [rect(j3["cadera"][0] - 52, 0, 104, 205, COLOR["objeto"], COLOR["objeto_borde"], 1, 3)]
    f4, j4 = monito(**dict(tronco=88, brazo_c=(188, 92), brazo_l=(268, 274), pierna_c=(296, 262, 0), pierna_l=(252, 274, 350), estira=("pecho",)))
    marco4 = [rect(j4["codo_c"][0] - 13, 0, 9, 205, COLOR["madera"], COLOR["objeto_borde"], 1.2, 1)]
    f5, j5 = monito(**dict(tronco=92, pierna_c=(252, 184, 182), pierna_l=(346, 256, 0), brazo_c=(94, 96), brazo_l=(268, 300), estira=("muslo_c",)))
    f6, j6 = monito(**dict(PUENTE_ABAJO, trabaja=("abdomen", "gluteo")))
    f7, j7 = monito(**GATO)
    return imagen("postura-diaria", [
        panel("1 · Mentón adentro", silla1 + f1),
        panel("2 · Extensión torácica", rollo + f2, colchoneta=True),
        panel("3 · Ángeles en la pared", fondo3 + f3),
        panel("4 · Pectoral en la puerta", marco4 + f4),
        panel("5 · Flexores de cadera", f5, colchoneta=True),
        panel("6 · Retroversión pélvica", f6, colchoneta=True),
        panel("7 · Gato-camello", f7, colchoneta=True),
    ], columnas=4, alt="Rutina diaria de postura en siete ejercicios: mentón adentro, extensión torácica, ángeles en la pared, pectoral en la puerta, flexores de cadera, retroversión pélvica y gato-camello")


# ---------------------------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------------------------

def escribir_catalogo(hechas, carpeta, por_hoja=6, ancho=560):
    """
    Inputs: hechas (lista de (nombre, svg, tamaño, interior)), carpeta destino, imágenes por hoja, ancho de cada una.
    Return: lista de rutas de las hojas escritas.
    Qué hace: junta varias imágenes en hojas SVG para revisarlas de una vez (no se publican).
    """
    carpeta.mkdir(parents=True, exist_ok=True)
    rutas = []
    for n in range(0, len(hechas), por_hoja):
        grupo = hechas[n:n + por_hoja]
        y = 10
        partes = []
        for nombre, _, (w, h), interior in grupo:
            alto = h * ancho / w
            partes.append(f'<text x="10" y="{num(y + 14)}" font-size="14" font-weight="700">{nombre}</text>')
            partes.append(f'<svg x="10" y="{num(y + 22)}" width="{ancho}" height="{num(alto)}" viewBox="0 0 {num(w)} {num(h)}">{interior}</svg>')
            y += alto + 40
        hoja = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho + 20}" height="{num(y)}" '
                f'font-family="sans-serif"><rect width="100%" height="100%" fill="#fff"/>{"".join(partes)}</svg>')
        ruta = carpeta / f"catalogo-{n // por_hoja + 1}.svg"
        ruta.write_text(hoja, encoding="utf-8")
        rutas.append(ruta)
    return rutas


def main():
    """
    Inputs: argumentos de la terminal (filtros opcionales y --catalogo CARPETA).
    Return: nada.
    Qué hace: dibuja cada imagen registrada y la guarda en assets/img/. Si se dan filtros,
              solo dibuja las imágenes cuyo nombre contiene alguno de ellos.
    """
    args = sys.argv[1:]
    catalogo = None
    if "--catalogo" in args:
        i = args.index("--catalogo")
        catalogo = Path(args[i + 1])
        del args[i:i + 2]
    filtros = args
    CARPETA.mkdir(parents=True, exist_ok=True)
    hechas = []
    for funcion in IMAGENES:
        for nombre, svg, tam, interior in funcion():
            if filtros and not any(f in nombre for f in filtros):
                continue
            (CARPETA / f"{nombre}.svg").write_text(svg, encoding="utf-8")
            hechas.append((nombre, svg, tam, interior))
            print(f"{nombre}.svg  {num(tam[0] * ESCALA)} x {num(tam[1] * ESCALA)}")
    if catalogo:
        for ruta in escribir_catalogo(hechas, catalogo):
            print("catálogo:", ruta)


if __name__ == "__main__":
    main()
