"""Informe semanal de velocidades: lee el Detalle de Infracciones de Filarus y arma la semana.

Apartado «Informe de velocidades» (Administración y control). Corre en el navegador con Pyodide y desde
la consola con ``control_velocidades.py`` / ``cargar_velocidades.py``. La especificación está en el
proyecto «LYSI app» (documento «Informe semanal de velocidades — Especificación para la app»).

Reglas:
- Un export por semana (lunes a domingo): Reportes → Detalle de Infracciones, sin flota ni móvil.
  Hoja ``FilarusXls``; encabezados exactos en la fila 1 (``ENCABEZADOS``). Si no coinciden, no se carga.
- Interno = lo que va entre paréntesis en Movil: ``(215) AE-184-ZB`` → ``215``; ``(T052) AH-743-TJ`` →
  ``T052``. Las semanas se comparan por interno, porque la patente puede cambiar.
- De Descripcion: nivel (+40/+60/+80), velocidad máxima (número antes de «km/h», sin decimales) y, solo
  en +80, la duración («N min.» y «N seg.» en segundos).
- Chofer tal como viene, sin espacios de más (``Romero , Claudio`` → ``Romero, Claudio``). Se agrupa por
  chofer, nunca por móvil.
- Clave de un evento = Movil + Fecha/Hora + Descripcion. Un evento ya cargado se descarta.
- Nada se corrige: lo raro se marca («dato a revisar», «sin chofer») y se muestra.
"""
import io
import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

import openpyxl

HOJA = "FilarusXls"
ENCABEZADOS = ["Movil", "Chofer", "Flota", "Fecha/Hora", "Riesgo", "Descripcion", "Referencia", "Lugar"]
NIVELES = (80, 60, 40)

# Parámetros de prioridad: valores provisorios de la especificación. Administración los puede cambiar.
PARAMETROS = {
    "alta_mas_de": 90,           # Prioridad alta: velocidad máx. de más de 90 km/h (o reincidente)
    "preventivo_hasta": 81,      # Preventivo: un solo +80 confirmado y velocidad máx. de hasta 81 km/h
    "reincidencia_semanas": 4,   # Reincidente: +80 confirmado en alguna de las N semanas anteriores
    "top_unidades": 2,           # Unidades con más +60 y +40 que se controlan
}
PRIORIDADES = ["Prioridad alta", "Seguimiento", "Preventivo"]

MARCA_REVISAR = "dato a revisar"
MARCA_SIN_CHOFER = "sin chofer"

RX_NIVEL = re.compile(r"^\s*Exceso\s*\+(\d+)", re.I)
RX_VEL = re.compile(r"(\d+(?:[.,]\d+)?)\s*km/h", re.I)
RX_MIN = re.compile(r"(\d+)\s*min\.", re.I)
RX_SEG = re.compile(r"(\d+)\s*seg\.", re.I)
RX_INTERNO = re.compile(r"^\s*\(([^)]+)\)")


class ErrorVelocidades(Exception):
    pass


# ── Lectura ──────────────────────────────────────────────────────────────────────────────────────────

RX_SIN_CHOFER = re.compile(r"^\[.*seleccione.*\]$", re.I)  # «[ Seleccione Chofer ]»: Filarus sin chofer asignado


def limpiar_chofer(s):
    if s is None:
        return ""
    s = " ".join(str(s).split())
    if RX_SIN_CHOFER.match(s):
        return ""
    return s.replace(" ,", ",")


def interno(movil):
    m = RX_INTERNO.match(str(movil or ""))
    return m.group(1).strip() if m else ""


def lunes(d):
    """Lunes de la semana de una fecha (date o datetime)."""
    if isinstance(d, datetime):
        d = d.date()
    return d - timedelta(days=d.weekday())


def parsear_descripcion(desc):
    """(nivel, velocidad máx., duración en segundos o None). nivel/velocidad None si no se reconocen."""
    desc = str(desc or "")
    m = RX_NIVEL.match(desc)
    nivel = int(m.group(1)) if m else None
    v = RX_VEL.search(desc)
    vel = int(float(v.group(1).replace(",", "."))) if v else None
    dur = None
    if nivel == 80:
        mi, se = RX_MIN.search(desc), RX_SEG.search(desc)
        if mi or se:
            dur = (int(mi.group(1)) * 60 if mi else 0) + (int(se.group(1)) if se else 0)
    return nivel, vel, dur


def _fecha(v):
    if isinstance(v, datetime):
        return v
    if isinstance(v, date):
        return datetime(v.year, v.month, v.day)
    s = str(v or "").strip()
    for f in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(s, f)
        except ValueError:
            pass
    return None


