"""Arma plataforma/index.html: inserta el logo y la librería de Supabase en la página.

Uso: python3 construir.py <supabase.js (UMD)> <logo_symbol.svg> <salida.html>
"""
import sys
from pathlib import Path

umd_path, logo_path, out_path = sys.argv[1:4]
aqui = Path(__file__).parent
src = (aqui / "index.src.html").read_text(encoding="utf-8")
umd = Path(umd_path).read_text(encoding="utf-8")
logo = Path(logo_path).read_text(encoding="utf-8")

# Un "</script" dentro de la librería cerraría la etiqueta antes de tiempo.
umd = umd.replace("</script", "<\\/script")
assert src.count("/*SUPABASE_UMD*/") == 1 and src.count("/*LOGO_SYMBOL*/") == 1
html = src.replace("/*SUPABASE_UMD*/", umd).replace("/*LOGO_SYMBOL*/", logo)
Path(out_path).write_text(html, encoding="utf-8")
print(f"{out_path}: {len(html.encode('utf-8')) // 1024} KB")
