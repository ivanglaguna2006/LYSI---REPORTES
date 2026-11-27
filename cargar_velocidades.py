# -*- coding: utf-8 -*-
"""Carga una semana (o historia) del Informe de velocidades en LYSI Reportes desde la línea de comandos.

  python3 cargar_velocidades.py <DetInfracciones.xlsx> --semana AAAA-MM-DD            -> control. NO publica.
  python3 cargar_velocidades.py <DetInfracciones.xlsx> --semana AAAA-MM-DD --publicar -> además reescribe datos.json.
  python3 cargar_velocidades.py <archivo.xlsx> [<otro.xlsx> ...] [--publicar]         -> historia: se reparte por semana.

--semana es el lunes de la semana pedida; con él, un evento fuera de esa semana corta la carga (es lo que usa
la carga automática de los lunes). Los eventos ya cargados se descartan; lo que había no se pisa.
Contraseñas, solo por variables de entorno (nunca se escriben en el repositorio):
  LYSI_ADMIN        contraseña de administración (obligatoria)
  LYSI_VELOCIDADES  contraseña del Informe de velocidades. Solo la primera vez o para cambiarla.
Necesita mails habilitados con permiso velocidades_control (y velocidades_descargos para Descargos) y la
conexión al repositorio privado de las acciones. Después de --publicar: commit y push de datos.json."""
import datetime
import json
import os
import sys

from motor import portal as P, velocidades as V

AQUI = os.path.dirname(os.path.abspath(__file__))


def main():
    argv = sys.argv[1:]
    semana, archivos, publicar = None, [], "--publicar" in argv
    it = iter(argv)
    for a in it:
        if a == "--semana":
            semana = next(it, None)
        elif not a.startswith("--"):
            archivos.append(a)
    if not archivos or any(not os.path.isfile(a) for a in archivos):
        sys.exit(__doc__)
    if semana:
        try:
            d = datetime.date.fromisoformat(semana)
        except ValueError:
            sys.exit("--semana tiene que ser el lunes en formato AAAA-MM-DD.")
        if d.weekday() != 0:
            sys.exit("--semana tiene que ser un lunes (%s es %s)." % (semana, ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"][d.weekday()]))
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

    base = V.abrir_base(datos, adm, P)
    antes = sum(len(s["eventos"]) for s in base["semanas"].values())
    print("Publicado hasta ahora: %d eventos en %d semanas." % (antes, len(base["semanas"])))
    ok_total, total_nuevos = True, 0
    for ruta_x in archivos:
        print("=" * 100)
        print("Archivo:", os.path.basename(ruta_x))
        try:
            eventos, problemas = V.leer(ruta_x)
        except V.ErrorVelocidades as e:
            print("No se carga:", e)
            ok_total = False
            continue
        res = V.controlar(eventos, base, semana, problemas)
        for linea in V.texto_control(res):
            print(linea)
        if not res["ok"] or res["confirmar"]:
            ok_total = False
            continue
        V.incorporar(base, res["nuevos"], os.path.basename(ruta_x))
        total_nuevos += len(res["nuevos"])
        for sem in res["por_semana"]:
            for linea in V.texto_semana(V.armar_semana(base, sem, {}, (adm.get(V.CAJA) or {}).get("parametros"))):
                print(linea)
    print("=" * 100)
    if not ok_total:
        sys.exit("No se publica: hay archivos con errores o que necesitan confirmación (ver arriba).")
    if not total_nuevos:
        sys.exit("Nada nuevo para publicar: todos los eventos ya estaban cargados.")
    if not publicar:
        print("Solo control: no se modificó nada. Para publicar, repetir con --publicar.")
        return
    cv = os.environ.get("LYSI_VELOCIDADES") or (adm.get("claves") or {}).get(V.CAJA)
    if not cv:
        sys.exit("Falta definir la contraseña del Informe de velocidades: pasala en la variable de entorno LYSI_VELOCIDADES.")
    if cv == clave or cv in [v for k, v in (adm.get("claves") or {}).items() if k != V.CAJA]:
        sys.exit("La contraseña del Informe de velocidades tiene que ser distinta de las demás.")
    if os.environ.get("LYSI_VELOCIDADES"):
        ok, _, motivo = P.fuerza(cv)
        if not ok:
            sys.exit("No se publica: la contraseña nueva es débil (%s). Usá una frase de 5 o 6 palabras." % motivo)
    adm.setdefault("claves", {})[V.CAJA] = cv
    generado = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime("%d/%m/%Y %H:%M")
    nuevo = dict(datos)
    nuevo["cajas"] = dict(datos.get("cajas", {}))
    nuevo["accesos"] = dict(datos.get("accesos", {}))
    nuevo["info"] = dict(datos.get("info", {}))
    try:
        V.sellar(nuevo, adm, base, P, generado)
    except ValueError as e:
        sys.exit("No se publica: %s." % e)
    nuevo["admin"] = P.cifrar(json.dumps(adm, ensure_ascii=False), clave)
    with open(ruta + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(nuevo, fh, ensure_ascii=False)
    os.replace(ruta + ".tmp", ruta)
    print("datos.json actualizado: %d eventos nuevos (%d en total, %d semanas). Falta commit y push para que el sitio lo muestre."
          % (total_nuevos, antes + total_nuevos, len(base["semanas"])))


if __name__ == "__main__":
    main()
