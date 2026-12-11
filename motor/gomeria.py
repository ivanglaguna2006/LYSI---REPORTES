# -*- coding: utf-8 -*-
"""Uso de gomería (herramienta de la hoja «Taller y mantenimiento»).

Corre en el navegador (Pyodide) y desde la consola con `control_gomeria.py`. No guarda nada: la persona sube los Excel y
el resultado se abre como un reporte con pestañas.

Fuentes (se reconocen por los encabezados de cada hoja, no por el nombre del archivo):
- Planilla de neumáticos del taller (`UBICACION_DE_NEUMATICOS_….xlsx`):
  · hoja de movimientos de gomería: FECHA, CANTIDAD, MOVIMIENTO (o TRABAJO REALIZADO), INTERNO, PATENTE, N° ORDEN.
    La columna sin título que sigue a N° ORDEN trae «ANULADA» en las órdenes anuladas: no se cuentan.
  · BASE DE DATOS: INTERNO, PATENTE, MARCA, N° INTERNO ANTERIOR (para pasar internos viejos al actual).
  · HISTORIA: una fila por cubierta (Estado, FUEGO, MEDIDA, MARCA, INTERNO, Fecha de montaje, L/T).
- Servicios de gomería facturados (`movimiento gomeria DEL PARQUE.xlsx`), opcional: N° DE REMITO, Nº ORDEN, FECHA,
  TRABAJO REALIZADO, CANTIDAD, VALOR UNITARIO, TOTAL, DOMINIO, INTERNO. Da el gasto y el control de órdenes. La gomería
  sale del nombre de la hoja («SERVICIO GOMERIA ESCURRA» → Escurra).
Si hay más de una hoja de movimientos (el archivo de servicios trae también una), se usa la que llega a la fecha más
reciente y se avisa.

Reglas:
- Visita = una unidad en un día (si ese día tuvo dos órdenes, cuentan como una visita).
- Volvió a gomería = visita a menos de DIAS_VUELTA días de la visita anterior de la misma unidad.
- Internos: «Tk 204», «T 025», «C 002», «PRIII-05». En los servicios a veces viene solo el número (204): se busca entre
  Tk y Tr (las T y C siempre llevan la letra); si no hay uno solo, la línea queda «sin identificar». Primero se busca por
  dominio (patente) si lo tiene.
- No se corrige ni se inventa ningún dato: lo que no se puede leer queda en los avisos."""
import re
import json
import html
import datetime
import unicodedata
from collections import defaultdict, Counter

VERSION = "1.0"
DIAS_VUELTA = 30
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MESES_L = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
NB = "&#160;"

# Tipos de trabajo (orden de las columnas)
TIPOS = ["Desarme y arme", "Rotación", "Reparación", "Parche", "Durol", "Entalonado", "Balanceo", "Picos y válvulas",
         "Servicio en ruta / taller", "Reajuste", "Otros"]
ARREGLOS = {"Reparación", "Parche", "Durol", "Entalonado"}  # trabajos sobre una cubierta dañada


def tipo_trabajo(t):
    s = _norm(re.sub(r"\(.*?\)", " ", str(t or "")))
    if not s or s in ("-", "ANULADA"):
        return None
    if re.search(r"DESAR|DEASR|\bARME", s):
        return "Desarme y arme"
    if "ROTA" in s:
        return "Rotación"
    if "BALAN" in s:
        return "Balanceo"
    if "PARCHE" in s:
        return "Parche"
    if "DUROL" in s or "DUROZ" in s:
        return "Durol"
    if "ENTAL" in s or "ENTAC" in s or "TALONAD" in s:
        return "Entalonado"
    if "REPARA" in s:
        return "Reparación"
    if re.search(r"PICO|VALV|VIGIA|ALARG|OVULO|YACC", s):
        return "Picos y válvulas"
    if re.search(r"SERVIC|SERVICO|SERVIO", s):
        return "Servicio en ruta / taller"
    if re.search(r"APRET|AJUST", s):
        return "Reajuste"
    return "Otros"


# ───────────────────────── utilidades ─────────────────────────

def _norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().upper()


def _fecha(v):
    if isinstance(v, datetime.datetime):
        return v.date()
    if isinstance(v, datetime.date):
        return v
    if isinstance(v, str):
        m = re.match(r"\s*(\d{1,2})[/.-]+(\d{1,2})[/.-]+(\d{2,4})", v)
        if m:
            d, mm, a = int(m.group(1)), int(m.group(2)), int(m.group(3))
            a += 2000 if a < 100 else 0
            try:
                return datetime.date(a, mm, d)
            except ValueError:
                return None
    return None


def _num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        s = v.strip().replace("$", "").replace(" ", "")
        if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", s):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", ".")
        try:
            return float(s)
        except ValueError:
            return None
    return None


def _patente(v):
    s = re.sub(r"[^A-Z0-9]", "", _norm(v or ""))
    return s if re.fullmatch(r"[A-Z]{2}\d{3}[A-Z]{2}|[A-Z]{3}\d{3}", s) else ""


def _orden(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return int(v)
    if isinstance(v, str) and re.fullmatch(r"\s*\d+\s*", v):
        return int(v)
    return None


def e(s):
    return html.escape("" if s is None else str(s))


def n(v, dec=0):
    if v is None:
        return "—"
    s = f"{v:,.{dec}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", NB).replace("-", "−")


def pesos(v):
    return "—" if v is None else "$" + NB + n(v)


def ftxt(d):
    return d.strftime("%d/%m/%Y") if d else "—"


def mes_id(d):
    return f"{d.year}-{d.month:02d}"


def mes_txt(mid, largo=False):
    a, m = mid.split("-")
    return (MESES_L if largo else MESES)[int(m) - 1] + (" " if largo else " ") + (a if largo else a[2:])


# ───────────────────────── internos ─────────────────────────

PREF = {"T": "T", "TK": "Tk", "TQ": "Tk", "TR": "Tr", "C": "C", "PRIII": "PRIII", "PR": "PRIII", "PRII": "PRIII"}


def clave_interno(v):
    """('Tk', 204) a partir de 'Tk 204', 'TK204', 'T 025', 'C002', 'PRIII - 05'. Solo número: (None, 204)."""
    if v is None:
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return (None, int(v))
    s = _norm(v)
    m = re.match(r"^(PRIII|PRII|PR|TK|TQ|TR|T|C)\s*[-.]?\s*0*(\d{1,4})(?!\d)", s)
    if m:
        return (PREF[m.group(1)], int(m.group(2)))
    m = re.match(r"^0*(\d{1,4})(?!\d)", s)
    if m:
        return (None, int(m.group(1)))
    return None


def tipo_unidad(pref):
    return {"T": "Tractor", "Tr": "Tractor", "Tk": "Tanque", "C": "Tanque", "PRIII": "Otro"}.get(pref, "Otro")


class Flota:
    """Internos de la BASE DE DATOS: nombre visible, patente, marca/modelo, internos anteriores."""

    def __init__(self):
        self.u = {}          # clave -> {nombre, patente, marca, tipo}
        self.por_pat = {}    # patente -> clave
        self.viejo = {}      # clave anterior -> clave actual

    def agregar(self, interno, patente, marca, anterior=None):
        k = clave_interno(interno)
        if not k or k[0] is None:
            return
        nombre = f"{k[0]}-{k[1]:02d}" if k[0] == "PRIII" else f"{k[0]} {k[1]:03d}"
        pat = _patente(patente)
        self.u[k] = {"clave": k, "nombre": nombre, "patente": pat, "marca": re.sub(r"\s+", " ", str(marca or "")).strip(),
                     "tipo": tipo_unidad(k[0])}
        if pat:
            self.por_pat[pat] = k
        ka = clave_interno(anterior)
        if ka and ka[0]:
            self.viejo[ka] = k

    def resolver(self, interno, patente=None):
        """Devuelve la clave de la unidad o None. Agrega una unidad nueva si el interno tiene letra y no está en la base."""
        pat = _patente(patente) or _patente(interno)
        if pat and pat in self.por_pat:
            return self.por_pat[pat]
        k = clave_interno(interno)
        if not k:
            return None
        if k[0] is None:
            cand = [c for c in self.u if c[1] == k[1] and c[0] in ("Tk", "Tr")]
            if len(cand) == 1:
                return cand[0]
            return None
        k = self.viejo.get(k, k)
        if k not in self.u:
            nombre = f"{k[0]}-{k[1]:02d}" if k[0] == "PRIII" else f"{k[0]} {k[1]:03d}"
            self.u[k] = {"clave": k, "nombre": nombre, "patente": pat, "marca": "", "tipo": tipo_unidad(k[0]), "fuera_base": True}
        return k

    def nombre(self, k):
        x = self.u.get(k)
        return x["nombre"] if x else "Sin identificar"

    def etiqueta(self, k):
        x = self.u.get(k)
        if not x:
            return "Sin identificar"
        return x["nombre"] + (f" · {x['patente']}" if x["patente"] else "")


# ───────────────────────── lectura ─────────────────────────

