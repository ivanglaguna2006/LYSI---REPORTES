#!/usr/bin/env python3
"""Suma días de Filarus a la planilla de circulación nocturna y la procesa.

    python3 sumar_nocturna.py <planilla.xlsx> <filarus.json> <salida.xlsx>

`filarus.json` es lo que baja la tarea programada desde Filarus (Reportes → Circulación Nocturna, un pedido
por día con «Inicio de Jornada» = ese día, todas las flotas, solo móviles con circulación):

    {"desde": "AAAA-MM-DD", "hasta": "AAAA-MM-DD",
     "dias": [{"fecha": "AAAA-MM-DD", "filas": [{"Movil", "Flota", "Chofer", "CNFechaHoraInicio",
               "CNFechaHoraFin", "Duracion", "DistanciaKM"}]}]}

Por cada día que todavía no está en la planilla agrega sus circulaciones al final (Fecha = el día pedido, que es
la mañana en que termina la noche, igual que se cargaba a mano), o una fila «NO HAY REPORTE» si ese día no hubo.
Los días que ya están no se tocan. Después corre las reglas de `motor/nocturna.py` sobre la planilla entera y
valida el resultado contra la planilla con las filas sumadas. No pisa la planilla de entrada.
"""
import copy
import json
import os
import sys
import tempfile
from datetime import date, datetime

import openpyxl

from motor import nocturna

COLUMNAS = {  # clave del JSON -> encabezado normalizado de la planilla
    "fecha": "fecha", "Movil": "movil", "Flota": "flota", "Chofer": "chofer",
    "CNFechaHoraInicio": "cnfechahorainicio", "CNFechaHoraFin": "cnfechahorafin",
    "Duracion": "duracion", "DistanciaKM": "distancia km",
}


class ErrorSuma(Exception):
    pass


def _fecha_hora(s):
    return datetime.fromisoformat(str(s)[:19])


def _km(x):
    """Filarus da los km con decimales; el Excel que exporta los redondea al entero (22,54 -> 23)."""
    return int(float(x) + 0.5)


def _ultima_fila(ws):
    for f in range(ws.max_row, 1, -1):
        if any(ws.cell(f, c).value not in (None, "") for c in range(1, ws.max_column + 1)):
            return f
    return 1


def leer_json(ruta):
    with open(ruta, encoding="utf-8") as f:
        d = json.load(f)
    dias = d.get("dias")
    if not isinstance(dias, list) or not dias:
        raise ErrorSuma("El archivo de Filarus no trae días.")
    vistos = set()
    for dia in dias:
        f = date.fromisoformat(dia["fecha"])
        if f in vistos:
            raise ErrorSuma("El día %s viene dos veces en el archivo de Filarus." % f)
        vistos.add(f)
        for fila in dia["filas"]:
            for k in ("Movil", "CNFechaHoraInicio", "Duracion"):
                if fila.get(k) in (None, ""):
                    raise ErrorSuma("Una circulación del %s viene sin %s." % (f, k))
    return sorted(dias, key=lambda x: x["fecha"])


def sumar(planilla, dias, salida):
    """Agrega a una copia de `planilla` los días que faltan. Devuelve el resumen de lo agregado."""
    wb = openpyxl.load_workbook(planilla)
    ws, mapa = nocturna._hoja(wb)
    col = {}
    for clave, enc in COLUMNAS.items():
        if enc not in mapa:
            raise ErrorSuma("La planilla no tiene la columna «%s» en la fila 1." % enc)
        col[clave] = mapa[enc]

    ultima = _ultima_fila(ws)
    ya = set()
    modelo = None  # última fila con una circulación: de ahí se copia el formato
    for f in range(2, ultima + 1):
        v = ws.cell(f, col["fecha"]).value
        if isinstance(v, datetime):
            ya.add(v.date())
        if modelo is None or isinstance(ws.cell(f, col["CNFechaHoraInicio"]).value, datetime):
            if isinstance(ws.cell(f, col["CNFechaHoraInicio"]).value, datetime):
                modelo = f
    if modelo is None:
        modelo = ultima if ultima > 1 else None
    ultima_fecha = max(ya) if ya else None

    fila = ultima
    agregados, sin_reporte, salteados, antes_de_la_ultima = [], [], [], []
    ncols = ws.max_column

    def nueva_fila():
        nonlocal fila
        fila += 1
        if modelo:
            for c in range(1, ncols + 1):
                ws.cell(fila, c)._style = copy.copy(ws.cell(modelo, c)._style)
            if ws.row_dimensions[modelo].height:
                ws.row_dimensions[fila].height = ws.row_dimensions[modelo].height
        return fila

    for dia in dias:
        f = date.fromisoformat(dia["fecha"])
        if f in ya:
            salteados.append(f)
            continue
        if ultima_fecha and f < ultima_fecha:
            antes_de_la_ultima.append(f)
        fecha = datetime(f.year, f.month, f.day)
        if not dia["filas"]:
            r = nueva_fila()
            ws.cell(r, col["fecha"]).value = fecha
            ws.cell(r, col["Movil"]).value = "NO HAY REPORTE"
            sin_reporte.append(f)
            continue
        for x in dia["filas"]:
            r = nueva_fila()
            ws.cell(r, col["fecha"]).value = fecha
            ws.cell(r, col["Movil"]).value = x["Movil"]
            ws.cell(r, col["Flota"]).value = x.get("Flota")
            ws.cell(r, col["Chofer"]).value = x.get("Chofer")
            ws.cell(r, col["CNFechaHoraInicio"]).value = _fecha_hora(x["CNFechaHoraInicio"])
            ws.cell(r, col["CNFechaHoraFin"]).value = _fecha_hora(x["CNFechaHoraFin"]) if x.get("CNFechaHoraFin") else None
            ws.cell(r, col["Duracion"]).value = int(x["Duracion"])
            ws.cell(r, col["DistanciaKM"]).value = _km(x["DistanciaKM"]) if x.get("DistanciaKM") is not None else None
        agregados.append((f, len(dia["filas"])))

    wb.save(salida)
    return {"agregados": agregados, "sin_reporte": sin_reporte, "salteados": salteados,
            "antes_de_la_ultima": antes_de_la_ultima, "fila_desde": ultima + 1, "fila_hasta": fila}


