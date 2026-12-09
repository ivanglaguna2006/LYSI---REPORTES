# -*- coding: utf-8 -*-
"""Llave de carga del Informe de combustible: lo mínimo para sumar una semana de ralentí o un mes sin la
contraseña de administración (para que esas cargas puedan correr como tarea programada).

Las fuentes de Combustible (archivos de cada mes, decisiones de criterio, importados y ralentí semanal) viven en
una caja propia, `cajas.comb_base`, cifrada con una clave fija `adm["comb_carga"]["kb"]`, y no dentro de la caja
de administración. La llave de carga es {"kb", "mc"}: la clave de esa caja y la maestra vigente de Combustible.
Con ella se puede volver a armar Combustible y re-cifrarlo con la MISMA maestra, dejando los accesos como están.
No abre Mantenimiento, Velocidades ni Administración, y no puede cambiar quién entra ni ninguna contraseña.

Rotación: la maestra de Combustible (y con ella kb) rota solo cuando cambia la contraseña del Informe de
combustible o cuando se quita un mail con acceso a Combustible: lo que hace falta para dar de baja a alguien.
Entre bajas la llave sigue sirviendo. Cuando rota, se baja una llave nueva desde Administración.
Solo Python (no se lleva a la app); la app tiene la misma lógica en JavaScript (motor/app.py)."""
import base64
import json
import os

CAJA_BASE = "comb_base"
ADM_CLAVE = "comb_carga"
CLAVES = ("fuentes", "ajustes", "importados", "ralenti")
PREFIJO = "LYSI-COMBUSTIBLE-CARGA:"
LLAVE_ARCHIVO = "llave-carga-combustible.txt"
VARIABLE = "LYSI_LLAVE_COMB"


def _kb(adm):
    v = (adm.get(ADM_CLAVE) or {}).get("kb")
    return base64.b64decode(v) if v else None


def abrir_base(datos, adm, P):
    """Pasa a adm (en memoria) las fuentes de Combustible: de la caja propia, o de adm si todavía no migró."""
    c = (datos.get("cajas") or {}).get(CAJA_BASE)
    if c:
        kb = _kb(adm)
        if not kb:
            raise ValueError("hay una caja de fuentes de Combustible pero administración no tiene su clave")
        base = json.loads(P.descifrar(c, kb))
        for k in CLAVES:
            if base.get(k) is not None:
                adm[k] = base[k]
    adm.setdefault("fuentes", {})
    adm.setdefault("ajustes", {})
    return adm


def separar(adm):
    """(administración sin las fuentes, fuentes). No modifica adm."""
    resto = {k: v for k, v in adm.items() if k not in CLAVES}
    base = {"v": 1}
    for k in CLAVES:
        if adm.get(k):
            base[k] = adm[k]
    return resto, base


def _texto(base):
    return json.dumps(base, ensure_ascii=False, separators=(",", ":"))


def debe_rotar(datos, adm, cambio_clave=False):
    """La maestra de Combustible rota si no hay una vigente con la que esté cifrado lo publicado, si cambió la
    contraseña del informe o si se quitó algún mail con acceso a Combustible."""
    if not adm.get("usuarios"):
        return True
    if cambio_clave or not (adm.get("maestras") or {}).get("combustible"):
        return True
    caja = (datos.get("cajas") or {}).get("combustible")
    if not caja or caja.get("n") != 0:
        return True
    from . import portal as P
    antes = set(((datos.get("accesos") or {}).get("combustible") or {}).keys())
    ahora = {P.id_mail(m) for m, r in adm["usuarios"].items() if "combustible" in (r or [])}
    return bool(antes - ahora)


def sellar(nuevo, datos, adm, html, clave_admin, P, rotar=None):
    """Publicación con la contraseña de administración: Combustible + caja de fuentes + caja de administración
    (sin las fuentes). rotar=None decide solo (debe_rotar). Devuelve True si rotó (hay que bajar una llave nueva)."""
    if rotar is None:
        rotar = debe_rotar(datos, adm)
    resto, base = separar(adm)
    cc = resto.setdefault(ADM_CLAVE, {})
    if rotar or not cc.get("kb"):
        cc["kb"] = base64.b64encode(os.urandom(64)).decode()
    nuevo.setdefault("cajas", {})
    P.sellar(nuevo, resto, "combustible", html, rotar=rotar)
    nuevo["cajas"][CAJA_BASE] = P.cifrar(_texto(base), base64.b64decode(cc["kb"]), True)
    nuevo["admin"] = P.cifrar(json.dumps(resto, ensure_ascii=False), clave_admin)
    # lo que se sumó a resto (maestras, comb_carga) vuelve a adm para quien siga usándolo
    for k in ("maestras", ADM_CLAVE, "usuarios"):
        if k in resto:
            adm[k] = resto[k]
        else:
            adm.pop(k, None)
    return rotar


# ── la llave ─────────────────────────────────────────────────────────────────────────────────────

def llave_carga(adm):
    kb = (adm.get(ADM_CLAVE) or {}).get("kb")
    mc = (adm.get("maestras") or {}).get("combustible")
    if not kb or not mc or not adm.get("usuarios"):
        raise ValueError("todavía no hay una llave de carga de Combustible: hace falta publicar una vez con la "
                         "contraseña de administración y tener mails habilitados")
    return PREFIJO + base64.b64encode(json.dumps({"v": 1, "kb": kb, "mc": mc}).encode()).decode()


