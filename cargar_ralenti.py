# -*- coding: utf-8 -*-
"""Ralentí semanal: suma una semana (Resumen de rendimientos de My Scania, lunes a domingo) a la pestaña
«Ralentí semanal» del Informe de combustible, y maneja las unidades en seguimiento.

  python3 cargar_ralenti.py <resumen.xlsx> [--semana AAAA-MM-DD]       -> control, NO publica
  python3 cargar_ralenti.py <resumen.xlsx> [--semana AAAA-MM-DD] --publicar
  python3 cargar_ralenti.py --seguir AF123AB --desde AAAA-MM-DD --motivo "texto" [--publicar]
  python3 cargar_ralenti.py --terminar AF123AB [--hasta AAAA-MM-DD] [--publicar]
  python3 cargar_ralenti.py --quitar-semana AAAA-MM-DD [--publicar]
  python3 cargar_ralenti.py --ver                                       -> semanas cargadas y seguimiento

--semana es el lunes de la semana. Si no se da, se toma del encabezado del archivo.
La contraseña de administración se lee de LYSI_ADMIN (nunca se escribe en el repositorio).
Se vuelve a armar todo Combustible con los archivos guardados (los meses no cambian) y, con --publicar, se
reescribe datos.json. Después hay que hacer commit y push de datos.json."""
import os
import sys
import json
import base64
import datetime

from motor import portal as P, ralenti as RA, fuentes as F
from regenerar import armar, info_ralenti

AQUI = os.path.dirname(os.path.abspath(__file__))


def opcion(nombre):
    if nombre in sys.argv:
        i = sys.argv.index(nombre)
        if i + 1 >= len(sys.argv) or sys.argv[i + 1].startswith("--"):
            sys.exit(f"Falta el valor de {nombre}.")
        return sys.argv[i + 1]
    return None


def num(v, dec=0):
    return "—" if v is None else f"{v:,.{dec}f}".replace(",", " ").replace(".", ",")


def pct(v):
    return "—" if v is None else num(v, 1) + " %"


