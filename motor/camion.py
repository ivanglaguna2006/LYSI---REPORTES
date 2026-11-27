"""Cisterna animada de LYSI (pantalla de carga), redibujada en vector a partir del diseño elegido por Ivo.

Un solo dibujo para la plataforma y para Reportes. Partes animadas por separado:
ruta que pasa, líneas de viento, humo del escape, ruedas que giran y el camión que rebota.
Con "reducir movimiento" activado en el sistema, queda quieto.
Clases con prefijo "lc-" para no chocar con los estilos de cada app.
"""

CSS = (
    "@keyframes lc-humo{0%{transform:translate(0,0) scale(.35);opacity:0}12%{opacity:.95}100%{transform:translate(-230px,-70px) scale(1.5);opacity:0}}"
    "@keyframes lc-rebote{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}"
    "@keyframes lc-ruta{to{stroke-dashoffset:112}}"
    "@keyframes lc-rueda{to{transform:rotate(360deg)}}"
    "@keyframes lc-viento{0%{transform:translateX(0);opacity:0}25%{opacity:1}100%{transform:translateX(-90px);opacity:0}}"
    "@keyframes lc-entrar{from{opacity:0}to{opacity:1}}"
    ".lc-camion{display:block;width:min(230px,55vw);height:auto;overflow:visible}"
    ".lc-camion .lc-h{transform-box:fill-box;transform-origin:center;animation:lc-humo 1.8s ease-out infinite;opacity:0}"
    ".lc-camion .lc-r{transform-box:fill-box;transform-origin:center;animation:lc-rueda .55s linear infinite}"
    ".lc-camion .lc-b{animation:lc-rebote .4s ease-in-out infinite}"
    ".lc-camion .lc-ruta{animation:lc-ruta .4s linear infinite}"
    ".lc-camion .lc-v{animation:lc-viento .8s linear infinite}"
    ".lc-carga{position:fixed;inset:0;z-index:9999;background:#F6F7F3;display:grid;place-items:center;animation:lc-entrar .2s ease-out}"
    ".lc-caja{display:flex;flex-direction:column;align-items:center;gap:14px;padding:24px;text-align:center}"
    ".lc-txt{font:500 16px Barlow,'Segoe UI',system-ui,sans-serif;color:#5A6055;margin:0}"
    ".lc-espera{display:flex;align-items:center;gap:14px}.lc-espera .lc-camion{width:96px;flex:none}"
    ".lc-linea{display:inline-flex;align-items:center;gap:8px}.lc-linea .lc-camion{width:56px}"
    "@media (prefers-reduced-motion:reduce){.lc-camion *{animation:none!important}.lc-camion .lc-h{opacity:.9}}"
)

V = "#4B7010"      # verde oscuro
L = "#94C337"      # verde lima
N = "#1A1A1A"      # negro
G1 = "#3D3F3A"     # contornos
G2 = "#5A5C57"     # chasis
G3 = "#6E706B"     # guardabarros, barras
G4 = "#7A7C76"     # detalles claros
H = "#DFE2D8"      # llantas
O = "#F08A24"      # panel de riesgo
HUMO = "#B9BDB2"


def _rueda(cx, cy=662):
    lugs = "".join(
        f'<circle cx="{cx + dx}" cy="{cy + dy}" r="5.5" fill="{G3}"/>'
        for dx, dy in [(0, -24), (23, -7), (14, 19), (-14, 19), (-23, -7)])
    return (f'<g class="lc-r"><circle cx="{cx}" cy="{cy}" r="77" fill="{N}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="40" fill="{H}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="11" fill="#9A9C95"/>{lugs}</g>')


def _nube(x, y, delay):
    # tres círculos que forman una nube, nacen en la boca del escape y se van hacia atrás
    return (f'<g transform="translate({x} {y})"><g class="lc-h" style="animation-delay:{delay}s">'
            f'<circle cx="-18" cy="6" r="17" fill="{HUMO}"/><circle cx="4" cy="-6" r="22" fill="{HUMO}"/>'
            f'<circle cx="26" cy="5" r="17" fill="{HUMO}"/><rect x="-30" y="4" width="66" height="18" rx="9" fill="{HUMO}"/></g></g>')


