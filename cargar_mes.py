# -*- coding: utf-8 -*-
"""Carga un mes en LYSI Reportes desde la línea de comandos, igual que la pantalla de Administración.

  python3 cargar_mes.py 2026-10 <carpeta_con_los_archivos>            -> calcula y muestra el control. NO publica.
  python3 cargar_mes.py 2026-10 <carpeta_con_los_archivos> --publicar -> además reescribe datos.json.

Se abre con LYSI_LLAVE_COMB (ruta de la llave de carga, para la tarea programada) o con LYSI_ADMIN (contraseña de
administración; con --llave-salida <ruta> guarda la llave vigente). Ninguna de las dos se escribe en el repositorio.
Los archivos se reconocen por el nombre: ReporteConsumos, KmRecorridos/Filarus, Informe de combustible, Resumen.
Después de --publicar hay que hacer commit y push de datos.json para que el sitio se actualice."""
import os
import sys
import json
import base64
import datetime

from motor import portal as P, carga as CG
from regenerar import armar, info_ralenti

AQUI = os.path.dirname(os.path.abspath(__file__))
TIPOS = ["cargas", "filarus", "malla", "resumen"]


def clasificar(nombre):
    n = nombre.lower()
    if "consumo" in n and "informe" not in n:
        return "cargas"
    if "km" in n or "filarus" in n:
        return "filarus"
    if "informe" in n or "combustible" in n or "malla" in n:
        return "malla"
    if "resumen" in n or "rendimiento" in n:
        return "resumen"
    return None


def main():
    argv = sys.argv[1:]
    args = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--llave-salida")]
    publicar = "--publicar" in sys.argv
    if len(args) != 2 or len(args[0]) != 7 or args[0][4] != "-":
        sys.exit(__doc__)
    mes, carpeta = args
    llave_salida = CG.opcion_llave_salida(sys.argv)
    ruta = os.path.join(AQUI, "datos.json")
    datos = json.load(open(ruta, encoding="utf-8"))
    ctx = CG.abrir(datos, P)
    adm = ctx["base"]
    adm.setdefault("fuentes", {}); adm.setdefault("ajustes", {})

    nuevos, sin = {}, []
    for f in sorted(os.listdir(carpeta)):
        if not f.lower().endswith((".xlsx", ".xls")) or f.startswith("~$"):
            continue
        t = clasificar(f)
        if t is None or t in nuevos:
            sin.append(f)
            continue
        nuevos[t] = {"n": f, "b": base64.b64encode(open(os.path.join(carpeta, f), "rb").read()).decode()}
    print(f"Mes {mes}. Archivos reconocidos:")
    for t in TIPOS:
        print(f"  {t:8s} {nuevos[t]['n'] if t in nuevos else '— FALTA —'}")
    if sin:
        print("  No reconocidos o repetidos (no se usan):", ", ".join(sin))
    if not nuevos:
        sys.exit("No hay archivos para cargar.")
    adm["fuentes"].setdefault(mes, {}).update(nuevos)

    r = armar(adm)

    print("\nCONTROL")
    for e in r["errores"]:
        print("  ERROR:", e)
    for p in r["pendientes"]:
        print("  Pendiente:", p)
    for m in r["meses"]:
        if m.get("importado"):
            print(f"  {m['nombre']}: {m['km']:,.0f} km · {m['gasoil']:,.2f} L · coef {m['coef']:.2f} · importado de un reporte ({m['metodo']})")
            continue
        print(f"  {m['nombre']}: {m['km']:,.0f} km · {m['gasoil']:,.2f} L · coef {m['coef']:.2f} · {m['operativas']} de {m['totales']} operativas · "
              f"{m['criticas']} crít. / {m['atencion']} atenc. / {m['normales']} norm. / {m['coef_bajo']} bajo / {len(m['investigar'])} invest. · "
              f"YPF {'cierra' if m['cierra_ypf'] else 'NO CIERRA'} · km: {m['fuente_odo']} odómetro, {m['fuente_filarus']} Filarus"
              + ("" if m["malla_anterior"] else " · sin malla del mes anterior"))
        if m["id"] == mes:
            for x in m["investigar"]:
                print(f"      a investigar {x['unidad']}: {x['motivo']}" + (" [decisión registrada]" if x["manual"] else ""))
    if r["errores"] or not r["html"]:
        sys.exit("\nNo se publica: hay errores o no hay ningún mes calculable.")
    if mes not in [m["id"] for m in r["meses"]]:
        print(f"\nAVISO: {mes} quedó cargado pero todavía no se puede calcular (ver pendientes).")
    if not publicar:
        print("\nSolo control: no se modificó nada. Para publicar, repetir con --publicar.")
        return
    nuevo = dict(datos)
    nuevo["cajas"] = dict(datos.get("cajas", {}))
    CG.publicar(nuevo, datos, ctx, r["html"], P, llave_salida)
    nuevo["info"] = {"meses": [m["nombre"] for m in r["meses"]], "ids": [m["id"] for m in r["meses"] if not m.get("importado")],
                     "generado": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime("%d/%m/%Y %H:%M"),
                     "reglas": r["reglas"]}
    info_ralenti(nuevo["info"], r)
    for k in ("gastos", "gastos_fecha", "gastos_orig", "velocidades"):
        if (datos.get("info") or {}).get(k):
            nuevo["info"][k] = datos["info"][k]
    # se escribe aparte y se reemplaza de una: si algo se corta, datos.json no queda a medias
    with open(ruta + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(nuevo, fh, ensure_ascii=False)
    os.replace(ruta + ".tmp", ruta)
    print("\ndatos.json actualizado. Falta commit y push para que el sitio lo muestre.")


if __name__ == "__main__":
    main()
