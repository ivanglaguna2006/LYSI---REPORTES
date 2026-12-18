# -*- coding: utf-8 -*-
"""Ralentí semanal (pestaña «Ralentí semanal» del Informe de combustible).

Fuente: el Resumen de rendimientos de My Scania bajado para una semana (lunes a domingo), el mismo export que se
usa para el mes. Se guarda en administración como adm["ralenti"]["semanas"][<lunes ISO>] = {n, b} y, para armar,
se vuelca en <base>/ralenti/<lunes>.xlsx. El seguimiento por unidad (lo decide Ivo) va en
adm["ralenti"]["seguimiento"] = {patente: {desde: <lunes ISO>, motivo, alta, hasta?}} -> <base>/ralenti/seguimiento.json.

Mismas reglas que el ralentí del mes: el ralentí ya está dentro de los litros del motor (no se suma); % del consumo =
litros de ralentí × 100 / litros del motor; L/h = litros de ralentí / horas de ralentí; excluidas de la Regla 5 fuera;
el par gemelo se lee junto. En la semana no hay Filarus para detectar telemetría parcial: por eso, con menos de
RALENTI_MIN_MOTOR_L_SEMANA litros de motor la unidad queda fuera del ranking. Nada se calcula en el navegador."""
import os
import re
import json
import base64
import datetime
import calendar
import pandas as pd
from . import config as C, fuentes as F
from .render import n, e, NB, tabla, kpi, nulo

CARPETA = "ralenti"
SEMANAS_MATRIZ = 12  # columnas de la tabla «Por unidad»
SEMANAS_BASE = 4     # semanas antes del alta que forman la línea de base de una unidad en seguimiento
SEMANAS_INTERV = 4   # semanas antes y después de una intervención que se comparan (L/h)
ALERTA_SEMANAS = 2   # semanas seguidas por encima de la flota para la alerta de taller
ALERTA_MARGEN_PP = 0.0  # cuánto por encima del % del consumo de la flota tiene que estar (0 = cualquier valor por encima)


# ───────────────────────── lectura ─────────────────────────
def lunes_de(s):
    d = datetime.date.fromisoformat(s)
    if d.weekday() != 0:
        raise ValueError(f"{s} no es lunes")
    return d


def etq(s, largo=False):
    d = lunes_de(s)
    fin = d + datetime.timedelta(days=6)
    return f"{d:%d/%m} al {fin:%d/%m/%Y}" if largo else f"{d:%d/%m}"


def periodo_archivo(ruta):
    """Fechas que trae el encabezado del export (las tres primeras filas de la hoja Informe). None si no hay."""
    try:
        cab = pd.read_excel(ruta, sheet_name="Informe", header=None, nrows=3, dtype=str)
    except Exception:
        return None
    txt = " ".join(str(x) for x in cab.values.ravel() if isinstance(x, str))
    fechas = []
    for m in re.finditer(r"(\d{4})[/-](\d{1,2})[/-](\d{1,2})|(\d{1,2})[/-](\d{1,2})[/-](\d{4})", txt):
        try:
            if m.group(1):
                fechas.append(datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))))
            else:
                fechas.append(datetime.date(int(m.group(6)), int(m.group(5)), int(m.group(4))))
        except ValueError:
            pass
    if len(fechas) < 2:
        return None
    return min(fechas), max(fechas)


def controlar_periodo(ruta, lunes):
    """Devuelve (error, aviso). Error si el encabezado trae otro período; aviso si no se pudo leer."""
    d = lunes_de(lunes)
    p = periodo_archivo(ruta)
    if p is None:
        return None, "No se pudo leer el período en el encabezado del archivo: se toma la semana indicada."
    a, b = p
    dom = d + datetime.timedelta(days=6)
    if a != d or b not in (dom, dom + datetime.timedelta(days=1)):
        return (f"El archivo es del {a:%d/%m/%Y} al {b:%d/%m/%Y} y la semana es del {d:%d/%m/%Y} al {dom:%d/%m/%Y}. "
                "Hay que bajar el Resumen de rendimientos de My Scania de lunes a domingo."), None
    return None, None


def leer_semana(ruta):
    """Resumen de rendimientos de una semana -> filas por unidad (sin excluidas ni unidades sin motor)."""
    df = F.leer_resumen(ruta)
    out = []
    for _, r in df.iterrows():
        u = r.unidad
        if not u or u in C.EXCLUIDAS or nulo(r.motor_l) or r.motor_l <= 0 or nulo(r.ralenti_l):
            continue
        rh, mh = _horas(r.ralenti_hm), _horas(r.motor_hm)
        mo, rl = float(r.motor_l), float(r.ralenti_l)
        out.append({"unidad": u, "modelo": r.modelo_scania or "", "km": None if nulo(r.km) else float(r.km),
                    "motor": mo, "motor_h": mh, "ral_l": rl, "ral_h": rh,
                    "pct": rl * 100 / mo, "pct_t": (rh * 100 / mh) if (rh is not None and mh) else (None if nulo(r.ralenti_pct) else float(r.ralenti_pct)),
                    "lh": (rl / rh) if rh else None})
    if not out:
        raise ValueError("el archivo no tiene unidades con consumo de motor")
    return pd.DataFrame(out)


def _horas(v):
    from .calculo import horas_hm
    return horas_hm(v)


def cargar(base):
    """Lee <base>/ralenti/. Devuelve {"semanas": [(lunes, df)], "seguimiento": {...}, "errores": [], "avisos": []}."""
    d = os.path.join(base, CARPETA)
    out = {"semanas": [], "seguimiento": {}, "errores": [], "avisos": []}
    if not os.path.isdir(d):
        return out
    for f in sorted(os.listdir(d)):
        if not f.endswith(".xlsx"):
            continue
        lunes = f[:-5]
        try:
            lunes_de(lunes)
            out["semanas"].append((lunes, leer_semana(os.path.join(d, f))))
        except Exception as ex:
            out["errores"].append(f"Ralentí semanal, semana {lunes}: no se pudo leer el Resumen de rendimientos. Detalle: {type(ex).__name__}: {ex}")
    sg = os.path.join(d, "seguimiento.json")
    if os.path.exists(sg):
        out["seguimiento"] = json.load(open(sg, encoding="utf-8"))
    iv = os.path.join(d, "intervenciones.json")
    if os.path.exists(iv):
        out["intervenciones"] = json.load(open(iv, encoding="utf-8"))
    return out


def volcar(adm, base):
    """Escribe las semanas y el seguimiento guardados en administración, para que armado.procesar los lea."""
    ra = adm.get("ralenti") or {}
    if not ra.get("semanas") and not ra.get("seguimiento") and not ra.get("intervenciones"):
        return
    d = os.path.join(base, CARPETA)
    os.makedirs(d, exist_ok=True)
    for lunes, x in (ra.get("semanas") or {}).items():
        open(os.path.join(d, lunes + ".xlsx"), "wb").write(base64.b64decode(x["b"]))
    if ra.get("seguimiento"):
        json.dump(ra["seguimiento"], open(os.path.join(d, "seguimiento.json"), "w", encoding="utf-8"), ensure_ascii=False)
    if ra.get("intervenciones"):
        json.dump(ra["intervenciones"], open(os.path.join(d, "intervenciones.json"), "w", encoding="utf-8"), ensure_ascii=False)


# ───────────────────────── cálculo ─────────────────────────
def pares():
    p = {}
    for a, b in C.PARES_GEMELOS:
        p[a], p[b] = b, a
    return p


def semana(df):
    """Marca quién rankea y arma los totales de la flota de esa semana."""
    W = df.copy()
    pr = pares()
    W["par"] = W.unidad.map(pr)
    W["rankea"] = (W.motor >= C.RALENTI_MIN_MOTOR_L_SEMANA) & W.par.isna()
    rl, rh, mo = float(W.ral_l.sum()), float(pd.to_numeric(W.ral_h, errors="coerce").sum()), float(W.motor.sum())
    mh = float(pd.to_numeric(W.motor_h, errors="coerce").sum())
    T = {"litros": rl, "horas": rh, "motor": mo, "motor_h": mh, "unidades": int(len(W)),
         "pct": rl * 100 / mo if mo else None, "pct_t": rh * 100 / mh if mh else None, "lh": rl / rh if rh else None}
    return W.sort_values(["ral_l", "pct"], ascending=False).reset_index(drop=True), T


def armar(datos, res=None):
    """datos: salida de cargar(). res: resultados mensuales (para la evolución por mes). Devuelve el resultado semanal."""
    sems = sorted(datos["semanas"], key=lambda x: x[0])
    S = []
    for lunes, df in sems:
        W, T = semana(df)
        S.append({"id": lunes, "W": W, "T": T})
    # serie por unidad: {u: {lunes: fila}}
    serie = {}
    for s in S:
        for _, r in s["W"].iterrows():
            serie.setdefault(r.unidad, {})[s["id"]] = r
    meses = []
    for R in (res or []):
        if R.get("importado") or not R.get("ralenti") or not len(R.get("ralenti_u", [])):
            continue
        meses.append({"id": f'{R["anio"]}-{R["mes"]:02d}', "nombre": f'{R["nombre_mes"][:3].capitalize()} {str(R["anio"])[2:]}',
                      "T": R["ralenti"], "U": R["ralenti_u"].set_index("unidad")})
    seg = {}
    for u, x in (datos.get("seguimiento") or {}).items():
        seg[u] = dict(x)
        seg[u].update(progreso(u, x, S, serie))
    iv = []
    for x in sorted(datos.get("intervenciones") or [], key=lambda t: (t["fecha"], t["unidad"])):
        y = dict(x)
        y.update(intervencion(x, S, serie))
        iv.append(y)
    return {"S": S, "serie": serie, "meses": meses, "seg": seg, "iv": iv, "alertas": alertas(S, serie)}


def _h(v):
    return 0.0 if nulo(v) else float(v)


def _grupo(u):
    """Unidades que se leen juntas: la unidad sola o el par gemelo completo (telemetría cruzada)."""
    for a, b in C.PARES_GEMELOS:
        if u in (a, b):
            return [a, b], f"{a} / {b}"
    return [u], u