def leer(origen):
    """origen: ruta, bytes o archivo. Devuelve (eventos, problemas). Corta si la hoja o los encabezados
    no son los del export de Filarus. ``problemas`` son filas que no se pudieron leer (fecha inválida)."""
    if isinstance(origen, (bytes, bytearray)):
        origen = io.BytesIO(origen)
    try:
        wb = openpyxl.load_workbook(origen, read_only=True, data_only=True)
    except Exception as e:  # noqa: BLE001
        raise ErrorVelocidades("El archivo no se pudo abrir como Excel (.xlsx): %s" % e)
    if HOJA not in wb.sheetnames:
        raise ErrorVelocidades("No tiene la hoja «%s» del export de Filarus (tiene: %s)." % (HOJA, ", ".join(wb.sheetnames)))
    filas = wb[HOJA].iter_rows(values_only=True)
    cab = [("" if c is None else str(c).strip()) for c in (next(filas, None) or [])]
    while cab and cab[-1] == "":
        cab.pop()
    if cab != ENCABEZADOS:
        raise ErrorVelocidades("Los encabezados no son los del Detalle de Infracciones.\n  Esperados: %s\n  Recibidos: %s"
                               % (", ".join(ENCABEZADOS), ", ".join(cab) or "(vacío)"))
    eventos, problemas = [], []
    for n, r in enumerate(filas, start=2):
        r = list(r) + [None] * (8 - len(r))
        if not any(x not in (None, "") for x in r[:8]):
            continue
        movil, chofer, flota, fh, riesgo, desc, ref, lugar = r[:8]
        f = _fecha(fh)
        if f is None:
            problemas.append("Fila %d: Fecha/Hora inválida (%r)" % (n, fh))
            continue
        nivel, vel, dur = parsear_descripcion(desc)
        ch = limpiar_chofer(chofer)
        marcas = []
        if not ch:
            marcas.append(MARCA_SIN_CHOFER)
        if nivel == 80 and (vel is None or vel <= 80):
            marcas.append(MARCA_REVISAR)
        ev = {
            "k": "%s|%s|%s" % (str(movil or "").strip(), f.strftime("%Y-%m-%dT%H:%M:%S"), str(desc or "").strip()),
            "m": str(movil or "").strip(), "i": interno(movil), "ch": ch, "cho": str(chofer or "").strip(),
            "fl": str(flota or "").strip(),
            "f": f.strftime("%Y-%m-%dT%H:%M:%S"), "r": riesgo if isinstance(riesgo, int) else (int(riesgo) if str(riesgo or "").strip().isdigit() else None),
            "d": str(desc or "").strip(), "ref": str(ref or "").strip(), "lug": str(lugar or "").strip(),
            "n": nivel, "v": vel, "s": dur, "mk": marcas,
        }
        eventos.append(ev)
    return eventos, problemas


# ── Base de eventos (lo que se guarda cifrado en datos.json) ────────────────────────────────────────

def base_vacia():
    return {"v": 1, "semanas": {}}


def semana_de(ev):
    return lunes(datetime.strptime(ev["f"], "%Y-%m-%dT%H:%M:%S")).isoformat()


def claves(base):
    return {e["k"] for s in base["semanas"].values() for e in s["eventos"]}


def controlar(eventos, base=None, semana=None, problemas=None):
    """Controles de carga (tabla «Carga semanal automática»). semana: lunes ISO pedido, o None para un
    archivo histórico de varias semanas (se reparte por semana). Devuelve un dict con ``ok`` (se puede
    publicar), ``errores`` (cortan), ``avisos`` (no cortan), ``nuevos`` y el detalle de cada control."""
    base = base or base_vacia()
    res = {"ok": True, "errores": [], "avisos": [], "confirmar": [], "total": len(eventos), "semana": semana,
           "problemas": list(problemas or [])}
    if res["problemas"]:
        res["ok"] = False
        res["errores"].append("%d filas con Fecha/Hora inválida" % len(res["problemas"]))
    if not eventos:
        res["confirmar"].append("El archivo no tiene eventos: confirmar antes de cargar.")
    if semana:
        ini = date.fromisoformat(semana)
        fin = ini + timedelta(days=6)
        fuera = [e for e in eventos if not (ini <= date.fromisoformat(e["f"][:10]) <= fin)]
        if fuera:
            res["ok"] = False
            fs = sorted(e["f"][:10] for e in fuera)
            res["errores"].append("%d eventos fuera de la semana pedida (%s a %s): del %s al %s"
                                  % (len(fuera), _dmy(ini), _dmy(fin), _dmy(fs[0]), _dmy(fs[-1])))
    ya = claves(base)
    nuevos, repetidos, vistos = [], 0, set()
    for e in eventos:
        if e["k"] in ya or e["k"] in vistos:
            repetidos += 1
            continue
        vistos.add(e["k"])
        nuevos.append(e)
    res["nuevos"] = nuevos
    res["repetidos"] = repetidos
    if repetidos:
        res["avisos"].append("%d eventos ya estaban cargados: se descartan" % repetidos)
    raros = Counter(e["d"].split(" max")[0][:40] for e in eventos if e["n"] not in NIVELES)
    res["niveles_raros"] = dict(raros)
    if raros:
        res["avisos"].append("%d eventos con un nivel que no es +40, +60 ni +80 (se cargan igual): %s"
                             % (sum(raros.values()), "; ".join("%s ×%d" % kv for kv in raros.most_common(5))))
    rev = [e for e in eventos if MARCA_REVISAR in e["mk"]]
    sinch = [e for e in eventos if MARCA_SIN_CHOFER in e["mk"]]
    res["revisar"] = rev
    res["sin_chofer"] = sinch
    if rev:
        res["avisos"].append("%d eventos +80 con velocidad máx. de 80 km/h o menos: se cargan como «dato a revisar»" % len(rev))
    if sinch:
        res["avisos"].append("%d eventos sin chofer: se cargan como «sin chofer»" % len(sinch))
    por_semana = Counter(semana_de(e) for e in nuevos)
    res["por_semana"] = dict(sorted(por_semana.items()))
    previas = [s for s in por_semana if s in base["semanas"]]
    if previas:
        res["avisos"].append("Semanas que ya tenían eventos (no se pisa nada, solo se suman los nuevos): %s"
                             % ", ".join(_dmy(s) for s in sorted(previas)))
    res["niveles"] = {n: sum(1 for e in eventos if e["n"] == n) for n in NIVELES}
    return res