def _encabezado(ws, max_filas=4):
    """Busca la fila de encabezados en las primeras filas: devuelve (n° de fila, {nombre normalizado: columna})."""
    for i, fila in enumerate(ws.iter_rows(min_row=1, max_row=max_filas, values_only=True), start=1):
        cols = {}
        for j, v in enumerate(fila):
            if isinstance(v, str) and v.strip():
                cols.setdefault(_norm(v), j)
        if len(cols) >= 3:
            return i, cols
    return None, {}


def _col(cols, *nombres):
    for nm in nombres:
        nm = _norm(nm)
        for k, j in cols.items():
            if k == nm or k.startswith(nm):
                return j
    return None


def _clasificar(cols):
    tiene = lambda *a: _col(cols, *a) is not None
    if tiene("N° DE REMITO", "Nº DE REMITO", "N DE REMITO", "NO DE REMITO") and tiene("TOTAL") and tiene("INTERNO"):
        return "servicios"
    if tiene("FECHA") and tiene("INTERNO") and tiene("MOVIMIENTO", "TRABAJO REALIZADO") and tiene("N° ORDEN", "NUM. DE ORDEN", "Nº ORDEN", "N ORDEN"):
        return "movimientos"
    if tiene("FUEGO") and tiene("ESTADO") and tiene("INTERNO"):
        return "historia"
    if tiene("INTERNO") and tiene("PATENTE") and tiene("MARCA") and len(cols) <= 6:
        return "base"
    if tiene("INTERNO") and tiene("CUBIERTAS"):
        return "posiciones"
    if any("BAJA" in k for k in cols) or tiene("DESCARTES"):
        return "bajas"
    return None


VERDE = {"FF92D050", "FF00B050", "FF00FF00", "FFC6EFCE", "FFA9D08E"}  # verdes de Excel: «puesta»


def _es_verde(celda):
    try:
        f = celda.fill
    except Exception:
        return False
    if f is None or f.fill_type != "solid":
        return False
    c = f.fgColor
    if c is not None and c.type == "rgb" and str(c.rgb).upper() in VERDE:
        return True
    return bool(c is not None and c.type == "theme" and c.theme == 9)  # verde del tema de Office


