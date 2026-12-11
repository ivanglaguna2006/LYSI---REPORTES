# -*- coding: utf-8 -*-
"""Uso de gomería desde la consola: el mismo cálculo que corre la herramienta de la app.

  python3 control_gomeria.py <planilla_neumaticos.xlsx> [servicios_gomeria.xlsx ...]           -> imprime el resumen (texto)
  python3 control_gomeria.py <planilla.xlsx> [servicios.xlsx] --html x.html                    -> además guarda la pantalla (sin estilos)

No publica nada ni toca datos.json. Requisitos: openpyxl."""
import sys
from motor import gomeria


def main():
    args, i = [], 1
    while i < len(sys.argv):
        if sys.argv[i].startswith("--"):
            i += 2
            continue
        args.append(sys.argv[i])
        i += 1
    if not args:
        sys.exit(__doc__)
    R = gomeria.procesar(args)
    for a in R.get("avisos", []):
        print("AVISO:", a)
    for e in R.get("errores", []):
        print("ERROR:", e)
    if R.get("errores"):
        sys.exit(1)
    print(R["texto"])
    if "--html" in sys.argv:
        out = sys.argv[sys.argv.index("--html") + 1]
        open(out, "w", encoding="utf-8").write(R["html"])
        print("\nHTML:", out)


if __name__ == "__main__":
    main()