def incorporar(base, nuevos, archivo="", cuando=None):
    """Suma los eventos nuevos a la base (ya filtrados por ``controlar``). No pisa ni borra nada."""
    cuando = cuando or datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    for e in nuevos:
        s = base["semanas"].setdefault(semana_de(e), {"eventos": [], "cargas": []})
        s["eventos"].append(e)
    for sem in {semana_de(e) for e in nuevos}:
        s = base["semanas"][sem]
        s["eventos"].sort(key=lambda e: (e["f"], e["m"]))
        s["cargas"].append({"archivo": archivo, "cuando": cuando,
                            "eventos": sum(1 for e in nuevos if semana_de(e) == sem)})
    return base


# ── Armado de la semana ──────────────────────────────────────────────────────────────────────────────

def lugar_corto(e):
    primera = e["lug"].split(",")[0].strip() if e["lug"] else ""
    partes = [p for p in (e["ref"], primera) if p]
    return " · ".join(partes)


def _eventos(base, sem):
    return (base["semanas"].get(sem) or {}).get("eventos", [])


def prioridad(n_confirmados, vel_max, reincidente, p=None):
    p = {**PARAMETROS, **(p or {})}
    if reincidente or (vel_max is not None and vel_max > p["alta_mas_de"]):
        return "Prioridad alta"
    if n_confirmados == 1 and vel_max is not None and vel_max <= p["preventivo_hasta"]:
        return "Preventivo"
    return "Seguimiento"


def reincidentes(historial, sem, p=None):
    """historial: {lunes ISO: [choferes con +80 confirmado esa semana]}. Choferes con +80 confirmado en
    alguna de las N semanas anteriores a ``sem``."""
    p = {**PARAMETROS, **(p or {})}
    ini = date.fromisoformat(sem)
    out = set()
    for k in range(1, int(p["reincidencia_semanas"]) + 1):
        out |= set(historial.get((ini - timedelta(weeks=k)).isoformat(), []))
    return out


def grupos_80(eventos, reinc=frozenset(), p=None):
    """+80 agrupados por chofer, con la prioridad sugerida (con todos los +80, antes del control)."""
    g = defaultdict(list)
    for e in eventos:
        if e["n"] == 80:
            g[e["ch"] or "Sin chofer"].append(e)
    out = []
    for ch, evs in g.items():
        evs.sort(key=lambda e: e["f"])
        vmax = max((e["v"] for e in evs if e["v"] is not None), default=None)
        dmax = max((e["s"] for e in evs if e["s"] is not None), default=None)
        out.append({"chofer": ch, "eventos": evs, "cantidad": len(evs), "vmax": vmax, "dmax": dmax,
                    "moviles": sorted({e["i"] or e["m"] for e in evs}), "reincidente": ch in reinc,
                    "prioridad": prioridad(len(evs), vmax, ch in reinc, p) if ch != "Sin chofer" else "—"})
    orden = {k: i for i, k in enumerate(PRIORIDADES)}
    out.sort(key=lambda x: (x["chofer"] == "Sin chofer", orden.get(x["prioridad"], 9), -(x["vmax"] or 0), x["chofer"]))
    return out