def fuego(v):
    """Número de fuego normalizado para cruzar hojas: '0006644', 6644 y '6644 ' → '6644'. Textos sueltos quedan en mayúsculas."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).strip().upper()
    if s in ("", "-", "--", "UNIDAD", "SERIE", "Nº CUBIERTA", "N° CUBIERTA"):
        return None
    m = re.fullmatch(r"0*(\d{3,})", s)
    return m.group(1) if m else s


def leer(rutas, nombres=None, avisos=None):
    """Lee todas las hojas reconocibles de los archivos subidos."""
    import openpyxl
    avisos = avisos if avisos is not None else []
    H = {"movimientos": [], "servicios": [], "historia": [], "base": [], "posiciones": [], "bajas": []}
    for i, ruta in enumerate(rutas):
        nom = (nombres or [None] * len(rutas))[i] or ruta.rsplit("/", 1)[-1]
        wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
        for ws in wb.worksheets:
            fila, cols = _encabezado(ws)
            tipo = _clasificar(cols) if fila else None
            if not tipo:
                continue
            if tipo == "posiciones":
                # se leen las celdas con su color: verde = cubierta puesta
                cab = next(ws.iter_rows(min_row=fila, max_row=fila, values_only=True))
                grupos = {j: {"DELANTERAS": "Delanteras", "EJE MOTRIZ": "Eje motriz", "BALANCIN": "Balancín", "AUXILIO": "Auxilio"}.get(
                    re.sub(r"^CUBIERTAS (DEL? )?", "", _norm(v)), v.strip().capitalize()) for j, v in enumerate(cab) if isinstance(v, str) and v.strip() and j > 0
                    and "FECHA" not in _norm(v)}
                filas, vacias = [], 0
                for row in ws.iter_rows(min_row=fila + 1, max_col=max(40, len(cab))):
                    a = row[0].value if row else None
                    celdas = [(j, c.value, _es_verde(c)) for j, c in enumerate(row) if j > 0 and c.value not in (None, "")]
                    if a in (None, "") and not celdas:
                        vacias += 1
                        if vacias > 200:
                            break
                        continue
                    vacias = 0
                    if isinstance(a, str) and clave_interno(a) and clave_interno(a)[0]:
                        filas.append((a.strip(), celdas))
                H[tipo].append({"archivo": nom, "hoja": ws.title, "cols": cols, "grupos": grupos, "filas": filas})
                continue
            filas, vacias = [], 0
            for r in ws.iter_rows(min_row=1 if tipo == "bajas" else fila + 1, values_only=True):
                if r and any(c not in (None, "") for c in r):
                    filas.append(r)
                    vacias = 0
                else:
                    vacias += 1
                    if vacias > 500:  # hojas con miles de filas vacías con formato
                        break
            H[tipo].append({"archivo": nom, "hoja": ws.title, "cols": cols, "filas": filas})
        wb.close()
    return H


def fechas_raras(fechas, gap=45):
    """Fechas sueltas al final, separadas del resto por más de `gap` días (p. ej. 11/12/2026 tipeado en julio): no se cuentan.
    Solo si son pocas (hasta 2 % de las líneas y no más de 10)."""
    fs = sorted(fechas)
    if len(fs) < 20:
        return set()
    tope = min(10, max(1, len(fs) // 50))
    for k in range(1, tope + 1):
        if (fs[-k] - fs[-k - 1]).days > gap:
            return {d for d in fs[-k:]}
    return set()


def _gomeria_de_hoja(nombre):
    s = _norm(nombre)
    s = re.sub(r"^(SERVICIO(S)? (DE )?)?GOMERIA ?", "", s).strip()
    return s.title() if s else "Gomería"


def armar(H, hoy=None, avisos=None):
    """Arma todo lo que muestra la herramienta. Devuelve el dict A."""
    hoy = hoy or datetime.date.today()
    avisos = avisos if avisos is not None else []
    F = Flota()
    for h in H["base"]:
        c = h["cols"]
        ji, jp, jm, ja = _col(c, "INTERNO"), _col(c, "PATENTE"), _col(c, "MARCA"), _col(c, "N° INTERNO ANTERIOR", "Nº INTERNO ANTERIOR", "INTERNO ANTERIOR")
        for r in h["filas"]:
            g = lambda j: r[j] if j is not None and j < len(r) else None
            F.agregar(g(ji), g(jp), g(jm), g(ja))
    if not F.u:
        avisos.append("No se encontró la hoja BASE DE DATOS (interno, patente, marca): las unidades se identifican solo por lo que dice cada fila.")

    # ── movimientos del taller ──
    movs, fuente_mov = [], None
    if H["movimientos"]:
        def ultima(h):
            j = _col(h["cols"], "FECHA")
            ds = [_fecha(r[j]) for r in h["filas"] if j < len(r)]
            ds = [d for d in ds if d and d <= hoy]
            return (max(ds) if ds else datetime.date.min, len(h["filas"]))
        hs = sorted(H["movimientos"], key=ultima, reverse=True)
        fuente_mov = hs[0]
        for otra in hs[1:]:
            avisos.append(f"Hay otra hoja de movimientos («{otra['hoja']}» de {otra['archivo']}): se usa «{fuente_mov['hoja']}» de "
                          f"{fuente_mov['archivo']}, que llega a la fecha más reciente.")
        c = fuente_mov["cols"]
        jf, jc, jt = _col(c, "FECHA"), _col(c, "CANTIDAD"), _col(c, "MOVIMIENTO", "TRABAJO REALIZADO")
        ji, jp, jo = _col(c, "INTERNO"), _col(c, "PATENTE"), _col(c, "N° ORDEN", "NUM. DE ORDEN", "Nº ORDEN", "N ORDEN")
        jx = jo + 1 if jo is not None else None
        sin_fecha = anuladas = sin_unidad = futuras = 0
        for r in fuente_mov["filas"]:
            g = lambda j: r[j] if j is not None and j < len(r) else None
            texto = g(jt)
            if texto is None:
                continue
            extra = g(jx)
            if (isinstance(extra, str) and "ANULAD" in _norm(extra)) or "ANULAD" in _norm(texto):
                anuladas += 1
                continue
            tt = tipo_trabajo(texto)
            if not tt:
                continue
            d = _fecha(g(jf))
            if not d:
                sin_fecha += 1
                continue
            if d > hoy:
                futuras += 1
                continue
            k = F.resolver(g(ji), g(jp))
            if not k:
                sin_unidad += 1
            cant = _num(g(jc))
            if cant is None:
                m = re.match(r"\s*(\d+)", str(texto))
                cant = float(m.group(1)) if m else 1.0
            nota = extra.strip() if isinstance(extra, str) and extra.strip() else ""
            movs.append({"fecha": d, "cant": cant, "tipo": tt, "texto": str(texto).strip(), "u": k, "orden": _orden(g(jo)),
                         "interno_txt": str(g(ji) or "").strip(), "nota": nota})
        raras = fechas_raras([m["fecha"] for m in movs])
        if raras:
            movs = [m for m in movs if m["fecha"] not in raras]
            avisos.append("Movimientos con fecha suelta, muy posterior al resto (" + ", ".join(ftxt(d) for d in sorted(raras))
                          + "): no se cuentan; parece una fecha mal tipeada.")
        if anuladas:
            avisos.append(f"{anuladas} línea(s) de órdenes anuladas no se cuentan.")
        if sin_fecha:
            avisos.append(f"{sin_fecha} línea(s) de movimientos sin fecha legible no se cuentan.")
        if futuras:
            avisos.append(f"{futuras} línea(s) de movimientos con fecha posterior a hoy no se cuentan (fecha mal cargada).")
        if sin_unidad:
            avisos.append(f"{sin_unidad} línea(s) de movimientos con un interno que no se pudo identificar: cuentan en los totales y figuran como «Sin identificar».")

    # ── servicios facturados por la gomería ──
    serv = []
    unidad_ot = {}
    for m in movs:
        if m["orden"] is not None and m["u"]:
            unidad_ot.setdefault(m["orden"], m["u"])
    for h in H["movimientos"]:  # las otras hojas de órdenes también sirven para saber de qué unidad es cada orden
        c = h["cols"]
        ji, jp, jo = _col(c, "INTERNO"), _col(c, "PATENTE"), _col(c, "N° ORDEN", "NUM. DE ORDEN", "Nº ORDEN", "N ORDEN")
        for r in h["filas"]:
            g = lambda j: r[j] if j is not None and j < len(r) else None
            o = _orden(g(jo))
            if o is not None and o not in unidad_ot:
                k = F.resolver(g(ji), g(jp))
                if k:
                    unidad_ot[o] = k
    for h in H["servicios"]:
        hoja = []
        c = h["cols"]
        gom = _gomeria_de_hoja(h["hoja"])
        jr, jo, jf = _col(c, "N° DE REMITO", "Nº DE REMITO", "N DE REMITO", "NO DE REMITO"), _col(c, "Nº ORDEN", "N° ORDEN", "N ORDEN"), _col(c, "FECHA")
        jt, jc, jv, jtot = _col(c, "TRABAJO REALIZADO"), _col(c, "CANTIDAD"), _col(c, "VALOR UNITARIO"), _col(c, "TOTAL")
        jd, ji = _col(c, "DOMINIO"), _col(c, "INTERNO")
        sin_fecha = futuras = sin_imp = sin_unidad = heredadas = 0
        ant = None  # (fecha, remito) de la última línea con fecha: las líneas de abajo sin fecha ni remito son del mismo remito
        for r in h["filas"]:
            g = lambda j: r[j] if j is not None and j < len(r) else None
            texto = g(jt)
            if texto is None:
                continue
            tt = tipo_trabajo(texto) or "Otros"
            d = _fecha(g(jf))
            rem = g(jr)
            if d:
                ant = (d, rem)
            elif rem in (None, "") and ant:
                d, rem = ant
                heredadas += 1
            if not d:
                sin_fecha += 1
                continue
            if d > hoy:
                futuras += 1
                continue
            tot = _num(g(jtot))
            if tot is None:
                sin_imp += 1
            k = F.resolver(g(ji), g(jd)) or unidad_ot.get(_orden(g(jo)))
            if not k:
                sin_unidad += 1
            hoja.append({"fecha": d, "cant": _num(g(jc)) or 0.0, "tipo": tt, "texto": str(texto).strip(), "u": k,
                         "orden": _orden(g(jo)), "remito": rem, "vu": _num(g(jv)), "total": tot, "gomeria": gom,
                         "interno_txt": str(g(ji) or "").strip()})
        nm = f"«{h['hoja'].strip()}»"
        raras = fechas_raras([x["fecha"] for x in hoja])
        if raras:
            hoja = [x for x in hoja if x["fecha"] not in raras]
            avisos.append(f"Servicios {nm}: líneas con fecha suelta, muy posterior al resto (" + ", ".join(ftxt(d) for d in sorted(raras))
                          + "): no se cuentan; parece una fecha mal tipeada.")
        serv += hoja
        if heredadas:
            avisos.append(f"Servicios {nm}: {heredadas} línea(s) sin fecha ni remito se toman como parte del remito de la línea de arriba (misma fecha).")
        if sin_fecha:
            avisos.append(f"Servicios {nm}: {sin_fecha} línea(s) sin fecha no se cuentan.")
        if futuras:
            avisos.append(f"Servicios {nm}: {futuras} línea(s) con fecha posterior a hoy no se cuentan (fecha mal cargada).")
        if sin_imp:
            avisos.append(f"Servicios {nm}: {sin_imp} línea(s) sin importe en TOTAL: cuentan como trabajo pero no suman gasto.")
        if sin_unidad:
            avisos.append(f"Servicios {nm}: {sin_unidad} línea(s) con un interno que no se pudo identificar (vacío, o solo un número que "
                          "coincide con más de una unidad) y sin una orden del taller que diga la unidad: suman al gasto total y figuran como «Sin identificar».")

    # ── cubiertas (HISTORIA) ──
    cub = []
    for h in H["historia"][:1]:
        c = h["cols"]
        je, jfu, jm, jmed, ji, jmo, jlt, jctl = (_col(c, "ESTADO"), _col(c, "FUEGO"), _col(c, "MARCA"), _col(c, "MEDIDA"), _col(c, "INTERNO"),
                                                 _col(c, "FECHA DE MONTAJE"), _col(c, "L/T"), _col(c, "FECHA DE CONTROL"))
        for r in h["filas"]:
            g = lambda j: r[j] if j is not None and j < len(r) else None
            est = _norm(g(je) or "")
            if not est:
                continue
            ki = g(ji)
            k = F.resolver(ki) if ki not in (None, "") else None
            cub.append({"estado": est.title(), "fuego": fuego(g(jfu)), "marca": _norm(g(jm) or "") or "Sin dato", "medida": _norm(g(jmed) or "") or "Sin dato",
                        "u": k, "montaje": _fecha(g(jmo)), "lt": _norm(g(jlt) or "") or "Sin dato", "control": _fecha(g(jctl))})

    UB = ubicacion_y_bajas(H, F, cub, avisos)

    fuera = sorted(x["nombre"] for x in F.u.values() if x.get("fuera_base"))
    if F.por_pat and fuera:
        avisos.append("Internos que no están en la BASE DE DATOS (se muestran tal cual, revisar si están bien escritos): " + ", ".join(fuera) + ".")
    A = {"F": F, "movs": movs, "serv": serv, "cub": cub, "avisos": avisos, "hoy": hoy,
         "fuente_mov": fuente_mov and f"«{fuente_mov['hoja']}» de {fuente_mov['archivo']}",
         "fuentes_serv": [f"«{h['hoja']}» de {h['archivo']}" for h in H["servicios"]],
         "fuente_cub": H["historia"] and f"«{H['historia'][0]['hoja']}» de {H['historia'][0]['archivo']}", "UB": UB}
    calcular(A)
    return A


def ubicacion_y_bajas(H, F, cub, avisos):
    """Tractores / Tanques (verde = puesta) y Bajas, con los cruces para revisar. None si no vinieron esas hojas."""
    if not H["posiciones"] and not H["bajas"]:
        return None
    POS = {}            # unidad -> [(grupo, fuego, verde, texto)]
    puesta = defaultdict(list)   # fuego -> [unidades donde está en verde]
    for h in H["posiciones"]:
        gcols = sorted(h["grupos"])
        for interno, celdas in h["filas"]:
            k = F.resolver(interno)
            if not k:
                continue
            lst = POS.setdefault(k, [])
            for j, v, verde in celdas:
                fg = fuego(v)
                if not fg:
                    continue
                g = ""
                if k[0] in ("T", "Tr"):
                    prev = [c for c in gcols if c <= j]
                    g = h["grupos"][prev[-1]] if prev else ""
                lst.append((g, fg, verde, str(v).strip()))
                if verde and k not in puesta[fg]:
                    puesta[fg].append(k)
    # bajas: un bloque de columnas por fecha (el título de la columna trae la fecha); abajo puede venir «UNIDAD» con la unidad
    BJ = []
    for h in H["bajas"][:1]:
        filas = h["filas"]
        if not filas:
            continue
        cab = filas[0]
        heads = [(j, v) for j, v in enumerate(cab) if isinstance(v, str) and v.strip()]
        for i, (j, v) in enumerate(heads):
            fin = heads[i + 1][0] if i + 1 < len(heads) else max(len(r) for r in filas)
            d = _fecha(re.search(r"\d{1,2}/\d{1,2}/\d{2,4}", v).group(0)) if re.search(r"\d{1,2}/\d{1,2}/\d{2,4}", v) else None
            for r in filas[1:]:
                u = None
                for c in range(j, min(fin, len(r))):
                    x = r[c]
                    if x in (None, ""):
                        continue
                    if isinstance(x, str) and clave_interno(x) and clave_interno(x)[0] and re.fullmatch(r"\s*[A-Za-z]{1,5}\s*-?\s*\d{1,3}\s*", x):
                        u = F.resolver(x)
                        continue
                    fg = fuego(x)
                    if fg:
                        BJ.append({"fecha": d, "fuego": fg, "u": u, "texto": str(x).strip(), "bloque": v.strip()})
    en_baja = {}
    for b in BJ:
        if re.fullmatch(r"\d+", b["fuego"]):
            en_baja.setdefault(b["fuego"], b)
    hist = defaultdict(list)
    for c in cub:
        if c["fuego"]:
            hist[c["fuego"]].append(c)
    R = {"pos": POS, "puesta": puesta, "bajas": BJ, "rev_dos": [], "rev_baja": [], "rev_hist": [], "rev_rodando": []}
    for fg, us in sorted(puesta.items()):
        if len(us) > 1:
            R["rev_dos"].append((fg, us))
        if fg in en_baja:
            R["rev_baja"].append((fg, us, en_baja[fg]))
        hs = hist.get(fg)
        if hs:
            for u in us:
                if not any(c["u"] == u for c in hs):
                    R["rev_hist"].append((fg, u, hs))
    if H["posiciones"]:
        for fg, hs in sorted(hist.items()):
            for c in hs:
                if c["estado"] == "Rodando" and c["u"] and not puesta.get(fg):
                    R["rev_rodando"].append((fg, c))
    return R


# ───────────────────────── cálculo ─────────────────────────

def _visitas(movs):
    """Agrupa movimientos en visitas: una unidad en un día (si ese día tuvo más de una orden, van juntas)."""
    V = {}
    for m in movs:
        key = (m["u"], m["fecha"]) if m["u"] else (None, m["fecha"], m["orden"])
        v = V.get(key)
        if not v:
            v = V[key] = {"u": m["u"], "orden": m["orden"], "ordenes": [], "fecha": m["fecha"], "items": Counter(), "texto": []}
        if m["orden"] is not None and m["orden"] not in v["ordenes"]:
            v["ordenes"].append(m["orden"])
        v["items"][m["tipo"]] += m["cant"]
        v["texto"].append(m["texto"] if m["cant"] in (None, 1) or re.match(r"\s*\d", m["texto"]) else f"{n(m['cant'])} {m['texto']}")
    return sorted(V.values(), key=lambda v: (v["fecha"], v["orden"] or 0))


def _desc_visita(v):
    return ", ".join(f"{n(c)} {t.lower()}" for t, c in sorted(v["items"].items(), key=lambda x: TIPOS.index(x[0])))


def calcular(A):
    movs, serv, F, hoy = A["movs"], A["serv"], A["F"], A["hoy"]
    vis = _visitas(movs)
    A["visitas"] = vis
    meses = sorted({mes_id(m["fecha"]) for m in movs} | {mes_id(s["fecha"]) for s in serv})
    A["meses"] = meses
    A["desde"] = min([m["fecha"] for m in movs], default=None)
    A["hasta"] = max([m["fecha"] for m in movs], default=None)

    # por unidad
    U = defaultdict(lambda: {"vis": [], "items": Counter(), "gasto": 0.0, "gasto_n": 0, "vueltas": [], "montajes": 0, "rodando": Counter()})
    for v in vis:
        U[v["u"]]["vis"].append(v)
        U[v["u"]]["items"].update(v["items"])
    for s in serv:
        if s["total"] is not None:
            U[s["u"]]["gasto"] += s["total"]
            U[s["u"]]["gasto_n"] += 1
    for c in A["cub"]:
        if c["u"] and c["estado"] == "Rodando":
            U[c["u"]]["rodando"][c["marca"]] += 1
            if c["montaje"]:
                U[c["u"]]["montajes"] += 1
    hace90 = (A["hasta"] or hoy) - datetime.timedelta(days=90)
    for k, x in U.items():
        vs = x["vis"]
        for a, b in zip(vs, vs[1:]):
            dd = (b["fecha"] - a["fecha"]).days
            if dd <= DIAS_VUELTA:
                mismo = bool(set(a["items"]) & set(b["items"]) & ARREGLOS)
                x["vueltas"].append({"a": a, "b": b, "dias": dd, "arreglo": mismo})
        x["n90"] = sum(1 for v in vs if v["fecha"] >= hace90)
        x["ult"] = vs[-1]["fecha"] if vs else None
        x["prom"] = ((vs[-1]["fecha"] - vs[0]["fecha"]).days / (len(vs) - 1)) if len(vs) > 1 else None
        x["cubiertas"] = x["items"]["Desarme y arme"]
        x["arreglos"] = sum(x["items"][t] for t in ARREGLOS)
    A["U"] = dict(U)

    # por mes y tipo (cantidades) y visitas por mes
    PM = defaultdict(Counter)
    for m in movs:
        PM[mes_id(m["fecha"])][m["tipo"]] += m["cant"]
    VM = Counter(mes_id(v["fecha"]) for v in vis)
    A["PM"], A["VM"] = PM, VM

    # gasto
    GM = defaultdict(float)
    GT = defaultdict(float)
    GG = defaultdict(lambda: {"total": 0.0, "lineas": 0, "desde": None, "hasta": None, "tipos": defaultdict(float)})
    PU = defaultdict(lambda: defaultdict(list))  # tipo -> mes -> [valor unitario]
    for s in serv:
        if s["total"] is not None:
            GM[mes_id(s["fecha"])] += s["total"]
            GT[s["tipo"]] += s["total"]
            g = GG[s["gomeria"]]
            g["total"] += s["total"]
            g["tipos"][s["tipo"]] += s["total"]
        g = GG[s["gomeria"]]
        g["lineas"] += 1
        g["desde"] = min(g["desde"] or s["fecha"], s["fecha"])
        g["hasta"] = max(g["hasta"] or s["fecha"], s["fecha"])
        if s["vu"] and s["vu"] > 0:
            PU[s["tipo"]][mes_id(s["fecha"])].append(s["vu"])
    A["GM"], A["GT"], A["GG"], A["PU"] = GM, GT, dict(GG), PU
    A["serv_desde"] = min([s["fecha"] for s in serv], default=None)
    A["serv_hasta"] = max([s["fecha"] for s in serv], default=None)

    # control de órdenes: taller vs gomería, en el período que cubren los dos
    C = {"sin_remito": [], "sin_orden_taller": [], "sin_numero": [], "difs": [], "coinciden": 0, "comunes": 0}
    if serv and movs:
        d0 = max(A["serv_desde"], A["desde"])
        d1 = min(A["serv_hasta"], A["hasta"])
        C["desde"], C["hasta"] = d0, d1
        OT = defaultdict(lambda: {"items": Counter(), "fecha": None, "u": None})
        for m in movs:
            if m["orden"] is None:
                continue
            o = OT[m["orden"]]
            o["items"][m["tipo"]] += m["cant"]
            o["fecha"] = min(o["fecha"] or m["fecha"], m["fecha"])
            o["u"] = o["u"] or m["u"]
        OS = defaultdict(lambda: {"items": Counter(), "fecha": None, "u": None, "total": 0.0, "remitos": set(), "gomeria": None})
        for s in serv:
            if s["orden"] is None:
                if d0 <= s["fecha"] <= d1:
                    C["sin_numero"].append(s)
                continue
            o = OS[s["orden"]]
            o["items"][s["tipo"]] += s["cant"]
            o["fecha"] = min(o["fecha"] or s["fecha"], s["fecha"])
            o["u"] = o["u"] or s["u"]
            o["total"] += s["total"] or 0
            o["gomeria"] = s["gomeria"]
            if s["remito"] not in (None, ""):
                o["remitos"].add(str(s["remito"]))
        # margen: lo de los últimos 15 días del período puede no estar facturado todavía
        corte = d1 - datetime.timedelta(days=15)
        for k, o in sorted(OT.items()):
            if k in OS:
                continue
            if o["fecha"] and d0 <= o["fecha"] <= corte:
                C["sin_remito"].append((k, o))
        rango = (min(OT), max(OT)) if OT else None
        for k, o in sorted(OS.items()):
            if k in OT:
                C["comunes"] += 1
                a, b = OT[k]["items"]["Desarme y arme"], o["items"]["Desarme y arme"]
                if a != b:
                    C["difs"].append((k, OT[k], o, a, b))
                else:
                    C["coinciden"] += 1
            elif o["fecha"] and d0 <= o["fecha"] <= d1 and rango and rango[0] <= k <= rango[1] + 50:
                C["sin_orden_taller"].append((k, o))
    A["C"] = C


# ───────────────────────── pantalla ─────────────────────────

def _kpi(valor, rotulo, nota=""):
    return f'<div class="kpi"><div class="kv">{valor}</div><div class="kl">{rotulo}</div>{f"<div class=kn>{nota}</div>" if nota else ""}</div>'


def _tabla(cols, filas):
    th = "".join(f'<th class="{a}">{t}</th>' for t, a in cols)
    trs = []
    for f in filas:
        cls = ""
        if isinstance(f, dict):
            cls, f = f' class="{f["cls"]}"', f["c"]
        trs.append(f"<tr{cls}>" + "".join(f'<td class="{cols[i][1]}">{c}</td>' for i, c in enumerate(f)) + "</tr>")
    return f'<div class="tw"><table><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'


def _barras(etqs, vals, aria, fmt=n, alto=200, color="#1B5E20"):
    """Barras verticales simples, con el valor arriba de cada una."""
    if not vals or not any(vals):
        return ""
    W, Hh, ml, mr, mt, mb = 680, alto, 12, 12, 22, 36
    hi = max(vals) or 1
    k = len(vals)
    paso = (W - ml - mr) / k
    bw = min(46, paso * 0.68)
    out = [f'<line x1="{ml}" x2="{W - mr}" y1="{Hh - mb}" y2="{Hh - mb}" stroke="#c9cec9"/>']
    cada = max(1, k // 12)
    for i, (t, v) in enumerate(zip(etqs, vals)):
        x = ml + paso * i + (paso - bw) / 2
        h = (Hh - mt - mb) * (v / hi) if v else 0
        y = Hh - mb - h
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="2" fill="{color}"><title>{e(t)}: {fmt(v)}</title></rect>')
        if k <= 18 or i % cada == 0:
            out.append(f'<text x="{x + bw / 2:.1f}" y="{y - 5:.1f}" text-anchor="middle" class="dl" style="font-size:11.5px">{fmt(v) if k <= 18 else ""}</text>')
        if k <= 18 or i % cada == 0 or i == k - 1:
            t1, _, t2 = str(t).partition(" ")
            out.append(f'<text x="{x + bw / 2:.1f}" y="{Hh - 16}" text-anchor="middle" class="ax">{e(t1)}</text>')
            if t2 and (i == 0 or t1 == "ene"):
                out.append(f'<text x="{x + bw / 2:.1f}" y="{Hh - 2}" text-anchor="middle" class="ax">{e("20" + t2 if len(t2) == 2 else t2)}</text>')
    return f'<svg class="chart" viewBox="0 0 {W} {Hh}" role="img" aria-label="{e(aria)}" style="max-width:820px">{"".join(out)}</svg>'


def _ap(pid, titulo, bajada, secciones):
    nav = "".join(f'<a href="#{pid}-{sid}">{t}</a>' for sid, t, _ in secciones) if len(secciones) > 1 else ""
    cuerpo = "".join(f'<section id="{pid}-{sid}"><h2>{t}</h2>{h}</section>' for sid, t, h in secciones)
    return (f'<article class="apartado" id="{pid}" data-ap="{pid}" hidden><header class="aph"><h1>{titulo}</h1><p>{bajada}</p></header>'
            + (f'<nav class="subnav" aria-label="Secciones de {e(titulo)}">{nav}</nav>' if nav else "") + cuerpo + "</article>")


def _u(A, k, con_marca=False):
    F = A["F"]
    x = F.u.get(k)
    if not x:
        return "<i>Sin identificar</i>"
    s = f"<b>{e(x['nombre'])}</b>" + (f' <span class="sm">{e(x["patente"])}</span>' if x["patente"] else "")
    if con_marca and x.get("marca"):
        s += f' <span class="sm">· {e(x["marca"])}</span>'
    return s


def _posiciones(A, k):
    """Las cubiertas de la unidad según Tractores / Tanques: en verde (puestas) resaltadas."""
    UB = A.get("UB")
    if not UB or k not in UB["pos"]:
        return ""
    grupos = []
    for g, fg, verde, txt in UB["pos"][k]:
        if not grupos or grupos[-1][0] != g:
            grupos.append((g, []))
        grupos[-1][1].append(f'<b style="color:#1B5E20">{e(txt)}</b>' if verde else f'<span class="sm">{e(txt)}</span>')
    puestas = sum(1 for x in UB["pos"][k] if x[2])
    cuerpo = " · ".join((f"{e(g)}: " if g else "") + ", ".join(c) for g, c in grupos)
    return (f'<p class="nota">Ubicación (Tractores / Tanques): {puestas} puesta{"s" if puestas != 1 else ""} en verde de {len(UB["pos"][k])} anotadas. '
            f'{cuerpo}</p>')


def _vis_txt(v):
    ots = v.get("ordenes") or []
    return f"{ftxt(v['fecha'])}" + (f" · OT {' y '.join(str(o) for o in ots)}" if ots else "") + f": {e(_desc_visita(v))}"


def render_html(A, nombres):
    F, U = A["F"], A["U"]
    hay_serv, hay_cub = bool(A["serv"]), bool(A["cub"])
    tabs = [("gm-resumen", "Resumen"), ("gm-unidades", "Por unidad"), ("gm-vueltas", "Volvieron a gomería"), ("gm-trabajos", "Por tipo de trabajo")]
    if hay_serv:
        tabs += [("gm-costos", "Gasto y gomerías"), ("gm-control", "Control de órdenes")]
    if hay_cub:
        tabs.append(("gm-cubiertas", "Cubiertas"))
    UB = A.get("UB")
    if UB:
        tabs.append(("gm-ubicacion", "Ubicación y bajas"))
    botones = "".join(f'<button type="button" data-ir="{i}">{e(nm)}</button>' for i, nm in tabs)
    P = []
    per = f"{ftxt(A['desde'])} al {ftxt(A['hasta'])}" if A["desde"] else "sin movimientos"
    unidades = [k for k in U if k]
    con_v = sorted([k for k in unidades if U[k]["vueltas"]], key=lambda k: (-len(U[k]["vueltas"]), F.nombre(k)))
    vis = A["visitas"]
    cubs = sum(m["cant"] for m in A["movs"] if m["tipo"] == "Desarme y arme")
    gasto = sum(s["total"] or 0 for s in A["serv"])

    # ── Resumen ──
    av = "".join(f'<p class="aviso">{e(a)}</p>' for a in A["avisos"])
    kp = (_kpi(n(len(vis)), "Visitas a gomería", "una unidad en un día") + _kpi(n(cubs), "Cubiertas desarmadas y armadas")
          + _kpi(n(len(unidades)), "Unidades atendidas") + _kpi(n(len(con_v)), "Unidades que volvieron", f"a menos de {DIAS_VUELTA} días"))
    if hay_serv:
        kp += _kpi(pesos(gasto), "Gasto en gomería", f"{ftxt(A['serv_desde'])} al {ftxt(A['serv_hasta'])}")
    meses = [m for m in A["meses"] if A["VM"].get(m)]
    top = sorted(unidades, key=lambda k: (-len(U[k]["vis"]), -U[k]["cubiertas"]))[:10]
    filas = [[str(i + 1), _u(A, k), e(F.u[k]["tipo"]), n(len(U[k]["vis"])), n(U[k]["cubiertas"]), n(U[k]["arreglos"]), n(len(U[k]["vueltas"])),
              ftxt(U[k]["ult"])] for i, k in enumerate(top)]
    prom_mes = len(vis) / len(meses) if meses else 0
    lead = (f"Del {per} hubo {n(len(vis))} visitas a gomería ({n(prom_mes, 0)} por mes en promedio) en {n(len(unidades))} unidades. "
            f"{n(len(con_v))} unidades volvieron a gomería a menos de {DIAS_VUELTA} días de la visita anterior.") if vis else "No hay movimientos para mostrar."
    sec = [("res", "Resumen", f'<p class="lead">{lead}</p><div class="kpis">{kp}</div>'),
           ("mes", "Visitas por mes", _barras([mes_txt(m) for m in meses], [A["VM"][m] for m in meses], "Visitas a gomería por mes")),
           ("top", "Las 10 unidades que más fueron a gomería",
            _tabla([("#", "r"), ("Unidad", "l"), ("Tipo", "l"), ("Visitas", "r"), ("Cubiertas desarme y arme", "r"), ("Arreglos", "r"),
                    (f"Volvió (&lt;{DIAS_VUELTA} días)", "r"), ("Última visita", "l")], filas)
            + '<p class="nota">Arreglos = reparaciones, parches, durol y entalonados: trabajos sobre una cubierta dañada.</p>')]
    if A["avisos"]:
        sec.append(("avisos", f"Notas sobre los datos · {len(A['avisos'])}", '<p class="nota">Lo que la herramienta no pudo leer o tomó de una forma '
                    'particular. No cambia nada de las planillas: si algo está mal cargado, se corrige en el Excel y se vuelve a procesar.</p>' + av))
    fuentes = [f"Movimientos: {A['fuente_mov']}" if A["fuente_mov"] else "Sin hoja de movimientos"]
    if A["fuentes_serv"]:
        fuentes.append("Servicios facturados: " + ", ".join(A["fuentes_serv"]))
    if A["fuente_cub"]:
        fuentes.append(f"Cubiertas: {A['fuente_cub']}")
    P.append(_ap("gm-resumen", "Uso de gomería", e(f"{per} · " + " · ".join(fuentes) + f". Reglas v{VERSION}."), sec))

    # ── Por unidad ──
    cols = [("Unidad", "l"), ("Tipo", "l"), ("Marca / modelo", "l"), ("Visitas", "r"), ("Últimos 90 días del período", "r")] + \
           [(t, "r") for t in ["Desarme y arme", "Rotación", "Balanceo"]] + [("Arreglos", "r"), (f"Volvió (&lt;{DIAS_VUELTA} d)", "r"),
                                                                             ("Días entre visitas", "r"), ("Última visita", "l")]
    if hay_serv:
        cols.append(("Gasto", "r"))
    orden = sorted(U, key=lambda k: (k is None, -len(U[k]["vis"]), F.nombre(k)))
    filas = []
    for k in orden:
        x = U[k]
        if not x["vis"] and not (hay_serv and x["gasto"]):
            continue
        f = [_u(A, k), e(F.u[k]["tipo"]) if k in F.u else "", e(F.u[k]["marca"]) if k in F.u else "", n(len(x["vis"])), n(x["n90"]),
             n(x["items"]["Desarme y arme"]), n(x["items"]["Rotación"]), n(x["items"]["Balanceo"]), n(x["arreglos"]),
             n(len(x["vueltas"])) if x["vueltas"] else "", n(x["prom"]) if x["prom"] is not None else "—", ftxt(x["ult"])]
        if hay_serv:
            f.append(pesos(x["gasto"]) if x["gasto"] else "—")
        filas.append(f)
    det = []
    for k in orden:
        x = U[k]
        if not x["vis"] or k is None:
            continue
        lis = "".join(f"<li>{_vis_txt(v)}</li>" for v in reversed(x["vis"]))
        rod = ", ".join(f"{c} {e(m.title())}" for m, c in x["rodando"].most_common())
        extra = (f'<p class="nota">Cubiertas rodando según HISTORIA: {sum(x["rodando"].values())} ({rod}).</p>' if x["rodando"] else "")
        extra += _posiciones(A, k)
        det.append(f'<details class="hist"><summary>{_u(A, k, True)} <span class="sm">{len(x["vis"])} visita{"s" if len(x["vis"]) != 1 else ""} · '
                   f'{n(x["cubiertas"])} desarme y arme · última {ftxt(x["ult"])}</span></summary>{extra}<ul>{lis}</ul></details>')
    P.append(_ap("gm-unidades", "Por unidad", f"Cada unidad con sus visitas a gomería del {per}. Cantidades = cubiertas (lo que dice CANTIDAD en cada línea).",
                 [("tabla", "Todas las unidades", _tabla(cols, filas)),
                  ("detalle", "Visita por visita", '<p class="nota">Abrí una unidad para ver qué se le hizo en cada visita, de la más reciente a la más vieja.</p>' + "".join(det))]))

    # ── Volvieron a gomería ──
    if con_v:
        filas = []
        for k in con_v:
            x = U[k]
            ult = x["vueltas"][-1]
            arr = sum(1 for v in x["vueltas"] if v["arreglo"])
            filas.append([_u(A, k), e(F.u[k]["tipo"]), n(len(x["vis"])), n(len(x["vueltas"])), n(arr) if arr else "",
                          n(min(v["dias"] for v in x["vueltas"])), f"{ftxt(ult['a']['fecha'])} → {ftxt(ult['b']['fecha'])}"])
        tabla_v = _tabla([("Unidad", "l"), ("Tipo", "l"), ("Visitas", "r"), ("Veces que volvió", "r"), ("Con arreglo repetido", "r"),
                          ("Menos días entre dos visitas", "r"), ("Última vez", "l")], filas)
        det = []
        for k in con_v:
            lis = "".join(f'<li><b>{v["dias"]} día{"s" if v["dias"] != 1 else ""}</b>' + (' <span class="tag">arreglo repetido</span>' if v["arreglo"] else "")
                          + f'<br>{_vis_txt(v["a"])}<br>{_vis_txt(v["b"])}</li>' for v in reversed(U[k]["vueltas"]))
            det.append(f'<details class="hist"><summary>{_u(A, k, True)} <span class="sm">volvió {len(U[k]["vueltas"])} '
                       f'{"veces" if len(U[k]["vueltas"]) != 1 else "vez"}</span></summary><ul>{lis}</ul></details>')
        cuerpo = [("ranking", "Ranking", f'<p class="nota">Unidades con dos visitas a gomería separadas por {DIAS_VUELTA} días o menos. '
                   '«Arreglo repetido»: en las dos visitas hubo reparación, parche, durol o entalonado: puede ser la misma cubierta o una llanta, '
                   'un pico o una alineación que conviene revisar en el taller.</p>' + tabla_v),
                  ("detalle", "Cada vuelta", "".join(det))]
    else:
        cuerpo = [("ranking", "Ranking", f'<p class="nota">Ninguna unidad volvió a gomería a menos de {DIAS_VUELTA} días.</p>')]
    P.append(_ap("gm-vueltas", "Volvieron a gomería", f"Unidades que fueron a gomería dos veces en {DIAS_VUELTA} días o menos, del {per}.", cuerpo))

    # ── Por tipo de trabajo ──
    tipos = [t for t in TIPOS if any(A["PM"][m][t] for m in A["meses"])]
    filas = []
    for m in A["meses"]:
        if not A["PM"].get(m):
            continue
        filas.append([e(mes_txt(m, True))] + [n(A["PM"][m][t]) if A["PM"][m][t] else "" for t in tipos] + [n(A["VM"][m])])
    tot = Counter()
    for m in A["meses"]:
        tot.update(A["PM"][m])
    filas.append({"cls": "tot", "c": ["Total"] + [n(tot[t]) for t in tipos] + [n(len(vis))]})
    mt = [m for m in A["meses"] if A["PM"].get(m)]
    graf = "".join(f'<h3>{e(t)}</h3>' + _barras([mes_txt(m) for m in mt], [A["PM"][m][t] for m in mt], f"{t} por mes", alto=170)
                   for t in tipos[:3])
    P.append(_ap("gm-trabajos", "Por tipo de trabajo", f"Cubiertas trabajadas por mes según el tipo de trabajo, del {per}.",
                 [("tabla", "Mes a mes", _tabla([("Mes", "l")] + [(t, "r") for t in tipos] + [("Visitas", "r")], filas)
                   + '<p class="nota">Los nombres de trabajo se agrupan: «DESAR Y ARME», «DESARME-ARME», «DESARME Y ARME» van todos a Desarme y arme; '
                   'pico, pico vigía, válvula y alargue a Picos y válvulas; servicio en ruta, en taller y en planta a Servicio.</p>'),
                  ("graf", "Los tres trabajos más comunes", graf)]))

    # ── Gasto y gomerías ──
    if hay_serv:
        sd, sh = A["serv_desde"], A["serv_hasta"]
        gm = [m for m in A["meses"] if A["GM"].get(m)]
        filas_g = [[e(g), n(x["lineas"]), pesos(x["total"]), f'{ftxt(x["desde"])} al {ftxt(x["hasta"])}'] for g, x in sorted(A["GG"].items(), key=lambda z: -z[1]["total"])]
        nota_g = ('<p class="nota">En los archivos subidos hay una sola gomería. Para compararla con otra, subí también la planilla de servicios de la otra '
                  'gomería (mismas columnas): aparece acá al lado.</p>' if len(A["GG"]) == 1 else "")
        tt = sorted(A["GT"].items(), key=lambda z: -z[1])
        filas_t = [[e(t), pesos(v), n(v * 100 / gasto, 1) + NB + "%" if gasto else "—"] for t, v in tt]
        filas_t.append({"cls": "tot", "c": ["Total", pesos(gasto), "100" + NB + "%"]})
        # precio unitario de referencia: el más frecuente del mes
        pu_t = [t for t in TIPOS if A["PU"].get(t)]
        pu_t = sorted(pu_t, key=lambda t: -sum(len(v) for v in A["PU"][t].values()))[:6]
        filas_p = []
        for m in gm:
            fila = [e(mes_txt(m, True))]
            for tp in pu_t:
                vs = A["PU"][tp].get(m)
                fila.append(pesos(Counter(vs).most_common(1)[0][0]) if vs else "")
            filas_p.append(fila)
        Ug = sorted([k for k in U if k and U[k]["gasto"]], key=lambda k: -U[k]["gasto"])
        sin_id = U.get(None, {}).get("gasto") or 0
        filas_u = [[str(i + 1), _u(A, k), e(F.u[k]["tipo"]) if k in F.u else "", n(U[k]["gasto_n"]), pesos(U[k]["gasto"]),
                    n(U[k]["gasto"] * 100 / gasto, 1) + NB + "%" if gasto else ""] for i, k in enumerate(Ug[:20])]
        sec = [("gomerias", "Por gomería", _tabla([("Gomería", "l"), ("Líneas", "r"), ("Gasto", "r"), ("Período", "l")], filas_g) + nota_g),
               ("mes", "Gasto por mes", _barras([mes_txt(m) for m in gm], [A["GM"][m] for m in gm], "Gasto en gomería por mes",
                                               fmt=lambda v: n(v / 1000) + "k")
                + '<p class="nota">En miles de pesos. Pesos corrientes: los precios suben con el tiempo (ver «Precio por trabajo»).</p>'),
               ("tipo", "Gasto por tipo de trabajo", _tabla([("Trabajo", "l"), ("Gasto", "r"), ("% del gasto", "r")], filas_t)),
               ("unidades", "Las 20 unidades con más gasto", _tabla([("#", "r"), ("Unidad", "l"), ("Tipo", "l"), ("Líneas", "r"), ("Gasto", "r"), ("% del total", "r")], filas_u)
                + (f'<p class="nota">Además, {pesos(sin_id)} ({n(sin_id * 100 / gasto, 1)}{NB}% del total) son de líneas sin una unidad identificable '
                   '(ver «Notas sobre los datos» en el Resumen).</p>' if sin_id and gasto else "")),
               ("precios", "Precio por trabajo", '<p class="nota">El valor unitario que más se cobró cada mes, por cubierta.</p>'
                + _tabla([("Mes", "l")] + [(t, "r") for t in pu_t], filas_p))]
        P.append(_ap("gm-costos", "Gasto y gomerías", f"Lo facturado por la gomería del {ftxt(sd)} al {ftxt(sh)}, según la planilla de servicios.", sec))

        # ── Control de órdenes ──
        C = A["C"]
        if C.get("desde"):
            d0, d1 = C["desde"], C["hasta"]
            lead = (f"Del {ftxt(d0)} al {ftxt(d1)} (el período que cubren las dos planillas): {n(C['comunes'])} órdenes del taller tienen su línea "
                    f"en la facturación de la gomería; en {n(C['coinciden'])} coinciden las cubiertas de desarme y arme y en {n(len(C['difs']))} no. "
                    f"{n(len(C['sin_remito']))} órdenes del taller no aparecen facturadas y {n(len(C['sin_orden_taller']))} órdenes facturadas no están en la planilla del taller.")
            f1 = [[f"<b>{k}</b>", ftxt(ot['fecha']), _u(A, ot["u"] or o["u"]), e(_desc_visita({"items": ot["items"]})), e(_desc_visita({"items": o["items"]})),
                   n(a), n(b), pesos(o["total"])] for k, ot, o, a, b in sorted(C["difs"], key=lambda z: -abs(z[4] - z[3]))]
            f2 = [[f"<b>{k}</b>", ftxt(o["fecha"]), _u(A, o["u"]), e(_desc_visita({"items": o["items"]}))] for k, o in C["sin_remito"]]
            f3 = [[f"<b>{k}</b>", ftxt(o["fecha"]), _u(A, o["u"]), e(", ".join(sorted(o["remitos"]))), e(_desc_visita({"items": o["items"]})), pesos(o["total"])]
                  for k, o in C["sin_orden_taller"]]
            sn = C["sin_numero"]
            f4 = [[ftxt(s["fecha"]), e(s["remito"]), _u(A, s["u"]) if s["u"] else e(s["interno_txt"] or "—"), e(s["texto"]), n(s["cant"]), pesos(s["total"])] for s in sn]
            sec = [("res", "Resumen", f'<p class="lead">{lead}</p>'
                    '<p class="nota">Se compara por número de orden. Desarme y arme es lo único que se compara en cantidad, porque es lo que las dos planillas '
                    'cargan igual (el taller anota «reparación» donde la gomería factura durol, parche o entalonado). Las órdenes de los últimos 15 días '
                    'del período no se cuentan como faltantes: pueden no estar facturadas todavía. Esto es para revisar, no son errores seguros.</p>'),
                   ("difs", f"Cubiertas distintas · {len(f1)}", _tabla([("Orden", "l"), ("Fecha", "l"), ("Unidad", "l"), ("Taller anotó", "l"), ("Gomería facturó", "l"),
                                                                        ("Desarme y arme taller", "r"), ("Desarme y arme gomería", "r"), ("Importe", "r")], f1)
                    if f1 else '<p class="nota">Sin diferencias.</p>'),
                   ("sinrem", f"Órdenes sin facturar · {len(f2)}", _tabla([("Orden", "l"), ("Fecha", "l"), ("Unidad", "l"), ("Taller anotó", "l")], f2)
                    if f2 else '<p class="nota">Todas las órdenes del taller tienen su facturación.</p>'),
                   ("sinot", f"Facturado sin orden del taller · {len(f3)}", _tabla([("Orden", "l"), ("Fecha", "l"), ("Unidad", "l"), ("Remito", "l"),
                                                                                    ("Gomería facturó", "l"), ("Importe", "r")], f3)
                    if f3 else '<p class="nota">Todo lo facturado con número de orden está en la planilla del taller.</p>'),
                   ("sinnum", f"Facturado sin número de orden · {len(f4)}", _tabla([("Fecha", "l"), ("Remito", "l"), ("Unidad", "l"), ("Trabajo", "l"),
                                                                                    ("Cantidad", "r"), ("Importe", "r")], f4)
                    if f4 else '<p class="nota">Todas las líneas facturadas tienen número de orden.</p>')]
        else:
            sec = [("res", "Resumen", '<p class="nota">Las planillas del taller y de la gomería no tienen fechas en común: no hay nada para cruzar.</p>')]
        P.append(_ap("gm-control", "Control de órdenes", "Cruce de las órdenes de trabajo del taller contra lo que facturó la gomería.", sec))

    # ── Cubiertas ──
    if hay_cub:
        cub = A["cub"]
        est = Counter(c["estado"] for c in cub)
        kp = "".join(_kpi(n(v), e(k)) for k, v in est.most_common())
        marcas = sorted({c["marca"] for c in cub}, key=lambda m: -sum(1 for c in cub if c["marca"] == m))
        ests = [k for k, _ in est.most_common()]
        fm = [[e(m.title())] + [n(sum(1 for c in cub if c["marca"] == m and c["estado"] == s)) or "" for s in ests] + [n(sum(1 for c in cub if c["marca"] == m))] for m in marcas]
        fm.append({"cls": "tot", "c": ["Total"] + [n(est[s]) for s in ests] + [n(len(cub))]})
        medidas = Counter((c["medida"], c["lt"]) for c in cub if c["estado"] == "Stock")
        fs = [[e(m), e(lt.title()), n(v)] for (m, lt), v in medidas.most_common()]
        mo = Counter(mes_id(c["montaje"]) for c in cub if c["montaje"] and c["montaje"] <= A["hoy"])
        mm = sorted(mo)
        mu = Counter(c["u"] for c in cub if c["u"] and c["montaje"] and c["montaje"] >= A["hoy"] - datetime.timedelta(days=365))
        fu = [[str(i + 1), _u(A, k), e(F.u[k]["tipo"]), n(v)] for i, (k, v) in enumerate(mu.most_common(15))]
        sec = [("estado", "Estado de las cubiertas", f'<div class="kpis">{kp}</div>'
                + _tabla([("Marca", "l")] + [(s, "r") for s in ests] + [("Total", "r")], fm)),
               ("stock", "Stock por medida", _tabla([("Medida", "l"), ("Lineal / taco", "l"), ("Cubiertas en stock", "r")], fs) if fs else '<p class="nota">No hay cubiertas en stock.</p>'),
               ("montajes", "Cubiertas montadas por mes", _barras([mes_txt(m) for m in mm], [mo[m] for m in mm], "Cubiertas montadas por mes")
                + '<p class="nota">Según la fecha de montaje de cada cubierta que hoy figura en HISTORIA (una cubierta que se movió de unidad cuenta en su último montaje).</p>'),
               ("unidades", "Unidades con más cubiertas montadas en el último año",
                _tabla([("#", "r"), ("Unidad", "l"), ("Tipo", "l"), ("Cubiertas montadas", "r")], fu) if fu else '<p class="nota">Sin montajes en el último año.</p>')]
        P.append(_ap("gm-cubiertas", "Cubiertas", f"Las {n(len(cub))} cubiertas de la hoja HISTORIA: estado, marcas, stock y montajes.", sec))

    if UB:
        P.append(_render_ubicacion(A))
    return f'<template data-tabs>{botones}</template><div data-inicio="gm-resumen"></div>' + "".join(P)


def _render_ubicacion(A):
    UB, F = A["UB"], A["F"]
    pos = UB["pos"]
    nv = sum(1 for v in pos.values() for x in v if x[2])
    ns = sum(1 for v in pos.values() for x in v if not x[2])
    bj = UB["bajas"]
    con_f = [b for b in bj if b["fecha"]]
    rev = len(UB["rev_dos"]) + len(UB["rev_baja"]) + len(UB["rev_hist"]) + len(UB["rev_rodando"])
    kp = (_kpi(n(len(pos)), "Unidades con ubicación") + _kpi(n(nv), "Cubiertas puestas", "en verde") + _kpi(n(ns), "Anotadas sin verde")
          + _kpi(n(len(con_f)), "Cubiertas dadas de baja", "con fecha") + _kpi(n(rev), "Casos para revisar"))
    lead = (f"En Tractores y Tanques hay {n(len(pos))} unidades con {n(nv)} cubiertas marcadas en verde (puestas). Al cruzarlas con HISTORIA y Bajas "
            f"aparecen {n(rev)} casos para revisar: cubiertas puestas en dos unidades, puestas que figuran dadas de baja, puestas que HISTORIA "
            f"ubica en otra unidad o en stock, y cubiertas «Rodando» en HISTORIA que no están en verde en ninguna unidad.")
    sec = [("res", "Resumen", f'<p class="lead">{lead}</p><div class="kpis">{kp}</div>'
            '<p class="nota">Se cruza por número de fuego. Es para revisar: un caso puede ser una cubierta que se movió y no se actualizó el verde, '
            'un número mal tipeado o un número repetido.</p>')]
    f1 = [[f"<b>{e(fg)}</b>", ", ".join(_u(A, u) for u in us)] for fg, us in UB["rev_dos"]]
    sec.append(("dos", f"Puesta en dos unidades · {len(f1)}", _tabla([("Fuego", "l"), ("En verde en", "l")], f1) if f1 else '<p class="nota">Ninguna.</p>'))
    f2 = [[f"<b>{e(fg)}</b>", ", ".join(_u(A, u) for u in us), ftxt(b["fecha"]) if b["fecha"] else "Descartes (sin fecha)", _u(A, b["u"]) if b["u"] else "—"]
          for fg, us, b in UB["rev_baja"]]
    sec.append(("baja", f"Puesta pero dada de baja · {len(f2)}", _tabla([("Fuego", "l"), ("En verde en", "l"), ("Baja", "l"), ("Unidad de la baja", "l")], f2)
                if f2 else '<p class="nota">Ninguna.</p>'))
    f3 = [[f"<b>{e(fg)}</b>", _u(A, u), "; ".join(f'{e(c["estado"])}' + (f" en {F.nombre(c['u'])}" if c["u"] else "") for c in hs)]
          for fg, u, hs in UB["rev_hist"]]
    sec.append(("hist", f"Puesta en una unidad, HISTORIA dice otra cosa · {len(f3)}", _tabla([("Fuego", "l"), ("En verde en", "l"), ("Según HISTORIA", "l")], f3)
                if f3 else '<p class="nota">Ninguna.</p>'))
    f4 = [[f"<b>{e(fg)}</b>", _u(A, c["u"]), e(c["marca"].title()), ftxt(c["montaje"])] for fg, c in UB["rev_rodando"]]
    sec.append(("rodando", f"Rodando en HISTORIA, sin verde · {len(f4)}", _tabla([("Fuego", "l"), ("Unidad según HISTORIA", "l"), ("Marca", "l"), ("Montaje", "l")], f4)
                if f4 else '<p class="nota">Ninguna.</p>'))
    # puestas por unidad
    filas = []
    for k in sorted(pos, key=lambda k: (F.u[k]["tipo"] if k in F.u else "", F.nombre(k))):
        v = pos[k]
        pu = sum(1 for x in v if x[2])
        filas.append([_u(A, k), e(F.u[k]["tipo"]) if k in F.u else "", n(pu), n(len(v) - pu), n(len(v))])
    sec.append(("unidades", "Cubiertas por unidad", _tabla([("Unidad", "l"), ("Tipo", "l"), ("Puestas (verde)", "r"), ("Anotadas sin verde", "r"), ("Anotadas", "r")], filas)
                + '<p class="nota">El detalle por posición está en «Por unidad» → «Visita por visita», abriendo cada unidad.</p>'))
    # bajas por fecha
    fechas = Counter(b["fecha"] for b in bj)
    fb = [[ftxt(d) if d else "Descartes (sin fecha)", n(c)] for d, c in sorted(fechas.items(), key=lambda z: (z[0] is None, z[0] or datetime.date.min))]
    fb.append({"cls": "tot", "c": ["Total", n(len(bj))]})
    ds = sorted(d for d in fechas if d)
    bu = Counter(b["u"] for b in bj if b["u"])
    fu = [[_u(A, k), e(F.u[k]["tipo"]) if k in F.u else "", n(c), e(", ".join(b["texto"] for b in bj if b["u"] == k))] for k, c in bu.most_common()]
    sec.append(("bajas", "Bajas por fecha", _barras([ftxt(d)[:5] + " " + str(d.year)[2:] for d in ds], [fechas[d] for d in ds], "Cubiertas dadas de baja por fecha", alto=180)
                + _tabla([("Fecha de baja", "l"), ("Cubiertas", "r")], fb)))
    if fu:
        sec.append(("bajasu", "Bajas con la unidad de donde salieron", '<p class="nota">Solo en las fechas en que la hoja Bajas anota la unidad.</p>'
                    + _tabla([("Unidad", "l"), ("Tipo", "l"), ("Cubiertas", "r"), ("Fuegos", "l")], fu)))
    return _ap("gm-ubicacion", "Ubicación y bajas", "Dónde está puesta cada cubierta (verde en Tractores y Tanques), las bajas y los cruces con HISTORIA.", sec)


def texto(A):
    """Salida de texto para el control desde la consola."""
    F, U = A["F"], A["U"]
    vis = A["visitas"]
    L = [f"USO DE GOMERÍA · {ftxt(A['desde'])} al {ftxt(A['hasta'])}",
         f"Visitas: {len(vis)} · unidades: {len([k for k in U if k])} · desarme y arme: {n(sum(m['cant'] for m in A['movs'] if m['tipo'] == 'Desarme y arme'))}"]
    if A["serv"]:
        L.append(f"Gasto: {pesos(sum(s['total'] or 0 for s in A['serv']))} ({ftxt(A['serv_desde'])} al {ftxt(A['serv_hasta'])})")
    L += ["", "VISITAS POR MES"] + [f"  {mes_txt(m, True)}: {A['VM'][m]}" for m in A["meses"] if A["VM"].get(m)]
    L += ["", "TOP 10 UNIDADES"]
    for k in sorted([k for k in U if k], key=lambda k: -len(U[k]["vis"]))[:10]:
        x = U[k]
        L.append(f"  {F.etiqueta(k)}: {len(x['vis'])} visitas · {n(x['cubiertas'])} desarme y arme · {len(x['vueltas'])} vueltas · gasto {pesos(x['gasto'])}")
    con_v = sorted([k for k in U if k and U[k]["vueltas"]], key=lambda k: -len(U[k]["vueltas"]))
    L += ["", f"VOLVIERON A GOMERÍA (<= {DIAS_VUELTA} días): {len(con_v)} unidades"]
    for k in con_v[:10]:
        L.append(f"  {F.etiqueta(k)}: {len(U[k]['vueltas'])} veces")
    C = A.get("C") or {}
    if C.get("desde"):
        L += ["", f"CONTROL DE ÓRDENES {ftxt(C['desde'])} al {ftxt(C['hasta'])}: comunes {C['comunes']}, coinciden {C['coinciden']}, "
                  f"difieren {len(C['difs'])}, sin facturar {len(C['sin_remito'])}, facturado sin OT del taller {len(C['sin_orden_taller'])}, "
                  f"facturado sin número {len(C['sin_numero'])}"]
    UB = A.get("UB")
    if UB:
        L += ["", f"UBICACIÓN: {len(UB['pos'])} unidades, {sum(1 for v in UB['pos'].values() for x in v if x[2])} puestas en verde; bajas {len(UB['bajas'])}; "
                  f"para revisar: en dos unidades {len(UB['rev_dos'])}, puesta y dada de baja {len(UB['rev_baja'])}, HISTORIA dice otra cosa {len(UB['rev_hist'])}, "
                  f"rodando sin verde {len(UB['rev_rodando'])}"]
    if A["cub"]:
        L += ["", "CUBIERTAS: " + ", ".join(f"{k} {v}" for k, v in Counter(c["estado"] for c in A["cub"]).most_common())]
    return "\n".join(L).replace(NB, " ")


def procesar(rutas, nombres=None, hoy=None):
    """Punto de entrada único (consola y navegador)."""
    nombres = nombres or [r.rsplit("/", 1)[-1] for r in rutas]
    avisos, errores = [], []
    H = None
    try:
        H = leer(rutas, nombres, avisos)
    except Exception as ex:
        errores.append(f"No se pudo leer el archivo: {type(ex).__name__}: {ex}")
    if H is not None and not H["movimientos"] and not H["servicios"]:
        errores.append("No se encontró una hoja de movimientos de gomería (FECHA, CANTIDAD, MOVIMIENTO, INTERNO, PATENTE, N° ORDEN) "
                       "ni una de servicios (N° DE REMITO, Nº ORDEN, FECHA, TRABAJO REALIZADO, CANTIDAD, VALOR UNITARIO, TOTAL, INTERNO).")
    if errores:
        return {"errores": errores, "avisos": avisos, "html": ""}
    A = armar(H, hoy, avisos)
    return {"errores": [], "avisos": avisos, "html": render_html(A, nombres), "texto": texto(A),
            "periodo": f"{ftxt(A['desde'])} al {ftxt(A['hasta'])}" if A["desde"] else "", "A": A}


def procesar_json(rutas, nombres=None):
    R = procesar(list(rutas), list(nombres) if nombres else None)
    R.pop("A", None)
    return json.dumps(R, ensure_ascii=False, default=str)
