# -*- coding: utf-8 -*-
"""Ralentí semanal: suma una semana (Resumen de rendimientos de My Scania, lunes a domingo) a la pestaña
«Ralentí semanal» del Informe de combustible, y maneja las unidades en seguimiento.

  python3 cargar_ralenti.py <resumen.xlsx> [--semana AAAA-MM-DD]       -> control, NO publica
  python3 cargar_ralenti.py <resumen.xlsx> [--semana AAAA-MM-DD] --publicar
  python3 cargar_ralenti.py --seguir AF123AB --desde AAAA-MM-DD --motivo "texto" [--publicar]
  python3 cargar_ralenti.py --terminar AF123AB [--hasta AAAA-MM-DD] [--publicar]
  python3 cargar_ralenti.py --intervencion AF123AB --fecha AAAA-MM-DD --motivo "qué se hizo" [--publicar]
  python3 cargar_ralenti.py --quitar-intervencion AF123AB --fecha AAAA-MM-DD [--publicar]
  python3 cargar_ralenti.py --quitar-semana AAAA-MM-DD [--publicar]
  python3 cargar_ralenti.py --ver                                       -> semanas cargadas y seguimiento

--semana es el lunes de la semana. Si no se da, se toma del encabezado del archivo.
Intervención: --fecha es el día en que se hizo (cualquier día). Una unidad puede tener varias; misma unidad y misma
fecha reemplaza la anterior. Se compara el L/h de hasta 4 semanas antes contra hasta 4 semanas después.
Se abre con LYSI_LLAVE_COMB (ruta de la llave de carga: la carga de los lunes, sin contraseña) o con LYSI_ADMIN
(contraseña de administración). Ninguna de las dos se escribe en el repositorio.
Se vuelve a armar todo Combustible con los archivos guardados (los meses no cambian) y, con --publicar, se
reescribe datos.json. Después hay que hacer commit y push de datos.json."""
import os
import sys
import json
import base64
import datetime