SVG = (
    '<svg class="lc-camion" viewBox="20 60 1880 740" role="img" aria-label="Camión cisterna de LYSI en marcha">'
    '<defs><clipPath id="lc-tanque"><rect x="97" y="268" width="1222" height="282" rx="141"/></clipPath></defs>'
    # ruta
    f'<line x1="30" y1="738" x2="1870" y2="738" stroke="#D3D6CC" stroke-width="14" stroke-linecap="round"/>'
    f'<line class="lc-ruta" x1="55" y1="775" x2="1850" y2="775" stroke="#C8CCC0" stroke-width="11" stroke-dasharray="60 52" stroke-linecap="round"/>'
    # viento
    f'<g stroke="#B9BDB2" stroke-width="10" stroke-linecap="round">'
    f'<line class="lc-v" x1="1785" y1="353" x2="1875" y2="353"/>'
    f'<line class="lc-v" x1="1752" y1="390" x2="1840" y2="390" style="animation-delay:.27s"/>'
    f'<line class="lc-v" x1="1775" y1="426" x2="1818" y2="426" style="animation-delay:.54s"/></g>'
    # humo
    + _nube(1300, 140, 0) + _nube(1300, 140, .6) + _nube(1300, 140, 1.2) +
    # camión (rebota sobre la suspensión; las ruedas van aparte)
    '<g class="lc-b">'
    # semirremolque: chasis, paragolpes, guardabarros y soporte
    f'<rect x="135" y="562" width="510" height="78" rx="6" fill="{G2}"/>'
    f'<rect x="100" y="595" width="42" height="42" rx="5" fill="{G2}"/>'
    f'<g fill="none" stroke="#858781" stroke-width="24" stroke-linecap="round">'
    f'<path d="M150 664A86 86 0 0 1 318 664"/><path d="M305 664A86 86 0 0 1 474 664"/><path d="M461 664A86 86 0 0 1 630 664"/></g>'
    f'<g fill="{G3}"><rect x="686" y="545" width="22" height="95" rx="3"/><rect x="908" y="545" width="22" height="95" rx="3"/>'
    f'<rect x="640" y="598" width="312" height="16" rx="8"/><rect x="652" y="645" width="300" height="20" rx="10"/></g>'
    # tanque
    f'<rect x="97" y="268" width="1222" height="282" rx="141" fill="{L}"/>'
    f'<rect x="90" y="472" width="1240" height="28" fill="{V}" clip-path="url(#lc-tanque)"/>'
    f'<rect x="97" y="268" width="1222" height="282" rx="141" fill="none" stroke="{V}" stroke-width="9"/>'
    # baranda, boca de carga y escalera
    f'<g stroke="{V}" stroke-width="13" stroke-linecap="round">'
    + "".join(f'<line x1="{x}" y1="240" x2="{x}" y2="270"/>' for x in (240, 438, 590, 858, 1110, 1240)) +
    '</g>'
    f'<rect x="232" y="226" width="1015" height="20" rx="10" fill="{L}" stroke="{V}" stroke-width="8"/>'
    f'<rect x="665" y="214" width="190" height="58" rx="24" fill="{L}" stroke="{V}" stroke-width="7"/>'
    f'<line x1="672" y1="240" x2="848" y2="240" stroke="{V}" stroke-width="5"/>'
    f'<rect x="757" y="192" width="13" height="24" fill="{V}"/><rect x="724" y="184" width="80" height="15" rx="7.5" fill="{V}"/>'
    f'<g stroke="{V}" stroke-linecap="round"><line x1="306" y1="252" x2="306" y2="540" stroke-width="10"/><line x1="379" y1="252" x2="379" y2="540" stroke-width="10"/>'
    + "".join(f'<line x1="306" y1="{y}" x2="379" y2="{y}" stroke-width="8"/>' for y in (312, 362, 410, 458)) +
    '</g>'
    # panel naranja del tanque
    f'<rect x="993" y="333" width="182" height="105" rx="4" fill="{O}" stroke="{N}" stroke-width="6"/>'
    f'<line x1="996" y1="385" x2="1172" y2="385" stroke="{N}" stroke-width="5"/>'
    # tractor: quinta rueda, chasis, tanque de combustible, rejilla, paragolpes
    f'<rect x="1065" y="548" width="150" height="22" rx="6" fill="{G1}"/>'
    f'<rect x="968" y="568" width="765" height="122" rx="10" fill="{G2}"/>'
    f'<rect x="1222" y="615" width="115" height="55" rx="8" fill="{G4}"/>'
    f'<g stroke="{G1}" stroke-width="5" stroke-linecap="round">'
    + "".join(f'<line x1="1372" y1="{y}" x2="1408" y2="{y}"/>' for y in (624, 639, 654, 668)) +
    '</g>'
    f'<rect x="1622" y="612" width="111" height="80" rx="8" fill="{G3}"/>'
    f'<g fill="none" stroke="#858781" stroke-width="24" stroke-linecap="round"><path d="M1006 666A94 94 0 0 1 1194 666"/><path d="M1436 666A94 94 0 0 1 1624 666"/></g>'
    # caño de escape
    f'<path d="M1302 152L1338 174Q1352 183 1352 200V548H1325V206Q1325 194 1314 188L1300 180Z" fill="{G3}" stroke="{G2}" stroke-width="3" stroke-linejoin="round"/>'
    f'<rect x="1319" y="512" width="40" height="38" rx="3" fill="{G2}"/>'
    # cabina
    f'<path d="M1378 610V214Q1380 181 1412 180L1500 182Q1640 194 1690 240Q1714 252 1707 272H1699L1725 425V610Z" fill="#F4F4F1" stroke="{G1}" stroke-width="7" stroke-linejoin="round"/>'
    f'<path d="M1395 199Q1600 203 1688 246" fill="none" stroke="{G1}" stroke-width="4" stroke-linecap="round"/>'
    f'<path d="M1470 278L1668 282L1716 412L1458 368Z" fill="#A3C4CF" stroke="{N}" stroke-width="6" stroke-linejoin="round"/>'
    f'<rect x="1638" y="300" width="42" height="84" rx="10" fill="{G2}"/>'
    f'<path d="M1448 282L1436 522Q1565 518 1612 548L1632 610" fill="none" stroke="{G1}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
    f'<path d="M1385 410V440L1560 466Q1622 482 1640 556H1657Q1632 452 1562 440Z" fill="{G4}"/>'
    f'<rect x="1474" y="470" width="48" height="15" rx="7.5" fill="{G4}"/>'
    f'<rect x="1672" y="455" width="50" height="55" rx="3" fill="{O}" stroke="{N}" stroke-width="5"/>'
    f'<line x1="1674" y1="482.5" x2="1720" y2="482.5" stroke="{N}" stroke-width="4"/>'
    f'<rect x="1676" y="560" width="50" height="48" rx="6" fill="#F6D046" stroke="{G1}" stroke-width="5"/>'
    '</g>'
    # ruedas (giran)
    + _rueda(235) + _rueda(390) + _rueda(545) + _rueda(1100) + _rueda(1530) +
    '</svg>'
)


def overlay_html(texto, id_="carga"):
    return f'<div class="lc-carga" id="{id_}" role="status"><div class="lc-caja">{SVG}<p class="lc-txt">{texto}</p></div></div>'