def _agg(serie, us, sid):
    """Totales de una semana para una unidad o un par: (litros ralentí, horas ralentí, litros motor) o None si no está."""
    rows = [serie[v][sid] for v in us if sid in serie.get(v, {})]
    if not rows:
        return None
    return sum(r.ral_l for r in rows), sum(_h(r.ral_h) for r in rows), sum(r.motor for r in rows)


def lunes_iso(fecha):
    d = datetime.date.fromisoformat(fecha)
    return (d - datetime.timedelta(days=d.weekday())).isoformat()


def intervencion(x, S, serie):
    """L/h en ralentí de hasta SEMANAS_INTERV semanas antes de la intervención contra hasta SEMANAS_INTERV semanas después.
    La semana en que se hizo no cuenta para ninguno de los dos lados (mezcla el antes y el después). Promedios ponderados:
    litros de ralentí / horas de ralentí de esas semanas juntas. Se informa también la flota en las mismas semanas."""
    us, nombre = _grupo(x["unidad"])
    sem = lunes_iso(x["fecha"])
    con = [s["id"] for s in S if _agg(serie, us, s["id"]) and _agg(serie, us, s["id"])[1] > 0]
    antes = [i for i in con if i < sem][-SEMANAS_INTERV:]
    despues = [i for i in con if i > sem][:SEMANAS_INTERV]
    TS = {s["id"]: s["T"] for s in S}
    def pond(ids):
        if not ids:
            return None, None, 0.0
        a = [_agg(serie, us, i) for i in ids]
        rl, rh, mo = sum(t[0] for t in a), sum(t[1] for t in a), sum(t[2] for t in a)
        return (rl / rh if rh else None), (rl * 100 / mo if mo else None), rh
    def flota(ids):
        rl, rh = sum(TS[i]["litros"] for i in ids), sum(TS[i]["horas"] for i in ids)
        return rl / rh if (ids and rh) else None
    lh_a, pct_a, h_a = pond(antes)
    lh_d, pct_d, h_d = pond(despues)
    if not antes:
        estado = "sin_antes"
    elif not despues:
        estado = "esperando"
    elif len(despues) < SEMANAS_INTERV:
        estado = "parcial"
    else:
        estado = "completa"
    d = (lh_d - lh_a) if (lh_a is not None and lh_d is not None) else None
    return {"nombre": nombre, "par": len(us) > 1, "semana": sem, "antes": antes, "despues": despues,
            "lh_a": lh_a, "lh_d": lh_d, "d_lh": d, "d_rel": (d * 100 / lh_a) if (d is not None and lh_a) else None,
            "pct_a": pct_a, "pct_d": pct_d, "h_a": h_a, "h_d": h_d,
            "flota_a": flota(antes), "flota_d": flota(despues), "estado": estado}


def alertas(S, serie):
    """Unidades (o el par gemelo, leído junto) por encima del % del consumo de la flota en las últimas semanas,
    seguidas, contando hacia atrás desde la última cargada. Corta la racha: una semana que falta en la carga, una
    semana sin datos de la unidad, menos de RALENTI_MIN_MOTOR_L_SEMANA de motor, o quedar igual o por debajo."""
    if not S:
        return []
    pr = pares()
    grupos = {u: [u] for u in serie if u not in pr}
    for a, b in C.PARES_GEMELOS:
        if a in serie or b in serie:
            grupos[f"{a} / {b}"] = [a, b]
    out = []
    for nombre, us in grupos.items():
        semanas = []
        for i in range(len(S) - 1, -1, -1):
            s = S[i]
            if i < len(S) - 1 and (lunes_de(S[i + 1]["id"]) - lunes_de(s["id"])).days != 7:
                break
            a = _agg(serie, us, s["id"])
            if not a or a[2] < C.RALENTI_MIN_MOTOR_L_SEMANA:
                break
            p = a[0] * 100 / a[2]
            if p <= s["T"]["pct"] + ALERTA_MARGEN_PP:
                break
            semanas.append({"id": s["id"], "pct": p, "flota": s["T"]["pct"], "lh": (a[0] / a[1]) if a[1] else None,
                            "flota_lh": s["T"]["lh"], "litros": a[0]})
        if len(semanas) >= ALERTA_SEMANAS:
            ult = semanas[0]
            mod = next((r.modelo for v in us for r in serie.get(v, {}).values() if r.modelo), "")
            out.append({"unidad": nombre, "unidades": us, "modelo": mod, "racha": len(semanas), "semanas": list(reversed(semanas)),
                        "pct": ult["pct"], "flota": ult["flota"], "dif": ult["pct"] - ult["flota"], "lh": ult["lh"],
                        "flota_lh": ult["flota_lh"], "litros": ult["litros"]})
    out.sort(key=lambda x: (-x["racha"], -x["dif"]))
    return out


def progreso(u, x, S, serie):
    """Línea de base (promedio de hasta SEMANAS_BASE semanas antes del alta) contra la última semana cargada."""
    su = serie.get(u, {})
    antes = [s["id"] for s in S if s["id"] < x["desde"] and s["id"] in su][-SEMANAS_BASE:]
    desde = [s["id"] for s in S if s["id"] >= x["desde"] and s["id"] in su and (not x.get("hasta") or s["id"] <= x["hasta"])]
    def pond(ids):
        if not ids:
            return None, None
        rl = sum(su[i].ral_l for i in ids)
        mo = sum(su[i].motor for i in ids)
        rh = sum((su[i].ral_h or 0) for i in ids)
        return rl * 100 / mo if mo else None, rl / rh if rh else None
    if antes:
        b_pct, b_lh = pond(antes)
        base_txt = f"promedio de {len(antes)} semana" + ("" if len(antes) == 1 else "s") + f" antes del alta ({etq(antes[0])} a {etq(antes[-1])})"
    elif desde:
        b_pct, b_lh = pond(desde[:1])
        base_txt = f"primera semana del seguimiento ({etq(desde[0])})"
    else:
        b_pct, b_lh, base_txt = None, None, ""
    ult = desde[-1] if desde else None
    a_pct = su[ult].pct if ult else None
    a_lh = su[ult].lh if ult else None
    return {"base_pct": b_pct, "base_lh": b_lh, "base_txt": base_txt, "ultima": ult, "act_pct": a_pct, "act_lh": a_lh,
            "semanas": len(desde), "ids": antes + desde}


# ───────────────────────── pantalla ─────────────────────────
def pp(d):
    return n(d, 1, True) + NB + "pp"


def flecha(d, umbral=0.05):
    """Variación de un porcentaje: que suba es peor."""
    if d is None or nulo(d):
        return "—"
    if abs(d) < umbral:
        return '<span class="kd">= igual</span>'
    cls = "kd-p" if d > 0 else "kd-m"
    return f'<span class="kd {cls}">{"▲" if d > 0 else "▼"} {pp(d)}</span>'