from motor import portal as P, ralenti as RA, fuentes as F, carga as CG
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
    con_valor = {"--semana", "--seguir", "--desde", "--motivo", "--terminar", "--hasta", "--quitar-semana", "--intervencion", "--fecha",
                 "--quitar-intervencion", "--llave-salida"}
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
    interv, quitar_iv = opcion("--intervencion"), opcion("--quitar-intervencion")
    if not (archivo or seguir or terminar or quitar or ver or interv or quitar_iv):
        sys.exit(__doc__)

    llave_salida = CG.opcion_llave_salida(sys.argv)
    ruta = os.path.join(AQUI, "datos.json")
    datos = json.load(open(ruta, encoding="utf-8"))
    ctx = CG.abrir(datos, P)
    adm = ctx["base"]
    ra = adm.setdefault("ralenti", {})
    ra.setdefault("semanas", {})
    ra.setdefault("seguimiento", {})
    ra.setdefault("intervenciones", [])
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

    if interv or quitar_iv:
        u = F.patente(interv or quitar_iv)
        fecha = opcion("--fecha")
        if not fecha:
            sys.exit("Para una intervención hace falta --fecha AAAA-MM-DD (el día en que se hizo).")
        try:
            fd = datetime.date.fromisoformat(fecha)
        except ValueError:
            sys.exit(f"--fecha: {fecha} no es una fecha AAAA-MM-DD.")
        prev = [x for x in ra["intervenciones"] if x["unidad"] == u and x["fecha"] == fecha]
        if quitar_iv:
            if not prev:
                sys.exit(f"No hay ninguna intervención de {u} del {fd:%d/%m/%Y}.")
            ra["intervenciones"] = [x for x in ra["intervenciones"] if not (x["unidad"] == u and x["fecha"] == fecha)]
            cambios.append(f"Quita la intervención de {u} del {fd:%d/%m/%Y}.")
        else:
            if fd > datetime.date.today():
                sys.exit(f"--fecha: el {fd:%d/%m/%Y} todavía no llegó.")
            motivo = (opcion("--motivo") or "").strip()
            if not motivo:
                sys.exit("Falta --motivo \"qué se hizo\" (por ejemplo: \"ajuste de corte de ralentí\").")
            ra["intervenciones"] = [x for x in ra["intervenciones"] if not (x["unidad"] == u and x["fecha"] == fecha)]
            ra["intervenciones"].append({"unidad": u, "fecha": fecha, "motivo": motivo, "alta": hoy})
            cambios.append(f"Intervención de {u} del {fd:%d/%m/%Y}: {motivo}" + (" (reemplaza la anterior de esa fecha)" if prev else "") + ".")

    if not ra["intervenciones"]:
        ra.pop("intervenciones", None)
    if not ra["semanas"] and not ra["seguimiento"] and not ra.get("intervenciones"):
        adm.pop("ralenti", None)

    print("Semanas cargadas:", ", ".join(RA.etq(s, True) for s in sorted(ra["semanas"])) or "ninguna")
    activos = {u: x for u, x in ra["seguimiento"].items() if not x.get("hasta")}
    print("En seguimiento:", ", ".join(f"{u} (desde {RA.etq(x['desde'])})" for u, x in activos.items()) or "ninguna")
    print("Intervenciones:", "; ".join(f"{x['unidad']} {datetime.date.fromisoformat(x['fecha']):%d/%m/%Y} ({x['motivo']})"
                                       for x in sorted(ra.get("intervenciones") or [], key=lambda t: t["fecha"])) or "ninguna")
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
    m = c.get("mes")
    if m:
        ref = m["ref"]
        print(f"  Mes en curso, {m['mes']}: {m['dias']} de {m['dias_mes']} días cubiertos ({m['semanas']} semanas) · {num(m['litros'])} L acumulados · "
              f"{pct(m['pct'])} del consumo · {pct(m['pct_t'])} del tiempo de motor · {num(m['lh'], 2)} L/h · proyección al cierre {num(m['p_litros'])} L"
              + (f" (mes anterior, {ref['nombre']}: {num(ref['litros'])} L, {pct(ref['pct'])}; {ref['fuente']})" if ref else "")
              + (f" · faltan {m['faltan']} días sin semana cargada" if m["faltan"] else ""))
    for x in c["seguimiento"]:
        if x["hasta"]:
            continue
        print(f"  Seguimiento {x['unidad']}: base {pct(x['base'])} → última {pct(x['ultima'])} ({x['semanas']} semanas desde el alta)")
    al = c.get("alertas") or []
    print(f"  Para revisar en taller (por encima de la flota {RA.ALERTA_SEMANAS} semanas seguidas o más): {len(al)}")
    for a in al:
        print(f"    {a['unidad']:19s} {a['racha']} semanas · última {pct(a['pct'])} vs flota {pct(a['flota'])} · {num(a['lh'], 2)} L/h vs {num(a['flota_lh'], 2)}")
    for y in c.get("intervenciones") or []:
        fd = datetime.date.fromisoformat(y["fecha"]).strftime("%d/%m/%Y")
        if y["d_lh"] is None:
            txt = "sin semanas antes para comparar" if y["estado"] == "sin_antes" else "todavía sin semanas después"
        else:
            txt = (f"L/h {num(y['lh_a'], 2)} → {num(y['lh_d'], 2)} ({'+' if y['d_lh'] >= 0 else '−'}{num(abs(y['d_lh']), 2)} L/h, "
                   f"{'+' if y['d_rel'] >= 0 else '−'}{num(abs(y['d_rel']), 1)} %) · {y['antes']} semanas antes, {y['despues']} de {RA.SEMANAS_INTERV} después"
                   f" · flota {num(y['flota_a'], 2)} → {num(y['flota_d'], 2)}")
        print(f"  Intervención {y['unidad']} {fd} ({y['motivo']}): {txt}")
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
    CG.publicar(nuevo, datos, ctx, r["html"], P, llave_salida)
    nuevo["info"] = dict(antes)
    nuevo["info"]["generado"] = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime("%d/%m/%Y %H:%M")
    info_ralenti(nuevo["info"], r)
    with open(ruta + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(nuevo, fh, ensure_ascii=False)
    os.replace(ruta + ".tmp", ruta)
    print("\ndatos.json actualizado (Combustible con la pestaña Ralentí semanal). Falta commit y push para que el sitio lo muestre.")


if __name__ == "__main__":
    main()
