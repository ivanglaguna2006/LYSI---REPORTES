"""Arma plataforma/index.html: inserta el logo y la librería de Supabase en la página.

Uso: python3 construir.py <supabase.js (UMD)> <logo_symbol.svg> <salida.html>
"""
import sys
from pathlib import Path
import importlib.util

umd_path, logo_path, out_path = sys.argv[1:4]
aqui = Path(__file__).parent
src = (aqui / "index.src.html").read_text(encoding="utf-8")
umd = Path(umd_path).read_text(encoding="utf-8")
logo = Path(logo_path).read_text(encoding="utf-8")

# La cisterna animada: el mismo dibujo que usa la app de Reportes (motor/camion.py).
_ruta = aqui.parents[1] / "motor" / "camion.py"
_spec = importlib.util.spec_from_file_location("camion", _ruta)
camion = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(camion)

# Un "</script" dentro de la librería cerraría la etiqueta antes de tiempo.
umd = umd.replace("</script", "<\\/script")
for marca in ("/*SUPABASE_UMD*/", "/*LOGO_SYMBOL*/", "/*CAMION_CSS*/", "<!--CAMION-->"):
    assert src.count(marca) == 1, marca
carga = f'<div class="lc-carga" id="carga" role="status" hidden><div class="lc-caja">{camion.SVG}<p class="lc-txt" id="carga-txt">Cargando…</p></div></div>'
html = (src.replace("/*CAMION_CSS*/", camion.CSS).replace("<!--CAMION-->", carga)
           .replace("/*LOGO_SYMBOL*/", logo).replace("/*SUPABASE_UMD*/", umd))
Path(out_path).write_text(html, encoding="utf-8")
print(f"{out_path}: {len(html.encode('utf-8')) // 1024} KB")