def svg_serie(etqs, vals, ref=None, alto=190, ref_nombre="Flota", marca=None, marcas=None, dec=1, sufijo="%",
              aria="% del consumo del motor en ralentí, semana a semana", nombre="Esta unidad"):
    """Línea de la unidad (o de la flota) con su valor en cada punto y, si hay, la flota punteada como referencia."""
    W, Hh, ml, mr, mt, mb = 640, alto, 46, 20, 24, 30
    todos = [v for v in vals + (ref or []) if v is not None]
    if not todos:
        return ""
    lo, hi = min(todos), max(todos)
    pad = (hi - lo) * 0.3 or 1.0
    lo, hi = max(lo - pad, 0), hi + pad
    nx = max(len(vals) - 1, 1)
    X = lambda i: ml + 24 + (W - ml - mr - 48) * (i / nx if len(vals) > 1 else 0.5)
    Y = lambda v: mt + (Hh - mt - mb) * (1 - (v - lo) / (hi - lo))
    g = []
    for j in range(4):
        v = lo + (hi - lo) * j / 3
        g.append(f'<line x1="{ml}" x2="{W - mr}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#e3e6e3"/>'
                 f'<text x="{ml - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" class="ax">{n(v, dec)}</text>')
    def linea(vs, col, punteada):
        pts = [(X(i), Y(v), v) for i, v in enumerate(vs) if v is not None]
        segs = "".join(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{col}" stroke-width="2"'
                       + (' stroke-dasharray="5 4"' if punteada else "") + "/>" for a, b in zip(pts, pts[1:]))
        return pts, segs
    out = []
    if marca is not None and 0 <= marca < len(vals):
        xm = X(marca) - (0 if marca == 0 else (X(marca) - X(marca - 1)) / 2)
        out.append(f'<line x1="{xm:.1f}" x2="{xm:.1f}" y1="{mt - 6}" y2="{Hh - mb}" stroke="#94C337" stroke-width="2"/>'
                   f'<text x="{xm + 5:.1f}" y="{mt + 4}" class="ax">alta</text>')
    for k, txt in (marcas or []):
        if 0 <= k < len(vals):
            out.append(f'<line x1="{X(k):.1f}" x2="{X(k):.1f}" y1="{mt - 6}" y2="{Hh - mb}" stroke="#E65100" stroke-width="2" stroke-dasharray="3 3"/>'
                       + (f'<text x="{X(k) - 5:.1f}" y="{mt + 4}" text-anchor="end" class="ax">{e(txt)}</text>' if X(k) > W - mr - 90
                        else f'<text x="{X(k) + 5:.1f}" y="{mt + 4}" class="ax">{e(txt)}</text>'))
    if ref:
        _, s = linea(ref, "#8a9590", True)
        out.append(s)
    pts, s = linea(vals, "#1B5E20", False)
    out.append(s)
    paso = max(1, len(vals) // 10)
    for i, (x, y, v) in enumerate(pts):
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="#1B5E20" stroke="#fff" stroke-width="2"><title>{n(v, dec)} {sufijo}</title></circle>')
        if len(pts) <= 14 or i % paso == 0 or i == len(pts) - 1:
            out.append(f'<text x="{x:.1f}" y="{y - 10:.1f}" text-anchor="middle" class="dl">{n(v, dec)}</text>')
    xl = "".join(f'<text x="{X(i):.1f}" y="{Hh - 8}" text-anchor="middle" class="ax">{e(t)}</text>'
                 for i, t in enumerate(etqs) if len(etqs) <= 14 or i % paso == 0 or i == len(etqs) - 1)
    ley = ""
    if ref:
        ley = (f'<div class="ley"><div class="le"><i style="background:#1B5E20"></i>{e(nombre)}</div>'
               f'<div class="le"><i style="width:22px;height:3px;border-radius:0;background:repeating-linear-gradient(90deg,#8a9590 0 6px,transparent 6px 10px)"></i>{e(ref_nombre)}</div></div>')
    return f'<svg class="chart" viewBox="0 0 {W} {Hh}" role="img" aria-label="{e(aria)}">{"".join(g)}{"".join(out)}{xl}</svg>{ley}'


def celdas(r):
    return [n(r.motor), n(r.ral_h, 0), (n(r.pct_t, 1) + NB + "%") if not nulo(r.pct_t) else "—", n(r.ral_l),
            n(r.pct, 1) + NB + "%", n(r.lh, 2)]


COLS_U = [("Motor L", "r"), ("Horas ralentí", "r"), ("% del tiempo de motor", "r"), ("Litros ralentí", "r"), ("% del consumo del motor", "r"), ("L/h", "r")]


def ranking(s, prev, seg, al=None):
    """Tabla de una semana: ranking por litros de ralentí (de mayor a menor), después las que no rankean."""
    W = s["W"]
    Wp = prev["W"].set_index("unidad") if prev else None
    def var(r):
        if Wp is None or r.unidad not in Wp.index:
            return "—"
        return flecha(r.pct - Wp.loc[r.unidad].pct)
    def tag(u):
        x = seg.get(u)
        return ((" " + TAG_TALLER) if al and u in al else "") + (' <span class="tag">en seguimiento</span>' if x and not x.get("hasta") else "")
    filas = []
    rk = W[W.rankea]
    for i, (_, r) in enumerate(rk.iterrows()):
        filas.append([str(i + 1), f"<b>{e(r.unidad)}</b>{tag(r.unidad)}", e(r.modelo)] + celdas(r) + [var(r), ""])
    for _, r in W[~W.rankea].iterrows():
        nt = (f"Se lee como par con {r.par}: va en la fila del par." if not nulo(r.par)
              else f"Menos de {n(C.RALENTI_MIN_MOTOR_L_SEMANA)} L de motor en la semana: fuera del ranking.")
        filas.append(["", f"<b>{e(r.unidad)}</b>{tag(r.unidad)}", e(r.modelo)] + celdas(r) + [var(r), f'<span class="obs">{e(nt)}</span>'])
    for a, b in C.PARES_GEMELOS:
        g = W[W.unidad.isin([a, b])]
        if len(g) == 2:
            rl, rh, mo = g.ral_l.sum(), pd.to_numeric(g.ral_h, errors="coerce").sum(), g.motor.sum()
            mh = pd.to_numeric(g.motor_h, errors="coerce").sum()
            filas.append(["", f"Par {e(a)} / {e(b)}", "", n(mo), n(rh, 0), (n(rh * 100 / mh, 1) + NB + "%") if mh else "—", n(rl),
                          n(rl * 100 / mo, 1) + NB + "%", n(rl / rh, 2) if rh else "—", "", '<span class="obs">Telemetría cruzada: las dos unidades se leen juntas.</span>'])
    T = s["T"]
    filas.append({"cls": "tot", "c": [f"{T['unidades']} unidades", "", "", n(T["motor"]), n(T["horas"], 0),
                                      (n(T["pct_t"], 1) + NB + "%") if T["pct_t"] is not None else "—", n(T["litros"]),
                                      n(T["pct"], 1) + NB + "%", n(T["lh"], 2),
                                      flecha(T["pct"] - prev["T"]["pct"]) if prev else "—", "Toda la flota"]})
    return tabla([("#", "r"), ("Unidad", "l"), ("Modelo", "l")] + COLS_U + [("vs semana anterior", "r"), ("Nota", "l")], filas)


def kpis_semana(s, prev):
    T = s["T"]
    P = prev["T"] if prev else None
    ant = f"la semana del {etq(prev['id'])}" if prev else ""
    def v(clave, dec=0, rel=False):
        if not P or T[clave] is None or P[clave] is None:
            return ""
        d = T[clave] - P[clave]
        if rel and P[clave]:
            txt = n((T[clave] / P[clave] - 1) * 100, 1, True) + NB + "%"
        else:
            txt = n(d, dec, True) + ("" if not clave.startswith("pct") else NB + "pp")
        if abs(d) < 10 ** -max(dec, 1) / 2:
            return f'<div class="kd">= igual que {ant}</div>'
        return f'<div class="kd {"kd-p" if d > 0 else "kd-m"}">{"▲" if d > 0 else "▼"} {txt} vs {ant}</div>'
    return ('<div class="kpis">'
            + kpi(n(T["litros"]), "litros en ralentí", "toda la flota en la semana", v("litros", rel=True))
            + kpi(n(T["pct"], 1) + NB + "%", "del consumo del motor", "litros de ralentí × 100 / litros del motor", v("pct", 1))
            + (kpi(n(T["pct_t"], 1) + NB + "%", "del tiempo de motor", f"en ralentí · ideal de la flota {n(C.RALENTI_IDEAL_PCT_TIEMPO, 0)}{NB}%",
                   v("pct_t", 1) + (lambda d: f'<div class="kd {"kd-p" if d > 0 else "kd-m"}">{n(abs(d), 1)}{NB}pp {"por encima" if d > 0 else "por debajo"} del ideal</div>'
                                    if abs(d) >= 0.05 else '<div class="kd">en el ideal</div>')(T["pct_t"] - C.RALENTI_IDEAL_PCT_TIEMPO))
               if T["pct_t"] is not None else "")
            + kpi(n(T["horas"]), "horas en ralentí", f"de {n(T['motor_h'])} h de motor" if T.get("motor_h") else "", v("horas", rel=True))
            + kpi(n(T["lh"], 2), "litros por hora", "en ralentí", v("lh", 2))
            + kpi(str(T["unidades"]), "unidades con motor", "en el Resumen de My Scania", "")
            + "</div>")


MESES_C = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def anio_datos(A, anio):
    """Mes a mes del año: el dato del Informe de combustible de cada mes publicado; si el mes todavía no está
    publicado, las semanas cargadas que caen en ese mes, repartidas por días como en «Mes en curso» (parcial)."""
    meses = {m["id"]: m for m in A["meses"]}
    out = []
    for k in range(1, 13):
        mid = f"{anio}-{k:02d}"
        m = meses.get(mid)
        if m and m["T"].get("motor_h"):
            T = m["T"]
            out.append({"mes": k, "horas": T["horas"], "motor_h": T["motor_h"], "litros": T["litros"], "motor_l": T["motor_l"],
                        "fuente": "mes", "semanas": 0})
            continue
        pasos = mes_semanas(A, mid)
        x = pasos[-1] if pasos else None
        if x and x["motor_h"]:
            out.append({"mes": k, "horas": x["horas"], "motor_h": x["motor_h"], "litros": x["litros"], "motor_l": x["motor"],
                        "fuente": "semanas", "semanas": len(pasos)})
        else:
            out.append({"mes": k, "horas": None, "motor_h": None, "litros": None, "motor_l": None, "fuente": None, "semanas": 0})
    for x in out:
        x["pct_t"] = x["horas"] * 100 / x["motor_h"] if x["motor_h"] else None
        x["pct_c"] = x["litros"] * 100 / x["motor_l"] if x["motor_l"] else None
    return out


def svg_anual(D, ideal, anio, pre="ral"):
    """Barras del % del tiempo de motor en ralentí, Ene a Dic, con la línea del ideal. Verde = en o bajo el ideal,
    naranja = por encima. Rayada = mes todavía no publicado, armado con las semanas cargadas."""
    W, Hh, ml, mr, mt, mb = 720, 250, 44, 74, 26, 30
    vals = [x["pct_t"] for x in D if x["pct_t"] is not None]
    hi = max(vals + [ideal]) * 1.18
    hi = max(10, (int(hi / 5) + 1) * 5)
    Y = lambda v: mt + (Hh - mt - mb) * (1 - v / hi)
    paso = (W - ml - mr) / 12
    bw = paso * 0.62
    g = []
    for j in range(0, int(hi) + 1, 5 if hi <= 40 else 10):
        g.append(f'<line x1="{ml}" x2="{W - mr}" y1="{Y(j):.1f}" y2="{Y(j):.1f}" stroke="#e3e6e3"/>'
                 f'<text x="{ml - 6}" y="{Y(j) + 4:.1f}" text-anchor="end" class="ax">{j}</text>')
    b = []
    for i, x in enumerate(D):
        cx = ml + paso * i + paso / 2
        b.append(f'<text x="{cx:.1f}" y="{Hh - 9}" text-anchor="middle" class="ax">{MESES_C[i]}</text>')
        v = x["pct_t"]
        if v is None:
            continue
        col = "#E65100" if v > ideal + 1e-9 else "#2E7D32"
        par = x["fuente"] == "semanas"
        fill = f'url(#{pre}-ray-{"n" if v > ideal + 1e-9 else "v"})' if par else col
        tit = (f"{MESES_C[i]} {anio}: {n(v, 1)} % del tiempo de motor en ralentí · {n(x['horas'])} h de {n(x['motor_h'])} h de motor"
               + (f" · parcial, {x['semanas']} semana" + ("" if x["semanas"] == 1 else "s") if par else ""))
        b.append(f'<rect x="{cx - bw / 2:.1f}" y="{Y(v):.1f}" width="{bw:.1f}" height="{Y(0) - Y(v):.1f}" fill="{fill}" stroke="{col}" stroke-width="{1.5 if par else 0}" rx="2">'
                 f'<title>{e(tit)}</title></rect>'
                 f'<text x="{cx:.1f}" y="{Y(v) - 6:.1f}" text-anchor="middle" class="dl">{n(v, 1)}</text>')
    yi = Y(ideal)
    li = (f'<line x1="{ml}" x2="{W - mr}" y1="{yi:.1f}" y2="{yi:.1f}" stroke="#1A1A1A" stroke-width="2" stroke-dasharray="7 5"/>'
          f'<text x="{W - mr + 6}" y="{yi + 4:.1f}" class="dl">Ideal {n(ideal, 0)} %</text>')
    defs = (f'<defs><pattern id="{pre}-ray-n" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#fff"/><rect width="3" height="6" fill="#E65100"/></pattern>'
            f'<pattern id="{pre}-ray-v" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#fff"/><rect width="3" height="6" fill="#2E7D32"/></pattern></defs>')
    ley = ('<div class="ley"><div class="le"><i style="background:#2E7D32"></i>En el ideal o por debajo</div>'
           '<div class="le"><i style="background:#E65100"></i>Por encima del ideal</div>'
           '<div class="le"><i style="width:22px;height:3px;border-radius:0;background:repeating-linear-gradient(90deg,#1A1A1A 0 7px,transparent 7px 12px)"></i>Ideal de la flota</div>'
           + ('<div class="le"><i style="background:repeating-linear-gradient(45deg,#2E7D32 0 3px,#fff 3px 6px);border:1px solid #2E7D32"></i>Mes no publicado: con las semanas cargadas</div>'
              if any(x["fuente"] == "semanas" for x in D) else "") + "</div>")
    return (f'<svg class="chart" viewBox="0 0 {W} {Hh}" role="img" aria-label="Ralentí de la flota en {anio}: % del tiempo de motor, mes a mes, contra el ideal de {n(ideal, 0)} %">'
            f'{defs}{"".join(g)}{"".join(b)}{li}</svg>{ley}')


def anual_html(A, solo=None, pre="ral"):
    """Un gráfico por año con datos: % del tiempo de motor de toda la flota en ralentí, mes a mes, contra el ideal.
    solo = un año (para la pestaña Evaluación AAAA): ese año solo, sin repetir el título del año."""
    ideal = C.RALENTI_IDEAL_PCT_TIEMPO
    anios = sorted({m["id"][:4] for m in A["meses"]} | {s["id"][:4] for s in A["S"]}, reverse=True)
    if solo is not None:
        anios = [a for a in anios if a == str(solo)]
    out = []
    for anio in anios:
        D = anio_datos(A, anio)
        con = [x for x in D if x["pct_t"] is not None]
        if not con:
            continue
        h, mh = sum(x["horas"] for x in con), sum(x["motor_h"] for x in con)
        rl, ml_ = sum(x["litros"] for x in con), sum(x["motor_l"] for x in con)
        acum = h * 100 / mh if mh else None
        dif = acum - ideal if acum is not None else None
        sob = [MESES_C[x["mes"] - 1] for x in con if x["pct_t"] > ideal + 1e-9]
        lead = (f'<p class="lead">En {anio}, la flota estuvo en ralentí el <strong>{n(acum, 1)}{NB}% del tiempo de motor</strong> '
                f'({n(h)} h de {n(mh)} h), ' + (f'{n(abs(dif), 1)}{NB}pp {"por encima" if dif > 0 else "por debajo"} del ideal de {n(ideal, 0)}{NB}%. '
                                               if abs(dif) >= 0.05 else f'justo en el ideal de {n(ideal, 0)}{NB}%. ')
                + f'Esos {n(rl)} L de ralentí son el {n(rl * 100 / ml_, 1)}{NB}% del consumo del motor.</p>')
        filas = [[f"<b>{MESES_C[x['mes'] - 1]}</b>", n(x["horas"]), n(x["motor_h"]), n(x["pct_t"], 1) + NB + "%",
                  n(x["pct_t"] - ideal, 1, True) + NB + "pp", n(x["litros"]), n(x["pct_c"], 1) + NB + "%",
                  "Informe del mes" if x["fuente"] == "mes" else f"{x['semanas']} semana" + ("" if x["semanas"] == 1 else "s") + " (parcial)"]
                 for x in con]
        filas.append({"cls": "tot", "c": [f"Año {anio}", n(h), n(mh), n(acum, 1) + NB + "%", n(dif, 1, True) + NB + "pp", n(rl),
                                          n(rl * 100 / ml_, 1) + NB + "%", f"{len(con)} mes" + ("" if len(con) == 1 else "es")]})
        out.append(("" if solo is not None else f'<h3>Año {anio} — % del tiempo de motor en ralentí, mes a mes</h3>') + lead
                   + (f'<p class="nota">Meses por encima del ideal: {", ".join(sob)}.</p>' if sob else "")
                   + svg_anual(D, ideal, anio, pre)
                   + '<details class="hist"><summary><b>Los números de cada mes</b></summary>'
                   + tabla([("Mes", "l"), ("Horas ralentí", "r"), ("Horas motor", "r"), ("% del tiempo de motor", "r"), ("vs ideal", "r"),
                            ("Litros ralentí", "r"), ("% del consumo del motor", "r"), ("Fuente", "l")], filas) + "</details>")
    if not out:
        return ""
    return (f'<div class="ral-anual"><p class="nota">Toda la flota: horas de ralentí × 100 / horas de funcionamiento del motor (el mismo indicador que My Scania muestra '
            f'como «Ralentí, % del tiempo de funcionamiento del motor»). El ideal de la flota es {n(ideal, 0)}{NB}%. Cada mes sale del Informe de combustible '
            'de ese mes (Resumen de My Scania del mes calendario, sin las unidades de telemetría parcial). Si el mes todavía no está publicado, '
            'se arma con las semanas cargadas (una semana que cruza de mes se reparte por días) y la barra se ve rayada.</p>' + "".join(out) + "</div>")


def seguimiento_html(A):
    seg = A["seg"]
    activos = {u: x for u, x in seg.items() if not x.get("hasta")}
    cerrados = {u: x for u, x in seg.items() if x.get("hasta")}
    if not seg:
        return ('<p class="nota">Todavía no hay unidades en seguimiento. Las elige Ivo: desde la semana que se indica, acá se ve '
                'cómo evoluciona el ralentí de cada una contra su punto de partida.</p>')
    S = {s["id"]: s for s in A["S"]}
    def bloque(u, x):
        d = (x["act_pct"] - x["base_pct"]) if (x["act_pct"] is not None and x["base_pct"] is not None) else None
        ids = x["ids"]
        vals = [A["serie"][u][i].pct for i in ids]
        ref = [S[i]["T"]["pct"] for i in ids]
        if d is None:
            res = "Todavía no hay semanas cargadas de esta unidad desde el alta."
        elif abs(d) < 0.05:
            res = f"Sin cambio: {n(x['act_pct'], 1)}{NB}% del consumo del motor, igual que la base."
        else:
            res = (f"{'Bajó' if d < 0 else 'Subió'} {n(abs(d), 1)}{NB}pp: de {n(x['base_pct'], 1)}{NB}% (base) a "
                   f"{n(x['act_pct'], 1)}{NB}% en la semana del {etq(x['ultima'])}.")
        lh = (f" L/h: {n(x['base_lh'], 2)} → {n(x['act_lh'], 2)}." if x["base_lh"] is not None and x["act_lh"] is not None else "")
        cab = (f"En seguimiento desde la semana del {etq(x['desde'], True)}" + (f" hasta la del {etq(x['hasta'], True)}" if x.get("hasta") else "")
               + f" · {x['semanas']} semana" + ("" if x["semanas"] == 1 else "s") + " cargada" + ("" if x["semanas"] == 1 else "s"))
        return (f'<div class="ral-seg"><h3><b>{e(u)}</b> {flecha(d) if d is not None else ""}</h3>'
                f'<p class="nota">{e(cab)}.' + (f" Motivo: {e(x['motivo'])}." if x.get("motivo") else "")
                + (f" Base: {e(x['base_txt'])}." if x.get("base_txt") else "") + "</p>"
                f'<p><b>{res}</b>{lh}</p>'
                + (svg_serie([etq(i) for i in ids], vals, ref, marca=next((k for k, i in enumerate(ids) if i >= x["desde"]), None)) if vals else "")
                + f'<p class="vtm"><button type="button" class="bt" data-ficha="{e(u)}">Ver la unidad en todos los informes</button></p></div>')
    filas = []
    for u, x in sorted(activos.items(), key=lambda t: t[1]["desde"]):
        d = (x["act_pct"] - x["base_pct"]) if (x["act_pct"] is not None and x["base_pct"] is not None) else None
        filas.append([f"<b>{e(u)}</b>", etq(x["desde"], True), str(x["semanas"]), (n(x["base_pct"], 1) + NB + "%") if x["base_pct"] is not None else "—",
                      (n(x["act_pct"], 1) + NB + "%") if x["act_pct"] is not None else "—", flecha(d), n(x["base_lh"], 2), n(x["act_lh"], 2), e(x.get("motivo") or "")])
    out = ""
    if activos:
        out += ('<p class="nota">Cada unidad se compara contra su punto de partida: el promedio de hasta '
                f'{SEMANAS_BASE} semanas antes de entrar en seguimiento (si no hay, su primera semana). «Última» es la última semana cargada. '
                'Que el porcentaje baje es mejora. La línea punteada es la flota en las mismas semanas.</p>'
                + tabla([("Unidad", "l"), ("Desde la semana del", "l"), ("Semanas", "r"), ("Base", "r"), ("Última", "r"), ("Cambio", "r"),
                         ("L/h base", "r"), ("L/h última", "r"), ("Motivo", "l")], filas)
                + "".join(bloque(u, x) for u, x in sorted(activos.items(), key=lambda t: t[1]["desde"])))
    if cerrados:
        out += (f'<details class="hist"><summary><b>Seguimientos terminados</b> <span class="sm">{len(cerrados)}</span></summary>'
                + "".join(bloque(u, x) for u, x in cerrados.items()) + "</details>")
    return out


TAG_TALLER = '<span class="tag" style="background:#E65100" title="Por encima de la flota en las últimas semanas seguidas">⚠ taller</span>'


def fecha_txt(iso):
    return datetime.date.fromisoformat(iso).strftime("%d/%m/%Y")


def flecha_lh(d, rel=None):
    """Variación de L/h: que suba es peor."""
    if d is None or nulo(d):
        return "—"
    if abs(d) < 0.005:
        return '<span class="kd">= igual</span>'
    txt = n(d, 2, True) + NB + "L/h" + (f" ({n(rel, 1, True)}{NB}%)" if rel is not None else "")
    return f'<span class="kd {"kd-p" if d > 0 else "kd-m"}">{"▲" if d > 0 else "▼"} {txt}</span>'


def mapa_alertas(A):
    return {v: a for a in A.get("alertas") or [] for v in a["unidades"]}


def mapa_iv(A):
    m = {}
    for y in A.get("iv") or []:
        for v in _grupo(y["unidad"])[0]:
            m.setdefault(v, []).append(y)
    return m


def tags_u(A, u, seg=True):
    t = ""
    if u in mapa_alertas(A):
        t += " " + TAG_TALLER
    if seg and A["seg"].get(u) and not A["seg"][u].get("hasta"):
        t += ' <span class="tag">en seguimiento</span>'
    if u in mapa_iv(A):
        t += ' <span class="tag" style="background:#1565C0">intervenida</span>'
    return t


def alertas_html(A):
    S, al = A["S"], A["alertas"]
    ult = S[-1]
    crit = (f'Por encima del % del consumo del motor de la flota en {ALERTA_SEMANAS} semanas seguidas o más, contando hacia atrás desde la '
            f'semana del {etq(ult["id"], True)}' + (f" (con un margen de {n(ALERTA_MARGEN_PP, 1)}{NB}pp)" if ALERTA_MARGEN_PP else "") + ". "
            '«Flota» es el total de la flota esa semana: litros de ralentí × 100 / litros del motor. Cuenta solo con '
            f'{n(C.RALENTI_MIN_MOTOR_L_SEMANA)} L de motor o más en la semana; el par AE162MR / AE162MN se lee junto. Una semana sin datos, '
            'con poco motor o igual o por debajo de la flota corta la racha.')
    if not al:
        return f'<div class="aviso"><b>Ninguna unidad para revisar.</b> {e(crit)}</div>'
    filas = []
    for a in al:
        cada = " · ".join(f"{etq(w['id'])}: {n(w['pct'], 1)} vs {n(w['flota'], 1)}" for w in a["semanas"])
        tg = tags_u(A, a["unidades"][0]).replace(" " + TAG_TALLER, "")
        filas.append([f"<b>{e(a['unidad'])}</b>{tg}", e(a["modelo"]), f"<b>{a['racha']}</b>", etq(a["semanas"][0]["id"], True),
                      n(a["pct"], 1) + NB + "%", n(a["flota"], 1) + NB + "%", f'<span class="kd kd-p">+{n(a["dif"], 1)}{NB}pp</span>',
                      n(a["lh"], 2), n(a["flota_lh"], 2), n(a["litros"]), f'<span class="obs">% de cada semana, unidad vs flota: {e(cada)}</span>'])
    cab = (f'<div class="aviso"><b>{len(al)} unidad{"" if len(al) == 1 else "es"} para revisar en taller.</b> {e(crit)} '
           'Para leer la tabla: el L/h dice cuánto gasta el motor por hora en ralentí. Con un L/h parecido al de la flota, la diferencia '
           'viene de más horas en ralentí; con un L/h más alto, el motor gasta más por cada hora.</div>')
    return cab + tabla([("Unidad", "l"), ("Modelo", "l"), ("Semanas seguidas arriba", "r"), ("Desde la semana del", "l"),
                        ("Última semana", "r"), ("Flota", "r"), ("Diferencia", "r"), ("L/h", "r"), ("L/h flota", "r"),
                        ("Litros ralentí", "r"), ("Detalle", "l")], filas)


ESTADO_IV = {"sin_antes": "No hay semanas cargadas antes de la intervención: no se puede comparar.",
             "esperando": "Todavía no hay semanas cargadas después de la intervención.",
             "parcial": "Resultado parcial: {d} de " + str(SEMANAS_INTERV) + " semanas después.",
             "completa": ""}


def intervenciones_html(A):
    iv = A["iv"]
    nota = ('<p class="nota">Cada intervención compara el <b>L/h en ralentí</b> (litros de ralentí / horas de ralentí) de hasta '
            f'{SEMANAS_INTERV} semanas antes contra hasta {SEMANAS_INTERV} semanas después. La semana en que se hizo no cuenta para ningún '
            'lado, porque mezcla el antes y el después. Los promedios son ponderados por horas. Que baje es mejora. Al lado va la flota en las '
            'mismas semanas: si la flota también se movió, una parte del cambio no es de la intervención. El par AE162MR / AE162MN se lee junto.</p>')
    if not iv:
        return nota + ('<p class="nota">Todavía no hay intervenciones cargadas. Se cargan con la unidad, la fecha y qué se hizo; desde ese '
                       'momento esta sección muestra el antes y el después.</p>')
    S = {s["id"]: s for s in A["S"]}
    filas, bloques = [], []
    for y in reversed(iv):
        est = ESTADO_IV[y["estado"]].format(d=len(y["despues"]))
        fl = (f'{n(y["flota_a"], 2)} → {n(y["flota_d"], 2)}' if y["flota_a"] is not None and y["flota_d"] is not None else "—")
        pc = (f'{n(y["pct_a"], 1)} → {n(y["pct_d"], 1)}{NB}%' if y["pct_a"] is not None and y["pct_d"] is not None else "—")
        filas.append([f"<b>{e(y['nombre'])}</b>", fecha_txt(y["fecha"]), e(y.get("motivo") or ""), str(len(y["antes"])), n(y["lh_a"], 2),
                      f'{len(y["despues"])} de {SEMANAS_INTERV}', n(y["lh_d"], 2), f"<b>{flecha_lh(y['d_lh'], y['d_rel'])}</b>", fl, pc,
                      f'<span class="obs">{e(est)}</span>' if est else ""])
        col = "#8a9590" if (y["d_lh"] is None or abs(y["d_lh"]) < 0.005) else ("#B3261E" if y["d_lh"] > 0 else "#2E7D32")
        if y["d_lh"] is None:
            res = est
        else:
            res = (("Sin cambio" if abs(y["d_lh"]) < 0.005 else ("Bajó" if y["d_lh"] < 0 else "Subió") + f" {n(abs(y['d_lh']), 2)}{NB}L/h "
                    f"({n(abs(y['d_rel']), 1)}{NB}%)") + f": de {n(y['lh_a'], 2)}{NB}L/h antes a {n(y['lh_d'], 2)}{NB}L/h después."
                   + (f" {est}" if est else ""))
        us = _grupo(y["unidad"])[0]
        ids = y["antes"] + ([y["semana"]] if (_agg(A["serie"], us, y["semana"]) or (0, 0))[1] > 0 else []) + y["despues"]
        vals = [(lambda t: t[0] / t[1])(_agg(A["serie"], us, i)) for i in ids]
        ref = [S[i]["T"]["lh"] for i in ids]
        k = next((j for j, i in enumerate(ids) if i >= y["semana"]), None)
        tw = []
        for i in ids:
            t = _agg(A["serie"], us, i)
            et = "antes" if i < y["semana"] else ("semana de la intervención (no cuenta)" if i == y["semana"] else "después")
            tw.append([etq(i, True), et, n(t[1], 1), n(t[0], 1), f"<b>{n(t[0] / t[1], 2)}</b>", n(S[i]["T"]["lh"], 2),
                       n(t[0] * 100 / t[2], 1) + NB + "%"])
        bloques.append(
            f'<div class="ral-seg" style="border-left:5px solid {col}"><h3><b>{e(y["nombre"])}</b> · intervención del {fecha_txt(y["fecha"])} '
            f'{flecha_lh(y["d_lh"], y["d_rel"]) if y["d_lh"] is not None else ""}</h3>'
            f'<p class="nota">Semana de la intervención: {etq(y["semana"], True)}.' + (f" Qué se hizo: {e(y['motivo'])}." if y.get("motivo") else "")
            + (" Telemetría cruzada: el par se lee junto." if y["par"] else "") + "</p>"
            f'<p><b>{res}</b>' + (f" Flota en las mismas semanas: {fl} L/h. % del consumo del motor de la unidad: {pc}." if y["d_lh"] is not None else "") + "</p>"
            + (svg_serie([etq(i) for i in ids], vals, ref, marcas=[(k, "intervención")] if k is not None else None, dec=2, sufijo="L/h",
                         aria="L/h en ralentí, semana a semana, antes y después de la intervención") if len(ids) > 1 else "")
            + (tabla([("Semana", "l"), ("Etapa", "l"), ("Horas ralentí", "r"), ("Litros ralentí", "r"), ("L/h", "r"), ("L/h flota", "r"),
                      ("% del consumo", "r")], tw) if tw else "")
            + "</div>")
    return (nota + tabla([("Unidad", "l"), ("Fecha", "l"), ("Qué se hizo", "l"), ("Semanas antes", "r"), ("L/h antes", "r"),
                          ("Semanas después", "r"), ("L/h después", "r"), ("Cambio", "r"), ("L/h flota antes → después", "r"),
                          ("% del consumo antes → después", "r"), ("Estado", "l")], filas)
            + "".join(bloques))


def flota_html(A):
    S, M = A["S"], A["meses"]
    out = ""
    if len(S) > 1:
        out += ('<h3>Flota, semana a semana — % del consumo del motor en ralentí</h3>'
                + svg_serie([etq(s["id"]) for s in S], [s["T"]["pct"] for s in S]))
    filas = []
    for i, s in enumerate(S):
        T, P = s["T"], (S[i - 1]["T"] if i else None)
        filas.append([f"<b>{etq(s['id'], True)}</b>", str(T["unidades"]), n(T["motor"]), n(T["horas"]), n(T["litros"]), n(T["pct"], 1) + NB + "%",
                      n(T["lh"], 2), flecha(T["pct"] - P["pct"]) if P else "—"])
    if filas:
        out += '<h3>Semanas cargadas</h3>' + tabla([("Semana", "l"), ("Unidades", "r"), ("Motor L", "r"), ("Horas ralentí", "r"), ("Litros ralentí", "r"),
                                                     ("% del consumo", "r"), ("L/h", "r"), ("vs semana anterior", "r")], list(reversed(filas)))
    if M:
        fm = [[f"<b>{e(m['nombre'])}</b>", n(m["T"]["litros"]), n(m["T"]["horas"]), n(m["T"]["pct_consumo"], 1) + NB + "%", n(m["T"]["lh"], 2)] for m in M]
        out += ('<h3>Por mes (Informe de combustible)</h3><p class="nota">Del Resumen de My Scania del mes calendario, sin las unidades de telemetría parcial: '
                'es el mismo dato de cada mes. Sirve de referencia para las semanas.</p>'
                + tabla([("Mes", "l"), ("Litros ralentí", "r"), ("Horas", "r"), ("% del consumo", "r"), ("L/h", "r")], fm))
    return out


def unidades_html(A):
    S = A["S"]
    ult = S[-SEMANAS_MATRIZ:]
    if not ult:
        return ""
    last = S[-1]
    seg = A["seg"]
    def orden(u):
        r = A["serie"][u].get(last["id"])
        return (r is None, r is not None and not r.rankea, -(r.pct if r is not None else 0))
    us = sorted(A["serie"], key=orden)
    cols = [("Unidad", "l"), ("Modelo", "l")] + [(etq(s["id"]), "r") for s in ult] + [("Promedio del período", "r"), ("Última vs 4 anteriores", "r")]
    th = "".join(f'<th class="{a}">{t}</th>' for t, a in cols)
    trs, bloques = [], []
    flota = {s["id"]: s["T"]["pct"] for s in S}
    for u in us:
        su = A["serie"][u]
        mod = next((r.modelo for r in su.values() if r.modelo), "")
        tds = []
        for s in ult:
            r = su.get(s["id"])
            if r is None:
                tds.append('<td class="r vac">—</td>')
            else:
                sobre = r.pct > s["T"]["pct"] and r.rankea
                tds.append(f'<td class="r{" mz" if sobre else ""}"' + (' style="box-shadow:inset 4px 0 0 #E65100" title="Por encima de la flota esa semana"' if sobre else "")
                           + f'>{n(r.pct, 1)}</td>')
        ids = [s["id"] for s in ult if s["id"] in su]
        mo = sum(su[i].motor for i in ids)
        prom = sum(su[i].ral_l for i in ids) * 100 / mo if mo else None
        tend = None
        if last["id"] in su:
            prev4 = [s["id"] for s in S[:-1] if s["id"] in su][-4:]
            m4 = sum(su[i].motor for i in prev4)
            if m4:
                tend = su[last["id"]].pct - sum(su[i].ral_l for i in prev4) * 100 / m4
        tag = tags_u(A, u)
        trs.append(f'<tr><td class="l"><b>{e(u)}</b>{tag}</td><td class="l">{e(mod)}</td>{"".join(tds)}'
                   f'<td class="r">{(n(prom, 1) + NB + "%") if prom is not None else "—"}</td><td class="r">{flecha(tend)}</td></tr>')
        bloques.append(bloque_unidad(u, mod, su, S, flota, A["meses"], tag, mapa_iv(A).get(u), mapa_alertas(A).get(u)))
    return (f'<p class="nota">% del consumo del motor en ralentí de cada unidad, últimas {len(ult)} semanas (la más reciente a la derecha). '
            'El borde naranja marca las semanas en que la unidad quedó por encima de la flota; «⚠ taller», las que están en la alerta de taller. «Última vs 4 anteriores» compara la última semana '
            'con el promedio de las cuatro anteriores: ▼ es mejora. Arriba, las que rankearon en la última semana; abajo, las que quedaron fuera '
            '(poco motor, par gemelo o sin datos esa semana). Tocá una patente para ver su evolución completa.</p>'
            f'<div class="tw"><table class="unid"><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'
            f'<h3>Evolución por unidad</h3>' + "".join(bloques))


def bloque_unidad(u, mod, su, S, flota, meses, tag, ivs=None, alerta=None):
    ids = [s["id"] for s in S if s["id"] in su]
    vals = [su[i].pct for i in ids]
    ref = [flota[i] for i in ids]
    S_lh = {s["id"]: s["T"]["lh"] for s in S}
    filas = []
    for i in reversed(ids):
        r = su[i]
        filas.append([etq(i, True)] + celdas(r) + [n(flota[i], 1) + NB + "%"])
    cuerpo = tabla([("Semana", "l")] + COLS_U + [("Flota", "r")], filas)
    fm = []
    for m in meses:
        if u in m["U"].index:
            r = m["U"].loc[u]
            fm.append([e(m["nombre"]), n(r.motor), n(r.ralenti_h, 0), n(r.ralenti_l),
                       (n(r.ralenti_pct_consumo, 1) + NB + "%") if not nulo(r.ralenti_pct_consumo) else "—", n(r.ralenti_lh, 2),
                       n(m["T"]["pct_consumo"], 1) + NB + "%"])
    if fm:
        cuerpo += "<h4>Por mes</h4>" + tabla([("Mes", "l"), ("Motor L", "r"), ("Horas ralentí", "r"), ("Litros ralentí", "r"), ("% del consumo", "r"), ("L/h", "r"), ("Flota", "r")], fm)
    extra = ""
    if alerta:
        extra += (f'<p class="aviso"><b>Para revisar en taller:</b> {alerta["racha"]} semanas seguidas por encima de la flota; la última, '
                  f'{n(alerta["pct"], 1)}{NB}% del consumo contra {n(alerta["flota"], 1)}{NB}% de la flota (L/h {n(alerta["lh"], 2)} contra '
                  f'{n(alerta["flota_lh"], 2)}).' + (" Se lee junto con su par gemelo." if len(alerta["unidades"]) > 1 else "") + "</p>")
    if ivs:
        lis = "".join(f'<li>{fecha_txt(y["fecha"])}' + (f' — {e(y["motivo"])}' if y.get("motivo") else "")
                      + (f': L/h {n(y["lh_a"], 2)} → {n(y["lh_d"], 2)} {flecha_lh(y["d_lh"], y["d_rel"])}' if y["d_lh"] is not None
                         else f': {e(ESTADO_IV[y["estado"]].format(d=len(y["despues"])))}')
                      + (" (par leído junto)" if y["par"] else "") + "</li>" for y in ivs)
        marcas = []
        for y in ivs:
            k = next((j for j, i in enumerate(ids) if i >= y["semana"]), None)
            if k is not None:
                marcas.append((k, datetime.date.fromisoformat(y["fecha"]).strftime("%d/%m")))
        lhs = [su[i].lh if not nulo(su[i].lh) else None for i in ids]
        extra += ("<h4>Intervenciones</h4><ul>" + lis + "</ul>"
                  + ("<h4>L/h en ralentí, semana a semana</h4>" if len(ids) > 1 else "")
                  + (svg_serie([etq(i) for i in ids], lhs, [S_lh[i] for i in ids], marcas=marcas, dec=2, sufijo="L/h",
                               aria="L/h en ralentí de la unidad, semana a semana") if len(ids) > 1 else ""))
    ult = su[ids[-1]]
    sm = f"última semana {n(ult.pct, 1)}{NB}% del consumo · {n(ult.lh, 2)} L/h · {len(ids)} semana" + ("" if len(ids) == 1 else "s")
    return (f'<details class="hist" id="ral-u-{e(u)}" data-u="{e(u)}"><summary><b>{e(u)}</b> {e(mod)}{tag} <span class="sm">{sm}</span></summary>'
            f'<p class="vtm"><button type="button" class="bt" data-ficha="{e(u)}">Ver la unidad en todos los informes</button></p>'
            + extra + ("<h4>% del consumo del motor en ralentí</h4>" if ivs and len(ids) > 1 else "")
            + (svg_serie([etq(i) for i in ids], vals, ref) if len(ids) > 1 else "") + cuerpo + "</details>")


def semanas_html(A):
    S = A["S"]
    if len(S) < 2:
        return ""
    out = []
    for i in range(len(S) - 2, -1, -1):
        s, prev = S[i], (S[i - 1] if i else None)
        out.append(f'<details class="hist"><summary><b>Semana del {etq(s["id"], True)}</b> <span class="sm">{n(s["T"]["litros"])} L · '
                   f'{n(s["T"]["pct"], 1)}{NB}% del consumo</span></summary>{ranking(s, prev, A["seg"])}</details>')
    return '<p class="nota">El ranking de cada semana anterior, por litros de ralentí.</p>' + "".join(out)


# ───────────────────────── mes en curso ─────────────────────────
MESES_L = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def mes_txt(mid, cap=True):
    a, m = int(mid[:4]), int(mid[5:7])
    t = f"{MESES_L[m - 1]} {a}"
    return t[0].upper() + t[1:] if cap else t


def mes_anterior(mid):
    a, m = int(mid[:4]), int(mid[5:7])
    return f"{a - 1}-12" if m == 1 else f"{a}-{m - 1:02d}"


def dias_del_mes(mid):
    return calendar.monthrange(int(mid[:4]), int(mid[5:7]))[1]


def reparto(sid):
    """Días de la semana (lunes a domingo) que caen en cada mes: {"AAAA-MM": días}. La del 30/11 al 06/12/2026 da
    {"2026-11": 1, "2026-12": 6}. El Resumen de la semana no trae el detalle por día: cada día pesa 1/7 de la semana."""
    d = lunes_de(sid)
    out = {}
    for k in range(7):
        x = d + datetime.timedelta(days=k)
        out[f"{x:%Y-%m}"] = out.get(f"{x:%Y-%m}", 0) + 1
    return out


def mes_semanas(A, mid):
    """El mes, semana a semana: lo acumulado con cada semana cargada (la parte de la semana que cae en el mes, por días)
    y la proyección al cierre = acumulado × días del mes / días cubiertos. Los porcentajes y el L/h no se proyectan:
    son cocientes y quedan iguales."""
    dm = dias_del_mes(mid)
    acc = {"litros": 0.0, "horas": 0.0, "motor": 0.0, "motor_h": 0.0}
    dias, pasos = 0, []
    for s in A["S"]:
        k = reparto(s["id"]).get(mid, 0)
        if not k:
            continue
        T = s["T"]
        for c in acc:
            acc[c] += _h(T.get(c)) * k / 7
        dias += k
        f = dm / dias
        x = dict(acc)
        x.update({"id": s["id"], "dias_sem": k, "dias": dias, "dias_mes": dm,
                  "pct": acc["litros"] * 100 / acc["motor"] if acc["motor"] else None,
                  "pct_t": acc["horas"] * 100 / acc["motor_h"] if acc["motor_h"] else None,
                  "lh": acc["litros"] / acc["horas"] if acc["horas"] else None,
                  "p_litros": acc["litros"] * f, "p_horas": acc["horas"] * f, "p_motor": acc["motor"] * f,
                  "hasta": min(lunes_de(s["id"]) + datetime.timedelta(days=6),
                               datetime.date(int(mid[:4]), int(mid[5:7]), dm))})
        pasos.append(x)
    if pasos:
        # días del mes, desde el 1 hasta el último cubierto, que no tienen semana cargada
        ini = datetime.date(int(mid[:4]), int(mid[5:7]), 1)
        pasos[-1]["faltan"] = (pasos[-1]["hasta"] - ini).days + 1 - dias
    return pasos


def mes_referencia(A, mid):
    """El mes anterior para comparar: el Informe de combustible publicado; si no está, lo armado con sus semanas."""
    pm = mes_anterior(mid)
    m = next((x for x in A["meses"] if x["id"] == pm), None)
    if m:
        T = m["T"]
        return {"id": pm, "nombre": mes_txt(pm), "fuente": "Informe de combustible del mes", "litros": T["litros"], "horas": T["horas"],
                "pct": T.get("pct_consumo"), "pct_t": T.get("pct_tiempo"), "lh": T.get("lh")}
    p = mes_semanas(A, pm)
    if not p:
        return None
    x = p[-1]
    completo = x["dias"] == x["dias_mes"]
    return {"id": pm, "nombre": mes_txt(pm), "fuente": "semanas cargadas" if completo else f"proyección con {x['dias']} de {x['dias_mes']} días",
            "litros": x["p_litros"], "horas": x["p_horas"], "pct": x["pct"], "pct_t": x["pct_t"], "lh": x["lh"]}


def mes_en_curso_id(A):
    """El mes del último domingo cargado."""
    if not A["S"]:
        return None
    return f'{lunes_de(A["S"][-1]["id"]) + datetime.timedelta(days=6):%Y-%m}'


def mes_unidades(A, mid, dias):
    """Por unidad, la parte del mes de cada semana (por días), con la proyección al cierre."""
    dm = dias_del_mes(mid)
    out = []
    for u, su in A["serie"].items():
        rl = rh = mo = 0.0
        ns = 0
        for sid, r in su.items():
            k = reparto(sid).get(mid, 0)
            if not k:
                continue
            rl += r.ral_l * k / 7
            rh += _h(r.ral_h) * k / 7
            mo += r.motor * k / 7
            ns += 1
        if not ns:
            continue
        mod = next((r.modelo for r in su.values() if r.modelo), "")
        out.append({"unidad": u, "modelo": mod, "litros": rl, "horas": rh, "motor": mo, "semanas": ns,
                    "pct": rl * 100 / mo if mo else None, "lh": rl / rh if rh else None, "p_litros": rl * dm / dias})
    out.sort(key=lambda x: -x["litros"])
    return out


def _var(act, ant, nombre, dec=0, rel=False, pp_=False):
    """Diferencia contra el mes anterior, debajo de un indicador. Que suba es peor."""
    if act is None or ant is None or nulo(act) or nulo(ant):
        return ""
    d = act - ant
    if rel:
        if not ant:
            return ""
        txt = n((act / ant - 1) * 100, 1, True) + NB + "%"
        d = act / ant - 1
        chico = abs(d) < 0.0005
    else:
        txt = n(d, dec, True) + (NB + "pp" if pp_ else "")
        chico = abs(d) < 10 ** -max(dec, 1) / 2
    if chico:
        return f'<div class="kd">= igual que {e(nombre)}</div>'
    return f'<div class="kd {"kd-p" if d > 0 else "kd-m"}">{"▲" if d > 0 else "▼"} {txt} vs {e(nombre)}</div>'


def _pct(v, dec=1):
    return (n(v, dec) + NB + "%") if v is not None and not nulo(v) else "—"


def tabla_pasos(pasos, ref):
    filas = []
    for i, x in enumerate(pasos):
        vs = "—"
        if ref and ref["litros"]:
            d = (x["p_litros"] / ref["litros"] - 1) * 100
            vs = f'<span class="kd {"kd-p" if d > 0 else "kd-m"}">{"▲" if d > 0 else "▼"} {n(d, 1, True)}{NB}%</span>' if abs(d) >= 0.05 else '<span class="kd">= igual</span>'
        filas.append([f"<b>{etq(x['id'], True)}</b>", f"{x['dias_sem']} de 7", f"{x['dias']} de {x['dias_mes']}", n(x["litros"]), n(x["horas"]),
                      _pct(x["pct"]), _pct(x["pct_t"]), n(x["lh"], 2), f"<b>{n(x['p_litros'])}</b>", n(x["p_horas"]), vs])
    return tabla([("Semana cargada", "l"), ("Días en el mes", "r"), ("Días cubiertos", "r"), ("Litros acumulados", "r"), ("Horas acumuladas", "r"),
                  ("% del consumo", "r"), ("% del tiempo de motor", "r"), ("L/h", "r"), ("Litros proyectados", "r"), ("Horas proyectadas", "r"),
                  ("Proyección vs mes anterior", "r")], list(reversed(filas)))


NOTA_MES = ('Cada semana cargada suma al mes la parte que cae en él, por días: una semana que cruza de mes se reparte, por ejemplo la '
            'del 30/11 al 06/12 pone 1/7 en noviembre y 6/7 en diciembre. El Resumen de My Scania de la semana no trae el detalle por día, '
            'así que cada día de esa semana pesa igual. <b>Proyección al cierre = acumulado × días del mes / días cubiertos</b>: supone que '
            'los días que faltan se parecen a los ya cargados. Los porcentajes y el L/h no se proyectan (son cocientes): el del mes es el '
            'acumulado. Se recalcula con cada semana que se carga. El mes anterior sale de su Informe de combustible si ya está publicado '
            '(ese no cuenta las unidades de telemetría parcial; las semanas sí), y si no, de sus semanas.')


def mes_html(A):
    mid = mes_en_curso_id(A)
    if not mid:
        return ""
    pasos = mes_semanas(A, mid)
    if not pasos:
        return ""
    x, ref = pasos[-1], mes_referencia(A, mid)
    rn = ref["nombre"].split()[0].lower() if ref else ""
    completo = x["dias"] == x["dias_mes"]
    lead = (f'<p class="lead"><strong>{mes_txt(mid)}</strong>: {x["dias"]} de {x["dias_mes"]} días cubiertos, con '
            f'{len(pasos)} semana{"" if len(pasos) == 1 else "s"} cargada{"" if len(pasos) == 1 else "s"} (hasta el {x["hasta"]:%d/%m/%Y}). '
            + (f'Van <strong>{n(x["litros"])} L de ralentí</strong>, el {_pct(x["pct"])} del consumo del motor; a este ritmo el mes cierra en '
               f'<strong>{n(x["p_litros"])} L</strong>' if not completo else
               f'El mes quedó completo con las semanas: <strong>{n(x["litros"])} L de ralentí</strong>, el {_pct(x["pct"])} del consumo del motor')
            + (f' ({mes_txt(ref["id"], False)}: {n(ref["litros"])} L, {_pct(ref["pct"])}).' if ref else ".") + "</p>")
    aviso = ""
    if x.get("faltan"):
        aviso = (f'<p class="aviso">Faltan {x["faltan"]} día{"" if x["faltan"] == 1 else "s"} del mes sin semana cargada entre el 1 y el '
                 f'{x["hasta"]:%d/%m}: la proyección se arma con los días que sí están.</p>')
    nota_p = f"{n(x['litros'])} L en {x['dias']} de {x['dias_mes']} días"
    kp = ('<div class="kpis">'
          + kpi(n(x["p_litros"]), "litros de ralentí proyectados al cierre" if not completo else "litros de ralentí en el mes", nota_p,
                _var(x["p_litros"], ref and ref["litros"], rn, rel=True))
          + kpi(_pct(x["pct"]), "del consumo del motor", "acumulado del mes", _var(x["pct"], ref and ref["pct"], rn, 1, pp_=True))
          + (kpi(_pct(x["pct_t"]), "del tiempo de motor", f"acumulado · ideal de la flota {n(C.RALENTI_IDEAL_PCT_TIEMPO, 0)}{NB}%",
                 _var(x["pct_t"], ref and ref["pct_t"], rn, 1, pp_=True)
                 + (lambda d: f'<div class="kd {"kd-p" if d > 0 else "kd-m"}">{n(abs(d), 1)}{NB}pp {"por encima" if d > 0 else "por debajo"} del ideal</div>'
                    if abs(d) >= 0.05 else '<div class="kd">en el ideal</div>')(x["pct_t"] - C.RALENTI_IDEAL_PCT_TIEMPO))
             if x["pct_t"] is not None else "")
          + kpi(n(x["p_horas"]), "horas de ralentí proyectadas" if not completo else "horas de ralentí en el mes",
                f"{n(x['horas'])} h acumuladas", _var(x["p_horas"], ref and ref["horas"], rn, rel=True))
          + kpi(n(x["lh"], 2), "litros por hora", "acumulado del mes", _var(x["lh"], ref and ref["lh"], rn, 2))
          + "</div>")
    if ref:
        kp += f'<p class="nota">Comparado contra {e(mes_txt(ref["id"], False))} ({e(ref["fuente"])}). ▲ es más ralentí que el mes anterior.</p>'
    graf = ""
    if len(pasos) > 1:
        et = [etq(p["id"]) for p in pasos]
        graf = ('<h3>Cómo fue cambiando la proyección del cierre</h3>'
                + svg_serie(et, [p["p_litros"] for p in pasos], [ref["litros"]] * len(pasos) if ref else None, ref_nombre=ref["nombre"] if ref else "",
                            nombre="Proyección del mes", dec=0, sufijo="L", aria="Litros de ralentí proyectados al cierre del mes, con cada semana cargada")
                + '<h3>% del consumo del motor, acumulado del mes</h3>'
                + svg_serie(et, [p["pct"] for p in pasos], [ref["pct"]] * len(pasos) if ref and ref["pct"] is not None else None,
                            ref_nombre=ref["nombre"] if ref else "", nombre="Acumulado del mes",
                            aria="% del consumo del motor en ralentí, acumulado del mes con cada semana cargada"))
    # por unidad
    U = mes_unidades(A, mid, x["dias"])
    mref = next((m for m in A["meses"] if ref and m["id"] == ref["id"]), None)
    pr = pares()
    fu = []
    for i, u in enumerate(U):
        ant = None
        if mref is not None and u["unidad"] in mref["U"].index:
            v = mref["U"].loc[u["unidad"]].ralenti_pct_consumo
            ant = None if nulo(v) else float(v)
        fu.append([f"<b>{e(u['unidad'])}</b>" + tags_u(A, u["unidad"]), e(u["modelo"]), n(u["motor"]), n(u["horas"], 0), n(u["litros"]),
                   _pct(u["pct"]), n(u["lh"], 2), n(u["p_litros"]), _pct(ant),
                   flecha(u["pct"] - ant) if (ant is not None and u["pct"] is not None) else "—",
                   '<span class="obs">Par gemelo: se lee junto con ' + e(pr[u["unidad"]]) + ".</span>" if u["unidad"] in pr else ""])
    tu = ""
    if fu:
        tu = (f'<details class="hist"><summary><b>Por unidad en {mes_txt(mid, False)}</b> <span class="sm">{len(U)} unidades · de más a menos litros '
              'de ralentí acumulados</span></summary><p class="nota">Lo mismo por unidad: la parte del mes de cada semana, por días. La proyección de la unidad '
              f'usa los días cubiertos del mes ({x["dias"]}). La columna del mes anterior es su % del consumo en ' + (e(ref["nombre"]) if ref else "el mes anterior")
              + (" (Informe de combustible)" if mref is not None else ": sin informe publicado") + '.</p>'
              + tabla([("Unidad", "l"), ("Modelo", "l"), ("Motor L", "r"), ("Horas ralentí", "r"), ("Litros ralentí", "r"), ("% del consumo", "r"),
                       ("L/h", "r"), ("Litros proyectados", "r"), ("% mes anterior", "r"), ("vs mes anterior", "r"), ("Nota", "l")], fu)
              + "</details>")
    # meses anteriores armados con semanas
    otros = sorted({m for s in A["S"] for m in reparto(s["id"])} - {mid}, reverse=True)
    det = []
    for om in otros:
        po = mes_semanas(A, om)
        if not po:
            continue
        y = po[-1]
        mo = next((m for m in A["meses"] if m["id"] == om), None)
        cierre = ""
        if mo:
            T = mo["T"]
            d = (y["p_litros"] / T["litros"] - 1) * 100 if T["litros"] else None
            cierre = (f'<p class="nota">Cierre del Informe de combustible: {n(T["litros"])} L, {_pct(T.get("pct_consumo"))} del consumo, '
                      f'{_pct(T.get("pct_tiempo"))} del tiempo de motor. La última proyección con semanas fue {n(y["p_litros"])} L'
                      + (f' ({n(d, 1, True)}{NB}%)' if d is not None else "") + '.</p>')
        det.append(f'<details class="hist"><summary><b>{mes_txt(om)}</b> <span class="sm">{y["dias"]} de {y["dias_mes"]} días con semanas · '
                   f'{n(y["p_litros"])} L proyectados · {_pct(y["pct"])} del consumo</span></summary>{cierre}'
                   + tabla_pasos(po, mes_referencia(A, om)) + "</details>")
    return (lead + aviso + kp + graf + '<h3>Semana a semana</h3><p class="nota">' + NOTA_MES + "</p>" + tabla_pasos(pasos, ref) + tu
            + (('<h3>Meses anteriores, armados con las semanas</h3><p class="nota">La misma cuenta para los meses que ya pasaron: sirve para ver '
                'qué tan cerca quedó la proyección del dato del mes.</p>' + "".join(det)) if det else ""))


def control_mes(A):
    mid = mes_en_curso_id(A)
    pasos = mes_semanas(A, mid) if mid else []
    if not pasos:
        return None
    x, ref = pasos[-1], mes_referencia(A, mid)
    return {"mes": mes_txt(mid), "dias": x["dias"], "dias_mes": x["dias_mes"], "semanas": len(pasos), "litros": x["litros"], "pct": x["pct"],
            "pct_t": x["pct_t"], "lh": x["lh"], "p_litros": x["p_litros"], "p_horas": x["p_horas"], "faltan": x.get("faltan") or 0,
            "ref": None if not ref else {"nombre": ref["nombre"], "fuente": ref["fuente"], "litros": ref["litros"], "pct": ref["pct"]}}


def html(A):
    """Devuelve (botón de pestaña, artículo) o (None, None) si no hay nada para mostrar."""
    S = A["S"]
    if not S and not A["meses"]:
        return None, None
    pid = "ral"
    sec = []
    if S:
        s, prev = S[-1], (S[-2] if len(S) > 1 else None)
        sec.append(("semana", f"Semana del {etq(s['id'], True)}", kpis_semana(s, prev)
                    + f'<h3>Ranking por litros de ralentí</h3><p class="nota">De mayor a menor según los litros que cada unidad quemó en ralentí en la semana. Resumen de rendimientos de My Scania, lunes a domingo, todas sus unidades. '
                    f'El ralentí ya está dentro de los litros del motor: no se suma. L/h = litros de ralentí / horas de ralentí. Fuera del ranking: menos de '
                    f'{n(C.RALENTI_MIN_MOTOR_L_SEMANA)} L de motor en la semana y el par gemelo (va en su propia fila). La toma de fuerza no se muestra.</p>'
                    + ranking(s, prev, A["seg"], mapa_alertas(A))))
        sec.insert(0, ("taller", "Para revisar en taller", alertas_html(A)))
        sec.insert(2, ("intervenciones", "Intervenciones", intervenciones_html(A)))
        mh = mes_html(A)
        if mh:
            sec.insert(2, ("mes", "Mes en curso: " + mes_txt(mes_en_curso_id(A)), mh))
    an = anual_html(A)
    if an:
        sec.append(("anio", "Ralentí del año vs ideal", an))
    if S:
        sec.append(("seguimiento", "Seguimiento por unidad", seguimiento_html(A)))
    sec.append(("flota", "Evolución de la flota", flota_html(A) if S or A["meses"] else ""))
    if S:
        sec.append(("unidades", "Por unidad", unidades_html(A)))
        sh = semanas_html(A)
        if sh:
            sec.append(("semanas", "Semanas anteriores", sh))
    na = len(A.get("alertas") or [])
    sub = (f"Semana del {etq(S[-1]['id'], True)} · {len(S)} semana" + ("" if len(S) == 1 else "s") + " cargada" + ("" if len(S) == 1 else "s")
           + (f" · {na} unidad{'' if na == 1 else 'es'} para revisar en taller" if na else "")) if S \
        else "Todavía no hay semanas cargadas: por ahora, solo los datos de cada mes."
    nav = "".join(f'<a href="#{pid}-{sid}">{t}</a>' for sid, t, _ in sec)
    cuerpo = "".join(f'<section id="{pid}-{sid}"><h2>{t}</h2>{h}</section>' for sid, t, h in sec)
    art = (f'<article class="apartado" id="{pid}" data-ap="{pid}" hidden><header class="aph"><h1>Ralentí semanal</h1>'
           f'<p>{sub}. Fuente: Resumen de rendimientos de My Scania.</p></header>'
           f'<nav class="subnav" aria-label="Secciones de Ralentí semanal">{nav}</nav>{cuerpo}</article>')
    return f'<span class="sep"></span><button type="button" data-ir="{pid}">Ralentí semanal</button>', art


def control(A):
    """Resumen en texto para mostrarle a Ivo antes de publicar."""
    out = []
    for i, s in enumerate(A["S"]):
        T, P = s["T"], (A["S"][i - 1]["T"] if i else None)
        out.append({"id": s["id"], "semana": etq(s["id"], True), "unidades": T["unidades"], "litros": T["litros"], "horas": T["horas"],
                    "pct": T["pct"], "pct_t": T["pct_t"], "ideal_pct_t": C.RALENTI_IDEAL_PCT_TIEMPO, "lh": T["lh"], "var_pp": (T["pct"] - P["pct"]) if P else None,
                    "top": [{"unidad": r.unidad, "pct": r.pct, "litros": r.ral_l, "lh": r.lh} for _, r in s["W"][s["W"].rankea].head(5).iterrows()],
                    "sin_rankear": int((~s["W"].rankea).sum())})
    seg = [{"unidad": u, "desde": x["desde"], "hasta": x.get("hasta"), "base": x["base_pct"], "ultima": x["act_pct"], "semanas": x["semanas"]}
           for u, x in A["seg"].items()]
    al = [{"unidad": a["unidad"], "racha": a["racha"], "pct": a["pct"], "flota": a["flota"], "lh": a["lh"], "flota_lh": a["flota_lh"]}
          for a in A.get("alertas") or []]
    iv = [{"unidad": y["nombre"], "fecha": y["fecha"], "motivo": y.get("motivo") or "", "lh_a": y["lh_a"], "lh_d": y["lh_d"], "d_lh": y["d_lh"],
           "d_rel": y["d_rel"], "antes": len(y["antes"]), "despues": len(y["despues"]), "flota_a": y["flota_a"], "flota_d": y["flota_d"],
           "estado": y["estado"]} for y in A.get("iv") or []]
    return {"semanas": out, "seguimiento": seg, "alertas": al, "intervenciones": iv, "mes": control_mes(A)}