def periodo(res):
    dias = [f for f, _ in res["agregados"]] + res["sin_reporte"]
    return (min(dias), max(dias)) if dias else (None, None)


def resumen_periodo(salida, desde, hasta):
    """Totales de lo agregado, leídos del archivo ya procesado."""
    wb = openpyxl.load_workbook(salida)
    ws, mapa = nocturna._hoja(wb)
    c = nocturna._columnas(mapa)
    cf = mapa["fecha"]
    t = {"circulaciones": 0, "trafico": 0, "inicio": 0, "min_aut": 0, "min_oper": 0, "choferes": {}}
    for f in range(2, ws.max_row + 1):
        v = ws.cell(f, cf).value
        if not isinstance(v, datetime) or not (desde <= v.date() <= hasta):
            continue
        if not isinstance(ws.cell(f, c["inicio"]).value, datetime):
            continue
        t["circulaciones"] += 1
        obs = ws.cell(f, c["obs"]).value
        t["trafico" if obs == "TRAFICO" else "inicio"] += 1
        t["min_aut"] += ws.cell(f, c["min_aut"]).value or 0
        t["min_oper"] += ws.cell(f, c["min_oper"]).value or 0
        ch = ws.cell(f, c["chofer"]).value or "(sin chofer)"
        t["choferes"][ch] = t["choferes"].get(ch, 0) + (ws.cell(f, c["min_oper"]).value or 0)
    return t


def main(argv):
    if len(argv) != 4:
        print(__doc__.strip())
        return 2
    planilla, ruta_json, salida = argv[1:]
    try:
        dias = leer_json(ruta_json)
        tmp = tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False).name
        res = sumar(planilla, dias, tmp)
        if not res["agregados"] and not res["sin_reporte"]:
            print("No había días nuevos: la planilla ya tiene todos los días del archivo de Filarus.")
            return 3
        r = nocturna.procesar(tmp, salida)
        fallas = nocturna.verificar(tmp, salida, r)
    except (ErrorSuma, nocturna.ErrorNocturna) as e:
        print("No se procesó:", e)
        return 1
    if fallas:
        os.remove(salida)
        print("El archivo no pasó la validación y no se entrega:")
        for f in fallas:
            print(" -", f)
        return 1
    desde, hasta = periodo(res)
    t = resumen_periodo(salida, desde, hasta)
    print("Días agregados: %s al %s (filas %d a %d)." % (desde.strftime("%d/%m/%Y"), hasta.strftime("%d/%m/%Y"),
                                                        res["fila_desde"], res["fila_hasta"]))
    print("Circulaciones: %d (TRAFICO %d, INICIO DE JORNADA %d). Minutos autorizados %d, operativos %d." % (
        t["circulaciones"], t["trafico"], t["inicio"], t["min_aut"], t["min_oper"]))
    if res["sin_reporte"]:
        print("Días sin circulaciones (NO HAY REPORTE): " + ", ".join(d.strftime("%d/%m") for d in res["sin_reporte"]))
    if res["salteados"]:
        print("Días que ya estaban en la planilla y no se tocaron: " + ", ".join(d.strftime("%d/%m") for d in res["salteados"]))
    if res["antes_de_la_ultima"]:
        print("Ojo: se agregaron días anteriores a la última fecha que tenía la planilla: " +
              ", ".join(d.strftime("%d/%m") for d in res["antes_de_la_ultima"]))
    for linea in nocturna.mensaje(r):
        print(linea)
    top = sorted(((m, ch) for ch, m in t["choferes"].items() if m), reverse=True)[:5]
    if top:
        print("Más minutos operativos en el período: " + "; ".join("%s %d" % (ch, m) for m, ch in top))
    print("Guardado en:", salida)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