def top_unidades(eventos, nivel, n=2):
    por = defaultdict(list)
    for e in eventos:
        if e["n"] == nivel:
            por[e["i"] or e["m"]].append(e)
    filas = []
    for i, evs in por.items():
        chs = Counter(e["ch"] or "Sin chofer" for e in evs)
        lug = Counter(lugar_corto(e) for e in evs if lugar_corto(e))
        lug_top = lug.most_common(1)[0] if lug else ("", 0)
        filas.append({"interno": i, "movil": Counter(e["m"] for e in evs).most_common(1)[0][0], "cantidad": len(evs),
                      "choferes": chs.most_common(), "lugar": lug_top[0], "lugar_veces": lug_top[1],
                      "vmax": max((e["v"] for e in evs if e["v"] is not None), default=None)})
    filas.sort(key=lambda x: (-x["cantidad"], str(x["interno"])))
    return filas[:n]


def armar_semana(base, sem, historial=None, p=None):
    """Lo que muestra el informe semanal (sección «Qué muestra el informe semanal»)."""
    p = {**PARAMETROS, **(p or {})}
    ini = date.fromisoformat(sem)
    ant = (ini - timedelta(weeks=1)).isoformat()
    evs, evs_ant = _eventos(base, sem), _eventos(base, ant)
    reinc = reincidentes(historial or {}, sem, p)
    cuenta = {n: sum(1 for e in evs if e["n"] == n) for n in NIVELES}
    cuenta_ant = {n: sum(1 for e in evs_ant if e["n"] == n) for n in NIVELES} if ant in base["semanas"] else None
    unid_ant = {e["i"] or e["m"] for e in evs_ant}
    unid = {e["i"] or e["m"] for e in evs}
    sin_eventos = []
    for i in sorted(unid_ant - unid, key=str):
        e = next(x for x in evs_ant if (x["i"] or x["m"]) == i)
        sin_eventos.append({"interno": i, "movil": e["m"], "eventos_ant": sum(1 for x in evs_ant if (x["i"] or x["m"]) == i)})
    sinch = Counter(e["i"] or e["m"] for e in evs if MARCA_SIN_CHOFER in e["mk"])
    return {
        "semana": sem, "desde": _dmy(ini), "hasta": _dmy(ini + timedelta(days=6)),
        "cuenta": cuenta, "cuenta_ant": cuenta_ant, "total": len(evs),
        "grupos80": grupos_80(evs, reinc, p),
        "top": {n: top_unidades(evs, n, int(p["top_unidades"])) for n in (60, 40)},
        "revisar": {
            "sin_chofer": [{"interno": i, "eventos": c} for i, c in sorted(sinch.items(), key=lambda x: (-x[1], str(x[0])))],
            "sin_chofer_total": sum(sinch.values()),
            "80_bajo": [e for e in evs if e["n"] == 80 and MARCA_REVISAR in e["mk"]],
            "sin_eventos": sin_eventos,
        },
        "parametros": p,
    }


def resumen_prioridades(evs80_confirmados, historial, sem, p=None):
    """Paso 2: propuesta por chofer con solo los +80 confirmados (Coincide)."""
    reinc = reincidentes(historial or {}, sem, p)
    filas = []
    for g in grupos_80(evs80_confirmados, reinc, p):
        if g["chofer"] == "Sin chofer":
            continue
        filas.append({"chofer": g["chofer"], "moviles": g["moviles"], "confirmados": g["cantidad"],
                      "vmax": g["vmax"], "dmax": g["dmax"], "reincidente": g["reincidente"],
                      "sugerida": g["prioridad"]})
    return filas


# ── Textos ───────────────────────────────────────────────────────────────────────────────────────────

def _dmy(d):
    if isinstance(d, str):
        d = date.fromisoformat(d[:10])
    return d.strftime("%d/%m/%Y")


def dur_txt(s):
    if s is None:
        return "—"
    return "%d min %02d s" % divmod(s, 60) if s >= 60 else "%d s" % s


def texto_control(res):
    L = []
    if res.get("semana"):
        ini = date.fromisoformat(res["semana"])
        L.append("Semana pedida: %s al %s" % (_dmy(ini), _dmy(ini + timedelta(days=6))))
    n = res["niveles"]
    L.append("Eventos en el archivo: %d  (+80: %d · +60: %d · +40: %d)" % (res["total"], n[80], n[60], n[40]))
    L.append("Nuevos para cargar: %d" % len(res["nuevos"]))
    if len(res["por_semana"]) > 1 or not res.get("semana"):
        for s, c in res["por_semana"].items():
            L.append("  semana del %s: %d" % (_dmy(s), c))
    for e in res["errores"]:
        L.append("ERROR: " + e)
    for p in res["problemas"][:10]:
        L.append("  " + p)
    for c in res["confirmar"]:
        L.append("CONFIRMAR: " + c)
    for a in res["avisos"]:
        L.append("Aviso: " + a)
    L.append("Resultado: " + ("se puede publicar" if res["ok"] and not res["confirmar"] else
                              "no se publica" if not res["ok"] else "esperar confirmación"))
    return L