def leer_llave(texto):
    t = (texto or "").strip()
    if not t.startswith(PREFIJO):
        raise ValueError("no es una llave de carga del Informe de combustible")
    d = json.loads(base64.b64decode(t.split(":", 1)[1]))
    return {"kb": base64.b64decode(d["kb"]), "mc": base64.b64decode(d["mc"])}


def llave_de_entorno():
    """Lee la llave del archivo que indica LYSI_LLAVE_COMB, o None si la variable no está."""
    ruta = os.environ.get(VARIABLE)
    if not ruta:
        return None
    try:
        return leer_llave(open(ruta, encoding="utf-8").read())
    except OSError as e:
        raise ValueError("no se pudo leer %s (%s)" % (ruta, e))


def base_con_llave(datos, llave, P):
    """Las fuentes publicadas, abiertas con la llave. Antes verifica que la llave abra Combustible tal como está."""
    cajas = datos.get("cajas") or {}
    if CAJA_BASE not in cajas:
        raise ValueError("lo publicado todavía no tiene la caja de fuentes de Combustible: hace falta publicar una vez "
                         "con la contraseña de administración (regenerar.py --publicar)")
    try:
        P.descifrar(cajas["combustible"], llave["mc"])
    except (KeyError, ValueError):
        raise ValueError("la llave de carga no abre lo publicado: probablemente cambió la contraseña del Informe de "
                         "combustible o se quitó un mail. Bajá la llave nueva desde Administración (sección Publicá)")
    try:
        base = json.loads(P.descifrar(cajas[CAJA_BASE], llave["kb"]))
    except ValueError:
        raise ValueError("la llave de carga no abre las fuentes de Combustible: bajá la llave nueva desde Administración")
    base.setdefault("fuentes", {})
    base.setdefault("ajustes", {})
    return base


def sellar_con_llave(nuevo, base, html, llave, P):
    """Suma lo cargado sin tocar accesos, acciones ni Administración: re-cifra Combustible con la maestra vigente
    y la caja de fuentes con su clave."""
    nuevo.setdefault("cajas", {})
    nuevo["cajas"]["combustible"] = P.cifrar(html, llave["mc"])
    b = {k: v for k, v in base.items() if k in CLAVES and v}
    b["v"] = 1
    nuevo["cajas"][CAJA_BASE] = P.cifrar(_texto(b), llave["kb"], True)


# ── lo que usan cargar_mes.py, cargar_ralenti.py y regenerar.py ─────────────────────────────────────

AYUDA = ("Dos formas de abrir lo publicado (nunca se escriben en el repositorio):\n"
         "  LYSI_LLAVE_COMB  ruta del archivo llave-carga-combustible.txt (carga semanal o mensual, sin contraseña).\n"
         "                   Solo suma o cambia fuentes de Combustible: no cambia mails, contraseñas ni Administración.\n"
         "  LYSI_ADMIN       contraseña de administración. Con --llave-salida <ruta> guarda la llave de carga vigente\n"
         "                   después de publicar.")


def abrir(datos, P):
    """Abre lo publicado con LYSI_ADMIN (tiene prioridad) o con LYSI_LLAVE_COMB.
    Devuelve {"clave", "adm", "base", "llave"}: base es donde están fuentes, ajustes, importados y ralenti."""
    import sys
    clave = os.environ.get("LYSI_ADMIN")
    if clave:
        P.avisar("de administración", clave)
        try:
            adm = json.loads(P.descifrar(datos["admin"], clave))
        except ValueError:
            sys.exit("La contraseña de administración no corresponde a este datos.json.")
        try:
            abrir_base(datos, adm, P)
        except ValueError as e:
            sys.exit("No se pudieron abrir las fuentes de Combustible: %s." % e)
        return {"clave": clave, "adm": adm, "base": adm, "llave": None}
    try:
        llave = llave_de_entorno()
        if llave:
            return {"clave": None, "adm": None, "base": base_con_llave(datos, llave, P), "llave": llave}
    except ValueError as e:
        sys.exit("La llave de carga no sirve: %s." % e)
    sys.exit("Falta %s (ruta de la llave de carga) o LYSI_ADMIN (contraseña de administración)." % VARIABLE)


def publicar(nuevo, datos, ctx, html, P, llave_salida=None):
    """Sella Combustible según cómo se abrió. Con la contraseña también guarda la llave si se pidió."""
    if ctx["llave"]:
        sellar_con_llave(nuevo, ctx["base"], html, ctx["llave"], P)
        return
    rota = sellar(nuevo, datos, ctx["adm"], html, ctx["clave"], P)
    if rota and ctx["adm"].get("usuarios"):
        print("La maestra de Combustible rotó: la llave de carga anterior ya no sirve. Bajá la nueva desde Administración"
              " o usá --llave-salida.")
    if llave_salida:
        with open(llave_salida, "w", encoding="utf-8") as fh:
            fh.write(llave_carga(ctx["adm"]) + "\n")
        print("Llave de carga guardada en", llave_salida)


def opcion_llave_salida(argv):
    if "--llave-salida" in argv:
        i = argv.index("--llave-salida")
        if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
            return argv[i + 1]
        raise SystemExit("Falta la ruta de --llave-salida.")
    return None
