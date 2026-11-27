#!/usr/bin/env python3
"""Informe de velocidades desde la consola, sin publicar nada.

  python3 control_velocidades.py <DetInfracciones.xlsx> [--semana AAAA-MM-DD] [<otro.xlsx> ...]

Lee uno o más exports de Detalle de Infracciones de Filarus, corre los controles de carga y muestra el
informe de cada semana. Con --semana (el lunes) se exige que todo el archivo caiga en esa semana: es lo
que usa la carga de los lunes. Sin --semana el archivo se reparte por semana (para cargar historia).
Varios archivos se suman en orden, como si se cargaran uno detrás del otro.
"""
import os
import sys

from motor import velocidades as V


def main(argv):
    args, semana = [], None
    it = iter(argv[1:])
    for a in it:
        if a == "--semana":
            semana = next(it, None)
        else:
            args.append(a)
    if not args:
        print(__doc__.strip())
        return 2
    base = V.base_vacia()
    rc = 0
    for ruta in args:
        print("=" * 100)
        print("Archivo:", os.path.basename(ruta))
        try:
            eventos, problemas = V.leer(ruta)
        except V.ErrorVelocidades as e:
            print("No se carga:", e)
            rc = 1
            continue
        res = V.controlar(eventos, base, semana, problemas)
        for linea in V.texto_control(res):
            print(linea)
        if not res["ok"]:
            rc = 1
            continue
        V.incorporar(base, res["nuevos"], os.path.basename(ruta))
        for sem in res["por_semana"]:
            for linea in V.texto_semana(V.armar_semana(base, sem)):
                print(linea)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv))