def main():
    con_valor = {"--semana", "--seguir", "--desde", "--motivo", "--terminar", "--hasta", "--quitar-semana"}
    libres, salto = [], False
    for a in sys.argv[1:]:
        if salto:
            salto = False
            continue
        if a in con_valor:
            salto = True
        elif not a.startswith("--"):
            libres.append(a)
    publicar, ver = "--publicar" in sys.argv, "--ver" in sys.argv
    archivo = libres[0] if libres else None
    seguir, terminar, quitar = opcion("--seguir"), opcion("--terminar"), opcion("--quitar-semana")
    if not (archivo or seguir or terminar or quitar or ver):
        sys.exit(__doc__)

    clave = os.environ.get("LYSI_ADMIN")
    if not clave:
        sys.exit("Falta la contraseña de administración en la variable de entorno LYSI_ADMIN.")
    P.avisar("de administración", clave)
    ruta = os.path.join(AQUI, "datos.json")
    datos = json.load(open(ruta, encoding="utf-8"))
    try:
        adm = json.loads(P.descifrar(datos["admin"], clave))
    except ValueError:
        sys.exit("La contraseña de administración no corresponde a este datos.json.")
    ra = adm.setdefault("ralenti", {})
    ra.setdefault("semanas", {})
    ra.setdefault("seguimiento", {})
    hoy = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime("%d/%m/%Y")
    cambios = []

    if archivo:
        if not os.path.exists(archivo) or not archivo.lower().endswith(".xlsx"):
            sys.exit(f"No encuentro el archivo .xlsx: {archivo}")
        lunes = opcion("--semana")
        if not lunes:
            p = RA.periodo_archivo(archivo)
            if not p:
                sys.exit("El archivo no dice de qué semana es: indicá el lunes con --semana AAAA-MM-DD.")
            lunes = p[0].isoformat()
        try:
            RA.lunes_de(lunes)
        except ValueError as ex:
            sys.exit(f"--semana: {ex}.")
        if datetime.date.fromisoformat(lunes) + datetime.timedelta(days=7) > datetime.date.today():
            sys.exit(f"La semana del {RA.etq(lunes, True)} todavía no terminó.")
        err, aviso = RA.controlar_periodo(archivo, lunes)
        if err:
            sys.exit("No se carga: " + err)
        try:
            RA.leer_semana(archivo)
        except Exception as ex:
            sys.exit(f"No se pudo leer el Resumen de rendimientos: {type(ex).__name__}: {ex}. Revisá que sea el export correcto.")
        if aviso:
            print("AVISO:", aviso)
        if lunes in ra["semanas"]:
            cambios.append(f"Reemplaza la semana del {RA.etq(lunes, True)} (antes: {ra['semanas'][lunes]['n']}).")
        else:
            cambios.append(f"Suma la semana del {RA.etq(lunes, True)}.")
        ra["semanas"][lunes] = {"n": os.path.basename(archivo), "b": base64.b64encode(open(archivo, "rb").read()).decode(), "en": hoy}

    if quitar:
        if quitar not in ra["semanas"]:
            sys.exit(f"No hay ninguna semana cargada con lunes {quitar}.")
        del ra["semanas"][quitar]
        cambios.append(f"Quita la semana del {RA.etq(quitar, True)}.")

    if seguir:
        u = F.patente(seguir)
        desde = opcion("--desde")
        if not desde:
            sys.exit("Para poner una unidad en seguimiento hace falta --desde AAAA-MM-DD (el lunes de la semana en que arranca).")
        try:
            RA.lunes_de(desde)
        except ValueError as ex:
            sys.exit(f"--desde: {ex}.")
        prev = ra["seguimiento"].get(u)
        ra["seguimiento"][u] = {"desde": desde, "motivo": (opcion("--motivo") or "").strip(), "alta": hoy}
        if prev:
            ra["seguimiento"][u]["antes"] = prev
        cambios.append(f"{u} en seguimiento desde la semana del {RA.etq(desde, True)}" + (" (reemplaza el seguimiento anterior)" if prev else "") + ".")

    if terminar:
        u = F.patente(terminar)
        x = ra["seguimiento"].get(u)
        if not x or x.get("hasta"):
            sys.exit(f"{u} no está en seguimiento.")
        hasta = opcion("--hasta") or (max(ra["semanas"]) if ra["semanas"] else x["desde"])
        RA.lunes_de(hasta)
        x["hasta"], x["baja"] = hasta, hoy
        cambios.append(f"Termina el seguimiento de {u} (última semana: {RA.etq(hasta, True)}).")

    if not ra["semanas"] and not ra["seguimiento"]:
        adm.pop("ralenti", None)

    print("Semanas cargadas:", ", ".join(RA.etq(s, True) for s in sorted(ra["semanas"])) or "ninguna")
    activos = {u: x for u, x in ra["seguimiento"].items() if not x.get("hasta")}
    print("En seguimiento:", ", ".join(f"{u} (desde {RA.etq(x['desde'])})" for u, x in activos.items()) or "ninguna")
    if ver and not cambios:
        return
    for c in cambios:
        print("CAMBIO:", c)

    r = armar(adm)
    print("\nCONTROL")
    for e in r["errores"]:
        print("  ERROR:", e)
    c = r.get("ralenti") or {"semanas": [], "seguimiento": []}
    foco = (opcion("--semana") or (RA.periodo_archivo(archivo)[0].isoformat() if archivo and RA.periodo_archivo(archivo) else None)) if archivo else None
    for s in c["semanas"]:
        if foco and s["id"] != foco:
            continue
        if not foco and s is not c["semanas"][-1]:
            continue
        var = "" if s["var_pp"] is None else f" · {'+' if s['var_pp'] >= 0 else '−'}{num(abs(s['var_pp']), 1)} pp vs semana anterior"
        print(f"  Semana del {s['semana']}: {s['unidades']} unidades · {num(s['litros'])} L en ralentí · {pct(s['pct'])} del consumo del motor · "
              f"{num(s['horas'])} h · {pct(s['pct_t'])} del tiempo de motor (ideal {num(s['ideal_pct_t'])} %) · {num(s['lh'], 2)} L/h{var}")
        print(f"  Fuera del ranking (poco motor o par gemelo): {s['sin_rankear']}")
        print("  Las 5 de más litros en ralentí:")
        for t in s["top"]:
            print(f"    {t['unidad']:8s} {num(t['litros'], 1)} L · {pct(t['pct'])} del consumo · {num(t['lh'], 2)} L/h")
    for x in c["seguimiento"]:
        if x["hasta"]:
            continue
        print(f"  Seguimiento {x['unidad']}: base {pct(x['base'])} → última {pct(x['ultima'])} ({x['semanas']} semanas desde el alta)")
    if r["errores"] or not r["html"]:
        sys.exit("\nNo se publica: hay errores o no hay ningún mes calculable.")
    antes = datos.get("info") or {}
    ahora = [m["nombre"] for m in r["meses"]]
    if antes.get("meses") and antes["meses"] != ahora:
        sys.exit(f"\nNo se publica: los meses armados ({ahora}) no coinciden con los publicados ({antes['meses']}). Hacé git pull y probá de nuevo.")
    if not publicar:
        print("\nSolo control: no se modificó nada. Para publicar, repetir con --publicar.")
        return
    nuevo = dict(datos)
    nuevo["cajas"] = dict(datos.get("cajas", {}))
    P.sellar(nuevo, adm, "combustible", r["html"])
    nuevo["admin"] = P.cifrar(json.dumps(adm, ensure_ascii=False), clave)
    nuevo["info"] = dict(antes)
    nuevo["info"]["generado"] = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime("%d/%m/%Y %H:%M")
    info_ralenti(nuevo["info"], r)
    with open(ruta + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(nuevo, fh, ensure_ascii=False)
    os.replace(ruta + ".tmp", ruta)
    print("\ndatos.json actualizado (Combustible con la pestaña Ralentí semanal). Falta commit y push para que el sitio lo muestre.")


if __name__ == "__main__":
    main()