def texto_semana(vm):
    L = ["", "INFORME DE VELOCIDADES — semana del %s al %s" % (vm["desde"], vm["hasta"])]
    c, a = vm["cuenta"], vm["cuenta_ant"]
    for n in NIVELES:
        L.append("  +%d: %4d   (semana anterior: %s)" % (n, c[n], "—" if a is None else a[n]))
    L.append("")
    L.append("EXCESOS +80 A CONTROLAR (%d)" % c[80])
    for g in vm["grupos80"]:
        L.append("  %s — %s · %d evento%s · máx. %s km/h%s" % (
            g["chofer"], g["prioridad"], g["cantidad"], "" if g["cantidad"] == 1 else "s", g["vmax"],
            " · reincidente" if g["reincidente"] else ""))
        for e in g["eventos"]:
            L.append("     %s  %-18s %3s km/h  %-12s %s%s" % (
                datetime.strptime(e["f"], "%Y-%m-%dT%H:%M:%S").strftime("%d/%m %H:%M"), e["m"], e["v"],
                dur_txt(e["s"]), lugar_corto(e), "  [%s]" % ", ".join(e["mk"]) if e["mk"] else ""))
    for n in (60, 40):
        L.append("")
        L.append("UNIDADES CON MÁS +%d" % n)
        for u in vm["top"][n]:
            chs = ", ".join("%s (%d)" % kv for kv in u["choferes"][:3])
            L.append("  %-18s %3d eventos · %s · más repetido: %s (%d)" % (u["movil"], u["cantidad"], chs, u["lugar"], u["lugar_veces"]))
    r = vm["revisar"]
    L.append("")
    L.append("DATOS A REVISAR")
    L.append("  Eventos sin chofer: %d%s" % (r["sin_chofer_total"], (" — " + ", ".join("%s (%d)" % (x["interno"], x["eventos"]) for x in r["sin_chofer"][:10])) if r["sin_chofer"] else ""))
    L.append("  +80 con velocidad máx. ≤ 80: %d" % len(r["80_bajo"]))
    L.append("  Unidades con eventos la semana anterior y ninguno esta: %s" % (
        ", ".join(str(x["interno"]) for x in r["sin_eventos"]) if r["sin_eventos"] else ("—" if vm["cuenta_ant"] is not None else "(sin semana anterior cargada)")))
    return L


def a_json(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


# ── Publicación: qué va en datos.json ────────────────────────────────────────────────────────────────
# La base completa de eventos (cajas["vel_base"]) se cifra con una clave propia (adm["velocidades"]["kb"], nunca
# rota): solo la usan los scripts y la carga desde Administración. Lo que ven Control y Administración
# (cajas["velocidades"]) es la vista ya armada de cada semana, cifrada con la maestra de «velocidades»; Descargos
# abre otra caja (cajas["vel_descargos"]) con otra maestra, que solo lleva la conexión al repositorio privado y la
# llave de descargos: con su mail no puede descifrar los eventos.
# Permisos en adm["usuarios"]: "velocidades_control" → caja velocidades; "velocidades_descargos" → caja vel_descargos.
# Las dos cajas usan la misma contraseña (adm["claves"]["velocidades"]).

PERMISO_CONTROL = "velocidades_control"
PERMISO_DESCARGOS = "velocidades_descargos"
CAJA = "velocidades"
CAJA_DESC = "vel_descargos"
CAJA_BASE = "vel_base"


MESES_ES = ["", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
            "noviembre", "diciembre"]


def ranking(eventos):
    """Ranking de choferes por excesos: primero los +80, después los +60 y los +40. Los eventos sin chofer no
    entran al ranking: se cuentan aparte, por unidad."""
    por = defaultdict(list)
    for e in eventos:
        por[e["ch"] or ""].append(e)
    filas = []
    for ch, evs in por.items():
        if not ch:
            continue
        n = Counter(e["n"] for e in evs)
        e80 = sorted((e for e in evs if e["n"] == 80), key=lambda e: e["f"])
        filas.append({"chofer": ch, "n80": n.get(80, 0), "n60": n.get(60, 0), "n40": n.get(40, 0), "total": len(evs),
                      "vmax": max((e["v"] for e in evs if e["v"] is not None), default=None),
                      "moviles": [m for m, _ in Counter(e["i"] or e["m"] for e in evs).most_common()],
                      "semanas80": len({semana_de(e) for e in e80}),
                      # días: [fecha ISO, cantidad] en orden de fecha
                      "dias80": sorted([d, c] for d, c in Counter(e["f"][:10] for e in e80).items()),
                      "dias6040": sorted([d, c] for d, c in Counter(e["f"][:10] for e in evs if e["n"] in (60, 40)).items()),
                      "dias": len({e["f"][:10] for e in evs}),
                      "ev80": [{"f": e["f"], "m": e["m"], "v": e["v"], "s": e["s"], "l": lugar_corto(e), "mk": e["mk"]} for e in e80]})
    filas.sort(key=lambda x: (-x["n80"], -x["n60"], -x["n40"], x["chofer"]))
    for i, f in enumerate(filas, 1):
        f["puesto"] = i
    sin = [e for e in por.get("", [])]
    return {"filas": filas, "sin_chofer": len(sin),
            "sin_chofer_unidades": [[u, c] for u, c in Counter(e["i"] or e["m"] for e in sin).most_common()]}


def _cubierto_hasta(base):
    """Último día cubierto por las cargas: el domingo de la última semana cargada."""
    if not base["semanas"]:
        return None
    return date.fromisoformat(max(base["semanas"])) + timedelta(days=6)


def historial(base):
    """Ranking por mes (según la fecha de cada evento) y por año, con totales por nivel."""
    todos = [e for s in base["semanas"].values() for e in s["eventos"]]
    hasta = _cubierto_hasta(base)
    meses, anios = {}, {}
    for e in todos:
        meses.setdefault(e["f"][:7], []).append(e)
        anios.setdefault(e["f"][:4], []).append(e)
    out_m = {}
    for m in sorted(meses):
        a, mm = int(m[:4]), int(m[5:])
        fin = (date(a + (mm == 12), mm % 12 + 1, 1) - timedelta(days=1))
        evs = meses[m]
        out_m[m] = {"nombre": "%s %d" % (MESES_ES[mm], a), "cuenta": {n: sum(1 for e in evs if e["n"] == n) for n in NIVELES},
                    "total": len(evs), "parcial": bool(hasta and hasta < fin),
                    "hasta": hasta.isoformat() if hasta and hasta < fin else fin.isoformat(),
                    "desde": min(e["f"][:10] for e in evs), "ranking": ranking(evs)}
    out_a = {}
    for a in sorted(anios):
        evs = anios[a]
        out_a[a] = {"cuenta": {n: sum(1 for e in evs if e["n"] == n) for n in NIVELES}, "total": len(evs),
                    "meses": [m for m in sorted(out_m) if m.startswith(a)], "ranking": ranking(evs)}
    return {"meses": out_m, "anios": out_a}


# ── Chofer corregido por Control (pedido de Ivo, 21/12/2026) ─────────────────────────────────────────────
# Filarus a veces pone el exceso a nombre de otro chofer (o «Sin chofer»); Laura lo corrige con el disco del
# tacógrafo, evento por evento, en el archivo de control (velocidades-control.json, ev[clave].ch = {n, de, por, en}).
# La base no se toca: al armar la vista cada evento corregido pasa al chofer nuevo y guarda el de Filarus en «ch0».

ARCHIVO_CONTROL = "velocidades-control.json"


def correcciones_de_control(ctrl):
    """{clave de evento: chofer correcto} a partir del archivo de control ya descifrado."""
    out = {}
    for sem in ((ctrl or {}).get("semanas") or {}).values():
        for k, r in ((sem or {}).get("ev") or {}).items():
            n = str(((r or {}).get("ch") or {}).get("n") or "").strip()
            if n:
                out[k] = n
    return out


def leer_correcciones(conexion, P, traer=None):
    """Lee el archivo de control del repositorio privado y devuelve (correcciones, aviso). Si no se puede leer,
    devuelve ({}, motivo): quien llama decide si sigue. ``traer(url, token)`` -> bytes, para pruebas."""
    import base64 as _b64, json as _json
    con = conexion or {}
    if not (con.get("o") and con.get("r") and con.get("t") and con.get("kc")):
        return {}, "no hay conexión al repositorio privado"
    url = "https://api.github.com/repos/%s/%s/contents/%s" % (con["o"], con["r"], ARCHIVO_CONTROL)

    def _traer(u, t):
        import urllib.request, urllib.error
        req = urllib.request.Request(u, headers={"Authorization": "Bearer " + t, "Accept": "application/vnd.github.raw",
                                                 "User-Agent": "lysi-reportes", "X-GitHub-Api-Version": "2022-11-28"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise
    try:
        crudo = (traer or _traer)(url, con["t"])
        if crudo is None:
            return {}, None
        ctrl = _json.loads(P.descifrar(_json.loads(crudo.decode("utf-8")), _b64.b64decode(con["kc"])))
    except Exception as e:  # red, token vencido, archivo dañado: no se frena la carga, se avisa
        return {}, "no se pudo leer el control (%s)" % (str(e) or type(e).__name__)
    return correcciones_de_control(ctrl), None


def con_correcciones(base, corr):
    """Copia de la base con el chofer corregido en cada evento de ``corr``; la base original no cambia."""
    if not corr:
        return base
    out = dict(base)
    out["semanas"] = {}
    for s, sem in base["semanas"].items():
        evs = []
        for e in sem["eventos"]:
            n = corr.get(e["k"])
            if n and n != (e.get("ch") or "Sin chofer"):
                e = dict(e, ch=n, ch0=e.get("ch") or "Sin chofer")
            evs.append(e)
        out["semanas"][s] = dict(sem, eventos=evs)
    return out


def vista(base, p=None, corr=None):
    """Lo que viaja a la app: la vista de cada semana (sin reincidencia: eso se calcula en la app con los
    resultados del control), el historial mensual y anual, y los parámetros vigentes. ``corr``: choferes
    corregidos por Control ({clave: chofer}); cambian grupos, rankings e historial, no la base."""
    p = {**PARAMETROS, **(p or {})}
    base = con_correcciones(base, corr)
    sem = {}
    for s in sorted(base["semanas"]):
        v = armar_semana(base, s, {}, p)
        v.pop("parametros", None)
        sem[s] = v
    return {"v": 1, "parametros": p, "semanas": sem, "historial": historial(base),
            "correcciones": len([1 for s in base["semanas"].values() for e in s["eventos"] if "ch0" in e])}


def _maestra(adm, caja, rotar, P):
    """Maestra de una caja: la vigente, o una nueva si se pide rotar o todavía no hay."""
    import base64 as _b64
    actual = (adm.get("maestras") or {}).get(caja)
    if actual and not rotar:
        return _b64.b64decode(actual)
    return P.maestra(adm, caja)


def sellar(nuevo, adm, base, P, generado, rotar=False):
    """Cifra las tres cajas de velocidades y arma sus accesos. P es motor.portal.
    Las maestras de Velocidades rotan solo cuando cambia la contraseña del informe (rotar=True): es lo que
    hay que hacer para dar de baja a alguien, y así la llave de carga de los lunes sigue sirviendo entre bajas."""
    import base64 as _b64, json as _json, os as _os
    pw = (adm.get("claves") or {}).get(CAJA)
    if not pw:
        raise ValueError("falta la contraseña del Informe de velocidades (LYSI_VELOCIDADES)")
    if not adm.get("usuarios"):
        raise ValueError("el Informe de velocidades necesita mails habilitados: habilitá al menos uno con permiso de control desde Administración")
    vel = adm.setdefault(CAJA, {})
    for k in ("kb", "kc", "kd"):
        vel.setdefault(k, _b64.b64encode(_os.urandom(64)).decode())
    con = adm.get("acciones") or {}
    if not (con.get("o") and con.get("r") and con.get("t")):
        raise ValueError("falta la conexión al repositorio privado (Administración → «Dónde se guardan las acciones»): ahí se guardan el control y los descargos")
    us = adm["usuarios"]
    ctrl = [m for m, r in us.items() if PERMISO_CONTROL in (r or [])]
    desc = [m for m, r in us.items() if PERMISO_DESCARGOS in (r or [])]
    if not ctrl:
        raise ValueError("ningún mail tiene permiso «%s»: nadie podría entrar al informe" % PERMISO_CONTROL)
    nuevo.setdefault("cajas", {})
    nuevo.setdefault("accesos", {})
    # base completa
    nuevo["cajas"][CAJA_BASE] = P.cifrar(_json.dumps(base, ensure_ascii=False, separators=(",", ":")), _b64.b64decode(vel["kb"]), True)
    # vista para Control / Administración
    k1 = _maestra(adm, CAJA, rotar, P)
    conexion = {"o": con["o"], "r": con["r"], "t": con["t"], "kc": vel["kc"], "kd": vel["kd"]}
    corr, aviso = leer_correcciones(conexion, P)
    if aviso:
        print("AVISO: choferes corregidos por Control: %s. Los rankings salen con los nombres de Filarus." % aviso)
    carga = vista(base, vel.get("parametros"), corr)
    carga["conexion"] = conexion
    # modelos de descargo (Word): viajan dentro de las dos cajas, solo los baja quien tiene acceso
    carga["modelos"] = vel.get("modelos") or {}
    carga["generado"] = generado
    nuevo["cajas"][CAJA] = P.cifrar(_json.dumps(carga, ensure_ascii=False, separators=(",", ":")), k1, True)
    nuevo["accesos"][CAJA] = {P.id_mail(m): P.cifrar(adm["maestras"][CAJA], P.mail_plano(m) + "\n" + pw) for m in ctrl}
    # conexión para Descargos
    k2 = _maestra(adm, CAJA_DESC, rotar, P)
    nuevo["cajas"][CAJA_DESC] = P.cifrar(_json.dumps({"v": 1, "conexion": {"o": con["o"], "r": con["r"], "t": con["t"], "kd": vel["kd"]},
                                                      "modelos": vel.get("modelos") or {}, "generado": generado}), k2, True)
    nuevo["accesos"][CAJA_DESC] = {P.id_mail(m): P.cifrar(adm["maestras"][CAJA_DESC], P.mail_plano(m) + "\n" + pw) for m in desc}
    nuevo["v"] = 3
    sems = sorted(base["semanas"])
    nuevo.setdefault("info", {})["velocidades"] = {"semanas": sems, "ultima": sems[-1] if sems else None, "generado": generado,
                                                    "eventos": sum(len(s["eventos"]) for s in base["semanas"].values())}


def abrir_base(datos, adm, P):
    """La base de eventos publicada, o una vacía si todavía no hay."""
    import base64 as _b64, json as _json
    c = (datos.get("cajas") or {}).get(CAJA_BASE)
    kb = (adm.get(CAJA) or {}).get("kb")
    if not c or not kb:
        return base_vacia()
    return _json.loads(P.descifrar(c, _b64.b64decode(kb)))


# ── Llave de carga: lo mínimo para sumar semanas sin la contraseña de administración ─────────────────
# {"v":1, "kb": clave de la base, "mv": maestra de la caja «velocidades"}. No abre Combustible, Mantenimiento,
# Descargos ni Administración, y no puede cambiar quién entra: re-cifra la vista con la misma maestra y deja los
# accesos como están. Vive en la PC de Ivo (Escritorio\LYSI\VELOCIDADES); deja de servir cuando cambia la
# contraseña del informe (rota la maestra) y entonces se baja una nueva desde Administración.

LLAVE_ARCHIVO = "llave-carga-velocidades.txt"


def llave_carga(adm):
    import base64 as _b64, json as _json
    kb = (adm.get(CAJA) or {}).get("kb")
    mv = (adm.get("maestras") or {}).get(CAJA)
    if not kb or not mv:
        raise ValueError("todavía no hay nada publicado del Informe de velocidades")
    return "LYSI-VELOCIDADES-CARGA:" + _b64.b64encode(_json.dumps({"v": 1, "kb": kb, "mv": mv}).encode()).decode()


def leer_llave(texto):
    import base64 as _b64, json as _json
    t = (texto or "").strip()
    if not t.startswith("LYSI-VELOCIDADES-CARGA:"):
        raise ValueError("no es una llave de carga del Informe de velocidades")
    d = _json.loads(_b64.b64decode(t.split(":", 1)[1]))
    return {"kb": _b64.b64decode(d["kb"]), "mv": _b64.b64decode(d["mv"])}


def base_con_llave(datos, llave, P):
    import json as _json
    c = (datos.get("cajas") or {}).get(CAJA_BASE)
    if not c:
        return base_vacia()
    return _json.loads(P.descifrar(c, llave["kb"]))


def sellar_con_llave(nuevo, datos, llave, base, P, generado):
    """Suma lo cargado sin tocar accesos ni Administración: re-cifra la base y la vista con las llaves vigentes."""
    import json as _json
    try:
        actual = _json.loads(P.descifrar(datos["cajas"][CAJA], llave["mv"]))
    except (KeyError, ValueError):
        raise ValueError("la llave de carga no abre lo publicado: probablemente cambió la contraseña del Informe de "
                         "velocidades. Bajá la llave nueva desde Administración (sección Informe de velocidades)")
    nuevo["cajas"][CAJA_BASE] = P.cifrar(_json.dumps(base, ensure_ascii=False, separators=(",", ":")), llave["kb"], True)
    corr, aviso = leer_correcciones(actual.get("conexion"), P)
    if aviso:
        print("AVISO: choferes corregidos por Control: %s. Los rankings salen con los nombres de Filarus." % aviso)
    carga = vista(base, actual.get("parametros"), corr)
    carga["conexion"] = actual.get("conexion")
    carga["modelos"] = actual.get("modelos") or {}
    carga["generado"] = generado
    nuevo["cajas"][CAJA] = P.cifrar(_json.dumps(carga, ensure_ascii=False, separators=(",", ":")), llave["mv"], True)
    sems = sorted(base["semanas"])
    nuevo.setdefault("info", {})["velocidades"] = {"semanas": sems, "ultima": sems[-1] if sems else None, "generado": generado,
                                                    "eventos": sum(len(s["eventos"]) for s in base["semanas"].values())}
