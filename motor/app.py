# -*- coding: utf-8 -*-
"""Arma la aplicación LYSI Reportes: un único archivo web con
  · acceso de consulta por contraseña (Combustible e Informe de mantenimiento, cada uno con la suya),
  · acceso de administración con otra contraseña: subir los archivos del mes, procesar y publicar.
El cálculo de la administración corre en el navegador con este mismo código Python (Pyodide)."""
import os
import json
import base64
from . import portal as P
from . import camion as CAMION
from . import velapp as VEL

PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/"

CSS_ADM = r"""
.adm-door{background:#fff;border:1px solid var(--ln);border-radius:12px;padding:18px 22px 10px;margin-top:26px;display:flex;gap:10px 14px;align-items:center;flex-wrap:wrap;color:var(--tx2);font-size:15px}
.adm-door span{flex:1 1 220px}
.adm-door input{font:inherit;padding:10px 13px;border:1px solid #8A8F84;background:#fff;color:var(--tx);border-radius:8px;width:230px}
.adm-door .campo-adm{position:relative;margin:0;width:270px;max-width:100%;flex:0 0 auto}.adm-door .campo-adm input{width:100%;padding-right:44px;font-size:inherit}.adm-door .campo-adm button.ojo{position:absolute;right:3px;top:50%;transform:translateY(-50%);width:38px;height:38px;padding:0;margin:0;border:0;border-radius:6px;background:none;color:var(--tx2);box-shadow:none}.adm-door .campo-adm button.ojo svg{width:20px;height:20px}
.adm-door button{font:600 15px var(--ti);padding:10px 18px;border:1px solid var(--lima);border-radius:8px;background:var(--lima);color:var(--ink);cursor:pointer}
.adm-door input::placeholder{color:#6B7066}
.adm-door .msj{flex-basis:100%;margin:0}
#previa{background:#FFF7E0;color:var(--ink);border-bottom:2px solid #E65100;padding:8px 20px;display:flex;gap:14px;align-items:center;flex-wrap:wrap;font-size:14.5px}
#previa button,.btn{font:600 15px var(--ti);padding:8px 16px;border-radius:8px;border:1px solid var(--ink);background:#fff;color:var(--ink);cursor:pointer}
.btn:hover{background:var(--bg2)}
.btn.pri{background:var(--lima);color:var(--ink);border-color:var(--lima);font-size:16.5px;padding:10px 22px}
.btn.pri:hover{background:#A9D64F}
.btn[disabled]{opacity:.45;cursor:not-allowed}
.btn.mini{font-size:13.5px;padding:3px 10px}
.adm section{padding-top:34px}
.adm .pasos{counter-reset:p}
.adm section>h2{counter-increment:p}
.adm section>h2:before{content:counter(p) ". "}
.adm label{font-weight:600;font-size:14.5px}
.adm input[type=text],.adm input[type=password],.adm select{font:inherit;padding:8px 10px;border:1px solid #B9BEB3;border-radius:6px;background:#fff;color:var(--tx)}
.anio{display:flex;gap:10px;align-items:center;margin:8px 0 12px}
.meses{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;max-width:1100px}
.mesb{text-align:left;font:inherit;border:1px solid var(--ln);background:#fff;border-radius:6px;padding:9px 11px;cursor:pointer;border-left:5px solid #C9CDC3}
.mesb b{display:block;font:600 18px var(--ti)}
.mesb span{font-size:13px;color:var(--tx2)}
.mesb.ok{border-left-color:var(--lima)}
.mesb.arr{border-left-color:#E65100}
.mesb[aria-pressed=true]{background:var(--lima0);border-color:var(--lima2)}
.panel{border:1px solid var(--ln);border-radius:6px;padding:14px 16px 16px;margin-top:14px;max-width:1100px}
.panel h3{margin-top:0;font-size:24px}
.slot{display:grid;grid-template-columns:minmax(210px,1.2fr) minmax(180px,1.4fr) auto auto;gap:6px 14px;align-items:center;padding:8px 0;border-top:1px solid var(--ln)}
.slot .q{font-weight:600}
.slot .q small{display:block;font-weight:400;color:var(--tx2);font-size:13px}
.slot .e{font-size:14px;color:var(--tx2);overflow-wrap:anywhere}
.slot .e.si{color:var(--lima2);font-weight:600}
.fila{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:8px 0}
.estado{padding:10px 13px;border-left:4px solid var(--lima);background:var(--lima0);border-radius:0 6px 6px 0;max-width:1100px;margin:10px 0;font-size:14.5px}
.estado.err{border-left-color:#C62828;background:#FDECEA}
.chk{display:inline-flex;align-items:center;gap:5px;font-size:.92em}.us{border-collapse:collapse;margin-top:8px;font-size:.93em}.us th,.us td{padding:6px 10px;border-bottom:1px solid var(--ln);text-align:left}.us td.c{text-align:center}.us .q{background:none;border:0;color:#C62828;cursor:pointer;font:inherit}.us tbody:empty+tfoot{display:table-footer-group}
.claves{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));margin:8px 0}.cl label{display:block;font-size:.9em;margin-bottom:4px}.clc{display:flex;gap:6px}.clc input{flex:1;min-width:0}.btn.gen{padding:6px 10px}.fz{display:block;min-height:1.2em;margin-top:4px;font-size:.85em;color:#6B7066}.fz.debil{color:#C62828}.fz.aceptable{color:#B26A00}.fz.fuerte{color:#2E7D32}
.estado.av{border-left-color:#E65100;background:#FFF7E0}
.sucio{display:inline-block;background:#E65100;color:#fff;font:600 13px var(--cu);letter-spacing:0;padding:3px 9px;border-radius:3px;margin-left:10px;vertical-align:middle}
@media (max-width:700px){.slot{grid-template-columns:1fr}}
"""

CSS_GAS = r"""
.busb{margin-left:auto;display:flex;align-items:center;gap:8px}
.busb svg{width:17px;height:17px}
.cab .imp{margin-left:0}
#bus-barra{position:relative;max-width:1500px;margin:0 auto;padding:8px 20px 10px}
#bus{font:inherit;font-size:16px;width:100%;padding:10px 14px;border:1px solid #8A8F84;border-radius:8px;background:#fff;color:var(--tx)}
#bus-res{position:absolute;left:20px;right:20px;top:100%;background:#fff;border:1px solid var(--ln);border-radius:10px;box-shadow:0 8px 24px rgba(26,26,26,.14);max-height:62vh;overflow:auto;z-index:45;padding:6px}
#bus-res h4{font:600 13.5px var(--ti);color:var(--tx2);margin:10px 10px 2px;text-transform:uppercase;letter-spacing:.04em}
#bus-res button{display:block;width:100%;text-align:left;font:400 14.5px var(--cu);background:none;border:0;border-radius:6px;padding:7px 10px;cursor:pointer;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#bus-res button:hover,#bus-res button:focus-visible{background:var(--lima0)}
#bus-res p{margin:8px 10px;color:var(--tx2);font-size:14px}
#bus-res mark{background:#FFE9A8;color:inherit;border-radius:2px}
tr.hit td,summary.hit{animation:hit 2.6s ease-out}
.hist .vtm{margin:10px 0 6px}.hist .vtm .bt{font-size:13.5px}
@keyframes hit{0%,60%{background-color:#FFE9A8}100%{background-color:transparent}}
td.un{cursor:pointer;text-decoration:underline dotted #8A8F84;text-underline-offset:3px}
td.un:hover{background:var(--lima0)!important}
#ficha td.un{text-decoration:none;cursor:auto}
#ficha td.un:hover{background:inherit!important}
th.ord{cursor:pointer;user-select:none}
th.ord:hover{text-decoration:underline}
th[aria-sort=ascending]:after{content:" ▲";font-size:.72em}
th[aria-sort=descending]:after{content:" ▼";font-size:.72em}
.filt{display:flex;align-items:center;gap:10px;margin:8px 0 6px}
.filt input{font:inherit;font-size:14.5px;padding:7px 11px;border:1px solid #8A8F84;border-radius:8px;width:min(300px,70%);background:#fff;color:var(--tx)}
.filt span{color:var(--tx2);font-size:13.5px}
table.plg tr.pl{display:none}
.vermas{font:500 14px var(--cu);border:1px solid #8A8F84;background:#fff;color:var(--tx);border-radius:16px;padding:4px 13px;cursor:pointer;margin:-6px 0 14px}
.vermas:hover{background:var(--bg2)}
@media print{table.plg tr.pl{display:table-row}.vermas{display:none}}
.nov{border:1px solid var(--ln);border-left:5px solid var(--lima);border-radius:8px;padding:12px 18px 12px;margin:16px 0;max-width:86em;background:#fff}
.nov h3{margin:0 0 6px;font-size:18px}
.nov ul{margin:0;padding-left:18px}
.nov li{margin:3px 0}
.nov p{margin:8px 0 0;color:var(--tx2);font-size:13px}
#ficha{position:fixed;inset:0;z-index:55;background:rgba(26,26,26,.5);display:flex;justify-content:flex-end}
#ficha .fi{background:#fff;width:min(1150px,100%);height:100%;overflow:auto;padding:0 22px 40px;box-shadow:-8px 0 30px rgba(0,0,0,.2)}
#ficha header{position:sticky;top:0;background:#fff;display:flex;align-items:center;gap:14px;padding:16px 0 12px;border-bottom:1px solid var(--ln);z-index:2}
#ficha h2{font:600 26px var(--ti);margin:0;flex:1}
#ficha h3{font:600 18px var(--ti);margin:22px 0 8px}
#ficha h3 small{font:400 13.5px var(--cu);color:var(--tx2);margin-left:10px}
#ficha .rep{font:600 13px var(--ti);letter-spacing:.1em;text-transform:uppercase;color:var(--lima2);margin:26px 0 -8px}
#ficha th{position:static;white-space:normal}
@media (max-width:640px){.busb span{display:none}.busb{padding:7px 10px}#bus-barra{padding:6px 16px 8px}#bus-res{left:16px;right:16px}#ficha .fi{padding:0 14px 30px}#ficha h2{font-size:20px}.filt input{width:100%}}
/* Flechas de la barra de pestañas: aparecen solo cuando hay pestañas fuera de la vista de ese lado */
.tabs-w{position:relative;max-width:1680px;margin:0 auto}
.tabs-w .tabs{-webkit-mask-image:none;mask-image:none;scroll-behavior:smooth}
.tabs-fl{position:absolute;top:0;bottom:3px;z-index:2;width:46px;display:flex;align-items:center;border:0;padding:0;margin:0;cursor:pointer;color:var(--ink);background:none}
.tabs-fl[hidden]{display:none}
.tabs-fl svg{width:30px;height:30px;padding:5px;border-radius:50%;background:#fff;border:1px solid var(--ln);box-shadow:0 1px 4px rgba(0,0,0,.12);flex:none}
.tabs-fl:hover svg{border-color:var(--ink)}
.tabs-fl.izq{left:0;justify-content:flex-start;padding-left:4px;background:linear-gradient(90deg,#fff 60%,rgba(255,255,255,0))}
.tabs-fl.der{right:0;justify-content:flex-end;padding-right:4px;background:linear-gradient(270deg,#fff 60%,rgba(255,255,255,0))}
@media (pointer:coarse){.tabs-fl{width:52px}.tabs-fl svg{width:36px;height:36px;padding:7px}}
@media print{.filt,#bus-barra,#ficha,.busb{display:none!important}td.un{text-decoration:none}th[aria-sort]:after{content:""}}
#imp-menu hr{border:0;border-top:1px solid var(--ln);margin:5px 4px;width:auto}
#xls-msj{margin:4px 12px 6px;font-size:13px;color:#C62828}
.tablero{margin:0 0 40px}
.est-l{background:#fff;border:1px solid var(--ln);border-radius:12px;box-shadow:0 1px 2px rgba(26,26,26,.04);overflow:hidden}
.est-l table{width:100%;border-collapse:collapse;font-size:16.5px}
.est-l th,.est-l td{position:static;background:none;color:var(--tx);text-align:left;padding:15px 24px;border-top:1px solid var(--ln);vertical-align:top;white-space:normal;font-family:var(--cu);font-weight:400}
.est-l thead th{border-top:0;font:600 16px var(--ti);color:var(--tx2);padding-bottom:11px;background:var(--bg2)}
.est-l tbody tr:nth-child(even) td{background:none}
.est-l tbody th{font:600 19px var(--ti);letter-spacing:-.01em;width:34%}
.est-l small{display:block;font:400 13.5px var(--cu);color:var(--tx2);margin-top:3px;letter-spacing:0}
.estc{display:inline-flex;align-items:center;gap:8px;border-radius:20px;padding:6px 15px;font:600 15px var(--ti);white-space:nowrap}
.estc:before{content:"";width:9px;height:9px;border-radius:50%;background:currentColor}
.estc.ok{background:var(--lima0);color:#2C3A14}
.estc.ok:before{background:var(--lima2)}
.estc.pend{background:#FFF1D6;color:#7A4A00}
.estc.curso{background:#E8EEF5;color:#274562}
.estc.prep{background:var(--bg2);color:var(--tx2)}
@media (max-width:640px){.tablero{margin-bottom:28px}.est-l table{font-size:15px}.est-l th,.est-l td{padding:12px 10px}.est-l th:first-child{padding-left:14px}.est-l tbody th{font-size:15.5px;width:36%}.est-l thead th{font-size:14px}.estc{font-size:13px;padding:4px 10px;gap:6px}.est-l small{font-size:12.5px}}
@media print{.tablero{display:none}}
/* Informe de mantenimiento: viene de Excel (títulos en mayúsculas, color por rubro). Se lleva al mismo sistema que Combustible. */
.gst .tw{margin:8px 0 14px}
.gst th{white-space:normal;text-align:center;vertical-align:bottom;min-width:62px;position:static;font-size:12px;letter-spacing:.04em;line-height:1.2}
.gst th[style*="2E5233"],.gst h3.barra[style*="2E5233"]{background:var(--ink)!important}
/* el ocre del Excel con texto blanco no llegaba al contraste mínimo: se oscurece */
.gst th[style*="C4841D"],.gst h3.barra[style*="C4841D"],.gst td[style*="C4841D;color:#fff"]{background:#8F5E0F!important}
.gst td.c{text-align:center}
.gst th.gap{background:#fff}
.gst .aph h1{font-size:clamp(23px,2.3vw,31px);line-height:1.15;letter-spacing:.01em}
.gst section>h2{font-size:19px;letter-spacing:.03em;line-height:1.25}
.gst section>h2[style*="2E5233"]{border-left-color:var(--lima)!important}
.gst .tw.sl{border:0;margin:14px 0 0}
.gst .tw.sl td{border:0;font:600 19px var(--ti);padding:2px 0}
.gst .gr{color:var(--tx2)}
.gst td .obs{min-width:220px;max-width:460px;color:inherit}
.gst tbody tr:nth-child(even) td{background:transparent}
.gst td{font-size:13.5px;padding-left:8px;padding-right:8px}
.gst th{padding-left:7px;padding-right:7px}
.gk{margin:14px 0 10px;grid-template-columns:repeat(auto-fit,minmax(225px,1fr))}
.gk .kl{font-size:12px;font-weight:600;color:var(--tx2);margin:0 0 5px;letter-spacing:.07em;line-height:1.3}
.gk .kv{font-size:28px}
.gk .kv[style*="2E5233"]{color:var(--ink)!important}
.gk .kn{margin-top:4px}
h3.barra{color:#fff;padding:8px 13px;margin:26px 0 8px;font-size:15px;letter-spacing:.05em;border-radius:6px}
h3.barra.b2{font-size:13.5px;margin:14px 0 4px}
details.gd>summary{font-weight:600}
details.gd .pt{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:8px}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:16px 0 4px}
.chips button{font:500 14px var(--cu);border:1px solid #8A8F84;background:#fff;color:var(--tx);border-radius:16px;padding:3px 11px;cursor:pointer;text-align:left}
.chips button:hover{background:var(--bg2)}
.chips button[aria-current=true]{background:var(--ink);color:#fff;border-color:var(--ink)}
.lnk{font:inherit;font-weight:600;color:var(--lima2);background:none;border:0;padding:0;cursor:pointer;text-decoration:underline}
.gfig{margin:14px 0 20px;max-width:1180px}
.gfig img{max-width:100%;height:auto;display:block;border:1px solid var(--ln);border-radius:10px;cursor:zoom-in}
#zoom{position:fixed;inset:0;z-index:60;background:rgba(26,26,26,.86);display:grid;place-items:center;padding:56px 18px 18px;cursor:zoom-out;outline:none}
#zoom img{max-width:100%;max-height:100%;background:#fff;border-radius:8px}
#zoom .bt{position:absolute;top:10px;right:14px}
.gfig img:focus-visible{outline:3px solid var(--lima2);outline-offset:2px}
@media print{#zoom{display:none!important}}
/* el gráfico de barras del Excel toma los colores de la marca */
.gst .chart rect[fill="#2E7D32"]{fill:var(--lima)}
.gst .gfig .le i[style*="2E7D32"]{background:var(--lima)!important}
.gst .gfig .ley{margin-top:10px}
.gp{max-width:100ch;margin:6px 0}
.gst p.aviso{margin:8px 0}
/* en pantallas anchas las 19 hojas pasan a un índice fijo a la izquierda */
@media (min-width:1500px){
 .gst[data-grupo]{display:grid;grid-template-columns:196px minmax(0,1fr);column-gap:32px;align-items:start}
 .gst[data-grupo]>*{grid-column:2;min-width:0}
 .gst[data-grupo]>.aph{grid-column:1/-1;padding-bottom:14px;border-bottom:1px solid var(--ln)}
 .gst[data-grupo]>.chips{grid-column:1;grid-row:2/span 300;position:sticky;top:calc(var(--cabh,96px) + 14px);max-height:calc(100vh - var(--cabh,96px) - 28px);overflow-y:auto;flex-direction:column;flex-wrap:nowrap;gap:0;margin:22px 0 0;padding:0 0 12px}
 .gst[data-grupo]>.chips button{border:0;border-left:3px solid var(--ln);border-radius:0;padding:6px 12px;font-size:14.5px;color:var(--tx2);background:none}
 .gst[data-grupo]>.chips button:hover{color:var(--ink);background:var(--bg2)}
 .gst[data-grupo]>.chips button[aria-current=true]{border-left-color:var(--lima);color:var(--ink);font-weight:600;background:var(--lima0)}
 .gst[data-grupo]>section:first-of-type{padding-top:26px}
}
/* en tablet y celular las hojas van en una tira fija bajo la cabecera, con la hoja activa siempre a la vista */
@media (max-width:900px){
 .gst .chips{position:sticky;top:var(--cabh,96px);z-index:20;background:var(--bg);flex-wrap:nowrap;overflow-x:auto;margin:14px -20px 0;padding:8px 20px;border-bottom:1px solid var(--ln);scrollbar-width:none}
 .gst .chips::-webkit-scrollbar{display:none}
 .gst .chips button{flex:none;white-space:nowrap}
}
@media (max-width:640px){.gk{grid-template-columns:1fr 1fr}.gk .kv{font-size:19px;white-space:normal;overflow-wrap:anywhere}.gk .kl{font-size:11px}
 .gst .chips{margin:14px -16px 0;padding:8px 16px}
 .gst .aph h1{font-size:23px}.gst section>h2{font-size:17px}}
"""

CSS_HOJAS = r"""
/* inicio: una hoja por área, con la misma lógica de pestañas que los apartados */
.hojas{display:flex;align-items:stretch;gap:2px;border-bottom:1px solid var(--ln);margin:0 0 clamp(26px,4vh,36px);overflow-x:auto;scrollbar-width:none}
.hojas::-webkit-scrollbar{display:none}
.hojas .hl{align-self:center;font:600 13px var(--ti);letter-spacing:.22em;text-transform:uppercase;color:var(--tx2);padding:0 20px 0 2px;white-space:nowrap}
.hojas button{font:500 18px var(--ti);background:none;border:0;color:var(--tx2);padding:13px 20px 11px;cursor:pointer;white-space:nowrap;border-bottom:3px solid transparent;margin-bottom:-1px}
.hojas button:hover{color:var(--ink)}
.hojas button[aria-selected=true]{color:var(--ink);font-weight:600;border-bottom-color:var(--lima)}
.hoja{padding-top:0}.hoja>.tablero{padding-top:0}
.hoja>.rdh:not(:first-child){margin-top:34px}
.puertas.herrs{grid-template-columns:repeat(auto-fill,minmax(min(100%,420px),1fr))}
.puerta.herr .ico{background:#EEF3FA;color:#274562}
.puerta.herr .per{background:#EEF3FA;color:#274562}
.puerta.herr .per svg{color:#274562}
.puerta.herr .pronto{margin-bottom:14px}
#salir-herr{margin-left:auto}
#herr-barra,#gom-barra{background:var(--lima0);color:var(--ink);border-bottom:2px solid var(--lima2);padding:8px 20px;display:flex;gap:14px;align-items:center;flex-wrap:wrap;font-size:14.5px}
#herr-barra button,#gom-barra button{font:600 15px var(--ti);padding:8px 16px;border-radius:8px;border:1px solid var(--ink);background:#fff;color:var(--ink);cursor:pointer}
@media (min-width:701px){#herr .slot,#noct .slot,#gom .slot{grid-template-columns:minmax(210px,1fr) minmax(180px,1.6fr) auto auto}}
@media print{#herr-barra,#gom-barra{display:none!important}}
@media (max-width:900px){.hojas{-webkit-mask-image:linear-gradient(90deg,#000 calc(100% - 30px),transparent);mask-image:linear-gradient(90deg,#000 calc(100% - 30px),transparent)}}
@media (max-width:640px){.estc{white-space:normal;text-align:left}.hojas{margin:0 -16px 22px;padding:0 16px}.hojas .hl{display:none}.hojas button{font-size:16px;padding:11px 14px 9px}.hoja>.rdh:not(:first-child){margin-top:26px}}
@media (pointer:coarse){.hojas button{min-height:44px}}
"""

CSS_ACN = r"""
#ral .chart{max-width:780px}
.ral-anual .chart{max-width:780px}
#ral .kpi .kd{white-space:normal}
.ral-seg{border:1px solid var(--ln);border-radius:6px;padding:4px 16px 10px;margin:14px 0}
.ral-seg h3{margin:12px 0 4px}
.ral-seg h3 .kd{font-size:14px;margin-left:8px;display:inline}
td .kd{display:inline;margin:0;font-size:inherit}
details.hist h4{font:600 15px var(--ti);margin:14px 13px 6px}
.acn-col{white-space:normal!important;min-width:280px;vertical-align:top}
th.acn-col{min-width:280px}
.acn-it{display:flex;flex-wrap:wrap;align-items:flex-start;gap:4px 8px;padding:5px 0;border-bottom:1px solid var(--ln);font-size:13px;line-height:1.35}
.acn-it:last-of-type{border-bottom:0}
.acn-tx{flex:1 1 150px;min-width:0;overflow-wrap:anywhere;white-space:pre-wrap}
.acn-it small{flex-basis:100%;color:var(--tx2);font-size:12px}
.acn-est{flex:none;font:600 12px var(--ti);padding:2px 9px;border-radius:999px;border:1px solid;cursor:pointer}
.acn-est.pen{background:#FFF3D6;color:#7A4F0B;border-color:#D9A441}
.acn-est.hec{background:var(--lima0);color:var(--lima2);border-color:var(--lima)}
.acn-est.seg{background:#E6EEF9;color:#1F4E8C;border-color:#7FA6D6}
.acn-tipo{display:inline-block;margin-left:6px;font:600 11px var(--ti);padding:1px 7px;border-radius:999px;background:#EEF0F2;color:var(--tx2);vertical-align:1px}
.acn-est[disabled]{opacity:.5;cursor:wait}
.acn-ln{background:none;border:0;padding:0 8px 0 0;font:inherit;font-size:12px;color:var(--lima2);text-decoration:underline;cursor:pointer}
.acn-ln.mal{color:#A32A1F;font-weight:600}
.acn-add{background:none;border:1px dashed var(--ln);border-radius:6px;padding:3px 10px;font:600 13px var(--ti);color:var(--lima2);cursor:pointer;margin-top:3px}
.acn-add:hover{border-color:var(--lima2)}
.acn-ed{display:grid;gap:6px;padding:6px 0;flex-basis:100%}
.acn-ed textarea{width:100%;min-height:62px;resize:vertical;font:14px/1.35 var(--cu);padding:6px 8px;border:1px solid var(--ln);border-radius:6px}
.acn-ed .fl{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.acn-ed select{font:14px var(--cu);padding:4px 6px;border:1px solid var(--ln);border-radius:6px;background:#fff}
.acn-aviso{margin:6px 0}
.acn-fil{display:flex;flex-wrap:wrap;align-items:center;gap:10px 14px;margin:20px 0 4px}
.acn-seg{display:inline-flex;border:1px solid var(--ink);border-radius:8px;overflow:hidden}
.acn-seg button{font:600 14px var(--ti);padding:6px 14px;background:#fff;color:var(--ink);border:0;border-left:1px solid var(--ln);cursor:pointer}
.acn-seg button:first-child{border-left:0}
.acn-seg button[aria-pressed=true]{background:var(--lima);color:var(--ink)}
.acn-fil select{font:15px var(--cu);padding:5px 8px;border:1px solid var(--ln);border-radius:6px;background:#fff}
td.acn-txt{white-space:normal;min-width:260px;width:100%}
td.acn-txt .acn-it{border-bottom:0;padding:0}
#ficha-acn h4{font:600 15px var(--ti);margin:14px 0 4px}
/* interno al lado de la patente (o patente al lado del interno): va por CSS, así no cambia el texto de la celda */
[data-int]::after{content:attr(data-int);display:inline-block;margin-left:7px;padding:0 6px;border-radius:4px;background:#EEF0F2;color:#3F453A;font:600 11.5px/1.65 var(--ti);letter-spacing:.02em;white-space:nowrap;vertical-align:1px}
thead [data-int]::after{display:none}
#fl-txt{width:100%;min-height:150px;resize:vertical;font:14px/1.4 ui-monospace,Consolas,monospace;padding:8px 10px;border:1px solid #8A8F84;border-radius:8px;tab-size:12}
@media print{[data-int]::after{background:none;border:1px solid #999}}
#ficha-acn .acn-it{font-size:14px}
#acn-toast{position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:70;max-width:min(560px,calc(100vw - 32px));background:var(--ink);color:#fff;padding:10px 16px;border-radius:8px;font-size:14px;box-shadow:0 4px 18px rgba(0,0,0,.3)}
@media print{.acn-add,.acn-ln,.acn-ed,.acn-aviso,.acn-fil{display:none!important}.acn-est{background:none!important;color:#000!important;border-color:#000!important}}
"""

HTML_CUERPO = r"""
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><symbol id="lg" viewBox="0 0 960 920"><path fill="currentColor" fill-rule="evenodd" d="M385 689C384 688 385 686 392 673C395 669 398 663 400 660C411 640 437 601 439 600C440 600 449 600 484 600C538 600 545 599 558 597C611 588 642 548 629 500C625 484 615 468 602 456C597 453 598 452 611 446C638 435 667 429 693 429C702 429 701 428 706 438C724 476 730 519 721 560C707 622 654 670 585 683C582 684 580 684 579 684C569 686 547 689 529 689C513 690 386 690 385 689ZM118 587C118 587 118 531 118 462C118 394 118 271 118 188C118 38 118 38 119 37C120 36 215 36 216 38C217 38 217 477 216 480C216 480 213 484 209 488C178 517 152 546 126 580C120 588 119 588 119 588C118 588 118 588 118 587ZM520 410C512 405 512 405 528 400C544 394 555 391 573 388C586 385 592 384 604 383C615 382 616 382 617 382C617 382 617 383 616 383C615 383 606 385 603 386C580 390 561 396 546 402C544 403 541 404 538 405C535 406 531 408 529 409C524 411 524 411 520 410ZM406 356C384 343 372 335 356 320C333 298 313 267 306 238C284 151 336 68 427 45C442 41 453 39 472 37C484 36 691 36 692 38C693 39 693 126 692 127C691 128 691 128 587 128C472 128 474 128 462 130C412 138 386 175 400 216C406 235 422 252 447 266C449 267 453 269 454 270C457 271 473 280 489 288C494 290 508 298 520 304C568 328 564 325 549 326C544 326 538 327 536 327C533 328 528 328 525 329C493 332 451 343 416 356C411 358 410 358 406 356Z"/><path fill="#94C337" fill-rule="evenodd" d="M291 897C289 896 283 886 278 880C277 878 274 874 273 872C271 870 269 867 269 866C268 865 266 863 266 862C264 860 263 858 262 856C260 854 257 850 255 846C252 843 250 839 250 838C249 837 248 836 247 835C247 834 244 831 242 827C238 821 235 817 231 811C230 810 227 806 225 802C222 799 220 795 219 793C216 790 216 789 217 786C218 784 219 780 220 778C220 777 221 775 222 773C222 772 223 770 224 769C224 768 225 766 225 765C226 764 226 763 226 763C226 763 227 761 228 759C228 757 230 754 230 753C231 751 232 748 234 746C240 732 244 724 246 719C250 711 254 704 256 701C257 699 259 695 260 692C262 688 264 686 264 685C264 684 266 682 267 680C268 678 270 675 271 673C272 671 274 668 275 666C276 664 277 663 277 662C278 662 278 660 279 658C280 657 282 653 284 650C286 647 289 643 289 642C293 637 309 613 314 605C318 600 333 580 337 575C338 573 340 571 341 570C342 568 344 566 345 564C347 563 348 561 349 560C350 559 352 557 354 554C356 552 358 549 359 548C361 546 366 541 370 536C372 535 375 531 378 528C392 513 406 499 416 491C418 489 421 486 422 485C423 484 426 482 428 480C429 479 433 476 436 474C450 463 462 454 475 446C477 444 480 442 482 441C483 440 486 439 487 438C488 438 491 436 493 435C497 433 500 431 508 427C511 425 527 417 530 416C531 415 534 414 537 413C540 412 543 410 544 410C545 409 548 408 550 408C552 407 554 406 556 406C557 405 559 404 561 404C562 403 565 402 566 402C568 401 570 401 572 400C573 400 576 399 576 399C580 398 588 395 594 394C596 394 598 393 600 393C601 393 604 392 606 392C609 391 611 391 612 390C613 390 615 390 616 390C618 390 626 389 628 389C635 387 678 387 686 389C687 389 692 390 695 390C696 390 698 390 700 391C702 391 705 392 707 392C710 393 715 394 719 394C721 395 727 396 728 397C728 397 729 397 730 398C732 398 734 399 737 400C739 400 742 401 744 402C746 402 748 403 750 404C752 405 755 406 757 407C764 410 780 417 785 420C786 421 789 422 791 423C796 426 811 436 817 440C819 442 822 444 824 445C826 447 830 450 838 458C849 467 868 486 875 494C876 496 878 498 879 499C882 503 888 510 890 511C890 512 892 514 893 516C894 517 896 520 897 522C899 523 900 526 901 527C903 529 908 536 912 542C913 544 915 547 916 548C918 551 919 553 919 554C919 555 914 550 910 545C909 543 906 540 901 534C888 517 869 498 852 483C850 482 848 480 847 480C847 479 845 478 843 476C841 475 838 472 835 470C833 469 829 466 828 465C824 462 818 459 808 453C800 448 787 441 784 440C783 440 782 440 781 439C780 439 779 438 778 438C777 438 775 437 774 436C772 436 770 435 768 434C767 434 764 433 762 432C754 430 745 427 740 426C739 426 736 426 735 425C733 425 730 424 724 424C723 424 721 423 719 423C711 421 681 422 672 423C670 423 667 424 665 424C662 424 659 425 658 425C656 426 654 426 652 426C651 427 649 427 648 427C648 428 646 428 644 428C643 428 640 429 637 430C635 431 632 432 631 432C629 432 628 433 627 433C626 434 623 435 621 436C618 436 615 438 614 438C612 439 610 440 608 441C597 445 576 456 563 465C548 475 544 478 532 488C531 489 528 491 527 492C515 502 493 524 482 536C480 539 476 542 475 544C474 545 471 548 469 551C467 553 464 556 463 558C461 560 458 564 456 566C455 568 452 571 451 572C447 578 441 586 438 589C437 591 436 593 435 594C434 595 431 600 421 614C416 622 414 625 410 630C410 631 407 635 406 638C404 640 402 643 402 643C401 645 395 655 393 658C391 661 390 664 388 668C385 673 383 677 381 680C380 682 377 686 376 690C374 693 372 696 371 697C368 703 344 750 344 752C344 752 342 756 340 760C338 765 336 769 336 770C336 770 335 772 334 775C333 777 332 780 331 782C331 783 330 784 329 786C329 787 328 788 328 789C328 790 327 792 326 794C325 796 324 798 324 799C324 799 324 800 323 801C323 802 322 804 322 804C322 805 321 807 320 809C320 811 318 814 317 817C316 820 315 824 314 825C314 827 313 830 312 831C312 832 311 834 311 834C311 835 310 836 310 836C310 837 310 838 310 839C308 844 305 854 304 857C304 858 303 860 303 861C303 861 302 863 302 865C301 868 298 879 297 883C297 884 297 886 296 887C296 888 296 890 296 891C295 893 295 894 294 895C294 898 292 899 291 897ZM177 736C177 735 175 733 174 730C172 728 170 726 170 725C168 721 163 714 162 712C161 711 157 705 152 698C147 691 142 682 139 679C137 676 134 671 132 668C128 663 126 660 123 654C120 650 107 631 104 627C102 623 101 625 116 604C118 601 122 596 123 594C125 591 128 588 129 586C131 584 133 582 134 580C137 576 139 573 142 570C143 568 146 565 147 563C149 561 152 558 153 556C155 554 158 551 160 548C162 545 164 543 164 543C164 543 166 542 168 540C180 525 204 501 219 487C230 477 232 476 234 473C236 472 238 470 240 469C242 467 245 465 247 463C249 461 253 458 256 456C258 454 261 451 262 450C263 450 267 447 271 444C275 441 280 437 283 435C285 434 288 431 290 430C294 427 315 413 321 410C323 409 326 406 329 405C332 404 335 402 336 401C337 400 340 398 343 397C347 394 376 380 382 377C384 376 387 375 389 374C392 373 394 372 395 372C396 371 397 370 399 370C404 368 407 366 412 365C414 364 418 362 421 361C423 360 427 359 429 358C431 358 435 356 437 356C439 355 442 354 443 354C444 354 446 353 447 353C449 352 455 350 456 350C457 350 459 349 462 348C464 348 467 347 469 346C476 345 480 344 483 343C485 342 487 342 488 342C488 342 490 342 492 341C497 340 504 338 508 338C510 338 513 337 514 337C516 337 518 336 520 336C522 336 525 335 527 335C529 335 533 334 536 334C540 334 544 333 545 333C554 332 554 332 584 332C609 332 613 332 615 332C619 333 620 333 627 334C630 334 635 335 636 335C638 335 641 336 643 336C645 336 647 336 648 337C649 337 651 338 653 338C655 338 657 338 659 339C660 339 663 340 664 340C666 340 668 341 670 341C671 341 674 342 676 343C679 343 682 344 683 344C684 345 687 345 688 346C691 346 696 348 699 349C700 350 704 351 707 352C713 354 722 357 732 361C735 362 738 364 738 364C742 365 773 382 776 384C777 385 778 386 778 386C782 388 801 401 806 405C807 406 809 408 810 408C812 409 814 411 815 412C816 413 818 415 820 416C821 417 824 420 826 422C828 424 831 427 833 428C835 430 848 443 852 448C854 449 856 452 857 453C860 456 864 461 866 464C867 464 869 467 871 469C874 474 881 483 884 487C885 489 886 491 887 492C888 492 889 495 890 496C891 498 893 502 895 504C899 510 903 517 905 522C906 524 908 526 908 527C910 529 914 537 914 537C914 539 912 538 910 535C908 531 903 522 902 521C902 520 901 519 900 518C899 517 897 513 894 510C892 507 890 503 889 502C888 502 887 499 885 497C884 496 882 493 880 491C879 490 876 486 874 484C873 482 869 478 867 476C861 469 847 455 842 450C838 446 834 443 831 441C830 440 828 438 826 437C824 435 818 430 811 425C805 421 793 413 787 410C772 402 771 401 769 400C768 400 766 399 764 398C762 397 760 396 759 396C758 395 755 394 753 394C746 391 735 387 732 386C730 386 729 385 728 385C728 385 727 385 725 384C724 384 722 384 721 383C720 383 718 382 717 382C716 382 714 381 713 381C712 381 710 380 708 380C707 380 705 380 704 379C703 379 700 378 699 378C696 378 694 378 689 377C688 377 684 376 682 376C679 376 675 375 673 375C659 374 618 374 610 375C609 376 606 376 604 376C600 376 596 377 592 378C590 378 588 378 588 378C586 378 580 379 568 382C564 382 561 383 546 387C543 388 537 390 526 394C520 396 512 398 510 399C508 400 507 400 507 400C507 400 505 401 503 402C501 403 499 404 498 404C497 404 495 405 494 406C492 407 490 408 489 408C488 408 483 411 478 413C473 415 468 417 468 417C468 417 444 430 441 432C440 432 439 433 437 434C435 435 416 446 412 449C411 450 410 451 409 451C406 453 405 454 400 458C397 460 392 463 390 464C387 466 384 468 382 470C381 471 378 473 376 474C374 476 371 478 369 480C368 481 365 483 364 484C362 485 359 488 357 490C355 492 352 494 352 494C350 495 349 497 340 504C327 516 302 541 294 550C293 552 291 554 289 556C288 558 285 561 284 562C283 564 281 566 280 566C276 571 275 573 273 575C272 577 270 579 269 581C262 590 251 604 241 620C237 625 234 631 232 632C231 634 230 636 229 637C226 643 221 651 216 660C207 676 206 680 200 693C196 701 195 703 193 707C193 708 192 710 191 711C191 712 190 715 189 717C186 726 181 736 181 737C180 738 178 737 177 736Z"/></symbol></svg>
<div id="acceso"><header class="barra"><div class="marca"><svg class="lgm" viewBox="0 0 960 920" role="img" aria-label="LYSI"><use href="#lg"/></svg></div><span class="razon">Logística y Servicios Integrales</span><span class="priv"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/><path d="M12 14.5v2.5"/></svg><span>Acceso privado</span></span></header>
<div class="acc">
<p class="ceja">Plataforma interna</p>
<h1>Reportes por área</h1>
<p class="sub">Elegí tu área y consultá sus reportes y herramientas.</p>
<!--HOJAS-->
<div class="adm-door" id="adm-door" hidden><span>Administración: cargar los archivos de un mes y publicar.</span>
<span class="campo campo-adm"><input id="pw-admin" type="password" placeholder="Contraseña de administración" aria-label="Contraseña de administración" autocomplete="one-time-code" data-lpignore="true" data-1p-ignore data-bwignore><button type="button" class="ojo" aria-label="Mostrar la contraseña" aria-pressed="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="2.8"/></svg></button></span><button type="button" id="btn-admin">Administrar</button>
<p class="msj" id="msj-admin" role="status"></p></div>
<p class="pie"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/><path d="M12 14.5v2.5"/></svg><span id="pie">Cada reporte tiene una contraseña independiente.</span></p></div>
<footer class="fin"><span>LYSI · Plataforma de reportes</span><span id="actualizado"></span></footer></div>
"""

# ── Pantalla de inicio: una hoja por área. Para sumar un área se agrega una entrada en AREAS. ──
# Cada tarjeta de reporte conserva sus ids (desc-, per-, fm-, pw-, msj-) porque el JavaScript los usa tal cual.
PUERTA_COMBUSTIBLE = r"""<div class="puerta"><div class="pc"><span class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 20.5V5.5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v15M3.5 20.5h13M7.5 7h5v4.5h-5zM15 9.5h1.5a2 2 0 0 1 2 2v4.2a1.4 1.4 0 0 0 2.8 0V8.8L18.6 6"/></svg></span><div><h3>Informe de combustible</h3><p id="desc-combustible">Consumos mensuales y evaluación anual de la flota.</p>
<span class="per" id="per-combustible" hidden><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="5.5" width="16" height="14.5" rx="2"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/></svg><span></span></span></div></div>
<div class="fm" data-caja="combustible" data-nombre="Informe de combustible"><label for="ml-combustible" class="lml" hidden>Tu mail</label>
<div class="campo campo-ml" hidden><input id="ml-combustible" type="email" inputmode="email" placeholder="Tu mail habilitado" autocomplete="off" autocapitalize="off" spellcheck="false" data-lpignore="true" data-1p-ignore data-bwignore></div>
<label for="pw-combustible">Contraseña del reporte</label>
<div class="campo"><input id="pw-combustible" type="password" placeholder="Ingresá tu contraseña" autocomplete="one-time-code" data-lpignore="true" data-1p-ignore data-bwignore><button type="button" class="ojo" aria-label="Mostrar la contraseña" aria-pressed="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="2.8"/></svg></button></div>
<button type="button" class="entrar">Acceder al reporte <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4.5 12h15M13.5 6l6 6-6 6"/></svg></button></div>
<p class="msj" id="msj-combustible" role="status"></p></div>"""

PUERTA_GASTOS = r"""<div class="puerta"><div class="pc"><span class="ico"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="3.5" y="13" width="4.4" height="8" rx="1"/><rect x="9.8" y="8.5" width="4.4" height="12.5" rx="1"/><rect x="16.1" y="3.5" width="4.4" height="17.5" rx="1"/></svg></span><div><h3>Informe de mantenimiento</h3><p id="desc-gastos">Compras, proveedores y gastos de mantenimiento.</p>
<span class="per" id="per-gastos" hidden><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="5.5" width="16" height="14.5" rx="2"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/></svg><span></span></span></div></div>
<div class="fm" data-caja="gastos" data-nombre="Informe de mantenimiento" id="fm-gastos" hidden><label for="ml-gastos" class="lml" hidden>Tu mail</label>
<div class="campo campo-ml" hidden><input id="ml-gastos" type="email" inputmode="email" placeholder="Tu mail habilitado" autocomplete="off" autocapitalize="off" spellcheck="false" data-lpignore="true" data-1p-ignore data-bwignore></div>
<label for="pw-gastos">Contraseña del reporte</label>
<div class="campo"><input id="pw-gastos" type="password" placeholder="Ingresá tu contraseña" autocomplete="one-time-code" data-lpignore="true" data-1p-ignore data-bwignore><button type="button" class="ojo" aria-label="Mostrar la contraseña" aria-pressed="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="2.8"/></svg></button></div>
<button type="button" class="entrar">Acceder al reporte <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4.5 12h15M13.5 6l6 6-6 6"/></svg></button></div><span class="pronto" id="pronto-gastos">En preparación</span>
<p class="msj" id="msj-gastos" role="status"></p></div>"""

PUERTA_VELOCIDADES = r"""<div class="puerta"><div class="pc"><span class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 16.5a8.5 8.5 0 1 1 16 0"/><path d="M12 16.5l4.2-5.6"/><circle cx="12" cy="16.5" r="1.4"/><path d="M6.2 13.2l1.2.6M17.8 13.2l-1.2.6M12 8.5v1.4M8.3 9.6l.7 1.2M15.7 9.6l-.7 1.2"/><path d="M3.5 20.5h17"/></svg></span><div><h3>Informe de velocidades</h3><p id="desc-velocidades">Excesos de velocidad por semana, control con tacógrafos y descargos.</p>
<span class="per" id="per-velocidades" hidden><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="5.5" width="16" height="14.5" rx="2"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/></svg><span></span></span></div></div>
<div class="fm" data-caja="velocidades" data-nombre="Informe de velocidades" id="fm-velocidades" hidden><label for="ml-velocidades" class="lml" hidden>Tu mail</label>
<div class="campo campo-ml" hidden><input id="ml-velocidades" type="email" inputmode="email" placeholder="Tu mail habilitado" autocomplete="off" autocapitalize="off" spellcheck="false" data-lpignore="true" data-1p-ignore data-bwignore></div>
<label for="pw-velocidades" id="lbl-pw-velocidades">Contraseña del reporte <small class="vel-una">(solo la primera vez en este equipo)</small></label>
<div class="campo"><input id="pw-velocidades" type="password" placeholder="Ingresá tu contraseña" autocomplete="one-time-code" data-lpignore="true" data-1p-ignore data-bwignore><button type="button" class="ojo" aria-label="Mostrar la contraseña" aria-pressed="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="2.8"/></svg></button></div>
<button type="button" class="entrar">Acceder al reporte <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4.5 12h15M13.5 6l6 6-6 6"/></svg></button></div><span class="pronto" id="pronto-velocidades">En preparación</span>
<p class="msj" id="msj-velocidades" role="status"></p><button type="button" class="vel-olv" id="vel-olvidar" hidden>Olvidar este equipo</button></div>"""

# Herramienta: procesa archivos en el navegador, no es un reporte con contraseña.
HERRAMIENTA_RENPRE = r"""<div class="puerta herr"><div class="pc"><span class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 3.5H7a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8.5l-5-5Z"/><path d="M14 3.5v5h5M8.5 12.5h7M8.5 16h4"/><path d="M15.5 17.5l1.6 1.6 3.2-3.4"/></svg></span><div><h3>Declaraciones RENPRE</h3><p>Procesador de las declaraciones para el Registro Nacional de Precursores Químicos.</p>
<span class="per"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3.5l7.5 3v5.3c0 4.3-3 7.6-7.5 8.7-4.5-1.1-7.5-4.4-7.5-8.7V6.5l7.5-3Z"/><path d="M9 12l2 2 4-4"/></svg><span>Cruza remitos contra lo declarado</span></span></div></div>
<div class="fm"><button type="button" class="entrar" id="abrir-renpre">Abrir la herramienta <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4.5 12h15M13.5 6l6 6-6 6"/></svg></button></div>
<p class="msj" role="status"></p></div>"""

# Herramienta: completa la planilla de circulación nocturna en el navegador, no es un reporte con contraseña.
HERRAMIENTA_NOCTURNA = r"""<div class="puerta herr"><div class="pc"><span class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z"/><path d="M3 20.5h9M5 17.5h5"/></svg></span><div><h3>Circulación nocturna</h3><p>Completa la planilla de circulaciones nocturnas: autorizado, tipo y minutos de cada una.</p>
<span class="per"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg><span>Clasifica por horario y duración</span></span></div></div>
<div class="fm"><button type="button" class="entrar" id="abrir-nocturna">Abrir la herramienta <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4.5 12h15M13.5 6l6 6-6 6"/></svg></button></div>
<p class="msj" role="status"></p></div>"""

# Herramienta: uso de gomería a partir de la planilla de neumáticos del taller, en el navegador, no es un reporte con contraseña.
HERRAMIENTA_GOMERIA = r"""<div class="puerta herr"><div class="pc"><span class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="3.2"/><path d="M12 3.5v5.3M12 15.2v5.3M3.5 12h5.3M15.2 12h5.3M6 6l3.7 3.7M14.3 14.3L18 18M18 6l-3.7 3.7M9.7 14.3L6 18"/></svg></span><div><h3>Uso de gomería</h3><p>Visitas a gomería por unidad, las que vuelven seguido, trabajos por mes, gasto y control de órdenes contra lo facturado.</p>
<span class="per"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 3.5H7a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8.5l-5-5Z"/><path d="M14 3.5v5h5M8.5 12.5h7M8.5 16h4"/></svg><span>Con la planilla de neumáticos del taller</span></span></div></div>
<div class="fm"><button type="button" class="entrar" id="abrir-gomeria">Abrir la herramienta <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4.5 12h15M13.5 6l6 6-6 6"/></svg></button></div>
<p class="msj" role="status"></p></div>"""

AREAS = [
    {"id": "admin-control", "nombre": "Administración y control", "estado": True,
     "reportes": [PUERTA_COMBUSTIBLE, PUERTA_GASTOS, PUERTA_VELOCIDADES], "herramientas": [HERRAMIENTA_RENPRE, HERRAMIENTA_NOCTURNA]},
    {"id": "taller", "nombre": "Taller y mantenimiento", "herramientas": [HERRAMIENTA_GOMERIA]},
]


def inicio_html():
    """Navegación de hojas (una por área) y el contenido de cada una."""
    nav, hojas = [], []
    for i, a in enumerate(AREAS):
        on = "true" if i == 0 else "false"
        nav.append(f'<button type="button" role="tab" id="hoja-{a["id"]}" data-hoja="{a["id"]}" aria-selected="{on}" aria-controls="area-{a["id"]}" tabindex="{0 if i == 0 else -1}">{a["nombre"]}</button>')
        h = [f'<section class="hoja" id="area-{a["id"]}" data-hoja="{a["id"]}" role="tabpanel" aria-labelledby="hoja-{a["id"]}"{"" if i == 0 else " hidden"}>']
        if a.get("estado"):
            h.append('<section class="tablero" id="estado" hidden><div class="rdh"><h2>Estado de los reportes</h2><span id="est-hoy"></span></div><div class="est-l" id="est-l"></div></section>')
        if a.get("reportes"):
            h.append('<div class="rdh"><h2>Reportes disponibles</h2><span id="cuantos"></span></div><div class="puertas">' + "\n".join(a["reportes"]) + "</div>")
        if a.get("herramientas"):
            n = len(a["herramientas"])
            h.append(f'<div class="rdh"><h2>Herramientas</h2><span>{n} herramienta{"s" if n != 1 else ""}</span></div><div class="puertas herrs">' + "\n".join(a["herramientas"]) + "</div>")
        if not a.get("reportes") and not a.get("herramientas"):
            h.append('<p class="pronto">Esta área todavía no tiene reportes ni herramientas publicados.</p>')
        h.append("</section>")
        hojas.append("\n".join(h))
    return ('<nav class="hojas" role="tablist" aria-label="Áreas"><span class="hl">Áreas</span>' + "".join(nav) + "</nav>\n" + "\n".join(hojas))


HTML_APP = r"""
<div id="app" hidden><a class="saltar" href="#contenido">Saltar al contenido</a><div class="cab"><div class="in"><span class="logo"><svg class="lgm" viewBox="0 0 960 920" role="img" aria-label="LYSI"><use href="#lg"/></svg></span><span class="donde" id="donde"></span><button id="bus-btn" class="bt busb" type="button" aria-label="Buscar en este reporte" aria-controls="bus-barra" aria-expanded="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/></svg><span>Buscar</span></button><div class="imp"><button id="imp-btn" class="bt" type="button" aria-label="Descargar en Excel, imprimir o guardar en PDF" aria-controls="imp-menu" aria-expanded="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 8.5V3.5h10v5M7 17H5a1.5 1.5 0 0 1-1.5-1.5v-5A2 2 0 0 1 5.5 8.5h13a2 2 0 0 1 2 2v5A1.5 1.5 0 0 1 19 17h-2"/><rect x="7" y="13.5" width="10" height="7" rx="1"/></svg><span>Descargar / Imprimir</span></button><div id="imp-menu" hidden><button type="button" data-imp="resumen">Solo el resumen<small>Para imprimir o guardar en PDF: la primera sección</small></button><button type="button" data-imp="todo">Todo lo de esta pestaña<small>Todas las secciones, con los detalles abiertos</small></button><hr><button type="button" data-xls="esta">Excel de esta pestaña<small>Las tablas y los indicadores que estás viendo</small></button><button type="button" data-xls="todo">Excel de todo el reporte<small>Una hoja por cada pestaña</small></button><button type="button" data-orig="resultados" hidden>Excel original: resultados del año<small>El archivo tal como se generó, con su formato</small></button><button type="button" data-orig="mensual" hidden>Excel original: mes a mes<small>El archivo tal como se generó, con su formato</small></button><p id="xls-msj" role="status" hidden></p></div></div><button id="salir" type="button">Cerrar</button></div>
<div class="tabs-w"><button type="button" class="tabs-fl izq" id="tabs-izq" aria-label="Ver pestañas anteriores" tabindex="-1" hidden><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg></button><div class="tabs" id="tabs" role="navigation" aria-label="Apartados"></div><button type="button" class="tabs-fl der" id="tabs-der" aria-label="Ver más pestañas" tabindex="-1" hidden><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg></button></div>
<div id="bus-barra" hidden><input id="bus" type="search" placeholder="Buscar patente, interno, chofer o proveedor…" aria-label="Buscar en este reporte" autocomplete="off"><div id="bus-res" hidden></div></div>
<div id="previa" hidden><b>Vista previa.</b> Así va a quedar; todavía no está publicado. <button type="button" id="volver-adm">Volver a administración</button></div>
<div id="herr-barra" hidden><b>Control RENPRE.</b> <span id="herr-barra-t"></span> <button type="button" id="herr-otros">Procesar otros archivos</button></div>
<div id="gom-barra" hidden><b>Uso de gomería.</b> <span id="gom-barra-t"></span> <button type="button" id="gom-otros">Procesar otros archivos</button></div></div>
<div class="imp-cab"><svg class="lgm" viewBox="0 0 960 920" role="img" aria-label="LYSI"><use href="#lg"/></svg><div><b>Logística y Servicios Integrales</b><span id="imp-tit"></span></div><span class="f" id="imp-fecha"></span></div>
<main id="contenido" tabindex="-1"></main>
<div id="ficha" hidden role="dialog" aria-modal="true" aria-labelledby="ficha-t"><div class="fi"><header><h2 id="ficha-t"></h2><button type="button" class="bt" id="ficha-x">Cerrar</button></header><div id="ficha-c"></div></div></div></div>

<div id="adm" class="adm" hidden><div class="cab"><div class="in"><span class="logo"><svg class="lgm" viewBox="0 0 960 920" role="img" aria-label="LYSI"><use href="#lg"/></svg></span><span class="donde">Administración</span><button id="salir-adm" type="button">Cerrar</button></div></div>
<main class="pasos">
<header class="aph"><h1>Administración <span class="sucio" id="sucio" hidden>Cambios sin publicar</span></h1>
<p>Subís los archivos del mes, el software calcula con las reglas v<span id="reglas"></span> y publicás. Nadie más entra acá.</p></header>
<section><h2>Elegí el mes y subí sus archivos</h2>
<p class="nota">Cada mes lleva cuatro archivos tal como bajan de cada plataforma. Para medir un mes también tiene que estar cargado el mes anterior: de ahí sale el arranque de cada ventana.</p>
<div class="anio"><label for="anio">Año</label><select id="anio"></select></div>
<div class="meses" id="meses"></div>
<div class="panel" id="panel" hidden></div></section>
<section><h2>Informe de mantenimiento</h2>
<p class="nota">Subí juntos los Excel del informe de mantenimiento tal como los generás: el reporte mensual (una hoja por mes) y el de resultados del año, más el Excel de flota (columnas Patente y MODELO) para que «Scania por camión» muestre el modelo de cada camión. Los dos reportes se muestran como están; las pestañas «Proveedores» y «Scania por camión» se arman con el detalle de OS del mensual. Si no subís nada, queda como está publicado.</p>
<div class="fila"><label for="gas-arch">Excel de resultados</label><input type="file" id="gas-arch" multiple accept=".xlsx,.xlsm"></div>
<div id="gas-estado" role="status"></div></section>
<!--VEL-ADM-->
<section><h2>Procesá y revisá</h2>
<p class="nota">El cálculo corre en esta computadora y necesita internet la primera vez de cada sesión (unos segundos). Los archivos no salen de acá.</p>
<div class="fila"><button type="button" class="btn pri" id="procesar">Procesar todo</button><button type="button" class="btn" id="ver-previa" disabled>Ver vista previa</button><button type="button" class="btn" id="ver-previa-g" disabled>Vista previa del Informe</button></div>
<div id="proc-estado" role="status"></div><div id="proc-res"></div></section>
<section><h2>Quién puede entrar</h2>
<p class="nota">Cada persona entra con su mail y la contraseña del reporte. El mail no es un simple chequeo: forma parte de la llave con la que se cifra el acceso, así que un mail que no esté acá no puede abrir nada aunque tenga la contraseña. Como la contraseña del reporte es compartida, para dar de baja a alguien hay que <b>quitar su mail y cambiar la contraseña del reporte</b> en el mismo paso; con eso lo anterior se vuelve a cifrar con una llave nueva y esa persona no puede entrar más.</p>
<div class="fila"><label for="us-mail">Mail</label><input type="email" id="us-mail" size="32" autocomplete="off" placeholder="nombre@empresa.com"><label class="chk"><input type="checkbox" id="us-comb" checked> Informe de combustible</label><label class="chk"><input type="checkbox" id="us-gas"> Informe de mantenimiento</label><label class="chk"><input type="checkbox" id="us-velc"> Velocidades: control</label><label class="chk"><input type="checkbox" id="us-veld"> Velocidades: descargos</label><button type="button" class="btn" id="us-agregar">Agregar</button></div>
<div id="us-estado" role="status"></div>
<table class="us" id="us-tabla"><thead><tr><th>Mail</th><th>Combustible</th><th>Mantenimiento</th><th>Velocidades: control</th><th>Velocidades: descargos</th><th></th></tr></thead><tbody></tbody></table></section>
<section><h2>Publicá</h2>
<p class="nota" id="pub-nota"></p>
<div class="claves"><div class="cl"><label for="cl-comb">Contraseña del Informe de combustible</label><div class="clc"><input type="text" id="cl-comb" autocomplete="off" spellcheck="false"><button type="button" class="btn gen" data-gen="cl-comb" title="Generar una frase al azar">Generar</button></div><small class="fz" id="fz-cl-comb" role="status"></small></div><div class="cl"><label for="cl-gas">Contraseña del Informe de mantenimiento</label><div class="clc"><input type="text" id="cl-gas" autocomplete="off" spellcheck="false"><button type="button" class="btn gen" data-gen="cl-gas" title="Generar una frase al azar">Generar</button></div><small class="fz" id="fz-cl-gas" role="status"></small></div><div class="cl"><label for="cl-vel">Contraseña del Informe de velocidades</label><div class="clc"><input type="text" id="cl-vel" autocomplete="off" spellcheck="false"><button type="button" class="btn gen" data-gen="cl-vel" title="Generar una frase al azar">Generar</button></div><small class="fz" id="fz-cl-vel" role="status"></small></div><div class="cl"><label for="cl-adm">Contraseña de administración</label><div class="clc"><input type="text" id="cl-adm" autocomplete="off" spellcheck="false"><button type="button" class="btn gen" data-gen="cl-adm" title="Generar una frase al azar">Generar</button></div><small class="fz" id="fz-cl-adm" role="status"></small></div></div>
<p class="nota">Las contraseñas son la única protección del sitio: el archivo publicado está cifrado, pero es público y se puede atacar sin límite de intentos. Lo seguro es una frase de 5 o 6 palabras al azar («Generar» arma una). No se publica con contraseñas cortas o previsibles, y cada cambio de contraseña vuelve a cifrar todo con la nueva.</p>
<div class="fila"><button type="button" class="btn pri" id="publicar" disabled>Publicar</button><button type="button" class="btn" id="copia" disabled>Guardar una copia en archivo</button><button type="button" class="btn" id="comb-llave" disabled>Bajar la llave de carga de Combustible</button></div>
<p class="nota">La llave de carga es lo que usa Claude para sumar la semana de ralentí o un mes sin la contraseña de administración (tarea programada). Solo sirve para Combustible: no abre Administración ni los otros informes, ni cambia quién entra. Deja de servir cuando cambia la contraseña del Informe de combustible o se quita un mail con acceso a Combustible; entonces se baja la nueva.</p>
<div id="pub-estado" role="status"></div></section>
<section><h2>Dónde se publica</h2>
<p class="nota" id="gh-nota"></p>
<div class="fila"><label for="gh-o">Cuenta de GitHub</label><input type="text" id="gh-o" size="18" autocomplete="off"><label for="gh-r">Repositorio</label><input type="text" id="gh-r" size="18" autocomplete="off"><label for="gh-t">Token</label><input type="password" id="gh-t" size="30" autocomplete="new-password"></div>
<div class="fila"><button type="button" class="btn" id="gh-probar">Guardar y probar la conexión</button></div>
<div id="gh-estado" role="status"></div></section>
<section><h2>Dónde se guardan las acciones</h2>
<p class="nota" id="ac-nota"></p>
<div class="fila"><label for="ac-o">Cuenta de GitHub</label><input type="text" id="ac-o" size="18" autocomplete="off"><label for="ac-r">Repositorio privado</label><input type="text" id="ac-r" size="18" autocomplete="off"><label for="ac-t">Token</label><input type="password" id="ac-t" size="30" autocomplete="new-password"></div>
<div class="fila"><button type="button" class="btn" id="ac-probar">Guardar y probar la conexión</button></div>
<div id="ac-estado" role="status"></div></section>
<section><h2>Internos de la flota</h2>
<p class="nota" id="fl-nota"></p>
<label for="fl-txt" class="nota">Pegá la lista desde Excel, dos columnas: Interno y Patente (una unidad por renglón; el encabezado puede ir o no).</label>
<textarea id="fl-txt" spellcheck="false" autocomplete="off" placeholder="Tr 226&#9;AE621GH"></textarea>
<div class="fila"><button type="button" class="btn" id="fl-pub">Guardar y publicar la lista</button></div>
<div id="fl-estado" role="status"></div></section>
</main></div>
"""

HTML_NOCT = r"""
<div id="noct" class="adm" hidden><div class="cab"><div class="in"><span class="logo"><svg class="lgm" viewBox="0 0 960 920" role="img" aria-label="LYSI"><use href="#lg"/></svg></span><span class="donde">Circulación nocturna</span><button id="salir-noct" class="bt" type="button">Cerrar</button></div></div>
<main class="pasos">
<header class="aph"><h1>Circulación nocturna</h1>
<p>Subís la planilla de circulaciones nocturnas tal como la tenés y la herramienta completa, para cada circulación, Autorizado, Observaciones y los minutos (autorizados u operativos). El archivo vuelve igual al que subiste, con esas columnas cargadas, listo para descargar. Nada sale de esta computadora ni queda guardado.</p></header>
<section><h2>Subí la planilla</h2>
<p class="nota">Un Excel (.xlsx) con los encabezados en la fila 1: Fecha, Movil, Flota, Chofer, CNFechaHoraInicio, CNFechaHoraFin, Duración, Distancia KM y las columnas de control. Podés subir la planilla ya procesada con las circulaciones nuevas agregadas abajo: se recalcula completa y las filas vacías o de «NO HAY REPORTE» quedan como están.</p>
<div class="slot"><div class="q">Planilla de circulaciones<small>CN 1.xlsx</small></div><div class="e" id="noct-arch-e">Sin cargar</div><input type="file" accept=".xlsx" id="noct-arch" aria-label="Planilla de circulación nocturna"><span></span></div>
</section>
<section><h2>Procesá y descargá</h2>
<p class="nota">Reglas: TRAFICO si la circulación empieza entre las 23:00 y las 03:29:59, INICIO DE JORNADA en el resto; la duración va a MINUTOS AUTORIZADOS si es menor a 29 y a MINUTOS OPERATIVOS desde 29. Corre en esta computadora y necesita internet la primera vez de cada sesión (unos segundos, para bajar el motor de cálculo).</p>
<div class="fila"><button type="button" class="btn pri" id="noct-procesar" disabled>Procesar</button><button type="button" class="btn" id="noct-bajar" disabled>Descargar el archivo procesado</button></div>
<div id="noct-estado" role="status"></div></section>
</main></div>
"""

HTML_GOM = r"""
<div id="gom" class="adm" hidden><div class="cab"><div class="in"><span class="logo"><svg class="lgm" viewBox="0 0 960 920" role="img" aria-label="LYSI"><use href="#lg"/></svg></span><span class="donde">Uso de gomería</span><button id="salir-gom" class="bt" type="button">Cerrar</button></div></div>
<main class="pasos">
<header class="aph"><h1>Uso de gomería</h1>
<p>Subís la planilla de neumáticos del taller y, si la tenés, la de servicios que factura la gomería. La herramienta arma un reporte con las visitas a gomería de cada unidad, las que vuelven seguido, los trabajos por mes, el gasto y el control de las órdenes contra lo facturado. Los archivos no salen de esta computadora ni quedan guardados.</p></header>
<section><h2>Subí los archivos</h2>
<p class="nota">Planilla del taller: el Excel de ubicación de neumáticos, con las hojas GOMERIA (fecha, cantidad, movimiento, interno, patente, N° de orden), BASE DE DATOS e HISTORIA. Servicios de la gomería (opcional): el Excel con N° de remito, N° de orden, fecha, trabajo realizado, cantidad, valor unitario, total e interno; sin este archivo no se muestran el gasto ni el control de órdenes. Las hojas se reconocen por sus encabezados.</p>
<div class="slot"><div class="q">Planilla de neumáticos del taller<small>UBICACION_DE_NEUMATICOS.xlsx</small></div><div class="e" id="gom-tal-e">Sin cargar</div><input type="file" accept=".xlsx,.xlsm" id="gom-tal" aria-label="Planilla de neumáticos del taller"><span></span></div>
<div class="slot"><div class="q">Servicios de la gomería (opcional)<small>movimiento gomeria DEL PARQUE.xlsx</small></div><div class="e" id="gom-ser-e">Sin cargar</div><input type="file" accept=".xlsx,.xlsm" id="gom-ser" aria-label="Servicios facturados por la gomería"><span></span></div>
</section>
<section><h2>Procesá y revisá</h2>
<p class="nota">Corre en esta computadora y necesita internet la primera vez de cada sesión (unos segundos, para bajar el motor de cálculo). El resultado se abre como un reporte: se puede buscar, imprimir y bajar en Excel con una hoja por pestaña.</p>
<div class="fila"><button type="button" class="btn pri" id="gom-procesar" disabled>Procesar</button><button type="button" class="btn" id="gom-ver" disabled>Ver el último resultado</button></div>
<div id="gom-estado" role="status"></div></section>
</main></div>
"""

HTML_HERR = r"""
<div id="herr" class="adm" hidden><div class="cab"><div class="in"><span class="logo"><svg class="lgm" viewBox="0 0 960 920" role="img" aria-label="LYSI"><use href="#lg"/></svg></span><span class="donde">Declaraciones RENPRE</span><button id="salir-herr" class="bt" type="button">Cerrar</button></div></div>
<main class="pasos">
<header class="aph"><h1>Control de declaraciones RENPRE</h1>
<p>Subís el archivo de remitos del mes y el de declaraciones tal como baja del RENPRE. La herramienta cruza uno contra otro y te dice qué está mal y qué hacer en cada caso. Los archivos no salen de esta computadora.</p></header>
<section><h2>Subí los dos archivos del mes</h2>
<p class="nota">Remitos: el Excel del mes con la hoja «Remitos» y las filas pendientes de control en amarillo. Tiene que ser el archivo original: si pasó por Google Drive o se convirtió, se pierden los colores. Declaraciones: el export de transacciones del RENPRE (.xls).</p>
<div class="slot"><div class="q">Remitos del mes<small>MM_-_REMITOS_MES.xlsx</small></div><div class="e" id="herr-rem-e">Sin cargar</div><input type="file" accept=".xlsx,.xlsm" id="herr-rem" aria-label="Archivo de remitos"><span></span></div>
<div class="slot"><div class="q">Declaraciones del RENPRE<small>MM-transacciones-MES.xls</small></div><div class="e" id="herr-dec-e">Sin cargar</div><input type="file" accept=".xls,.xlsx,.csv" id="herr-dec" aria-label="Archivo de declaraciones"><span></span></div>
</section>
<section><h2>Procesá y revisá</h2>
<p class="nota">El cruce corre en esta computadora y necesita internet la primera vez de cada sesión (unos segundos, para bajar el motor de cálculo). El resultado se abre como un reporte: se puede buscar, imprimir y bajar en Excel con una hoja por pestaña.</p>
<div class="fila"><button type="button" class="btn pri" id="herr-procesar" disabled>Procesar</button><button type="button" class="btn" id="herr-ver" disabled>Ver el último resultado</button></div>
<div id="herr-estado" role="status"></div></section>
</main></div>
"""

JS_UI = r"""
function b64(s){var bin=atob(s),o=new Uint8Array(bin.length),i;for(i=0;i<bin.length;i++)o[i]=bin.charCodeAt(i);return o;}
function a64(u){var s="",i;for(i=0;i<u.length;i+=0x8000)s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000));return btoa(s);}
function azar(n){var o=new Uint8Array(n);if(window.crypto&&crypto.getRandomValues)crypto.getRandomValues(o);else for(var i=0;i<n;i++)o[i]=Math.floor(Math.random()*256);return o;}
// Iteraciones de PBKDF2 para todo lo que se cifra desde acá (OWASP 2023). Las decide la app, no datos.json.
var ITER_APP=600000;
var MINIMO=14,PROHIBIDAS=["lysi","logistica","combustible","mantenimiento","velocidad","admin","reporte","informe","gastos","contrase","password","clave","camion","scania","ypf","filarus","renpre","qwerty","asdf","123456","abcdef","transporte","empresa"];
var PALABRAS="abeja abrigo aceite acero acorde agua aguila ajo alamo alba alce alfombra alga almendra altar alto amapola ambar anillo anis antena arado arbol arco arena arpa arroz asado astro atlas aurora avena azul bahia balcon ballena balsa banco bandera barco barro baston bata batuta bebida becerro beso biblia bigote bisagra blanco bloque boca bola bolsa bombilla bonito bosque bota botella brazo breve brillo brisa bronce bruma buey bufanda buho burbuja buzon caballo cabana cabello cabra cacao cadena cafe caja calle calma camino campana campo canasta cancion canela canoa cantera capa carbon carpa carreta carro carta casa cascada castor cebolla cedro ceniza centro cepillo cera cerca cereza cerro cesta chaleco chicle chimenea chispa ciclo cielo cinta circo ciruela cisne clavo cobre coche cocina codo cohete cola colina collar color cometa comida concha conejo copa coral corcho cordero corona corral correo cortina cosecha costa crema cristal cuadro cubo cuchara cuello cuenco cuerda cuerno cuervo cueva cumbre cuna dado dama danza dardo datil dedal dedo delfin delta diente dique disco doble domingo dorado dragon duende dulce duna edificio elefante enano encina eneldo enero envase equipo erizo escala escoba escudo esfera espejo espiga espuma estatua estrella estufa fabrica faro farol felpa feria fiesta figura filtro final firma flauta flecha flor foca fogata fondo foro fosforo fragua fraile frasco fresa fresco frio fruta fuego fuente fuerte gacela galaxia galleta gallo ganso garza gato gaviota gemelo girasol globo gorra gota granizo grillo grua grupo guante guinda guitarra habano hacha hada halcon harina hebilla helado helecho heno hermano hielo hierro higo hilo himno hoja hongo hormiga horno huerta hueso huevo humo iglesia iman imperio indice insecto invierno isla jabon jade jamon jardin jarra jazmin jinete jirafa joya juego jueves jugo junco junio laguna lampara lana lancha lapiz laurel lava lazo leche lechuza lengua leon letra libro licor lima limon lince lino lirio llama llanta llave lluvia lobo lomo loro lucero luna lupa luz madera madre maiz maleta mango manta manzana mapa mar marfil marmol martes martillo melon mente mesa metal miel miercoles mimbre mirlo mochila moneda monte morado mosca motor muelle mundo muro musgo musica nacar naranja nave nevada nido niebla nieve nogal norte nota nube nudo nuez oasis oboe ocaso oceano olivo olla olmo onda oro orquidea oruga oso ostra oveja padre paja pajaro paleta palma paloma pan panal pantano papel parra pasto pato pavo pecho peine pelota pera perla perro pez piano piedra pierna pimienta pino pintura pipa pista plata plato playa pluma polen polvo pomelo portal pozo pradera prisma puente puerta puerto pulpo puma punto quemado queso quilla quinua radio raiz rama rana rastro raton rayo red regalo reina reloj remo repollo reptil resina reto rienda rio risa roble roca rocio rodilla rojo ropa rosa rueda ruido rumbo sabana sabio sal salon salto sandia sapo sardina sauce seda sello selva semana semilla senda siesta silla sirena sol sombra sopa sorbete suela sueno sur tabaco tabla taller tambor tapa taza teatro techo tela templo tenedor tierra tigre tijera timon tinta toalla tomate tomillo torre tortuga trebol tren trigo trompa trueno tulipan tunel turbina umbral unicornio urbano uva vaca valle vapor vela velero venado verano verde vereda vidrio viento vinagre vino violin visera volcan vuelo yegua yema yunque yute zafiro zanja zapato zorro zumo".split(" ");
function plano(t){t=String(t||"").toLowerCase();try{t=t.normalize("NFKD").replace(/[\u0300-\u036f]/g,"");}catch(e){}return t;}
// Misma política que motor/portal.py (fuerza): sirve / nivel / motivo.
function fuerza(pw){pw=pw||"";if(pw.length<MINIMO)return{ok:false,nivel:"debil",motivo:"Tiene que tener al menos "+MINIMO+" caracteres: lo más cómodo es una frase de 5 o 6 palabras."};
 var p=plano(pw),q=p.replace(/[\s\-_]/g,""),i;for(i=0;i<PROHIBIDAS.length;i++)if(q.indexOf(PROHIBIDAS[i])>=0)return{ok:false,nivel:"debil",motivo:"No puede contener palabras previsibles como «"+PROHIBIDAS[i]+"»."};
 if(/(19|20)\d\d/.test(p))return{ok:false,nivel:"debil",motivo:"Evitá años y fechas: son lo primero que se prueba."};
 var dist={};for(i=0;i<p.length;i++)dist[p[i]]=1;if(/(.)\1{3,}/.test(p)||Object.keys(dist).length<=4)return{ok:false,nivel:"debil",motivo:"Tiene demasiados caracteres repetidos."};
 var partes=p.split(/[\s\-_.,\/]+/).filter(function(x){return x.length>=2;}),bits;
 if(partes.length>=4)bits=partes.length*10+(/\d/.test(pw)?4:0)+(/[A-Z]/.test(pw)?2:0);
 else{var pool=(/[a-z]/.test(pw)?26:0)+(/[A-Z]/.test(pw)?26:0)+(/\d/.test(pw)?10:0)+(/[^A-Za-z0-9]/.test(pw)?33:0);bits=pw.length*Math.log2(pool||26)*0.8;}
 if(bits<42)return{ok:false,nivel:"debil",motivo:"Es previsible: sumá palabras o caracteres, o generá una frase."};
 if(bits<60)return{ok:true,nivel:"aceptable",motivo:"Sirve. Una palabra más la haría fuerte."};
 return{ok:true,nivel:"fuerte",motivo:"Fuerte."};}
function frase(){var r=azar(7),o=[],i;for(i=0;i<6;i++)o.push(PALABRAS[r[i]%PALABRAS.length]);return o.join("-")+"-"+(10+r[6]%90);}
function cifrar(texto,pw,z){if(!(pw instanceof Uint8Array)&&!(typeof pw==="string"&&pw.length))return Promise.reject(new Error("clave vacía"));var salt=azar(16),iv=azar(16),n=(pw instanceof Uint8Array)?0:ITER_APP;
 var pd=z?new Response(new Blob([texto]).stream().pipeThrough(new CompressionStream("gzip"))).arrayBuffer().then(function(b){return new Uint8Array(b);}):Promise.resolve(utf8(texto));
 return pd.then(function(datos){return derivar(pw,salt,n).then(function(dk){var ct=ctr(dk.subarray(0,32),iv,datos),m=new Uint8Array(16+ct.length);m.set(iv);m.set(ct,16);
  var c={s:a64(salt),i:a64(iv),t:a64(hmac(hmacEst(dk.subarray(32)),m)),c:a64(ct),n:n};if(z)c.z=1;return c;});});}
window.__lysi={sha256:sha256,pbkdf2:pbkdf2,ctr:ctr,hmac:hmac,hmacEst:hmacEst,abrir:abrir,cifrar:cifrar};

var VISTOS={},CLAVE=null,IDX=null,HALL=[],FLOTA=null,ADM_CAJA=null;
var $=function(id){return document.getElementById(id);};
// Barra de pestañas: flechas a los costados, rueda del mouse y arrastre para moverse cuando no entran todas.
(function(){var tb=$("tabs"),iz=$("tabs-izq"),de=$("tabs-der");if(!tb||!iz||!de)return;
 function act(){var m=tb.scrollWidth-tb.clientWidth;iz.hidden=!(m>2&&tb.scrollLeft>2);de.hidden=!(m>2&&tb.scrollLeft<m-2);}
 function mover(s){var d=s*Math.max(160,Math.round(tb.clientWidth*.7));if(tb.scrollBy)tb.scrollBy({left:d,behavior:"smooth"});else tb.scrollLeft+=d;}
 iz.addEventListener("click",function(){mover(-1);});de.addEventListener("click",function(){mover(1);});
 tb.addEventListener("scroll",act,{passive:true});window.addEventListener("resize",act);
 tb.addEventListener("wheel",function(e){if(tb.scrollWidth<=tb.clientWidth+2||e.ctrlKey)return;var d=Math.abs(e.deltaY)>Math.abs(e.deltaX)?e.deltaY:e.deltaX;if(!d)return;if(e.deltaMode===1)d*=32;tb.style.scrollBehavior="auto";tb.scrollLeft+=d;tb.style.scrollBehavior="";e.preventDefault();},{passive:false});
 var arr=null;tb.addEventListener("mousedown",function(e){if(e.button!==0)return;arr={x:e.clientX,s:tb.scrollLeft,mov:false};});
 window.addEventListener("mousemove",function(e){if(!arr)return;var dx=e.clientX-arr.x;if(!arr.mov&&Math.abs(dx)>6){arr.mov=true;tb.style.scrollBehavior="auto";}if(arr.mov){tb.scrollLeft=arr.s-dx;e.preventDefault();}});
 window.addEventListener("mouseup",function(){if(arr&&arr.mov){tb.style.scrollBehavior="";var f=function(ev){ev.stopPropagation();ev.preventDefault();};tb.addEventListener("click",f,true);setTimeout(function(){tb.removeEventListener("click",f,true);},0);}arr=null;});
 if(window.MutationObserver)new MutationObserver(function(){setTimeout(act,0);}).observe(tb,{childList:true});
 if(window.ResizeObserver)new ResizeObserver(act).observe(tb);
 act();})();
var acceso=$("acceso"),app=$("app"),adm=$("adm"),cont=$("contenido");
var MESES=["","enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"];
var TIPOS=[["cargas","Cargas de la tarjeta YPF","ReporteConsumos"],["filarus","Km de Filarus","KmRecorridos"],["malla","Malla de tanque de My Scania","Informe de combustible"],["resumen","Resumen de My Scania","Resumen de rendimientos"]];
function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];});}
function num(v,d){if(v==null)return"—";var p=Number(v).toFixed(d||0).split(".");p[0]=p[0].replace(/\B(?=(\d{3})+(?!\d))/g," ");return p.join(",");}
function mayus(s){s=String(s||"");return s.charAt(0).toUpperCase()+s.slice(1);}
function periodo(id,txt){var c=$("per-"+id);c.hidden=!txt;c.lastChild.textContent=txt||"";}
var CARGADO=!LYSI.remoto,FALLO=false,PYO_URL=LYSI.pyodide,TITULO=document.title,ORIGEN=null;
var QUIETO=!!(window.matchMedia&&window.matchMedia("(prefers-reduced-motion:reduce)").matches);
function pintarAcceso(){Array.prototype.forEach.call(document.querySelectorAll("[data-caja]"),function(fm){var id=fm.getAttribute("data-caja"),con=!!(LYSI.accesos&&LYSI.accesos[id]);
 fm.querySelector(".lml").hidden=!con;fm.querySelector(".campo-ml").hidden=!con;});
 if(CARGADO)$("pie").textContent=LYSI.accesos?"Acceso con tu mail habilitado y la contraseña del reporte.":"Cada reporte tiene una contraseña independiente.";}
function pintarInfo(){pintarAcceso();var inf=LYSI.info||{},ms=inf.meses||[],t="";
 if(ms.length){var x=ms[0].split(" "),y=ms[ms.length-1].split(" ");t=ms.length>1?mayus(x[0])+(x[1]&&x[1]!==y[1]?" "+x[1]:"")+" – "+mayus(y[0])+(y[1]?" "+y[1]:""):mayus(ms[0]);}
 periodo("combustible",t);
 var g=/^(\d\d)\/(\d\d)\/(\d{4})/.exec(inf.generado||"");$("actualizado").textContent=g?"Actualizado el "+Number(g[1])+" de "+MESES[Number(g[2])]+" de "+g[3]:"";
 $("reglas").textContent=inf.reglas||"";}
// Mientras los datos se están bajando la tarjeta dice «Cargando…»; «En preparación» es solo para un reporte que todavía no existe.
function pintarGastos(){var hay=!!(LYSI.cajas&&LYSI.cajas.gastos),inf=LYSI.info||{},pr=$("pronto-gastos");$("fm-gastos").hidden=!hay;pr.hidden=hay;
 pr.textContent=CARGADO?"En preparación":(FALLO?"Sin cargar":"Cargando…");
 var t=hay&&inf.gastos?String(inf.gastos).split(" · ")[0].replace(/ a ([a-záéíóú])/,function(m,l){return " – "+l.toUpperCase();}):"";periodo("gastos",t);
 pintarVel();var nrep=1+(hay?1:0)+((LYSI.cajas&&LYSI.cajas.velocidades)?1:0);$("cuantos").textContent=CARGADO?(nrep+" reportes"):"";pintarEstado();}
// Estado de cada reporte mes por mes: el mes anterior (que ya tiene que estar cargado) y el mes en curso.
// Combustible es mensual; el Informe es quincenal (el corte parcial del mes en curso se espera desde el 16).
function pintarEstado(){var el=$("estado");if(!CARGADO||FALLO||!LYSI.info){el.hidden=true;return;}
 var inf=LYSI.info,hoy=new Date(),y=hoy.getFullYear(),m=hoy.getMonth()+1,d=hoy.getDate(),act=y*12+m,ant=act-1;
 function nom(i){var yy=Math.floor((i-1)/12),mm=i-yy*12;return mayus(MESES[mm])+" "+yy;}
 function celda(c){return'<td><span class="estc '+c[0]+'">'+esc(c[1])+"</span>"+(c[2]?"<small>"+esc(c[2])+"</small>":"")+"</td>";}
 var comb={},ms=inf.meses||[],i;for(i=0;i<ms.length;i++){var u=String(ms[i]).toLowerCase().split(" "),k=MESES.indexOf(u[0]);if(k>0)comb[Number(u[1])*12+k]=1;}
 function eComb(x){if(comb[x])return["ok","Cargado",""];return x===act?["curso","En curso","Se carga cuando cierre el mes"]:["pend","Pendiente","Falta cargarlo"];}
 var hayG=!!(LYSI.cajas&&LYSI.cajas.gastos&&inf.gastos),gi=0,par=false;
 if(hayG){var t=String(inf.gastos).split(" · ")[0],w=t.toLowerCase().split(" a ").pop().replace(/[^a-záéíóúñ ]/g," ").trim().split(" ")[0],gm=MESES.indexOf(w),gf=/^(\d\d)\/(\d\d)\/(\d{4})/.exec(inf.gastos_fecha||"");
  par=/parcial/i.test(t);var gy=gf?Number(gf[3]):y;if(gm>(gf?Number(gf[2]):m))gy--;gi=gm>0?gy*12+gm:0;}
 function eRes(x){if(!hayG)return["prep","En preparación",""];
  if(x<act){if(gi>x||(gi===x&&!par))return["ok","Cargado",""];return gi===x?["pend","Pendiente","Falta el cierre del mes"]:["pend","Pendiente","Falta cargarlo"];}
  if(gi>=x)return["ok","Corte cargado","Cierra el 1 de "+MESES[m<12?m+1:1]];
  return d>=16?["pend","Pendiente","Falta el corte del 16"]:["curso","En curso","Primer corte: 16 de "+MESES[m]];}
 var h='<table><thead><tr><th scope="col">Reporte</th><th scope="col">'+esc(nom(ant))+'</th><th scope="col">'+esc(nom(act))+"<small>mes en curso</small></th></tr></thead><tbody>"
  +'<tr><th scope="row">Informe de combustible<small>Mensual</small></th>'+celda(eComb(ant))+celda(eComb(act))+"</tr>"
  +'<tr><th scope="row">Informe de mantenimiento<small>Quincenal</small></th>'+celda(eRes(ant))+celda(eRes(act))+"</tr>"+velEstadoFila(nom,act,ant)+ralEstadoFila(act,ant)+"</tbody></table>";
 $("est-l").innerHTML=h;$("est-hoy").textContent="Hoy: "+d+" de "+MESES[m]+" de "+y;el.hidden=false;}
// Ralentí semanal (pestaña del Informe de combustible): semanas lunes a domingo ya cerradas de cada mes.
function ralEstadoFila(act,ant){var inf=(LYSI.info||{}).ralenti;if(!inf||!inf.semanas)return"";
 function celda(c){return'<td><span class="estc '+c[0]+'">'+esc(c[1])+"</span>"+(c[2]?"<small>"+esc(c[2])+"</small>":"")+"</td>";}
 function lunes(i){var yy=Math.floor((i-1)/12),mm=i-yy*12,hoy=new Date(),out=[],d=new Date(yy,mm-1,1);while(d.getDay()!==1)d.setDate(d.getDate()+1);
  for(;d.getMonth()===mm-1;d.setDate(d.getDate()+7)){var fin=new Date(d);fin.setDate(fin.getDate()+7);if(fin<=hoy)out.push(d.getFullYear()+"-"+("0"+(d.getMonth()+1)).slice(-2)+"-"+("0"+d.getDate()).slice(-2));}return out;}
 function e(i){var ls=lunes(i),ok=ls.filter(function(s){return inf.semanas.indexOf(s)>=0;}).length;
  if(!ls.length)return["curso","En curso","La primera semana cierra el domingo"];if(ok===ls.length)return["ok",ok+(ok===1?" semana":" semanas"),i===act?"Al día":""];
  return[ok?"curso":"pend",ok+" de "+ls.length+" semanas",ok?"Faltan "+(ls.length-ok):"Falta cargarlas"];}
 return'<tr><th scope="row">Ralentí de la flota<small>Semanal · dentro de Combustible</small></th>'+celda(e(ant))+celda(e(act))+"</tr>";}
// Ver u ocultar la contraseña mientras se escribe.
function ojo(inp,ver){inp.type=ver?"text":"password";var o=inp.parentNode.querySelector(".ojo");
 if(o){o.setAttribute("aria-pressed",ver?"true":"false");o.setAttribute("aria-label",ver?"Ocultar la contraseña":"Mostrar la contraseña");}}
document.addEventListener("click",function(ev){var o=ev.target.closest&&ev.target.closest(".ojo");if(!o)return;var inp=o.parentNode.querySelector("input");ojo(inp,inp.type==="password");inp.focus();});
pintarGastos();pintarInfo();
// Hojas del inicio: una por área. Se recuerda la última abierta en este navegador.
(function(){var nav=document.querySelector(".hojas");if(!nav)return;var bs=nav.querySelectorAll("button[data-hoja]"),hs=document.querySelectorAll(".hoja");if(!bs.length)return;
 function ver(id,foco){var ok=false,i;for(i=0;i<bs.length;i++)if(bs[i].getAttribute("data-hoja")===id)ok=true;if(!ok)id=bs[0].getAttribute("data-hoja");
  for(i=0;i<hs.length;i++)hs[i].hidden=hs[i].getAttribute("data-hoja")!==id;
  for(i=0;i<bs.length;i++){var on=bs[i].getAttribute("data-hoja")===id;bs[i].setAttribute("aria-selected",on?"true":"false");bs[i].tabIndex=on?0:-1;if(on&&foco)bs[i].focus();}
  try{localStorage.setItem("lysi-hoja",id);}catch(e){}}
 var ini=null;try{ini=localStorage.getItem("lysi-hoja");}catch(e){}if(ini)ver(ini,false);
 nav.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest("button[data-hoja]");if(b)ver(b.getAttribute("data-hoja"),false);});
 nav.addEventListener("keydown",function(ev){var k=ev.key,i,n=bs.length,at=-1;if(k!=="ArrowLeft"&&k!=="ArrowRight"&&k!=="Home"&&k!=="End")return;
  for(i=0;i<n;i++)if(bs[i].getAttribute("aria-selected")==="true")at=i;
  var j=k==="Home"?0:k==="End"?n-1:k==="ArrowRight"?(at+1)%n:(at-1+n)%n;ev.preventDefault();ver(bs[j].getAttribute("data-hoja"),true);});})();
// El acceso de administración no se muestra en el inicio: aparece entrando con #admin al final de la dirección…
var PUERTA_HASH=false;
function verPuertaAdm(){var v=/^#admin$/i.test(location.hash);
 if(v){PUERTA_HASH=true;$("adm-door").hidden=false;setTimeout(function(){try{$("pw-admin").focus();}catch(e){}},50);}
 else if(PUERTA_HASH){PUERTA_HASH=false;$("adm-door").hidden=true;}}
verPuertaAdm();window.addEventListener("hashchange",verPuertaAdm);
// …o, con el mismo link para todos, tocando cinco veces seguidas el logo de la pantalla de inicio.
(function(){var p=document.querySelector("#acceso .marca"),n=0,t=null;if(!p)return;
 p.addEventListener("click",function(){n++;clearTimeout(t);t=setTimeout(function(){n=0;},2500);
  if(n>=5){n=0;var d=$("adm-door");d.hidden=!d.hidden;if(!d.hidden){d.scrollIntoView({block:"center"});setTimeout(function(){try{$("pw-admin").focus();}catch(e){}},50);}}});})();
var LISTO=Promise.resolve();
function cargarDatos(){FALLO=false;var pie=$("pie"),r0=$("reintentar");if(r0)r0.remove();pie.parentNode.classList.remove("err");pie.textContent="Cargando los reportes…";pintarGastos();
 LISTO=fetch(LYSI.remoto+"?t="+Date.now(),{cache:"no-store"}).then(function(r){if(!r.ok)throw new Error("http "+r.status);ETAG=r.headers.get("ETag")||"";return r.json();})
  .then(function(d){d.remoto=LYSI.remoto;LYSI=d;window.LYSI=d;CARGADO=true;pintarInfo();pintarGastos();})
  .catch(function(e){FALLO=true;pintarGastos();pie.parentNode.classList.add("err");pie.textContent="No se pudieron cargar los reportes ("+(e&&e.message||e)+"). Revisá la conexión.";
   var b=document.createElement("button");b.type="button";b.id="reintentar";b.className="bt";b.textContent="Reintentar";b.addEventListener("click",cargarDatos);pie.parentNode.appendChild(b);
   throw new Error("sin datos");});
 LISTO.catch(function(){});}
if(LYSI.remoto)cargarDatos();
// Antes de cada ingreso se vuelven a bajar los datos: una pestaña abierta desde antes de una baja o un cambio
// de contraseña no puede validar contra una lista vieja. Si el servidor dice que no cambiaron (304), no baja nada.
var ETAG="";
function refrescar(){if(!LYSI.remoto||!CARGADO)return Promise.resolve();var h={};if(ETAG)h["If-None-Match"]=ETAG;
 return fetch(LYSI.remoto+"?t="+Date.now(),{cache:"no-store",headers:h}).then(function(r){if(r.status===304)return null;if(!r.ok)throw new Error("http "+r.status);ETAG=r.headers.get("ETag")||"";return r.json();})
  .then(function(d){if(!d)return;d.remoto=LYSI.remoto;LYSI=d;window.LYSI=d;pintarInfo();pintarGastos();})
  .catch(function(){/* sin conexión: se valida con lo que hay cargado */});}
function medir(){var cs=document.querySelectorAll(".cab"),i;for(i=0;i<cs.length;i++)if(cs[i].offsetHeight)document.documentElement.style.setProperty("--cabh",cs[i].offsetHeight+"px");}
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(medir);
// Tablas más anchas que la pantalla: se desvanecen a la derecha mientras quede algo por ver.
var SOM=0;
function sombras(){if(SOM)return;SOM=1;setTimeout(function(){SOM=0;var ap=cont.querySelector(".apartado:not([hidden])");if(!ap)return;
 var ts=ap.querySelectorAll(".tw"),i;for(i=0;i<ts.length;i++){var t=ts[i];if(!t.clientWidth)continue;t.classList.toggle("mas",t.scrollWidth-t.clientWidth-t.scrollLeft>6);}},60);}
document.addEventListener("scroll",function(ev){if(ev.target&&ev.target.classList&&ev.target.classList.contains("tw"))sombras();},true);
document.addEventListener("toggle",sombras,true);
function enfocar(el){if(!el)return;try{if(!el.hasAttribute("tabindex"))el.setAttribute("tabindex","-1");el.focus({preventScroll:true});}catch(e){}}
function mostrar(id,foco){var aps=cont.querySelectorAll(".apartado"),i,ok=false;for(i=0;i<aps.length;i++){var v=aps[i].id===id;aps[i].hidden=!v;ok=ok||v;}
 if(!ok&&aps.length){aps[aps.length-1].hidden=false;id=aps[aps.length-1].id;}
 var ap=document.getElementById(id),gr=ap&&ap.getAttribute("data-grupo");
 var bs=document.querySelectorAll(".tabs button");for(i=0;i<bs.length;i++){var on=bs[i].getAttribute("data-ir")===id||(gr&&bs[i].getAttribute("data-grupo")===gr);bs[i].setAttribute("aria-current",on?"true":"false");if(on&&bs[i].scrollIntoView)try{bs[i].scrollIntoView({block:"nearest",inline:"nearest"});}catch(e){}}
 // la hoja activa queda a la vista dentro de su lista (tira en celular, índice lateral en pantallas anchas)
 var ch=ap&&ap.querySelector(".chips"),ca=ch&&ch.querySelector('button[aria-current="true"]');
 if(ca){var rc=ch.getBoundingClientRect(),ra=ca.getBoundingClientRect();ch.scrollLeft+=ra.left-rc.left-(ch.clientWidth-ra.width)/2;ch.scrollTop+=ra.top-rc.top-(ch.clientHeight-ra.height)/2;}
 try{window.scrollTo({top:0,left:0,behavior:"instant"});}catch(e){window.scrollTo(0,0);}prepTablas(ap);if(FLOTA&&ap&&!ap.hasAttribute("data-fl")){marcarInt(ap);ap.setAttribute("data-fl","1");}medir();espiar();sombras();
 var h=ap&&ap.querySelector("h1");document.title=(h?h.textContent.trim()+" · ":"")+$("donde").textContent+" · "+TITULO;if(foco)enfocar(h);}
// Presentación solamente: no cambia ningún número ni texto de los reportes.
function realzar(){var i,st=cont.querySelectorAll("style");
 // colores que vienen del Excel: el verde por defecto pasa al negro de la marca y el ocre se oscurece para que el texto blanco se lea
 for(i=0;i<st.length;i++)st[i].textContent=st[i].textContent.replace(/#2E5233/gi,"#1A1A1A").replace(/#C4841D;color:#fff/gi,"#8F5E0F;color:#fff");
 var E={"críticas":"c","en atención":"a","normales":"n","coeficiente bajo":"b","a investigar":"i"},ks=cont.querySelectorAll(".kpi>.kl");
 for(i=0;i<ks.length;i++){var t=(ks[i].textContent||"").trim().toLowerCase(),k=ks[i].parentNode;if(t==="coeficiente general")k.classList.add("kpi-h");else if(E[t])k.setAttribute("data-e",E[t]);}
 // ayudas para lectores de pantalla y teclado
 var ths=cont.querySelectorAll("thead th");for(i=0;i<ths.length;i++)ths[i].setAttribute("scope","col");
 var ts=cont.querySelectorAll(".tw");for(i=0;i<ts.length;i++){var p=ts[i].previousElementSibling;while(p&&!/^H[23]$/.test(p.tagName))p=p.previousElementSibling;
  if(!p){var d=ts[i].closest("details");p=d&&d.querySelector("summary");}
  ts[i].setAttribute("role","region");ts[i].setAttribute("aria-label","Tabla"+(p?": "+p.textContent.trim().slice(0,90):""));}
 // tablas cuya primera columna es un texto largo (no una patente): en celular esa columna se ajusta en varias líneas
 var tb=cont.querySelectorAll(".apartado:not(.gst) table");for(i=0;i<tb.length;i++){var rs=tb[i].tBodies[0]?tb[i].tBodies[0].rows:[],mx=0,j;
  for(j=0;j<rs.length&&j<40;j++)if(rs[j].cells[0])mx=Math.max(mx,(rs[j].cells[0].textContent||"").length);if(mx>26)tb[i].classList.add("c1l");}
 var gs=cont.querySelectorAll(".gfig img");for(i=0;i<gs.length;i++){var s=gs[i].closest("section"),h=s&&s.querySelector("h2"),n=h?h.textContent.trim():"";
  gs[i].alt="Gráfico"+(n?": "+n:" del reporte");gs[i].setAttribute("role","button");gs[i].setAttribute("tabindex","0");gs[i].setAttribute("aria-label","Ampliar el gráfico"+(n?": "+n:""));}
 // franja del Informe de mantenimiento: cuántos días tienen los datos
 var fs=cont.querySelectorAll(".gfranja [data-fecha]");for(i=0;i<fs.length;i++){var m=/^(\d{4})-(\d\d)-(\d\d)$/.exec(fs[i].getAttribute("data-fecha"));if(!m||fs[i].getAttribute("data-dias"))continue;
  var hoy=new Date(),d0=new Date(+m[1],+m[2]-1,+m[3]),dd=Math.round((new Date(hoy.getFullYear(),hoy.getMonth(),hoy.getDate())-d0)/864e5);
  if(dd>=0){fs[i].setAttribute("data-dias",dd);fs[i].insertAdjacentText("afterend",dd===0?" (de hoy)":dd===1?" (hace 1 día)":" (hace "+dd+" días)");}}}
// Marca en la barra de secciones cuál se está leyendo.
var ESP=0;
function espiar(){if(ESP)return;ESP=1;(window.requestAnimationFrame||setTimeout)(function(){ESP=0;
 var ap=cont.querySelector(".apartado:not([hidden])"),nav=ap&&ap.querySelector(".subnav");if(!nav)return;
 var ls=nav.querySelectorAll("a"),corte=nav.getBoundingClientRect().bottom+60,act=null,i;
 for(i=0;i<ls.length;i++){var s=document.getElementById((ls[i].getAttribute("href")||"").slice(1));if(s&&s.getBoundingClientRect().top<=corte)act=ls[i];}
 if(!act)act=ls[0];
 for(i=0;i<ls.length;i++){var on=ls[i]===act;if((ls[i].getAttribute("aria-current")==="true")!==on){if(on){ls[i].setAttribute("aria-current","true");
   var d=ls[i].offsetLeft-nav.offsetLeft-(nav.clientWidth-ls[i].offsetWidth)/2;try{nav.scrollTo({left:d,behavior:QUIETO?"auto":"smooth"});}catch(e){nav.scrollLeft=d;}}else ls[i].removeAttribute("aria-current");}}},16);}
window.addEventListener("scroll",espiar,{passive:true});
function verReporte(htmlTxt,nombre,previa){cont.innerHTML=htmlTxt;realzar();herramientas();var t=cont.querySelector("template[data-tabs]");$("tabs").innerHTML=t?t.innerHTML:"";$("donde").textContent=nombre;
 $("previa").hidden=!previa;$("herr-barra").hidden=true;$("gom-barra").hidden=true;acceso.hidden=true;adm.hidden=true;herr.hidden=true;$("noct").hidden=true;$("gom").hidden=true;app.hidden=false;
 mostrar((cont.querySelector("[data-inicio]")||{getAttribute:function(){return"";}}).getAttribute("data-inicio"),true);}
document.addEventListener("click",function(ev){var c=ev.target.closest&&ev.target.closest.bind(ev.target);if(!c)return;
 var b=c("[data-ir]");if(b){mostrar(b.getAttribute("data-ir"),true);return;}
 // las secciones se recorren sin ensuciar la dirección ni el botón «Atrás»
 var a=c(".subnav a");if(a){var s=document.getElementById((a.getAttribute("href")||"").slice(1));if(s){ev.preventDefault();s.scrollIntoView({block:"start",behavior:QUIETO?"auto":"smooth"});enfocar(s.querySelector("h2"));}return;}
 if(c(".saltar")){ev.preventDefault();enfocar(cont);}});
function puerta(inp,btn,msj,accion,ml,recordado){
 function mal(t,inv){msj.style.color="";msj.textContent=t;if(inv)inp.setAttribute("aria-invalid","true");}
 function entrar(){if(btn.disabled)return;var pw=(inp.value||"").trim(),mail=ml?mailPlano(ml.value):"";if(!pw&&!(recordado&&recordado(mail))){mal(recordado?"Escribí la contraseña: es la primera vez que entrás desde este equipo.":"Escribí la contraseña.",true);inp.focus();return;}
  if(ml&&!ml.parentNode.hidden&&!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(mail)){mal("Escribí tu mail habilitado.");ml.focus();return;}
  inp.removeAttribute("aria-invalid");btn.disabled=true;msj.style.color="var(--tx2)";msj.textContent="Abriendo…";
  // la cisterna tapa la pantalla mientras se abre el informe
  var cg=null,tp=$("lc-tpl");if(tp&&!document.querySelector(".lc-carga")){cg=document.createElement("div");cg.className="lc-carga";cg.setAttribute("role","status");
   cg.innerHTML='<div class="lc-caja">'+tp.innerHTML+'<p class="lc-txt">Abriendo el informe…</p></div>';document.body.appendChild(cg);}
  function finCarga(){if(cg){cg.remove();cg=null;}}
  setTimeout(function(){var pr;try{pr=LISTO.then(refrescar).then(function(){return accion(pw,mail);});}catch(err){pr=Promise.reject(err);}
   pr.then(function(){finCarga();inp.value="";if(ml)ml.value="";ojo(inp,false);msj.textContent="";btn.disabled=false;})
    .catch(function(err){finCarga();btn.disabled=false;var m=err&&err.message;
     if(m==="clave"){mal("Mail o contraseña incorrectos. Probá de nuevo.",true);inp.select();}
     else if(m==="mail"){mal("Mail o contraseña incorrectos. Probá de nuevo.",true);inp.select();}
     else if(m==="sin datos"){mal("Todavía no se pudieron cargar los reportes. Tocá «Reintentar» al pie de la página.");}
     else if(m==="recordar"){mal("Hace falta volver a poner la contraseña en este equipo (cambió desde la última vez).",true);inp.focus();}
     else if(m==="viejo"){mal("Tu navegador es antiguo para este reporte. Actualizalo o abrilo con Chrome, Edge o Safari al día.");}
     else{mal("No se pudo abrir el reporte ("+(m||err)+"). Recargá la página y probá de nuevo.");}});},40);}
 if(msj.id)inp.setAttribute("aria-describedby",msj.id);
 inp.addEventListener("input",function(){inp.removeAttribute("aria-invalid");});
 btn.addEventListener("click",entrar);inp.addEventListener("keydown",function(ev){if(ev.key==="Enter"||ev.keyCode===13){ev.preventDefault();entrar();}});}
Array.prototype.forEach.call(document.querySelectorAll("[data-caja]"),function(fm){var id=fm.getAttribute("data-caja");if(id==="velocidades")return;
 puerta($("pw-"+id),fm.querySelector(".entrar"),$("msj-"+id),function(pw,mail){
  if(!LYSI.cajas||!LYSI.cajas[id])return Promise.reject(new Error("todavía no hay reportes publicados"));
  return abrirReporte(LYSI,id,mail,pw).then(function(r){ORIGEN=fm;VISTOS[id]={h:r.h,n:fm.getAttribute("data-nombre")};
   // en memoria queda la clave del reporte (al azar), no lo que escribió la persona
   CLAVE={id:id,k:r.k||pw};verReporte(r.h,fm.getAttribute("data-nombre"),false);actividad();flotaIniciar(id,CLAVE.k);if(id==="combustible")acnIniciar(CLAVE.k,mail);});},$("ml-"+id));});
// ── Sesión: se cierra sola a los 15 minutos sin actividad; al cerrar no queda nada descifrado en memoria ──
var INACTIVO=15*60*1000,ULT=0,TIM=null;
function actividad(){ULT=Date.now();}
function vencida(){return acceso.hidden&&ULT&&Date.now()-ULT>INACTIVO;}
function expirar(){cerrarTodo();$("pie").textContent="La sesión se cerró por inactividad. Volvé a ingresar.";}
function vigilar(){if(TIM)return;TIM=setInterval(function(){if(vencida())expirar();},30000);
 // si la pestaña vuelve del fondo (o la computadora del reposo) se controla al instante
 document.addEventListener("visibilitychange",function(){if(!document.hidden&&vencida())expirar();});}

["click","keydown","scroll","touchstart","pointermove"].forEach(function(ev){document.addEventListener(ev,function(){if(acceso.hidden)ULT=Date.now();},{passive:true});});
vigilar();
function cerrarTodo(){terminarImp();menuImp(false);cerrarZoom();cerrarFicha();barraBus(false);ACN=null;FLOTA=null;VEL=null;VC=null;VELA={arch:null,res:null};CLAVE=null;IDX=null;VISTOS={};HALL=[];ULT=0;cont.innerHTML="";$("tabs").innerHTML="";app.hidden=true;adm.hidden=true;herr.hidden=true;$("noct").hidden=true;$("gom").hidden=true;$("herr-barra").hidden=true;$("gom-barra").hidden=true;acceso.hidden=false;ADM=null;RES=null;
 // al cerrar no queda ninguna contraseña ni el token escritos en la página
 ["cl-comb","cl-gas","cl-vel","cl-adm","gh-t","ac-t","us-mail","gas-arch","vel-arch","herr-rem","herr-dec"].forEach(function(k){var x=$(k);if(x)try{x.value="";}catch(e){}});GAS=[];NUEVAS={};
 document.title=TITULO;window.scrollTo(0,0);var o=ORIGEN&&ORIGEN.querySelector(".entrar");ORIGEN=null;if(o)try{o.focus({preventScroll:true});}catch(e){}}
$("salir").addEventListener("click",function(){if(!$("previa").hidden){volverAdm();return;}cerrarTodo();});
window.addEventListener("resize",function(){medir();sombras();});

// ───────────── Imprimir o guardar en PDF ─────────────
// Solo cambia qué se muestra en el papel; al terminar, la pantalla queda como estaba.
var IMP=null;
function partesImp(ap){var ss=ap.querySelectorAll("section"),libre=false,i;
 // en el Informe, si la hoja ya abre con indicadores sueltos, el resumen son esos indicadores y sus notas
 if(ap.classList.contains("gst"))for(i=0;i<ap.children.length;i++)if(ap.children[i].classList.contains("kpis"))libre=true;
 return {ss:ss,libre:libre};}
function prepararImp(modo){terminarImp();cerrarZoom();var ap=cont.querySelector(".apartado:not([hidden])");if(!ap)return false;
 var p=partesImp(ap),oc=[],ds=[],i;
 if(modo==="resumen")for(i=0;i<p.ss.length;i++)if(p.libre||i>0){p.ss[i].classList.add("imp-o");oc.push(p.ss[i]);}
 if(modo==="todo")Array.prototype.forEach.call(ap.querySelectorAll("details:not([open])"),function(d){d.open=true;ds.push(d);});
 document.body.setAttribute("data-imp",modo);var h=ap.querySelector("h1"),hoy=new Date();
 var tit=$("donde").textContent+(h?" · "+h.textContent.trim():"")+(modo==="resumen"?" · resumen":"");$("imp-tit").textContent=tit;
 $("imp-fecha").textContent="Impreso el "+hoy.getDate()+" de "+MESES[hoy.getMonth()+1]+" de "+hoy.getFullYear();
 // pie en todas las hojas: qué reporte es y número de página (los navegadores que no lo soportan lo ignoran)
 var st=document.createElement("style");st.id="imp-pag";var f="font:8pt Barlow,Arial,sans-serif;color:#5A6055";
 st.textContent='@page{@bottom-left{content:"LYSI · '+tit.replace(/["\\\n\r]/g," ")+'";'+f+'}@bottom-right{content:"Página " counter(page) " de " counter(pages);'+f+'}}';
 document.head.appendChild(st);IMP={oc:oc,ds:ds,st:st};return true;}
function terminarImp(){if(!IMP)return;IMP.oc.forEach(function(s){s.classList.remove("imp-o");});IMP.ds.forEach(function(d){d.open=false;});if(IMP.st.parentNode)IMP.st.parentNode.removeChild(IMP.st);
 document.body.removeAttribute("data-imp");IMP=null;sombras();}
window.addEventListener("afterprint",terminarImp);
function menuImp(v){if(v){var ap=cont.querySelector(".apartado:not([hidden])"),r=document.querySelector('#imp-menu [data-imp="resumen"]');if(r)r.hidden=!ap||!partesImp(ap).ss.length;}
 if(v){var os=document.querySelectorAll("#imp-menu [data-orig]"),ho=hayOriginal(),i;for(i=0;i<os.length;i++)os[i].hidden=!ho;}
 $("imp-menu").hidden=!v;$("imp-btn").setAttribute("aria-expanded",v?"true":"false");}
$("imp-btn").addEventListener("click",function(ev){ev.stopPropagation();menuImp($("imp-menu").hidden);});
// ───────────── Descargar en Excel: arma un .xlsx con lo que muestra la pantalla (tablas, indicadores y textos) ─────────────
var CRCT=null;
function crc32(u){var t=CRCT,c,i,k;if(!t){t=CRCT=[];for(i=0;i<256;i++){c=i;for(k=0;k<8;k++)c=c&1?0xEDB88320^(c>>>1):c>>>1;t[i]=c>>>0;}}c=-1;for(i=0;i<u.length;i++)c=t[(c^u[i])&255]^(c>>>8);return(c^-1)>>>0;}
function comprimir(u){if(!window.CompressionStream)return Promise.resolve(null);
 try{return new Response(new Blob([u]).stream().pipeThrough(new CompressionStream("deflate-raw"))).arrayBuffer().then(function(b){return new Uint8Array(b);},function(){return null;});}catch(e){return Promise.resolve(null);}}
function armarZip(files){return Promise.all(files.map(function(f){return comprimir(f.d);})).then(function(zs){var parts=[],cen=[],off=0;
 files.forEach(function(f,i){var z=zs[i],met=z?8:0,dat=z||f.d,n=utf8(f.n),c=crc32(f.d),h=new Uint8Array(30+n.length),v=new DataView(h.buffer);
  v.setUint32(0,0x04034b50,true);v.setUint16(4,20,true);v.setUint16(6,0x0800,true);v.setUint16(8,met,true);v.setUint16(12,0x21,true);v.setUint32(14,c,true);v.setUint32(18,dat.length,true);v.setUint32(22,f.d.length,true);v.setUint16(26,n.length,true);h.set(n,30);
  var e=new Uint8Array(46+n.length),w=new DataView(e.buffer);w.setUint32(0,0x02014b50,true);w.setUint16(4,20,true);w.setUint16(6,20,true);w.setUint16(8,0x0800,true);w.setUint16(10,met,true);w.setUint16(14,0x21,true);w.setUint32(16,c,true);w.setUint32(20,dat.length,true);w.setUint32(24,f.d.length,true);w.setUint16(28,n.length,true);w.setUint32(42,off,true);e.set(n,46);
  parts.push(h,dat);cen.push(e);off+=h.length+dat.length;});
 var cs=0;cen.forEach(function(e){cs+=e.length;});var fin=new Uint8Array(22),q=new DataView(fin.buffer);q.setUint32(0,0x06054b50,true);q.setUint16(8,files.length,true);q.setUint16(10,files.length,true);q.setUint32(12,cs,true);q.setUint32(16,off,true);
 return new Blob(parts.concat(cen,[fin]),{type:"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"});});}
function xesc(t){return String(t).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g,"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");}
function limpio(el){if(el.querySelector&&el.querySelector("select,input,textarea,button")){var c=el.cloneNode(true),src=el.querySelectorAll("select,input,textarea,button"),dst=c.querySelectorAll("select,input,textarea,button"),i;
  for(i=0;i<src.length;i++){var x=src[i],v=x.tagName==="BUTTON"?"":x.tagName==="SELECT"?((x.selectedOptions&&x.selectedOptions[0])||{}).text||"":x.value||"";dst[i].parentNode.replaceChild(document.createTextNode(v),dst[i]);}el=c;}
 return (el.textContent||"").replace(/[ \t\r\n]+/g," ").replace(/^ +| +$/g,"");}
// Texto de pantalla a número de Excel: miles con punto o espacio fino, decimales con coma, $ y %.
function numero(t){var x=t.replace(/[  ]/g,"").replace(/−/g,"-"),pct=false,mon=false;
 if(!/^[+-]?\$?[+-]?\d[\d.]*(,\d+)?%?$/.test(x))return null;
 if(x.slice(-1)==="%"){pct=true;x=x.slice(0,-1);}if(x.indexOf("$")>=0){mon=true;x=x.replace("$","");}
 var neg=x.charAt(0)==="-",p=x.replace(/^[+-]/,"").split(","),ent=p[0];
 if(ent.indexOf(".")>=0&&!/^\d{1,3}(\.\d{3})+$/.test(ent))return null;
 if(/^0\d/.test(ent)||ent.replace(/\./g,"").length>15)return null;
 var v=Number((neg?"-":"")+ent.replace(/\./g,"")+(p[1]?"."+p[1]:""));if(!isFinite(v))return null;
 var dec=p[1]?p[1].length:0;
 return{v:pct?v/100:v,s:pct?(dec?4:9):mon?(dec?10:5):dec===0?(Math.abs(v)>=10000?2:0):dec===1?8:3};}
function celdaX(t,est){if(t==="")return null;var n=est?null:numero(t);return n?{n:n.v,s:n.s}:{t:t,s:est||0};}
// Recorre una pestaña en el orden en que se lee y devuelve las filas de su hoja.
function filasDe(ap){var F=[],els=ap.querySelectorAll("h1,h2,h3,summary,p,li,.kpi,.pod,figcaption,table"),i,j,k;
 for(i=0;i<els.length;i++){var e=els[i],tg=e.tagName;
  if(e.closest("nav,.subnav,.chips,template")||(tg!=="TABLE"&&e.closest("table"))||(e.closest(".kpi,.pod")&&!e.matches(".kpi,.pod")))continue;
  if(tg==="TABLE"){var trs=e.rows;for(j=0;j<trs.length;j++){var cab=trs[j].parentNode.tagName==="THEAD",fila=[],cs=trs[j].cells;
    for(k=0;k<cs.length;k++){var tx=cab?limpio(cs[k]):conInt(cs[k]);fila.push(cab?(tx?{t:tx,s:7}:{t:"",s:7}):celdaX(tx,0));var sp=cs[k].colSpan||1;while(--sp>0)fila.push(cab?{t:"",s:7}:null);}
    F.push(fila);}F.push([]);continue;}
  if(e.matches(".kpi")){var a=e.querySelector(".kl"),b=e.querySelector(".kv"),c=e.querySelector(".kn");F.push([celdaX(a?limpio(a):"",1),celdaX(b?limpio(b):"",0),celdaX(c?limpio(c):"",11)]);continue;}
  if(e.matches(".pod")){var ps=e.children,fp=[];for(j=0;j<ps.length;j++)fp.push(celdaX(limpio(ps[j]),j?11:1));F.push(fp);continue;}
  var t=conInt(e);if(!t)continue;
  if(tg==="H1"){F.push([{t:t,s:6}]);}
  else if(tg==="H2"){F.push([]);F.push([{t:t,s:6}]);}
  else if(tg==="H3"||tg==="SUMMARY"||tg==="FIGCAPTION"){F.push([]);F.push([{t:t,s:1}]);}
  else F.push([{t:(tg==="LI"?"• ":"")+t,s:11}]);}
 return F;}
function col(i){var s="";i++;while(i>0){var r=(i-1)%26;s=String.fromCharCode(65+r)+s;i=(i-r-1)/26;}return s;}
function hojaXml(F){var anc=[],o=[],i,j;
 for(i=0;i<F.length;i++){var f=F[i],r="";for(j=0;j<f.length;j++){var c=f[j];if(!c)continue;var ref=col(j)+(i+1);
   if(c.n!==undefined)r+='<c r="'+ref+'"'+(c.s?' s="'+c.s+'"':"")+"><v>"+c.n+"</v></c>";
   else{r+='<c r="'+ref+'" t="inlineStr"'+(c.s?' s="'+c.s+'"':"")+'><is><t xml:space="preserve">'+xesc(c.t)+"</t></is></c>";}
   if(c.s!==6&&c.s!==11){var l=c.n!==undefined?String(Math.round(c.n)).length+5:Math.min(c.t.length,60);if(!(anc[j]>=l))anc[j]=l;}}
  o.push('<row r="'+(i+1)+'">'+r+"</row>");}
 var cols="";for(j=0;j<anc.length;j++)cols+='<col min="'+(j+1)+'" max="'+(j+1)+'" width="'+Math.max(10,(anc[j]||0)+2)+'" customWidth="1"/>';
 return'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'+(cols?"<cols>"+cols+"</cols>":"")+"<sheetData>"+o.join("")+"</sheetData></worksheet>";}
var ESTILOS='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><numFmts count="4"><numFmt numFmtId="164" formatCode="&quot;$&quot;#,##0"/><numFmt numFmtId="165" formatCode="&quot;$&quot;#,##0.00"/><numFmt numFmtId="166" formatCode="#,##0.0"/><numFmt numFmtId="167" formatCode="0.0%"/></numFmts>'
 +'<fonts count="4"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="14"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts>'
 +'<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF4B7010"/><bgColor indexed="64"/></patternFill></fill></fills>'
 +'<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="12">'
 +'<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/><xf numFmtId="3" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="4" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
 +'<xf numFmtId="167" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
 +'<xf numFmtId="0" fontId="3" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf><xf numFmtId="166" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="9" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
 +'<xf numFmtId="165" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs></styleSheet>';
function nombreHoja(ap,usados){var b=ap.querySelector(".chips [aria-current=true]")||document.querySelector('#tabs [data-ir="'+ap.id+'"]'),h=ap.querySelector("h1");
 var n=(b?limpio(b):h?limpio(h):ap.id).replace(/[\[\]:*?\/\\]/g," ").slice(0,31).replace(/^'+|'+$/g,"")||"Hoja",base=n,k=2;
 while(usados[n.toLowerCase()]){var suf=" ("+k+++")";n=base.slice(0,31-suf.length)+suf;}usados[n.toLowerCase()]=1;return n;}
function excel(modo){var aps=modo==="todo"?cont.querySelectorAll(".apartado"):cont.querySelectorAll(".apartado:not([hidden])"),msj=$("xls-msj");msj.hidden=true;
 if(!aps.length)return;var usados={},hojas=[],i;for(i=0;i<aps.length;i++)hojas.push({n:nombreHoja(aps[i],usados),x:hojaXml(filasDe(aps[i]))});
 var ct='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
  wb='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>',
  rl='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',fs=[];
 hojas.forEach(function(h,k){var id=k+1;ct+='<Override PartName="/xl/worksheets/sheet'+id+'.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>';
  wb+='<sheet name="'+xesc(h.n).replace(/"/g,"&quot;")+'" sheetId="'+id+'" r:id="rId'+id+'"/>';rl+='<Relationship Id="rId'+id+'" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet'+id+'.xml"/>';
  fs.push({n:"xl/worksheets/sheet"+id+".xml",d:utf8(h.x)});});
 rl+='<Relationship Id="rId'+(hojas.length+1)+'" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>';
 var todos=[{n:"[Content_Types].xml",d:utf8(ct+"</Types>")},{n:"_rels/.rels",d:utf8('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')},
  {n:"xl/workbook.xml",d:utf8(wb+"</sheets></workbook>")},{n:"xl/_rels/workbook.xml.rels",d:utf8(rl)},{n:"xl/styles.xml",d:utf8(ESTILOS)}].concat(fs);
 var nombre=("LYSI "+($("donde").textContent||"Reporte")+" - "+(modo==="todo"?"completo":hojas[0].n)).replace(/[\\\/:*?"<>|]/g," ").replace(/ +/g," ")+".xlsx";
 return armarZip(todos).then(function(blob){var a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=nombre;document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},4000);})
  .catch(function(e){msj.textContent="No se pudo armar el Excel ("+(e&&e.message||e)+").";msj.hidden=false;menuImp(true);});}
document.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest("[data-xls]");if(!b)return;ev.stopPropagation();menuImp(false);var m=b.getAttribute("data-xls");setTimeout(function(){excel(m);},30);});
window.__lysi.excel={filasDe:filasDe,numero:numero};
// ───────────── Herramientas de lectura: buscador, ficha por unidad, novedades del mes, orden y filtro de tablas ─────────────
// No cambian ningún dato publicado: trabajan sobre lo que ya está en pantalla.
function norm(t){t=String(t||"").toLowerCase();try{t=t.normalize("NFD").replace(/[̀-ͯ]/g,"");}catch(e){}return t.replace(/\s+/g," ").trim();}
function nombreAp(ap){var b=ap.querySelector(".chips [aria-current=true]"),h=ap.querySelector("h1"),t=b?limpio(b):h?limpio(h):ap.id;return t.length>44?t.slice(0,42)+"…":t;}
function posic(tr){var o=[],p=0,k;for(k=0;k<tr.cells.length;k++){o.push(p);p+=tr.cells[k].colSpan||1;}return o.join(",");}
function celdaEn(tr,pos){var p=0,k;for(k=0;k<tr.cells.length;k++){if(p===pos)return tr.cells[k];p+=tr.cells[k].colSpan||1;}return null;}
function colDe(cab,rx){var p=0,k;for(k=0;k<cab.cells.length;k++){if(rx.test(norm(cab.cells[k].textContent)))return p;p+=cab.cells[k].colSpan||1;}return -1;}
// Unidades: patente (AB123CD o ABC123) o interno (TR 226, T 042, TK 087, C 011).
var RE_PAT=/^(?:[A-Z]{2}\d{3}[A-Z]{2}|[A-Z]{3}\d{3})$/,RE_INT=/^(TR|TK|TL|T|C)\s?0*(\d{1,3})(?:\s*\(=[^)]*\))?$/;
function unidadDe(t){t=String(t||"").trim();if(!t||t.length>34)return null;var u=t.toUpperCase();if(RE_PAT.test(u))return u;var m=RE_INT.exec(u);return m?m[1]+" "+("00"+m[2]).slice(-3):null;}

// ── Orden y filtro ──
function prepTablas(ap){if(!ap||ap.getAttribute("data-her"))return;ap.setAttribute("data-her","1");
 var ts=ap.querySelectorAll("table"),i,j,k;
 for(i=0;i<ts.length;i++){var t=ts[i],tb=t.tBodies[0];if(!tb)continue;
  for(j=0;j<tb.rows.length;j++){var cs=tb.rows[j].cells;if(!ap.hasAttribute("data-vel"))for(k=0;k<cs.length;k++)if(!cs[k].classList.contains("acn-col")&&unidadDe(limpio(cs[k])))cs[k].classList.add("un");}
  var hd=t.tHead;if(!hd||hd.rows.length!==1)continue;var cab=hd.rows[0],ref=posic(cab),n=0;
  for(j=0;j<tb.rows.length;j++)if(posic(tb.rows[j])===ref)n++;
  if(n<3)continue;
  for(k=0;k<cab.cells.length;k++)if(limpio(cab.cells[k])&&!cab.cells[k].classList.contains("acn-col")){cab.cells[k].classList.add("ord");cab.cells[k].setAttribute("tabindex","0");cab.cells[k].setAttribute("title","Ordenar por esta columna");}
  var tw=t.closest(".tw");
  var pv=tw&&tw.previousElementSibling;
  if(n>=12&&tw&&!(pv&&pv.classList.contains("filt"))){var f=document.createElement("div");f.className="filt";
   f.innerHTML='<input type="search" placeholder="Filtrar esta tabla…" aria-label="Filtrar esta tabla" autocomplete="off"><span role="status"></span>';tw.parentNode.insertBefore(f,tw);}
  // Informe de mantenimiento: una tabla de más de PLG_MAX filas muestra las primeras PLG_VER y un botón para ver todas
  var nd=0;for(j=0;j<tb.rows.length;j++)if(posic(tb.rows[j])===ref&&!esTotal(tb.rows[j]))nd++;
  if(ap.classList.contains("gst")&&nd>PLG_MAX&&tw&&!t.classList.contains("plg")){t.classList.add("plg");t.setAttribute("data-n",nd);
   var b=document.createElement("button");b.type="button";b.className="vermas";tw.parentNode.insertBefore(b,tw.nextSibling);plegar(t);}}}
var PLG_MAX=15,PLG_VER=10;
function esTotal(r){var c=r.cells[0];return r.classList.contains("gtot")||(c&&/^(sub)?total\b/i.test(limpio(c)));}
// Marca qué filas quedan ocultas. Con el filtro escrito o con «Ver todas» abierto no oculta nada. Solo cambia la vista.
function plegar(t){if(!t||!t.classList.contains("plg"))return;var tw=t.closest(".tw"),b=tw&&tw.nextElementSibling,f=tw&&tw.previousElementSibling,
  q=f&&f.classList.contains("filt")&&f.firstChild.value.trim(),abierta=t.hasAttribute("data-abierta"),rs=t.tBodies[0].rows,ref=posic(t.tHead.rows[0]),v=0,i;
 for(i=0;i<rs.length;i++){var r=rs[i],ult=i===rs.length-1;
  if(q||abierta||(ult&&esTotal(r))){r.classList.remove("pl");continue;}
  r.classList.toggle("pl",v>=PLG_VER);if(posic(r)===ref&&!esTotal(r))v++;}
 if(b&&b.classList.contains("vermas")){b.hidden=!!q;b.textContent=abierta?"Ver menos":"Ver las "+t.getAttribute("data-n")+" filas";b.setAttribute("aria-expanded",abierta?"true":"false");}
 sombras();}
document.addEventListener("click",function(ev){var b=ev.target&&ev.target.closest&&ev.target.closest(".vermas");if(!b)return;var tw=b.previousElementSibling,t=tw&&tw.querySelector("table.plg");if(!t)return;
 if(t.hasAttribute("data-abierta"))t.removeAttribute("data-abierta");else t.setAttribute("data-abierta","1");plegar(t);
 if(!t.hasAttribute("data-abierta")){try{tw.scrollIntoView({block:"nearest"});}catch(e){}}});
function claveOrden(t){if(!t||t==="—"||t==="-")return null;var n=numero(t);if(n)return{n:n.v};
 var m=/^(\d{1,2})\/(\d{1,2})(?:\/(\d{2,4}))?(?:\s+(\d{1,2}):(\d\d))?/.exec(t);if(m)return{n:(Number(m[3]||2000)*372+Number(m[2])*31+Number(m[1]))*1440+Number(m[4]||0)*60+Number(m[5]||0)};
 return{s:norm(t)};}
function ordenar(th){var cab=th.parentNode,t=cab.closest("table"),tb=t.tBodies[0],ref=posic(cab),pos=0,k;
 for(k=0;k<cab.cells.length&&cab.cells[k]!==th;k++)pos+=cab.cells[k].colSpan||1;
 var rows=Array.prototype.slice.call(tb.rows),a=th.getAttribute("aria-sort"),dir=a==="ascending"?"descending":a==="descending"?"":"ascending";
 rows.forEach(function(r,i){if(!r.hasAttribute("data-o"))r.setAttribute("data-o",i);});
 rows.sort(function(x,y){return x.getAttribute("data-o")-y.getAttribute("data-o");});
 for(k=0;k<cab.cells.length;k++)cab.cells[k].removeAttribute("aria-sort");
 if(dir){th.setAttribute("aria-sort",dir);var sg=dir==="ascending"?1:-1,out=[],seg=[];
  var cerrar=function(){seg.sort(function(x,y){var p=x.k,q=y.k;if(!p||!q)return p?-1:q?1:x.i-y.i;
    if(p.n!==undefined&&q.n!==undefined)return (p.n-q.n)*sg||x.i-y.i;if(p.n!==undefined)return -1;if(q.n!==undefined)return 1;return p.s.localeCompare(q.s,"es")*sg||x.i-y.i;});
   seg.forEach(function(z){out.push(z.r);});seg=[];};
  rows.forEach(function(r,i){if(posic(r)===ref){var c=celdaEn(r,pos);seg.push({r:r,i:i,k:claveOrden(c?limpio(c):"")});}else{cerrar();out.push(r);}});cerrar();rows=out;}
 rows.forEach(function(r){tb.appendChild(r);});plegar(t);sombras();}
function filtrar(inp){var f=inp.parentNode,tw=f.nextElementSibling,t=tw&&tw.querySelector("table");if(!t||!t.tHead)return;var ref=posic(t.tHead.rows[0]),q=norm(inp.value),ws=q?q.split(" "):[],rs=t.tBodies[0].rows,n=0,v=0,i;
 for(i=0;i<rs.length;i++){if(posic(rs[i])!==ref)continue;n++;var tx=norm(rs[i].textContent+" "+Array.prototype.map.call(rs[i].querySelectorAll("[data-int]"),function(x){return x.getAttribute("data-int");}).join(" ")),ok=ws.every(function(w){return tx.indexOf(w)>=0;});rs[i].hidden=!ok;if(ok)v++;}
 f.lastChild.textContent=q?v+" de "+n+" filas":"";plegar(t);sombras();}
document.addEventListener("input",function(ev){var t=ev.target;if(t&&t.parentNode&&t.parentNode.classList&&t.parentNode.classList.contains("filt"))filtrar(t);});

// ── Novedades del mes ──
function mill(v){var a=Math.abs(v);return(v<0?"−":"")+"$"+(a>=1e6?(a/1e6).toFixed(1).replace(".",",")+" M":String(Math.round(a)).replace(/\B(?=(\d{3})+(?!\d))/g,"."));}
function varia(a,b){if(!b)return"";var p=(a/b-1)*100;return(p>=0?"+":"−")+Math.abs(p).toFixed(1).replace(".",",")+" %";}
function lista(xs,max){max=max||8;return xs.slice(0,max).join(", ")+(xs.length>max?" y "+(xs.length-max)+" más":"");}
function cajaNov(tit,ls,pie){var d=document.createElement("div");d.className="nov";d.innerHTML="<h3>"+esc(tit)+"</h3><ul>"+ls.map(function(x){return"<li>"+x+"</li>";}).join("")+"</ul>"+(pie?"<p>"+esc(pie)+"</p>":"");return d;}
function mesDeH1(ap){var h=ap.querySelector("h1"),w=h?norm(h.textContent).split(" ")[0]:"";return MESES.indexOf(w)>0?w:"";}
function novedades(){var i,k;
 // Informe de mantenimiento: cada hoja de mes contra la del mes anterior
 var gs=cont.querySelectorAll(".apartado.gst"),prev=null;
 for(i=0;i<gs.length;i++){var ap=gs[i],mes=mesDeH1(ap);if(!mes){prev=null;continue;}
  var kp=ap.querySelector(".kpis"),act={mes:mes,k:{},top:null};if(!kp){prev=null;continue;}
  Array.prototype.forEach.call(kp.querySelectorAll(".kpi"),function(x){var l=x.querySelector(".kl"),v=x.querySelector(".kv"),n=v&&numero(limpio(v));if(l&&n)act.k[norm(l.textContent)]=n.v;});
  var ts=ap.querySelectorAll("table");for(k=0;k<ts.length&&!act.top;k++){var hd=ts[k].tHead&&ts[k].tHead.rows[0];if(!hd)continue;var cp=colDe(hd,/^proveedor$/),ct=colDe(hd,/^total$/),r=ts[k].tBodies[0]&&ts[k].tBodies[0].rows[0];
   if(cp>=0&&ct>=0&&r){var a=celdaEn(r,cp),b=celdaEn(r,ct),nb=b&&numero(limpio(b));if(a&&nb)act.top={n:limpio(a),v:nb.v};}}
  if(prev&&MESES.indexOf(mes)===MESES.indexOf(prev.mes)+1){var ls=[];
   [["mantenimiento","Mantenimiento"],["gomeria","Gomería"],["total general","Total general"]].forEach(function(p){var x=act.k[p[0]],y=prev.k[p[0]];if(x===undefined||y===undefined)return;
    ls.push("<b>"+p[1]+":</b> "+esc(mill(x))+(y?", "+esc(varia(x,y))+" contra "+esc(prev.mes)+" ("+esc(mill(y))+")":x?"; en "+esc(prev.mes)+" no hubo gasto":"; igual que en "+esc(prev.mes))+".");});
   var o1=act.k["os del mes"],o0=prev.k["os del mes"];if(o1!==undefined&&o0!==undefined)ls.push("<b>Órdenes de servicio:</b> "+o1+" ("+esc(prev.mes)+": "+o0+").");
   if(act.top&&prev.top)ls.push("<b>Proveedor con más gasto:</b> "+esc(act.top.n)+" ("+esc(mill(act.top.v))+")"+(norm(act.top.n)===norm(prev.top.n)?", igual que en "+esc(prev.mes):"; en "+esc(prev.mes)+" fue "+esc(prev.top.n)+" ("+esc(mill(prev.top.v))+")")+".");
   if(ls.length&&!ap.querySelector(".nov"))kp.parentNode.insertBefore(cajaNov("Novedades contra "+prev.mes,ls,"Comparación hecha por la aplicación con los indicadores de cada mes."),kp.nextSibling);}
  prev=act;}
 // Combustible: unidades que cambiaron de estado contra el mes anterior
 var ms=cont.querySelectorAll(".apartado[id^=m]"),ant=null;
 for(i=0;i<ms.length;i++){var m=/^m(\d{4})(\d\d)$/.exec(ms[i].id);if(!m){ant=null;continue;}
  var sec=document.getElementById(ms[i].id+"-unidades"),t=sec&&sec.querySelector("table"),hd2=t&&t.tHead&&t.tHead.rows[0],cu=hd2?colDe(hd2,/^unidad$/):-1,ce=hd2?colDe(hd2,/^estado$/):-1,est={},hay=false;
  if(cu>=0&&ce>=0)Array.prototype.forEach.call(t.tBodies[0].rows,function(r){var a=celdaEn(r,cu),b=celdaEn(r,ce);if(a&&b){var e=limpio(b).toLowerCase(),ne=norm(e);est[limpio(a)]=e;if(ne==="critico"||ne==="normal"||ne==="atencion")hay=true;}});
  var yo={i:Number(m[1])*12+Number(m[2]),est:est,hay:hay,n:limpio(ms[i].querySelector("h1")||ms[i]).split(" ")[0].toLowerCase()};
  if(ant&&ant.hay&&hay&&yo.i===ant.i+1){var ent=[],sal=[],inv=[],nue=[],fue=[],u;
   for(u in est){var e0=ant.est[u],e1=est[u];var c1=norm(e1)==="critico",c0=norm(e0)==="critico";if(e0===undefined){nue.push(u);if(c1)ent.push(u+" (nueva)");continue;}
    if(c1&&!c0)ent.push(u+" (era "+e0+")");if(c0&&!c1)sal.push(u+" (ahora "+e1+")");if(e1==="a investigar"&&e0!=="a investigar")inv.push(u);}
   for(u in ant.est)if(est[u]===undefined)fue.push(u);
   var l2=[];l2.push("<b>Pasaron a crítico:</b> "+(ent.length?esc(lista(ent)):"ninguna")+".");l2.push("<b>Salieron de crítico:</b> "+(sal.length?esc(lista(sal)):"ninguna")+".");
   if(inv.length)l2.push("<b>Nuevas a investigar:</b> "+esc(lista(inv))+".");
   if(nue.length||fue.length)l2.push("<b>Altas y bajas en la medición:</b> "+(nue.length?nue.length+" que no estaban en "+esc(ant.n)+" ("+esc(lista(nue,6))+")":"sin altas")+"; "+(fue.length?fue.length+" que ya no figuran ("+esc(lista(fue,6))+")":"sin bajas")+".");
   var rs=document.getElementById(ms[i].id+"-resumen"),ld=rs&&(rs.querySelector(".ley")||rs.querySelector(".lead")||rs.querySelector("h2"));
   if(ld&&!rs.querySelector(".nov"))ld.parentNode.insertBefore(cajaNov("Novedades contra "+ant.n,l2,""),ld.nextSibling);}
  ant=yo;}}

// ── Buscador ──
function indice(){if(IDX)return IDX;IDX=[];var aps=cont.querySelectorAll(".apartado"),i,j;
 for(i=0;i<aps.length;i++){var nm=nombreAp(aps[i]),rs=aps[i].querySelectorAll("tbody tr,summary");for(j=0;j<rs.length;j++){var t=rs[j].tagName==="TR"?Array.prototype.map.call(rs[j].cells,conInt).filter(function(x){return x;}).join(" · "):conInt(rs[j]);if(t)IDX.push({a:aps[i],n:nm,e:rs[j],t:t,k:norm(t)});}}return IDX;}
function recorte(t,k,q){var p=k.indexOf(q),ok=t.length===k.length,a=Math.max(0,p-40),b=Math.min(t.length,a+130),s=t.slice(a,b);
 if(!ok)return esc((a?"…":"")+s);var r=p-a;return(a?"…":"")+esc(s.slice(0,r))+"<mark>"+esc(s.slice(r,r+q.length))+"</mark>"+esc(s.slice(r+q.length))+(b<t.length?"…":"");}
function buscar(){var q=norm($("bus").value),res=$("bus-res");HALL=[];if(q.length<2){res.hidden=true;res.innerHTML="";return;}
 var ix=indice(),por={},ord=[],tot=0,i,h="";
 for(i=0;i<ix.length;i++){if(ix[i].k.indexOf(q)<0)continue;tot++;var id=ix[i].a.id;if(!por[id]){por[id]={n:ix[i].n,c:0,v:[]};ord.push(id);}por[id].c++;if(por[id].v.length<6)por[id].v.push(ix[i]);}
 if(!tot)h="<p>No hay resultados para «"+esc($("bus").value.trim())+"» en este reporte.</p>";
 else{h="<p>"+tot+(tot===1?" resultado":" resultados")+" en "+ord.length+(ord.length===1?" pestaña":" pestañas")+"</p>";
  ord.forEach(function(id){var g=por[id];h+="<h4>"+esc(g.n)+" · "+g.c+"</h4>";g.v.forEach(function(x){h+='<button type="button" data-hall="'+HALL.length+'">'+recorte(x.t,x.k,q)+"</button>";HALL.push(x);});
   if(g.c>g.v.length)h+="<p>y "+(g.c-g.v.length)+" más en esta pestaña: afiná la búsqueda o usá el filtro de la tabla.</p>";});}
 res.innerHTML=h;res.hidden=false;}
function irA(x){$("bus-res").hidden=true;mostrar(x.a.id,false);var e=x.e,d=e.closest("details");while(d){d.open=true;d=d.parentNode.closest?d.parentNode.closest("details"):null;}
 if(e.hidden){var tw=e.closest(".tw"),f=tw&&tw.previousElementSibling;if(f&&f.classList.contains("filt")){f.firstChild.value="";filtrar(f.firstChild);}}
 var tp=e.closest("table.plg");if(tp&&(e.closest("tr.pl")||e.classList.contains("pl"))){tp.setAttribute("data-abierta","1");plegar(tp);}
 setTimeout(function(){try{e.scrollIntoView({block:"center",behavior:"auto"});}catch(err){e.scrollIntoView();}e.classList.add("hit");setTimeout(function(){e.classList.remove("hit");},2700);sombras();},80);}
function barraBus(v){$("bus-barra").hidden=!v;$("bus-btn").setAttribute("aria-expanded",v?"true":"false");if(v){setTimeout(function(){try{$("bus").focus();}catch(e){}},30);}else{$("bus").value="";$("bus-res").hidden=true;}medir();}
var BT=0;$("bus").addEventListener("input",function(){clearTimeout(BT);BT=setTimeout(buscar,180);});
$("bus").addEventListener("keydown",function(ev){if(ev.key==="Enter"){ev.preventDefault();clearTimeout(BT);buscar();if(HALL.length)irA(HALL[0]);}if(ev.key==="Escape"){ev.stopPropagation();barraBus(false);$("bus-btn").focus();}});
$("bus").addEventListener("focus",function(){if($("bus-res").innerHTML)$("bus-res").hidden=false;});
$("bus-btn").addEventListener("click",function(ev){ev.stopPropagation();barraBus($("bus-barra").hidden);});

// ── Interno de cada unidad (pedido de Ivo, 10/12/2026: en las oficinas se manejan con patente y número de interno) ──
// La lista Interno ↔ Patente se carga en Administración y viaja cifrada en las cajas «flota_combustible» y «flota_gastos»
// (con la llave de cada informe): el sitio público no la muestra. Al lado de cada patente se ve su interno, y al lado de
// cada interno su patente, salvo que la fila ya tenga los dos. Es de pantalla: no cambia el texto de las celdas.
function flotaPat(t){return String(t||"").toUpperCase().replace(/[^A-Z0-9]/g,"");}
function flotaInt(t){t=String(t||"").replace(/\s+/g," ").trim();return unidadDe(t)||t.toUpperCase();}
function flotaMapa(l){var u={};(l||[]).forEach(function(x){u[x[1]]=x[0];});return u;}
function flotaUsar(u){var p={},i={},k;for(k in (u||{})){p[k]=u[k];i[u[k]]=k;}FLOTA={p:p,i:i};IDX=null;
 marcarInt(cont);Array.prototype.forEach.call(cont.querySelectorAll(".apartado"),function(a){a.setAttribute("data-fl","1");});
 if(!$("ficha").hidden)marcarInt($("ficha-c"));}
function flotaIniciar(id,llave){var c=LYSI.cajas&&LYSI.cajas["flota_"+id];if(!c)return;
 abrir(c,llave).then(function(t){if(!CLAVE||CLAVE.k!==llave)return;flotaUsar((JSON.parse(t)||{}).u);}).catch(function(){/* sin internos: el informe se lee igual */});}
function otroDe(u){return FLOTA&&u?(FLOTA.p[u]||FLOTA.i[u]||null):null;}
function marcarInt(root){if(!FLOTA||!root)return;var rs=root.querySelectorAll("tbody tr"),i,k;
 for(i=0;i<rs.length;i++){var cs=rs[i].cells,us={},cand=[];
  for(k=0;k<cs.length;k++){var c=cs[k];if(c.classList.contains("acn-col")||c.textContent.length>60)continue;var el=c,u=unidadDe(limpio(c));
   if(!u){var b=c.querySelector("b");if(b){u=unidadDe(limpio(b));el=b;}}
   if(u){us[u]=1;cand.push([el,u]);}}
  cand.forEach(function(x){var o=otroDe(x[1]);if(o&&!us[o])x[0].setAttribute("data-int",o);});}
 Array.prototype.forEach.call(root.querySelectorAll("summary b"),function(b){var u=unidadDe(limpio(b)),o=otroDe(u);if(o&&limpio(b.parentNode).toUpperCase().indexOf(o)<0)b.setAttribute("data-int",o);});}
// Texto de un elemento con el interno al lado de la unidad (buscador, Excel).
function conInt(el){var t=limpio(el),xs=[];if(el.hasAttribute&&el.hasAttribute("data-int"))xs.push(el);if(el.querySelectorAll)Array.prototype.push.apply(xs,el.querySelectorAll("[data-int]"));
 xs.forEach(function(x){var u=limpio(x),o=x.getAttribute("data-int"),p=u?t.indexOf(u):-1;t=p>=0?t.slice(0,p+u.length)+" · "+o+t.slice(p+u.length):t+" · "+o;});return t;}

// ── Ficha por unidad ──
function docDe(v){if(!v.d){v.d=document.createElement("div");v.d.innerHTML=v.h;}return v.d;}
function mapaUnidades(root,M){var rs=root.querySelectorAll("tbody tr"),i,k;for(i=0;i<rs.length;i++){var p=null,n=null,cs=rs[i].cells;if(cs.length<2)continue;
  for(k=0;k<cs.length&&k<6;k++){var u=unidadDe(limpio(cs[k]));if(!u)continue;if(RE_PAT.test(u)){if(!p)p=u;}else if(!n)n=u;}
  if(p&&n){if(!M[p])M[p]=n;if(!M[n])M[n]=p;}}}
function recolectar(root,claves,rep,G,ord){var aps=root.querySelectorAll(".apartado"),i,j,k,r;
 for(i=0;i<aps.length;i++){if(aps[i].id==="acn-hoja")continue;var nm=nombreAp(aps[i]),ts=aps[i].querySelectorAll("table");
  for(j=0;j<ts.length;j++){var t=ts[j],tb=t.tBodies[0];if(!tb)continue;var hd=t.tHead&&t.tHead.rows[t.tHead.rows.length-1],det=t.closest("details"),sm=det&&det.querySelector("summary");
   for(r=0;r<tb.rows.length;r++){var cs=tb.rows[r].cells,ok=false;for(k=0;k<cs.length&&!ok;k++){var u=unidadDe(limpio(cs[k]));if(u&&claves[u])ok=true;}
    if(!ok)continue;var sec=t.closest("section"),h2=sec&&sec.querySelector("h2"),tit=h2?limpio(h2):nm,sig=rep+"|"+tit+"|"+(hd?limpio(hd):"")+"|"+(sm?1:0);
    if(!G[sig]){G[sig]={rep:rep,tit:tit,hd:hd,sm:!!sm,rows:[]};ord.push(sig);}
    if(G[sig].rows.length<400)G[sig].rows.push({n:nm,r:tb.rows[r],s:sm?limpio(sm).split(" · ")[0]:""});}}}}
function abrirFicha(u){var M={},claves={},G={},ord=[],otros=[],faltan=[],k,act=CLAVE&&CLAVE.id;
 mapaUnidades(cont,M);for(k in VISTOS)if(k!==act)mapaUnidades(docDe(VISTOS[k]),M);
 claves[u]=1;if(M[u])claves[M[u]]=1;var ot=otroDe(u);if(ot)claves[ot]=1;
 recolectar(cont,claves,$("donde").textContent,G,ord);
 for(k in VISTOS)if(k!==act){recolectar(docDe(VISTOS[k]),claves,VISTOS[k].n,G,ord);otros.push(VISTOS[k].n);}
 Array.prototype.forEach.call(document.querySelectorAll("[data-caja]"),function(f){var id=f.getAttribute("data-caja");if(id!==act&&!VISTOS[id]&&LYSI.cajas&&LYSI.cajas[id])faltan.push(f.getAttribute("data-nombre"));});
 var h="",rep="",tot=0;
 ord.forEach(function(sig){var g=G[sig];if(g.rep!==rep){rep=g.rep;h+='<p class="rep">'+esc(rep)+"</p>";}tot+=g.rows.length;
  h+="<h3>"+esc(g.tit||"Detalle")+"<small>"+g.rows.length+(g.rows.length===1?" fila":" filas")+'</small></h3><div class="tw"><table><thead><tr><th>Pestaña</th>'+(g.sm?"<th>Detalle</th>":"")+(g.hd?g.hd.innerHTML:"")+"</tr></thead><tbody>";
  g.rows.forEach(function(x){h+='<tr><td class="l">'+esc(x.n)+"</td>"+(g.sm?'<td class="l">'+esc(x.s)+"</td>":"")+x.r.innerHTML+"</tr>";});h+="</tbody></table></div>";});
 if(!tot)h+='<p class="nota">No hay filas de esta unidad en lo que está cargado.</p>';
 if(faltan.length)h+='<p class="nota">Para ver acá también lo de «'+esc(faltan.join("» y «"))+'» sobre esta unidad, entrá una vez a ese reporte con su contraseña y volvé: queda disponible hasta que cierres o recargues la página.</p>';
 $("ficha-t").textContent="Unidad "+u+((ot||M[u])?" · "+(ot||M[u]):"");$("ficha-c").innerHTML=(ACN?'<div id="ficha-acn"></div>':"")+h;
 Array.prototype.forEach.call($("ficha-c").querySelectorAll(".acn-col"),function(x){x.remove();});marcarInt($("ficha-c"));if(ACN){ACN_F=claves;acnFicha();acnRefrescar();}var f=$("ficha");f.hidden=false;f.querySelector(".fi").scrollTop=0;document.body.style.overflow="hidden";enfocar($("ficha-x"));}
// Dentro de un mes de Combustible, tocar una patente lleva a su bloque en «Historial de cargas» de ese mes.
// Fuera de un mes (evaluación anual, mantenimiento, acciones) o si la unidad no tiene bloque, se abre la ficha.
function irHist(td,u){var ap=td.closest(".apartado");if(!ap||!(/^m\d{6}$/.test(ap.id)||ap.id==="ral"))return false;
 var sec=document.getElementById(ap.id==="ral"?"ral-unidades":ap.id+"-historial");if(!sec)return false;
 var d=sec.querySelector('details[data-u="'+u+'"]');
 if(!d){var M={};mapaUnidades(ap,M);if(M[u])d=sec.querySelector('details[data-u="'+M[u]+'"]');}
 if(!d||td.closest("details")===d)return false;
 d.open=true;var sm=d.querySelector("summary");
 setTimeout(function(){var z=sm||d,y=z.getBoundingClientRect().top+window.pageYOffset-Math.max(90,window.innerHeight*0.22);try{window.scrollTo({top:y,behavior:"auto"});}catch(err){window.scrollTo(0,y);}if(sm){sm.classList.remove("hit");void sm.offsetWidth;sm.classList.add("hit");setTimeout(function(){sm.classList.remove("hit");},2700);}sombras();},40);
 return true;}
function cerrarFicha(){ACN_F=null;var f=$("ficha");if(f.hidden)return;f.hidden=true;$("ficha-c").innerHTML="";document.body.style.overflow="";}
$("ficha").addEventListener("click",function(ev){if(ev.target===ev.currentTarget||ev.target.id==="ficha-x")cerrarFicha();});
document.addEventListener("click",function(ev){var c=ev.target.closest&&ev.target.closest.bind(ev.target);if(!c)return;
 var hb=c("[data-hall]");if(hb){var x=HALL[Number(hb.getAttribute("data-hall"))];if(x)irA(x);return;}
 var th=c("th.ord");if(th&&!c("#ficha")){ordenar(th);return;}
 var fb=c("[data-ficha]");if(fb&&!c("#ficha")){abrirFicha(fb.getAttribute("data-ficha"));return;}
 var td=c("td.un");if(td&&!c("#ficha")&&!(window.getSelection&&String(window.getSelection()))){var u=unidadDe(limpio(td));if(u&&!irHist(td,u))abrirFicha(u);return;}
 var ob=c("[data-orig]");if(ob){ev.stopPropagation();menuImp(false);original(ob.getAttribute("data-orig"));return;}
 if(!$("bus-res").hidden&&!c("#bus-barra"))$("bus-res").hidden=true;});
// ── Acciones por unidad ──
// La app es estática: lo que escribe la gente no va en datos.json, sino en acciones.json, cifrado, en un repositorio
// privado aparte. La conexión (ADM.acciones = {o, r, t, k}) viaja en la caja «acciones», sellada con la llave de Combustible.
// Una acción: {id, mes:"2026-10", unidad, texto, estado:"pendiente"|"seguimiento"|"hecha", autor, creado, mod_por, mod_en, hecha_por, hecha_en}.
// De un chofer: {tipo:"chofer", chofer:"APELLIDO NOMBRE", …} en lugar de unidad (se carga en la pestaña «Choferes» de cada mes).
// «Seguimiento» es una anotación que acompaña a la unidad o al chofer mes a mes: no es algo para hacer, no se marca hecha
// con un toque y en la hoja «Acciones» va junto con las pendientes.
// Cada escritura relee el archivo primero: si no abre, no se pisa, y si dos personas guardan juntas, reintenta sobre lo nuevo.
var ACN=null,ACN_F=null,ACN_T=null;
function acnValida(x){return x&&typeof x==="object"&&typeof x.id==="string"&&(x.tipo==="chofer"?typeof x.chofer==="string"&&x.chofer!=="":typeof x.unidad==="string")&&typeof x.texto==="string"&&/^\d{4}-\d{2}$/.test(x.mes)&&(x.estado==="pendiente"||x.estado==="seguimiento"||x.estado==="hecha");}
function acnCh(x){return x.tipo==="chofer";}
function acnCk(t){return String(t||"").toUpperCase().replace(/\s+/g," ").trim();}
function acnOrden(e){return e==="pendiente"?0:e==="seguimiento"?1:2;}
function acnQuien(x){return acnCh(x)?x.chofer:x.unidad;}
function acnError(e){var s=e&&e.st;
 if(s===401)return "El token de las acciones venció o fue revocado: hay que cargar uno nuevo en Administración.";
 if(s===403||s===404)return "GitHub no deja usar el repositorio de las acciones: revisá el token en Administración.";
 if(e&&e.message==="clave")return "El archivo de acciones no abre con la llave guardada. No se modificó nada.";
 if(e&&e.message==="grande")return "El archivo de acciones superó el tamaño que la app puede leer.";
 return "No hay conexión con GitHub. Probá de nuevo.";}
function acnFallo(r){var e=new Error("github");e.st=r.status;return e;}
function acnLeer(a){return ghApi(a.g,"/contents/acciones.json?t="+Date.now(),{cache:"no-store"}).then(function(r){
  if(r.status===404)return {items:[],otros:[],sha:null};if(!r.ok)throw acnFallo(r);
  return r.json().then(function(j){if(!j.content)throw new Error("grande");var txt=new TextDecoder().decode(b64(j.content.replace(/\s/g,"")));
   return abrir(JSON.parse(txt),a.k).then(function(s){var d=JSON.parse(s),xs=Array.isArray(d.items)?d.items:[];return {items:xs.filter(acnValida),otros:xs.filter(function(x){return !acnValida(x);}),sha:j.sha};});});});}
function acnIniciar(llave,mail){ACN=null;var c=LYSI.cajas&&LYSI.cajas.acciones;if(!c)return;
 abrir(c,llave).then(function(t){if(!CLAVE||CLAVE.k!==llave)return;var x=JSON.parse(t);
  ACN={g:{o:x.o,r:x.r,t:x.t},k:b64(x.k),mail:mail||"",items:[],ok:false,err:"",mapa:{},fil:{e:"todas",t:"todo",m:""},cola:Promise.resolve()};mapaUnidades(cont,ACN.mapa);acnColumna();acnHojaCrear();acnPintar();acnRefrescar();})
  .catch(function(){/* sin la columna: el informe se sigue leyendo igual */});}
function acnRefrescar(){var a=ACN;if(!a)return Promise.resolve();
 return a.cola=a.cola.then(function(){return acnLeer(a);}).then(function(d){a.items=d.items;a.ok=true;a.err="";},function(e){a.err=acnError(e);}).then(function(){if(ACN===a)acnPintar();});}
function acnGuardar(fn){var a=ACN;
 function intento(n){return acnLeer(a).then(function(d){fn(d.items);
   return cifrar(JSON.stringify({v:1,items:d.items.concat(d.otros||[])}),a.k,true).then(function(c){var b={message:"Acciones",content:a64(utf8(JSON.stringify(c)))};if(d.sha)b.sha=d.sha;
    return ghApi(a.g,"/contents/acciones.json",{method:"PUT",body:JSON.stringify(b)});}).then(function(r){
    if((r.status===409||r.status===422)&&n<3)return intento(n+1);if(!r.ok)throw acnFallo(r);a.items=d.items;a.ok=true;a.err="";});});}
 var pr=a.cola.then(function(){return intento(1);});a.cola=pr.catch(function(){});return pr;}
function acnYo(x,campo){x[campo+"_por"]=ACN.mail;x[campo+"_en"]=new Date().toISOString();}
function acnDe(items,id){return items.filter(function(x){return x.id===id;})[0];}
function acnClaves(u){var c={},o=otroDe(u);c[u]=1;if(ACN.mapa[u])c[ACN.mapa[u]]=1;if(o)c[o]=1;return c;}
function acnMes(m){return MESES[Number(m.slice(5))]+" "+m.slice(0,4);}
function acnFecha(s){var d=new Date(s);return s&&!isNaN(d)?("0"+d.getDate()).slice(-2)+"/"+("0"+(d.getMonth()+1)).slice(-2)+"/"+d.getFullYear():"";}
function acnNombre(m){m=String(m||"");return m.split("@")[0]||"sin firma";}
function acnItem(x,ver){var es=x.estado,hec=es==="hecha",det=[];if(ver)det.push("De "+acnMes(x.mes));
 det.push(hec&&x.hecha_en?"Hecha el "+acnFecha(x.hecha_en)+" por "+acnNombre(x.hecha_por):"Cargó "+acnNombre(x.autor)+" el "+acnFecha(x.creado));
 var cl=hec?"hec":es==="seguimiento"?"seg":"pen",et=hec?"Hecha":es==="seguimiento"?"Seguimiento":"Pendiente",ti=hec?"Tocá para volver a pendiente":es==="seguimiento"?"Anotación de seguimiento: tocá para cambiarla":"Tocá para marcarla como hecha";
 return '<div class="acn-it" data-acn-id="'+esc(x.id)+'"><button type="button" class="acn-est '+cl+'" data-acn-a="est" title="'+ti+'">'+et+'</button><span class="acn-tx">'+esc(x.texto)+"</span><small>"+esc(det.join(" · "))
  +' &nbsp;<button type="button" class="acn-ln" data-acn-a="ed">Editar</button><button type="button" class="acn-ln" data-acn-a="del">Borrar</button></small></div>';}
function acnEditor(x){var es=x?x.estado:"pendiente";function op(v,t){return '<option value="'+v+'"'+(es===v?" selected":"")+">"+t+"</option>";}
 return '<div class="acn-ed"'+(x?' data-acn-id="'+esc(x.id)+'"':"")+'><textarea maxlength="500" aria-label="Qué acción se va a tomar o qué hay que seguir" placeholder="Qué se va a hacer, o qué hay que seguir mes a mes">'+esc(x?x.texto:"")+'</textarea><div class="fl"><select aria-label="Estado de la acción" title="Seguimiento: una anotación para seguir con el paso de los meses, no algo puntual para hacer">'+op("pendiente","Pendiente")+op("seguimiento","Seguimiento")+op("hecha","Hecha")+'</select><button type="button" class="btn mini" data-acn-a="ok">Guardar</button><button type="button" class="acn-ln" data-acn-a="no">Cancelar</button></div></div>';}
// Agrega la columna a la tabla de cada mes («Consumo por unidad vs ideal» y la de «Choferes»). Es de pantalla: no cambia ni el
// reporte cifrado ni sus números. En «Choferes» hay una fila por chofer y unidad: las acciones son del chofer y salen en todas sus filas.
function acnColumna(){
 function poner(s,t,ult,celda){var m=/^m(\d{4})(\d{2})-/.exec(s.id);if(!m||!t||!t.tHead||!t.tBodies[0]||t.tHead.querySelector(".acn-col"))return;
  var th=document.createElement("th");th.className="l acn-col";th.textContent="Acciones";th.setAttribute("scope","col");var cab=t.tHead.rows[0],po=cab.cells.length-1;if(!ult.test(norm(cab.cells[po].textContent)))po=cab.cells.length;cab.insertBefore(th,cab.cells[po]||null);
  Array.prototype.forEach.call(t.tBodies[0].rows,function(r){var td=r.insertCell(Math.min(po,r.cells.length));td.className="l acn-col";td.setAttribute("data-acn-m",m[1]+"-"+m[2]);celda(r,td);});
  var av=document.createElement("p");av.className="nota acn-aviso";av.setAttribute("role","status");var tw=t.closest(".tw"),an=tw.previousElementSibling;tw.parentNode.insertBefore(av,an&&an.classList.contains("filt")?an:tw);}
 Array.prototype.forEach.call(cont.querySelectorAll('section[id$="-unidades"]'),function(s){poner(s,s.querySelector("table.unid"),/observacion/,function(r,td){td.setAttribute("data-acn-u",unidadDe(limpio(r.cells[0]))||limpio(r.cells[0]));});});
 Array.prototype.forEach.call(cont.querySelectorAll('section[id$="-choferes"]'),function(s){var t=s.querySelector("table");if(!t||!t.tHead||!/chofer/.test(norm(t.tHead.textContent)))return;
  var cab=t.tHead.rows[0],ic=-1,k;for(k=0;k<cab.cells.length;k++)if(norm(cab.cells[k].textContent)==="chofer"){ic=k;break;}if(ic<0)return;
  poner(s,t,/aviso/,function(r,td){var c=r.cells[ic],nm=c?limpio(c).replace(/\s+/g," ").trim():"";if(!nm||norm(nm)==="sin id conductor")return;td.setAttribute("data-acn-c",nm);});});}
// Hoja «Acciones», al final de las pestañas: junta las de todos los meses. Es de pantalla, como la columna.
function acnHojaCrear(){if($("acn-hoja"))return;var tb=$("tabs"),bt=document.createElement("button");bt.type="button";bt.setAttribute("data-ir","acn-hoja");bt.textContent="Acciones";tb.appendChild(bt);
 var ap=document.createElement("article");ap.className="apartado";ap.id="acn-hoja";ap.hidden=true;ap.setAttribute("data-her","1");
 ap.innerHTML='<header class="aph"><h1>Acciones</h1><p>Todas las acciones cargadas en «Consumo por unidad vs ideal» y en «Choferes», mes por mes. El mes es el del informe donde se cargó. Las de seguimiento son anotaciones que acompañan a la unidad o al chofer con el paso de los meses: van junto con las pendientes. Tocá una unidad para ver su ficha.</p></header><div id="acn-res"></div><div class="acn-fil"><div class="acn-seg" role="group" aria-label="Ver por estado"><button type="button" data-acn-a="fil" data-e="todas">Todas</button><button type="button" data-acn-a="fil" data-e="abiertas">Pendientes y seguimiento</button><button type="button" data-acn-a="fil" data-e="hecha">Hechas</button></div><div class="acn-seg" role="group" aria-label="Ver unidades o choferes"><button type="button" data-acn-a="tip" data-t="todo">Todo</button><button type="button" data-acn-a="tip" data-t="unidad">Unidades</button><button type="button" data-acn-a="tip" data-t="chofer">Choferes</button></div><label for="acn-mes">Mes</label><select id="acn-mes"></select></div><div id="acn-lista"></div>';
 cont.appendChild(ap);}
function acnHoja(forzar){var a=ACN,el=$("acn-lista");if(!a||!el||(!forzar&&el.querySelector(".acn-ed")))return;var f=a.fil,ms={},us={},cs={};
 var xs=a.items.filter(function(x){return f.t==="todo"||(f.t==="chofer")===acnCh(x);});
 function cuenta(g,e){return g.filter(function(x){return x.estado===e;}).length;}
 var pen=cuenta(xs,"pendiente"),seg=cuenta(xs,"seguimiento"),hec=cuenta(xs,"hecha");
 xs.forEach(function(x){ms[x.mes]=1;if(acnCh(x))cs[acnCk(x.chofer)]=1;else us[x.unidad]=1;});var meses=Object.keys(ms).sort().reverse();if(f.m&&!ms[f.m])f.m="";
 function kp(v,t){return '<div class="kpi"><div class="kv">'+v+'</div><div class="kl">'+t+"</div></div>";}
 var nu=Object.keys(us).length,nc=Object.keys(cs).length;
 $("acn-res").innerHTML='<div class="kpis">'+kp(pen,pen===1?"pendiente":"pendientes")+kp(seg,"en seguimiento")+kp(hec,hec===1?"hecha":"hechas")+(f.t!=="chofer"?kp(nu,nu===1?"unidad con acciones":"unidades con acciones"):"")+(f.t!=="unidad"?kp(nc,nc===1?"chofer con acciones":"choferes con acciones"):"")+"</div>";
 Array.prototype.forEach.call(document.querySelectorAll(".acn-seg button"),function(b){var e=b.getAttribute("data-e"),t=b.getAttribute("data-t");b.setAttribute("aria-pressed",(e?e===f.e:t===f.t)?"true":"false");});
 $("acn-mes").innerHTML='<option value="">Todos los meses</option>'+meses.map(function(m){return '<option value="'+esc(m)+'"'+(m===f.m?" selected":"")+">"+esc(acnCap(acnMes(m)))+"</option>";}).join("");
 var h="",vis=xs.filter(function(x){return (f.e==="todas"||(f.e==="abiertas"?x.estado!=="hecha":x.estado===f.e))&&(!f.m||x.mes===f.m);});
 if(a.err)h='<p class="nota">'+esc(a.err)+' <button type="button" class="acn-ln" data-acn-a="rec">Reintentar</button></p>';
 else if(!a.ok)h='<p class="nota">Cargando las acciones…</p>';
 else if(!a.items.length)h='<p class="nota">Todavía no hay acciones. Se cargan en «Consumo por unidad vs ideal» y en «Choferes» de cada mes.</p>';
 else if(!vis.length)h='<p class="nota">No hay acciones con ese filtro.</p>';
 meses.forEach(function(m){var g=vis.filter(function(x){return x.mes===m;}).sort(function(p,q){return (acnOrden(p.estado)-acnOrden(q.estado))||((acnCh(p)?1:0)-(acnCh(q)?1:0))||acnQuien(p).localeCompare(acnQuien(q),"es");});if(!g.length)return;
  var gp=cuenta(g,"pendiente"),gs=cuenta(g,"seguimiento"),gh=cuenta(g,"hecha");
  h+="<section><h2>"+esc(acnCap(acnMes(m)))+"</h2><p class=\"nota\">"+gp+(gp===1?" pendiente":" pendientes")+" · "+gs+" en seguimiento · "+gh+(gh===1?" hecha":" hechas")+'</p><div class="tw"><table><thead><tr><th class="l">Unidad o chofer</th><th class="l">Acción</th></tr></thead><tbody>'
   +g.map(function(x){return "<tr>"+(acnCh(x)?'<td class="l"><b>'+esc(x.chofer)+'</b><span class="acn-tipo">Chofer</span></td>':'<td class="l un"><b>'+esc(x.unidad)+"</b></td>")+'<td class="l acn-txt">'+acnItem(x,false)+"</td></tr>";}).join("")+"</tbody></table></div></section>";});
 el.innerHTML=h;marcarInt(el);}
function acnCap(t){return t.charAt(0).toUpperCase()+t.slice(1);}
function acnFicha(){var el=$("ficha-acn");if(!el||!ACN_F||el.querySelector(".acn-ed"))return;var a=ACN,xs=a.items.filter(function(x){return !acnCh(x)&&ACN_F[x.unidad];}),pen=[],por={},ms=[],h;
 xs.forEach(function(x){if(x.estado!=="hecha")pen.push(x);else{if(!por[x.mes]){por[x.mes]=[];ms.push(x.mes);}por[x.mes].push(x);}});
 pen.sort(function(p,q){return (acnOrden(p.estado)-acnOrden(q.estado))||(p.mes<q.mes?-1:p.mes>q.mes?1:0);});ms.sort().reverse();
 var np=pen.filter(function(x){return x.estado==="pendiente";}).length,ns=pen.length-np,nh=xs.length-pen.length;
 h="<h3>Acciones<small>"+np+(np===1?" pendiente":" pendientes")+" · "+ns+" en seguimiento · "+nh+(nh===1?" hecha":" hechas")+"</small></h3>";
 if(a.err)h+='<p class="nota">'+esc(a.err)+"</p>";
 else if(!a.ok)h+='<p class="nota">Cargando las acciones…</p>';
 else if(!xs.length)h+='<p class="nota">Esta unidad no tiene acciones. Se cargan en «Consumo por unidad vs ideal» de cada mes.</p>';
 if(pen.length)h+="<h4>"+(ns&&np?"Pendientes y seguimiento":ns?"Seguimiento":"Pendientes")+"</h4>"+pen.map(function(x){return acnItem(x,true);}).join("");
 ms.forEach(function(m){h+="<h4>Hechas en "+esc(acnMes(m))+"</h4>"+por[m].map(function(x){return acnItem(x,false);}).join("");});
 el.innerHTML=h;}
function acnPintar(){var a=ACN;if(!a)return;IDX=null;
 Array.prototype.forEach.call(cont.querySelectorAll(".acn-aviso"),function(p){p.hidden=a.ok&&!a.err;p.innerHTML=a.err?esc(a.err)+' <button type="button" class="acn-ln" data-acn-a="rec">Reintentar</button>':a.ok?"":"Cargando las acciones…";});
 Array.prototype.forEach.call(cont.querySelectorAll("td.acn-col"),function(td){if(td.querySelector(".acn-ed"))return;var m=td.getAttribute("data-acn-m"),u=td.getAttribute("data-acn-u"),ch=td.getAttribute("data-acn-c");if(!u&&!ch)return;
  var c=u?acnClaves(u):null,ck=ch?acnCk(ch):"";
  // las pendientes y las de seguimiento de meses anteriores siguen apareciendo en los meses siguientes
  var xs=a.items.filter(function(x){return (ch?acnCh(x)&&acnCk(x.chofer)===ck:!acnCh(x)&&c[x.unidad])&&(x.mes===m||(x.mes<m&&x.estado!=="hecha"));}).sort(function(p,q){return p.mes<q.mes?-1:p.mes>q.mes?1:0;});
  td.innerHTML=xs.map(function(x){return acnItem(x,x.mes!==m);}).join("")+(a.ok?'<button type="button" class="acn-add" data-acn-a="add">+ Agregar acción</button>':"");});
 acnFicha();acnHoja();sombras();}
function acnAviso(t){var el=$("acn-toast");if(!el){el=document.createElement("div");el.id="acn-toast";el.setAttribute("role","alert");document.body.appendChild(el);}el.textContent=t;el.hidden=false;clearTimeout(ACN_T);ACN_T=setTimeout(function(){el.hidden=true;},7000);}
document.addEventListener("change",function(ev){if(ev.target&&ev.target.id==="acn-mes"&&ACN){ACN.fil.m=ev.target.value;acnHoja(true);}});
document.addEventListener("click",function(ev){if(ACN&&ev.target.closest&&ev.target.closest('[data-ir="acn-hoja"]')){acnRefrescar();return;}var b=ev.target.closest&&ev.target.closest("[data-acn-a]");if(!b||!ACN)return;var q=b.getAttribute("data-acn-a"),it=b.closest("[data-acn-id]"),id=it&&it.getAttribute("data-acn-id"),td=b.closest("td.acn-col");
 if(q==="rec"){acnRefrescar();return;}
 if(q==="fil"){ACN.fil.e=b.getAttribute("data-e");acnHoja(true);return;}
 if(q==="tip"){ACN.fil.t=b.getAttribute("data-t");acnHoja(true);return;}
 if(q==="add"){b.hidden=true;b.insertAdjacentHTML("beforebegin",acnEditor(null));td.querySelector("textarea").focus();return;}
 if(q==="no"){b.closest(".acn-ed").remove();acnPintar();return;}
 if(q==="ed"||(q==="est"&&(acnDe(ACN.items,id)||{}).estado==="seguimiento")){var ox=acnDe(ACN.items,id);if(!ox)return;it.outerHTML=acnEditor(ox);return;}
 if(q==="del"&&!b.classList.contains("mal")){b.classList.add("mal");b.textContent="¿Seguro? Tocá de nuevo";return;}
 var fn,ed=b.closest(".acn-ed");
 if(q==="est")fn=function(xs){var x=acnDe(xs,id);if(!x)return;if(x.estado==="seguimiento")return;x.estado=x.estado==="hecha"?"pendiente":"hecha";acnYo(x,"mod");if(x.estado==="hecha")acnYo(x,"hecha");else{delete x.hecha_por;delete x.hecha_en;}};
 else if(q==="del")fn=function(xs){var i=xs.indexOf(acnDe(xs,id));if(i>=0)xs.splice(i,1);};
 else if(q==="ok"){var ta=ed.querySelector("textarea"),tx=ta.value.trim(),es=ed.querySelector("select").value;if(!tx){ta.focus();return;}
  if(id)fn=function(xs){var x=acnDe(xs,id);if(!x)return;var ce=x.estado!==es;x.texto=tx;x.estado=es;acnYo(x,"mod");if(ce&&es==="hecha")acnYo(x,"hecha");if(es!=="hecha"){delete x.hecha_por;delete x.hecha_en;}};
  else{var nu={id:a64(azar(9)).replace(/[+\/=]/g,"x"),mes:td.getAttribute("data-acn-m"),texto:tx,estado:es,autor:ACN.mail,creado:new Date().toISOString()};if(td.getAttribute("data-acn-c")){nu.tipo="chofer";nu.chofer=td.getAttribute("data-acn-c");}else nu.unidad=td.getAttribute("data-acn-u");if(es==="hecha"){nu.hecha_por=ACN.mail;nu.hecha_en=nu.creado;}
   fn=function(xs){xs.push(nu);};}}
 else return;
 b.disabled=true;var a=ACN;acnGuardar(fn).then(function(){if(ACN!==a)return;if(ed)ed.remove();acnPintar();},function(e){if(ACN!==a)return;b.disabled=false;acnAviso(acnError(e));acnPintar();});});
document.addEventListener("keydown",function(ev){if(ev.key==="Escape"&&!$("ficha").hidden){ev.stopPropagation();cerrarFicha();return;}
 if((ev.key==="Enter"||ev.key===" ")&&ev.target&&ev.target.classList&&ev.target.classList.contains("ord")){ev.preventDefault();ordenar(ev.target);}},true);

// ── Excel original del Informe de mantenimiento (se baja solo cuando se pide) ──
function hayOriginal(){return !!(CLAVE&&CLAVE.id==="gastos"&&LYSI.remoto&&LYSI.info&&LYSI.info.gastos_orig&&$("previa").hidden);}
function original(cual){var msj=$("xls-msj");msj.hidden=true;var base=String(LYSI.remoto).replace(/[^\/]*$/,""),pw=CLAVE&&CLAVE.k;
 fetch(base+"originales.json?t="+Date.now(),{cache:"no-store"}).then(function(r){if(!r.ok)throw new Error("http "+r.status);return r.json();})
  .then(function(o){var x=o&&o[cual];if(!x)throw new Error("no está cargado");return abrir(x.c,pw).then(function(t){var a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([b64(t)],{type:"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}));a.download=x.n||("LYSI "+cual+".xlsx");document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},4000);});})
  .catch(function(e){msj.textContent="No se pudo bajar el Excel original"+(e&&e.message==="clave"?": se actualiza con la próxima carga del reporte.":" ("+(e&&e.message||e)+").");msj.hidden=false;menuImp(true);});}
function herramientas(){IDX=null;HALL=[];cerrarFicha();barraBus(false);try{novedades();}catch(e){}}


document.querySelector(".imp").addEventListener("focusout",function(ev){if(ev.relatedTarget&&!this.contains(ev.relatedTarget))menuImp(false);});
document.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest("[data-imp]");
 if(b&&b.id!=="imp-btn"&&b.tagName==="BUTTON"){menuImp(false);if(prepararImp(b.getAttribute("data-imp")))setTimeout(function(){window.print();},60);return;}
 if(!$("imp-menu").hidden&&!(ev.target.closest&&ev.target.closest(".imp")))menuImp(false);});
// Gráficos que vienen como imagen: un clic (o Enter) los abre a pantalla completa.
var ZO=null;
function cerrarZoom(){var z=$("zoom");if(!z)return;z.parentNode.removeChild(z);document.body.style.overflow="";var o=ZO;ZO=null;if(o)try{o.focus({preventScroll:true});}catch(e){}}
function abrirZoom(im){ZO=im;var z=document.createElement("div");z.id="zoom";z.setAttribute("role","dialog");z.setAttribute("aria-modal","true");z.setAttribute("aria-label",im.alt||"Gráfico ampliado");z.tabIndex=-1;
 var b=document.createElement("button");b.type="button";b.className="bt";b.textContent="Cerrar";var c=document.createElement("img");c.src=im.src;c.alt=im.alt;
 z.appendChild(b);z.appendChild(c);document.body.appendChild(z);document.body.style.overflow="hidden";b.focus();}
document.addEventListener("click",function(ev){if($("zoom")){cerrarZoom();return;}var im=ev.target.closest&&ev.target.closest(".gfig img");if(im)abrirZoom(im);});
document.addEventListener("keydown",function(ev){var z=$("zoom");
 if(ev.key==="Escape"){if(z){cerrarZoom();return;}if(!$("imp-menu").hidden){menuImp(false);$("imp-btn").focus();}return;}
 if(z){if(ev.key==="Tab"){ev.preventDefault();z.querySelector("button").focus();}return;}
 if((ev.key==="Enter"||ev.key===" ")&&ev.target&&ev.target.matches&&ev.target.matches(".gfig img")){ev.preventDefault();abrirZoom(ev.target);}});

// ───────────── Administración ─────────────
var ADM=null,RES=null,SUCIO=false,MES=null,PYO=null,GAS=[];
function sucio(v){SUCIO=v;$("sucio").hidden=!v;if(ADM)pintarLlaveComb();}
window.addEventListener("beforeunload",function(ev){if(SUCIO){ev.preventDefault();ev.returnValue="";}});
puerta($("pw-admin"),$("btn-admin"),$("msj-admin"),function(pw){
 var cajaAdm=JSON.stringify(LYSI.admin);return abrir(LYSI.admin,pw).then(function(txt){ADM=JSON.parse(txt);ADM_CAJA=cajaAdm;return abrirBaseComb();}).then(function(){ADM.fuentes=ADM.fuentes||{};ADM.ajustes=ADM.ajustes||{};ADM.importados=ADM.importados||{};ADM.claves=ADM.claves||{};ADM.claves.admin=pw;CC_PUB=ADM.claves.combustible;abrirAdm();});});
// Fuentes de Combustible (archivos de cada mes, decisiones, importados y ralentí semanal): viven en la caja «comb_base»,
// cifrada con ADM.comb_carga.kb, y no en la de administración. Así la llave de carga (kb + maestra de Combustible) alcanza
// para sumar una semana o un mes sin la contraseña de administración (motor/carga.py hace lo mismo en Python).
var BASE_COMB=["fuentes","ajustes","importados","ralenti"],CC_PUB=null; // CC_PUB: contraseña de Combustible de lo publicado
function abrirBaseComb(){var c=LYSI.cajas&&LYSI.cajas.comb_base;if(!c)return Promise.resolve();var kb=ADM.comb_carga&&ADM.comb_carga.kb;
 if(!kb)return Promise.reject(new Error("hay una caja de fuentes de Combustible pero administración no tiene su clave"));
 return abrir(c,b64(kb)).then(function(t){var b=JSON.parse(t);BASE_COMB.forEach(function(k){if(b[k]!=null)ADM[k]=b[k];});});}
// lo que se guarda en la caja de administración: todo menos las fuentes de Combustible
function admTexto(){var o={},k;for(k in ADM)if(BASE_COMB.indexOf(k)<0)o[k]=ADM[k];return JSON.stringify(o);}
function baseTexto(){var o={v:1};BASE_COMB.forEach(function(k){var v=ADM[k];if(v&&(typeof v!=="object"||Object.keys(v).length))o[k]=v;});return JSON.stringify(o);}
function combLlave(){var kb=ADM&&ADM.comb_carga&&ADM.comb_carga.kb,m=ADM&&ADM.maestras&&ADM.maestras.combustible;if(!kb||!m||!conMails()||!(LYSI.cajas&&LYSI.cajas.comb_base))return null;
 return"LYSI-COMBUSTIBLE-CARGA:"+btoa(JSON.stringify({v:1,kb:kb,mc:m}))+"\n";}
function bajarLlaveComb(){var t=combLlave(),el=$("pub-estado");if(!t)return;var a=document.createElement("a");a.href=URL.createObjectURL(new Blob([t],{type:"text/plain"}));a.download="llave-carga-combustible.txt";document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},2000);
 estado(el,"Llave bajada a Descargas como llave-carga-combustible.txt. Guardala en Escritorio\\LYSI\\COMBUSTIBLE: de ahí la toman la carga de ralentí de los lunes y la del mes.","ok");}
function pintarLlaveComb(){var b=$("comb-llave");if(b)b.disabled=SUCIO||!combLlave();}
$("comb-llave").addEventListener("click",bajarLlaveComb);
var CL_IDS=["cl-comb","cl-gas","cl-vel","cl-adm"];
function pintarFz(id){(id?[id]:CL_IDS).forEach(function(k){var v=$(k).value.trim(),e=$("fz-"+k);if(!v){e.textContent="";e.className="fz";return;}var f=fuerza(v);e.textContent=(f.nivel==="debil"?"Débil: ":f.nivel==="aceptable"?"Aceptable. ":"")+f.motivo;e.className="fz "+f.nivel;});}
CL_IDS.forEach(function(k){$(k).addEventListener("input",function(){pintarFz(k);});});
document.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest("[data-gen]");if(!b)return;var k=b.getAttribute("data-gen");$(k).value=frase();pintarFz(k);$(k).focus();});
function usuarios(){ADM.usuarios=ADM.usuarios||{};return ADM.usuarios;}
function pintarUs(){var u=ADM?usuarios():{},tb=$("us-tabla").querySelector("tbody"),ks=Object.keys(u).sort(),h="";
 if(!ks.length)h='<tr><td colspan="6" class="nota">Todavía no hay ningún mail habilitado. Hasta que agregues al menos uno, los reportes se abren solo con la contraseña, como hasta ahora.</td></tr>';
 ks.forEach(function(m){var r=u[m]||[];h+='<tr><td>'+esc(m)+'</td><td class="c"><input type="checkbox" data-us="'+esc(m)+'" data-rep="combustible"'+(r.indexOf("combustible")>=0?" checked":"")+' aria-label="Combustible para '+esc(m)+'"></td><td class="c"><input type="checkbox" data-us="'+esc(m)+'" data-rep="gastos"'+(r.indexOf("gastos")>=0?" checked":"")+' aria-label="Mantenimiento para '+esc(m)+'"></td><td class="c"><input type="checkbox" data-us="'+esc(m)+'" data-rep="velocidades_control"'+(r.indexOf("velocidades_control")>=0?" checked":"")+' aria-label="Control de velocidades para '+esc(m)+'"></td><td class="c"><input type="checkbox" data-us="'+esc(m)+'" data-rep="velocidades_descargos"'+(r.indexOf("velocidades_descargos")>=0?" checked":"")+' aria-label="Descargos de velocidades para '+esc(m)+'"></td><td><button type="button" class="q" data-quitar="'+esc(m)+'">Quitar</button></td></tr>';});
 tb.innerHTML=h;}
$("us-agregar").addEventListener("click",function(){var m=mailPlano($("us-mail").value),el=$("us-estado");
 if(!/^[\x21-\x7e]+@[\x21-\x7e]+\.[A-Za-z0-9-]+$/.test(m)||m.indexOf("@")!==m.lastIndexOf("@")){estado(el,"Escribí un mail válido (sin acentos ni caracteres especiales).","err");return;}
 var r=[];if($("us-comb").checked)r.push("combustible");if($("us-gas").checked)r.push("gastos");if($("us-velc").checked)r.push("velocidades_control");if($("us-veld").checked)r.push("velocidades_descargos");
 if(!r.length){estado(el,"Marcá al menos un reporte.","err");return;}
 usuarios()[m]=r;$("us-mail").value="";el.innerHTML="";pintarUs();sucio(true);});
$("us-mail").addEventListener("keydown",function(ev){if(ev.key==="Enter"){ev.preventDefault();$("us-agregar").click();}});
$("us-tabla").addEventListener("change",function(ev){var c=ev.target;if(!c.getAttribute||!c.getAttribute("data-us"))return;var m=c.getAttribute("data-us"),rp=c.getAttribute("data-rep"),r=usuarios()[m]||[];
 r=r.filter(function(x){return x!==rp;});if(c.checked)r.push(rp);usuarios()[m]=r;sucio(true);});
$("us-tabla").addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest("[data-quitar]");if(!b)return;delete usuarios()[b.getAttribute("data-quitar")];pintarUs();sucio(true);});
function abrirAdm(){actividad();acceso.hidden=true;app.hidden=true;adm.hidden=false;pintarUs();$("cl-comb").value=ADM.claves.combustible||"";$("cl-adm").value=ADM.claves.admin||"";$("cl-gas").value=ADM.claves.gastos||"";$("cl-vel").value=ADM.claves.velocidades||"";pintarFz();VELA.arch=null;VELA.res=null;$("vel-arch").value="";$("vel-res").hidden=true;$("vel-estado").innerHTML="";pintarVelAdm();GAS=[];$("gas-arch").value="";pintarGas();$("ver-previa-g").disabled=true;
 var hoy=new Date(),y0=hoy.getFullYear(),ys={},k,sel=$("anio"),o="";ys[y0]=1;for(k in ADM.fuentes)ys[k.slice(0,4)]=1;ys[y0-1]=1;
 Object.keys(ys).sort().forEach(function(y){o+='<option value="'+y+'"'+(String(y)===String(y0)?" selected":"")+">"+y+"</option>";});sel.innerHTML=o;
 MES=null;$("panel").hidden=true;pintarMeses();pintarDestino();pintarFlota();$("fl-estado").innerHTML="";$("gh-estado").innerHTML="";$("copia").disabled=!LYSI.cajas;$("proc-estado").innerHTML="";$("proc-res").innerHTML="";$("pub-estado").innerHTML="";$("ver-previa").disabled=true;$("publicar").disabled=true;sucio(false);window.scrollTo(0,0);medir();}
function volverAdm(){app.hidden=true;adm.hidden=false;$("previa").hidden=true;cont.innerHTML="";window.scrollTo(0,0);medir();}
$("volver-adm").addEventListener("click",volverAdm);
$("salir-adm").addEventListener("click",function(){if(SUCIO&&!window.confirm("Hay cambios sin publicar. Si cerrás, se pierden. ¿Cerrar igual?"))return;sucio(false);cerrarTodo();});
$("anio").addEventListener("change",function(){MES=null;$("panel").hidden=true;pintarMeses();});
function estadoMes(id){var f=ADM.fuentes[id]||{},n=0;TIPOS.forEach(function(t){if(f[t[0]])n++;});
 var pub=(LYSI.info&&LYSI.info.ids||[]).indexOf(id)>=0,imp=!!ADM.importados[id];
 if(imp&&!pub)return["ok",n?"Importado ("+n+" de 4 archivos)":"Importado de un reporte"];
 if(n===0)return["","Sin cargar"];if(n===4)return["ok",pub?"Publicado":"4 de 4 archivos"];
 if(f.cargas&&f.filarus&&n===2)return["arr","Solo arranque (2 de 4)"];return["arr",n+" de 4 archivos"];}
function pintarMeses(){var y=$("anio").value,h="",m;for(m=1;m<=12;m++){var id=y+"-"+(m<10?"0":"")+m,e=estadoMes(id);
  h+='<button type="button" class="mesb '+e[0]+'" data-mes="'+id+'" aria-pressed="'+(MES===id)+'"><b>'+MESES[m].charAt(0).toUpperCase()+MESES[m].slice(1)+"</b><span>"+e[1]+"</span></button>";}
 $("meses").innerHTML=h;}
$("meses").addEventListener("click",function(ev){var b=ev.target.closest(".mesb");if(!b)return;MES=b.getAttribute("data-mes");pintarMeses();pintarPanel();});
function nombreMes(id){return MESES[parseInt(id.slice(5),10)]+" "+id.slice(0,4);}
function pintarPanel(){var p=$("panel"),f=ADM.fuentes[MES]||{},aj=(ADM.ajustes[MES]||{}).unidades||{},h="";
 h+="<h3>"+esc(nombreMes(MES).charAt(0).toUpperCase()+nombreMes(MES).slice(1))+"</h3>";
 if(ADM.importados[MES])h+='<div class="estado av">Este mes está cargado desde un reporte ya hecho ('+esc(ADM.importados[MES].origen||"")+'). Si subís sus cuatro archivos y están los del mes anterior, pasa a calcularse acá y reemplaza al importado.</div>';
 h+='<div class="fila"><label for="varios">Elegir los archivos del mes juntos</label><input type="file" id="varios" multiple accept=".xlsx,.xls"></div><p class="nota">Los reconoce por el nombre con que bajan (ReporteConsumos, KmRecorridos, Informe de combustible, Resumen). Si alguno queda en el lugar equivocado, cargalo abajo en su fila.</p>';
 TIPOS.forEach(function(t){var x=f[t[0]];
  h+='<div class="slot"><div class="q">'+t[1]+"<small>"+t[2]+'</small></div><div class="e'+(x?" si":"")+'">'+(x?esc(x.n)+" ("+num(x.b.length*0.75/1024)+" KB)":"Sin cargar")+"</div>"
   +'<input type="file" accept=".xlsx,.xls" data-tipo="'+t[0]+'" aria-label="Archivo de '+t[1]+'">'+(x?'<button type="button" class="btn mini" data-quitar="'+t[0]+'">Quitar</button>':"<span></span>")+"</div>";});
 h+='<h3 style="font-size:20px;margin-top:20px">Decisiones del analista para este mes</h3><p class="nota">Solo si hace falta: mandar una unidad a investigar por un motivo que las reglas no detectan solas. Queda escrito en el reporte como decisión registrada.</p>';
 var ks=Object.keys(aj).filter(function(u){return aj[u].estado==="A INVESTIGAR";});
 ks.forEach(function(u){h+='<div class="fila"><b>'+esc(u)+"</b><span>"+esc(aj[u].motivo||"")+"</span><span class=\"sm\">"+(aj[u].km_confiable===false?"sus km no cuentan":"sus km cuentan en el coeficiente general")+'</span><button type="button" class="btn mini" data-quitar-aj="'+esc(u)+'">Quitar</button></div>';});
 var otros=Object.keys(aj).length-ks.length;if(otros)h+='<p class="nota">Este mes tiene además '+otros+" ajuste(s) de km tomados del reporte ya circulado.</p>";
 h+='<div class="fila"><input type="text" id="aj-u" placeholder="Patente" size="9" aria-label="Patente"><input type="text" id="aj-m" placeholder="Motivo, tal como va a figurar" size="48" aria-label="Motivo"><label><input type="checkbox" id="aj-k" checked> Sus km siguen contando</label><button type="button" class="btn mini" id="aj-add">Agregar</button></div>';
 p.innerHTML=h;p.hidden=false;}
function clasificar(n){n=n.toLowerCase();if(n.indexOf("consumo")>=0&&n.indexOf("informe")<0)return"cargas";if(n.indexOf("km")>=0||n.indexOf("filarus")>=0)return"filarus";if(n.indexOf("informe")>=0||n.indexOf("combustible")>=0||n.indexOf("malla")>=0)return"malla";if(n.indexOf("resumen")>=0||n.indexOf("rendimiento")>=0)return"resumen";return null;}
function leer(file){return new Promise(function(ok,no){var r=new FileReader();r.onload=function(){ok({n:file.name,b:a64(new Uint8Array(r.result))});};r.onerror=function(){no(r.error);};r.readAsArrayBuffer(file);});}
function pintarGas(){var el=$("gas-estado"),hay=!!(LYSI.cajas&&LYSI.cajas.gastos);
 if(GAS.length)estado(el,"Para procesar: "+esc(GAS.map(function(x){return x.n;}).join(" · "))+". Reemplazan a lo publicado cuando publiques.","av");
 else estado(el,hay?"El Informe de mantenimiento está publicado"+(LYSI.info&&LYSI.info.gastos?" ("+esc(LYSI.info.gastos)+")":"")+". Para actualizarlo, subí los Excel nuevos (mensual, resultados y flota).":"Todavía no hay nada publicado en el Informe de mantenimiento.");}
$("gas-arch").addEventListener("change",function(ev){var fs=Array.prototype.slice.call(ev.target.files||[]);if(!fs.length)return;
 Promise.all(fs.map(leer)).then(function(xs){GAS=xs;invalidar();pintarGas();});});
function invalidar(){RES=null;$("ver-previa-g").disabled=true;$("ver-previa").disabled=true;$("publicar").disabled=true;$("proc-res").innerHTML="";$("proc-estado").innerHTML="";sucio(true);}
$("panel").addEventListener("change",function(ev){var t=ev.target;if(t.type!=="file"||!t.files.length)return;var fs=Array.prototype.slice.call(t.files),tipo=t.getAttribute("data-tipo");
 Promise.all(fs.map(leer)).then(function(xs){ADM.fuentes[MES]=ADM.fuentes[MES]||{};var sin=[];
  xs.forEach(function(x){var k=tipo||clasificar(x.n);if(k)ADM.fuentes[MES][k]=x;else sin.push(x.n);});
  invalidar();pintarMeses();pintarPanel();if(sin.length)$("panel").insertAdjacentHTML("beforeend",'<div class="estado av">No pude reconocer por el nombre: '+esc(sin.join(", "))+". Cargalos en su fila.</div>");});});
$("panel").addEventListener("click",function(ev){var t=ev.target,q=t.getAttribute("data-quitar"),qa=t.getAttribute("data-quitar-aj");
 if(q){delete ADM.fuentes[MES][q];if(!Object.keys(ADM.fuentes[MES]).length)delete ADM.fuentes[MES];invalidar();pintarMeses();pintarPanel();}
 if(qa){delete ADM.ajustes[MES].unidades[qa];invalidar();pintarPanel();}
 if(t.id==="aj-add"){var u=$("aj-u").value.replace(/[^A-Za-z0-9]/g,"").toUpperCase(),m=$("aj-m").value.trim();if(!u||!m){return;}
  ADM.ajustes[MES]=ADM.ajustes[MES]||{};ADM.ajustes[MES].unidades=ADM.ajustes[MES].unidades||{};
  var prev=ADM.ajustes[MES].unidades[u]||{};prev.estado="A INVESTIGAR";prev.motivo=m;prev.km_confiable=$("aj-k").checked;ADM.ajustes[MES].unidades[u]=prev;invalidar();pintarPanel();}});

// Mensajes de espera (sin clase y con «…»): van con la cisterna chica de la pantalla de carga.
function estado(el,txt,cls){var tp=$("lc-tpl");
 if(!cls&&tp&&String(txt).indexOf("…")>=0){el.innerHTML='<div class="estado lc-espera">'+tp.innerHTML+"<span>"+txt+"</span></div>";return;}
 el.innerHTML='<div class="estado '+(cls||"")+'">'+txt+"</div>";}
function cargarPyodide(){if(PYO)return Promise.resolve(PYO);var base=window.LYSI_PYO||PYO_URL||LYSI.pyodide; // la dirección sale de la app, no de datos.json
 return new Promise(function(ok,no){var s=document.createElement("script");s.src=base+"pyodide.js";s.onload=ok;s.onerror=function(){no(new Error("sin conexión"));};document.head.appendChild(s);})
  .then(function(){return loadPyodide({indexURL:base});})
  .then(function(p){return p.loadPackage(["pandas","micropip"]).then(function(){return p;});})
  .then(function(p){p.globals.set("WHEELS",p.toPy(window.LYSI_WHEELS||["openpyxl"]));return p.runPythonAsync("import micropip\nawait micropip.install(list(WHEELS))").then(function(){return p;});})
  .then(function(p){var src=JSON.parse($("py").textContent),k;p.FS.mkdirTree("/app/motor");for(k in src)p.FS.writeFile("/app/"+k,src[k]);p.runPython("import sys\nsys.path.insert(0,'/app')");PYO=p;return p;});}
function procesar(){var el=$("proc-estado");$("procesar").disabled=true;$("proc-res").innerHTML="";estado(el,"Preparando el motor de cálculo… la primera vez tarda unos segundos.");
 return cargarPyodide().then(function(p){estado(el,"Calculando todos los meses cargados…");
   return new Promise(function(ok){setTimeout(ok,60);}).then(function(){
    p.runPython("import shutil,os\nshutil.rmtree('/datos',ignore_errors=True)\nos.makedirs('/datos')");
    Object.keys(ADM.fuentes).forEach(function(id){p.FS.mkdirTree("/datos/"+id);var f=ADM.fuentes[id];Object.keys(f).forEach(function(k){p.FS.writeFile("/datos/"+id+"/"+k+".xlsx",b64(f[k].b));});
     if(ADM.ajustes[id])p.FS.writeFile("/datos/"+id+"/ajustes.json",JSON.stringify(ADM.ajustes[id]));});
    Object.keys(ADM.importados).forEach(function(id){p.FS.mkdirTree("/datos/"+id);p.FS.writeFile("/datos/"+id+"/importado.json",JSON.stringify(ADM.importados[id]));});
    var RAL=ADM.ralenti||{};if(RAL.semanas&&Object.keys(RAL.semanas).length||RAL.seguimiento&&Object.keys(RAL.seguimiento).length||RAL.intervenciones&&RAL.intervenciones.length){p.FS.mkdirTree("/datos/ralenti");
     Object.keys(RAL.semanas||{}).forEach(function(id){p.FS.writeFile("/datos/ralenti/"+id+".xlsx",b64(RAL.semanas[id].b));});
     if(RAL.seguimiento&&Object.keys(RAL.seguimiento).length)p.FS.writeFile("/datos/ralenti/seguimiento.json",JSON.stringify(RAL.seguimiento));
     if(RAL.intervenciones&&RAL.intervenciones.length)p.FS.writeFile("/datos/ralenti/intervenciones.json",JSON.stringify(RAL.intervenciones));}
    if(GAS.length){p.FS.mkdirTree("/datos/gastos");GAS.forEach(function(x,i){p.FS.writeFile("/datos/gastos/"+i+"_"+x.n.replace(/[^\w.\- ]/g,"_"),b64(x.b));});}
    return JSON.parse(p.runPython("from motor import armado\narmado.procesar('/datos')"));});})
  .then(function(r){RES=r;$("procesar").disabled=false;pintarRes();})
  .catch(function(err){$("procesar").disabled=false;var m=String(err&&err.message||err);
   estado(el,m.indexOf("sin conexión")>=0||m.indexOf("fetch")>=0||m.indexOf("Failed")>=0?"No se pudo descargar el motor de cálculo. Revisá la conexión a internet y probá de nuevo.":"No se pudo procesar: "+esc(m.slice(-600)),"err");});}
function pintarRes(){var r=RES,h="";
 r.errores.forEach(function(x){h+='<div class="estado err">'+esc(x)+"</div>";});r.pendientes.forEach(function(x){h+='<div class="estado av">'+esc(x)+"</div>";});
 if(r.meses.length){h+='<div class="tw"><table><thead><tr><th>Mes</th><th class="r">km</th><th class="r">Gasoil L</th><th class="r">Coef</th><th class="r">Operativas</th><th class="r">Crít.</th><th class="r">Atenc.</th><th class="r">Norm.</th><th class="r">Bajo</th><th class="r">Invest.</th><th>Total YPF</th><th>Fuente de km</th></tr></thead><tbody>';
  r.meses.forEach(function(m){var d=function(v){return v==null?"—":v;};
   h+="<tr><td><b>"+esc(m.nombre)+'</b></td><td class="r">'+num(m.km)+'</td><td class="r">'+num(m.gasoil,2)+'</td><td class="r">'+num(m.coef,2)+'</td><td class="r">'+m.operativas+(m.importado&&m.metodo!=="ventana"?"":" de "+m.totales)+'</td><td class="r">'+d(m.criticas)+'</td><td class="r">'+d(m.atencion)+'</td><td class="r">'+d(m.normales)+'</td><td class="r">'+d(m.coef_bajo)+'</td><td class="r">'+d(m.n_investigar)+"</td><td>"
    +(m.importado?"—":(m.cierra_ypf?"Cierra":"NO CIERRA")+" ("+num(m.total_ypf,2)+" L)")+"</td><td>"
    +(m.importado?(m.metodo==="ventana"?"Importado: ventana, km Filarus":"Importado: mes calendario, km Filarus"):m.fuente_odo+" odómetro, "+m.fuente_filarus+" Filarus"+(m.malla_anterior?"":" · sin malla del mes anterior"))+"</td></tr>";});
  h+="</tbody></table></div>";
  r.meses.forEach(function(m){if(m.investigar.length){h+='<h3 style="font-size:19px">A investigar en '+esc(m.nombre)+'</h3><ul class="hechos">';m.investigar.forEach(function(x){h+="<li><b>"+esc(x.unidad)+"</b>: "+esc(x.motivo)+(x.manual?" <span class=\"tag\">decisión registrada</span>":"")+"</li>";});h+="</ul>";}});}
 var g=r.gastos;if(g){h+='<h3 style="font-size:19px">Informe de mantenimiento</h3>';g.errores.forEach(function(x){h+='<div class="estado err">'+esc(x)+"</div>";});
  if(g.html){h+='<p class="nota">'+g.hojas+" hojas leídas · "+esc(g.descripcion)+". Control: el resumen de cada mes, tal como figura en el Excel.</p>";
   var ps=g.control_ps;if(ps){h+='<p class="nota">Proveedores: '+ps.proveedores+" · "+num(ps.os)+" OS · total $ "+num(ps.total)+". Scania por camión: "+ps.camiones+" camiones · $ "+num(ps.scania)+" · "+Object.keys(ps.modelos).map(function(m){return esc(m)+": "+ps.modelos[m];}).join(", ")+".</p>";
    if(ps.sin_modelo.length)h+='<div class="estado av">'+ps.sin_modelo.length+" camiones sin modelo (no están en el Excel de flota): "+esc(ps.sin_modelo.join(", "))+".</div>";}
   if(!g.archivos||!g.archivos.flota)h+='<div class="estado av">No subiste el Excel de flota: «Scania por camión» sale sin modelos.</div>';
   if(g.control){h+='<div class="tw"><table><thead><tr>'+g.control.cab.map(function(c){return"<th>"+esc(c)+"</th>";}).join("")+"</tr></thead><tbody>"+g.control.filas.map(function(f){return"<tr>"+f.map(function(c,i){return'<td'+(i?' class="r"':"")+">"+esc(c)+"</td>";}).join("")+"</tr>";}).join("")+"</tbody></table></div>";}}}
 $("proc-res").innerHTML=h;var ok=!!r.html&&!r.errores.length&&!(g&&(g.errores.length||!g.html));$("ver-previa-g").disabled=!(g&&g.html);
 estado($("proc-estado"),ok?"Listo: "+r.meses.length+" mes(es) armados. Revisá el control de abajo y la vista previa antes de publicar.":(r.html?"Se calculó, pero hay archivos con problemas. Corregilos antes de publicar.":"Todavía no hay ningún mes que se pueda calcular."),ok?"":"err");
 $("ver-previa").disabled=!r.html;$("publicar").disabled=!ok;}
$("procesar").addEventListener("click",procesar);
$("ver-previa").addEventListener("click",function(){if(RES&&RES.html)verReporte(RES.html,"Informe de combustible",true);});
$("ver-previa-g").addEventListener("click",function(){if(RES&&RES.gastos&&RES.gastos.html)verReporte(RES.gastos.html,"Informe de mantenimiento",true);});
function guardarArchivo(txt){var nombre="LYSI_Reportes.html";
 function bajar(){var a=document.createElement("a");a.href=URL.createObjectURL(new Blob([txt],{type:"text/html"}));a.download=nombre;document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},2000);return"descargado";}
 if(window.showSaveFilePicker){return window.showSaveFilePicker({suggestedName:nombre,types:[{description:"Página web",accept:{"text/html":[".html"]}}]})
   .then(function(h){return h.createWritable().then(function(w){return w.write(txt).then(function(){return w.close();});}).then(function(){return"guardado";});})
   .catch(function(e){if(e&&e.name==="AbortError")throw e;return bajar();});}
 return Promise.resolve(bajar());}
function gh(){var g=ADM&&ADM.github;return g&&g.o&&g.r&&g.t?g:null;}
function ghApi(g,ruta,opt){opt=opt||{};opt.headers={"Authorization":"Bearer "+g.t,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"};
 return fetch("https://api.github.com/repos/"+encodeURIComponent(g.o)+"/"+encodeURIComponent(g.r)+ruta,opt);}
function pintarDestino(){var g=gh();$("gh-o").value=(ADM.github||{}).o||"";$("gh-r").value=(ADM.github||{}).r||"";$("gh-t").value=(ADM.github||{}).t||"";
 $("pub-nota").textContent=g?"Publicar sube los reportes actualizados al sitio. En uno o dos minutos los ve todo el que entre al link; no hay que mandar nada.":"Todavía no hay un sitio conectado: publicar guarda una versión nueva de este archivo, y hay que reemplazar la anterior a mano.";
 $("gh-nota").textContent=g?"Conectado a "+g.o+"/"+g.r+". Los reportes se publican ahí.":"Para que publicar impacte en un único link, conectá el repositorio de GitHub donde está alojada la app. El token queda guardado cifrado con tu contraseña de administración.";
 $("publicar").textContent=g?"Publicar en el sitio":"Publicar y guardar archivo";
 var ac=ADM.acciones;$("ac-o").value=(ac||{}).o||"";$("ac-r").value=(ac||{}).r||"";$("ac-t").value=(ac||{}).t||"";
 $("ac-nota").textContent=ac?"Conectado a "+ac.o+"/"+ac.r+". Las acciones del Informe de combustible se guardan ahí, cifradas.":"Sin conexión, el Informe de combustible no muestra la columna Acciones. Usá un repositorio privado distinto del de la app y un token que solo tenga acceso a ese repositorio: lo reciben todos los que entran al informe.";}
$("gh-probar").addEventListener("click",function(){var el=$("gh-estado"),g={o:$("gh-o").value.trim(),r:$("gh-r").value.trim(),t:$("gh-t").value.trim(),p:"datos.json"};
 if(!g.o||!g.r||!g.t){ADM.github=null;sucio(true);pintarDestino();estado(el,"Sin conexión configurada: se publica guardando un archivo.","av");return;}
 estado(el,"Probando…");ghApi(g,"").then(function(r){return r.json().then(function(j){
   if(!r.ok){estado(el,"GitHub rechazó la conexión ("+r.status+"): "+esc(j.message||"")+". Revisá cuenta, repositorio y token.","err");return;}
   if(!(j.permissions&&j.permissions.push)){estado(el,"El token entra al repositorio pero no puede escribir. Tiene que tener permiso de escritura sobre el contenido.","err");return;}
   ADM.github=g;sucio(true);pintarDestino();estado(el,"Conexión correcta con "+esc(j.full_name)+" ("+(j.private?"privado":"público")+"). Queda guardada al publicar.");});})
  .catch(function(e){estado(el,"No se pudo conectar con GitHub: "+esc(String(e&&e.message||e)),"err");});});
// Lista Interno ↔ Patente: ADM.flota = {v:1, l:[[interno, patente], …], en, por}. Ver «Interno de cada unidad».
function flotaLeer(txt){var l=[],mal=[],vp={},vi={};
 String(txt||"").replace(/ /g," ").split(/\r?\n/).forEach(function(ln,n){if(!ln.trim())return;var a=null,b=null,m;
  if(ln.indexOf("\t")>=0){var ps=ln.split("\t").map(function(x){return x.trim();}).filter(function(x){return x;});if(ps.length>=2){a=ps[0];b=ps[ps.length-1];}}
  else if((m=/^(.*\S)\s+([A-Za-z]{2}\s?\d{3}\s?[A-Za-z]{2}|[A-Za-z]{3}\s?\d{3})\s*$/.exec(ln))){a=m[1];b=m[2];}
  if(a===null){mal.push("renglón "+(n+1)+": «"+ln.trim()+"»");return;}
  if(/^interno$/i.test(a)&&/^patente$/i.test(b))return;
  if(RE_PAT.test(flotaPat(a))&&!RE_PAT.test(flotaPat(b))){var x=a;a=b;b=x;}
  var p=flotaPat(b),i=flotaInt(a);
  if(!RE_PAT.test(p)){mal.push("renglón "+(n+1)+": «"+b+"» no es una patente");return;}
  if(vp[p]){mal.push("renglón "+(n+1)+": la patente "+p+" está repetida");return;}
  if(vi[i]){mal.push("renglón "+(n+1)+": el interno "+i+" está repetido");return;}
  vp[p]=1;vi[i]=1;l.push([i,p]);});
 return {l:l,mal:mal};}
function pintarFlota(){var f=ADM.flota,n=f&&f.l?f.l.length:0;
 $("fl-txt").value=n?"Interno\tPatente\n"+f.l.map(function(x){return x[0]+"\t"+x[1];}).join("\n"):"";
 $("fl-nota").textContent=n?n+" unidades"+(f.en?", actualizada el "+acnFecha(f.en):"")+". En los informes de combustible y de mantenimiento se ve el interno al lado de cada patente (y la patente al lado de cada interno). La lista viaja cifrada con la llave de cada informe.":"Todavía no hay lista. Con ella, los informes de combustible y de mantenimiento muestran el interno al lado de cada patente.";}
// Con la lista guardada, la publica sola: solo cambia la caja de Administración y las dos cajas de la lista, con las
// llaves vigentes. Lee datos.json de GitHub en el momento (no lo que se abrió) para no pisar una carga posterior.
function flotaSellar(ks){var u=flotaMapa(ADM.flota&&ADM.flota.l),out={},hay=Object.keys(u).length;
 return ["combustible","gastos"].reduce(function(pr,id){return pr.then(function(){if(!hay||!ks[id])return;return cifrar(JSON.stringify({v:1,u:u}),ks[id]).then(function(c){out[id]=c;});});},Promise.resolve()).then(function(){return out;});}
function publicarFlota(){var el=$("fl-estado"),g=gh(),r=flotaLeer($("fl-txt").value),antes=SUCIO;
 if(r.mal.length){estado(el,"No se guardó. Revisá "+(r.mal.length===1?"este renglón":"estos renglones")+": "+esc(r.mal.slice(0,8).join("; "))+(r.mal.length>8?" (y "+(r.mal.length-8)+" más)":"")+".","err");return;}
 ADM.flota=r.l.length?{v:1,l:r.l,en:new Date().toISOString()}:null;if(!ADM.flota)delete ADM.flota;pintarFlota();
 if(!g||antes||!LYSI.cajas){sucio(true);estado(el,"Lista guardada ("+r.l.length+" unidades). "+(antes?"Hay otros cambios sin publicar: se publica todo junto con «Publicar».":"Se publica con «Publicar»."),"av");return;}
 var ruta=g.p||"datos.json",sha=null,b=$("fl-pub");b.disabled=true;estado(el,"Publicando la lista…");
 ghApi(g,"/contents/"+ruta+"?t="+Date.now(),{cache:"no-store"}).then(function(x){if(!x.ok)throw new Error("GitHub ("+x.status+")");return x.json();})
  .then(function(j){sha=j.sha;return ghApi(g,"/git/blobs/"+j.sha,{cache:"no-store"});}).then(function(x){if(!x.ok)throw new Error("GitHub ("+x.status+")");return x.json();})
  .then(function(bl){var d=JSON.parse(new TextDecoder().decode(b64(bl.content.replace(/\s/g,""))));
   if(JSON.stringify(d.admin)!==ADM_CAJA)throw new Error("cambio");
   var nuevo={},k;for(k in d)nuevo[k]=d[k];nuevo.cajas={};for(k in (d.cajas||{}))nuevo.cajas[k]=d.cajas[k];
   var ks={};["combustible","gastos"].forEach(function(id){if(nuevo.cajas[id])ks[id]=llaveVieja(id,nuevo.cajas[id]);});
   return flotaSellar(ks).then(function(f){["combustible","gastos"].forEach(function(id){if(f[id])nuevo.cajas["flota_"+id]=f[id];else delete nuevo.cajas["flota_"+id];});return cifrar(admTexto(),ADM.claves.admin);})
    .then(function(c2){nuevo.admin=c2;return ghApi(g,"/contents/"+ruta,{method:"PUT",body:JSON.stringify({message:"Internos de la flota ("+r.l.length+" unidades)",content:a64(utf8(JSON.stringify(nuevo))),sha:sha})});})
    .then(function(x){return x.json().then(function(j){if(!x.ok)throw new Error("GitHub ("+x.status+"): "+(j.message||""));if(LYSI.remoto)nuevo.remoto=LYSI.remoto;LYSI=nuevo;window.LYSI=nuevo;ADM_CAJA=JSON.stringify(nuevo.admin);});});})
  .then(function(){b.disabled=false;sucio(false);estado(el,"Publicada: "+r.l.length+" unidades. En uno o dos minutos se ve en los informes (hay que volver a entrar).");},
   function(e){b.disabled=false;sucio(true);estado(el,e&&e.message==="cambio"?"La lista quedó guardada, pero alguien publicó cambios de Administración después de que entraste: se publica con «Publicar», o cerrá y volvé a entrar a Administración y guardala de nuevo.":"La lista quedó guardada pero no se pudo publicar ("+esc(String(e&&e.message||e))+"). Se publica con «Publicar».","err");});}
$("fl-pub").addEventListener("click",publicarFlota);
$("ac-probar").addEventListener("click",function(){var el=$("ac-estado"),ant=ADM.acciones||{},g={o:$("ac-o").value.trim(),r:$("ac-r").value.trim(),t:$("ac-t").value.trim(),k:ant.k||a64(azar(64))},pub=ADM.github||{};
 if(!g.o&&!g.r&&!g.t){if(ADM.acciones){ADM.acciones=null;sucio(true);}pintarDestino();estado(el,"Sin conexión: al publicar, el informe deja de mostrar la columna Acciones. Las acciones ya guardadas siguen en el repositorio.","av");return;}
 if(!g.o||!g.r||!g.t){estado(el,"Completá cuenta, repositorio y token.","err");return;}
 if(g.o.toLowerCase()===String(pub.o||"").toLowerCase()&&g.r.toLowerCase()===String(pub.r||"").toLowerCase()){estado(el,"Tiene que ser otro repositorio, no el de la app: este token lo reciben todos los que entran al informe.","err");return;}
 estado(el,"Probando…");ghApi(g,"").then(function(r){return r.json().then(function(j){
   if(!r.ok){estado(el,"GitHub rechazó la conexión ("+r.status+"): "+esc(j.message||"")+". Revisá cuenta, repositorio y token.","err");return;}
   if(!j.private){estado(el,"Ese repositorio es público. Tiene que ser privado: no se guardó la conexión.","err");return;}
   if(!(j.permissions&&j.permissions.push)){estado(el,"El token entra al repositorio pero no puede escribir. Tiene que tener permiso de lectura y escritura sobre Contents.","err");return;}
   ADM.acciones=g;sucio(true);pintarDestino();estado(el,"Conexión correcta con "+esc(j.full_name)+" (privado). Se activa para todos cuando publiques.");});})
  .catch(function(e){estado(el,"No se pudo conectar con GitHub: "+esc(String(e&&e.message||e)),"err");});});
function subirArchivo(g,ruta,texto,msg){var cuerpo=a64(utf8(texto));ruta="/contents/"+ruta;
 return ghApi(g,ruta).then(function(r){return r.status===404?null:r.json().then(function(j){if(!r.ok)throw new Error(j.message||r.status);return j.sha;});})
  .then(function(sha){var b={message:msg,content:cuerpo};if(sha)b.sha=sha;return ghApi(g,ruta,{method:"PUT",body:JSON.stringify(b)});})
  .then(function(r){return r.json().then(function(j){if(!r.ok)throw new Error("GitHub ("+r.status+"): "+(j.message||""));return j;});});}
function subirGitHub(g,nuevo,orig){var msg="Publicación "+nuevo.info.generado+": "+nuevo.info.meses.join(", "),d=g.p||"datos.json";
 // primero los originales (si cambió la llave de Gastos), después datos.json: si algo falla a mitad, lo publicado sigue abriendo con lo anterior
 var pr=orig?subirArchivo(g,d.replace(/[^\/]*$/,"")+"originales.json",JSON.stringify(orig),msg+" (Excel originales)"):Promise.resolve();
 return pr.then(function(){return subirArchivo(g,d,JSON.stringify(nuevo),msg);});}
function archivoCompleto(nuevo){var c={},k;for(k in nuevo)if(k!=="remoto")c[k]=nuevo[k];var a=PLANTILLA.indexOf("/*D0*/"),b=PLANTILLA.indexOf("/*D1*/");
 return "<!doctype html>\n"+PLANTILLA.slice(0,a+6)+JSON.stringify(c)+PLANTILLA.slice(b);}
$("copia").addEventListener("click",function(){var el=$("pub-estado");if(!LYSI.cajas){return;}
 guardarArchivo(archivoCompleto(LYSI)).then(function(como){estado(el,"Copia "+(como==="guardado"?"guardada":"descargada en Descargas")+". Es un archivo completo que abre sin internet, con lo último publicado.");})
  .catch(function(e){if(!(e&&e.name==="AbortError"))estado(el,"No se pudo guardar la copia: "+esc(String(e&&e.message||e)),"err");});});
// Clave maestra de un reporte: al azar, 64 bytes; se guarda en la caja de administración (base64).
// Clave maestra de un reporte: al azar, 64 bytes, guardada en la caja de administración (base64).
// Se ROTA en cada publicación: quien tuvo la anterior no abre lo que se publique de ahora en más.
var NUEVAS={};
function maestraActual(id){return (ADM.maestras&&ADM.maestras[id])?b64(ADM.maestras[id]):null;}
function maestraNueva(id){if(!NUEVAS[id])NUEVAS[id]=a64(azar(64));return b64(NUEVAS[id]);}
// Combustible no rota en cada publicación: solo si cambia su contraseña o se quita un mail con acceso (lo que hace falta
// para dar de baja a alguien). Así la llave de carga sigue sirviendo entre bajas. Devuelve true si rota.
function rotaComb(cc){var m=maestraActual("combustible"),c=LYSI.cajas&&LYSI.cajas.combustible;
 if(!conMails()||!m||!c||c.n!==0||cc!==CC_PUB)return true;
 var antes=Object.keys((LYSI.accesos&&LYSI.accesos.combustible)||{}),u=ADM.usuarios,ahora={};
 Object.keys(u).forEach(function(x){if((u[x]||[]).indexOf("combustible")>=0)ahora[idMail(x)]=1;});
 return antes.some(function(i){return !ahora[i];});}
function fijarMaestras(){ADM.maestras=ADM.maestras||{};Object.keys(NUEVAS).forEach(function(id){ADM.maestras[id]=NUEVAS[id];});}
function conMails(){return !!(ADM.usuarios&&Object.keys(ADM.usuarios).length);}
// llave con la que se cifra AHORA el reporte: la maestra nueva (modo mails) o la contraseña nueva (modo antiguo)
function llaveDe(id,pwNueva){return conMails()?maestraNueva(id):pwNueva;}
// llave con la que está cifrado lo PUBLICADO: maestra actual si la caja es n=0, si no la contraseña guardada
function llaveVieja(id,caja){return (caja&&caja.n===0)?maestraActual(id):ADM.claves[id];}
// Accesos del reporte: la clave maestra envuelta, por cada mail habilitado, con mail + "\n" + contraseña del reporte.
function accesos(id,pw){var u=ADM.usuarios||{},ks=Object.keys(u).filter(function(m){return (u[m]||[]).indexOf(id)>=0;}),out={};
 if(!ks.length)return Promise.reject(new Error("no hay ningún mail habilitado para el "+(id==="gastos"?"Informe de mantenimiento":"Informe de combustible")+": nadie podría entrar."));
 var k=NUEVAS[id];return ks.reduce(function(pr,m){return pr.then(function(){return cifrar(k,mailPlano(m)+"\n"+pw).then(function(c){out[idMail(m)]=c;});});},Promise.resolve()).then(function(){return out;});}
// HTML actual de Gastos: el recién procesado, o el publicado (abierto con la llave vigente)
function htmlGastos(){var g=RES.gastos,vieja=LYSI.cajas&&LYSI.cajas.gastos;
 if(g&&g.html)return Promise.resolve(g.html);if(!vieja)return Promise.resolve(null);
 var ant=llaveVieja("gastos",vieja);if(!ant)return Promise.reject(new Error("no se puede abrir lo publicado del Informe de mantenimiento con las llaves guardadas"));
 return abrir(vieja,ant).catch(function(e){throw new Error(e&&e.message==="clave"?"lo publicado del Informe de mantenimiento no abre con la contraseña de Mantenimiento guardada en Administración. Subí de nuevo los dos Excel del Informe (sección Informe de mantenimiento) y volvé a procesar y publicar.":"no se pudo abrir lo publicado del Informe de mantenimiento ("+(e&&e.message||e)+")");});}
function cajaGastos(cg){return htmlGastos().then(function(h){if(!h)return null;return cifrar(h,llaveDe("gastos",cg),true);});}
// Excel originales del Informe de mantenimiento: viven en originales.json cifrados con la llave de Gastos.
// Cuando la llave cambia (contraseña nueva, rotación de maestra, cambio de modo) hay que re-sellarlos y subirlos también.
function originalesNuevos(cg){var inf=LYSI.info||{};if(!LYSI.remoto||!inf.gastos_orig||!inf.gastos_orig.length||!(LYSI.cajas&&LYSI.cajas.gastos))return Promise.resolve(null);
 var base=String(LYSI.remoto).replace(/[^\/]*$/,""),ant=llaveVieja("gastos",LYSI.cajas.gastos),nueva=llaveDe("gastos",cg);
 if(typeof ant==="string"&&ant===nueva)return Promise.resolve(null); // misma contraseña, modo antiguo: no hace falta tocarlos
 if(!ant)return Promise.resolve({_sin:inf.gastos_orig.slice()});
 // si algún original no abre con la llave guardada, no frena la publicación: queda afuera y se avisa
 return fetch(base+"originales.json?t="+Date.now(),{cache:"no-store"}).then(function(r){if(!r.ok)throw new Error("http "+r.status);return r.json();})
  .then(function(o){var ks=Object.keys(o||{}),out={},sin=[];return ks.reduce(function(pr,t){return pr.then(function(){return abrir(o[t].c,ant).then(function(txt){return cifrar(txt,nueva).then(function(c){out[t]={n:o[t].n,c:c};});}).catch(function(){sin.push(t);});});},Promise.resolve()).then(function(){if(sin.length)out._sin=sin;return out;});})
  .catch(function(e){return {_sin:inf.gastos_orig.slice(),_err:String(e&&e.message||e)};});}
function publicar(){var el=$("pub-estado"),cc=$("cl-comb").value.trim(),ca=$("cl-adm").value.trim(),cg=$("cl-gas").value.trim();
 var hayG=!!((RES.gastos&&RES.gastos.html)||(LYSI.cajas&&LYSI.cajas.gastos)),hayV=!!(LYSI.cajas&&LYSI.cajas.velocidades),cv=$("cl-vel").value.trim();
 if(hayV&&!cv){estado(el,"Falta la contraseña del Informe de velocidades.","err");return;}
 if(hayV&&(cv===ca||cv===cc||cv===cg)){estado(el,"La contraseña del Informe de velocidades tiene que ser distinta de las demás.","err");return;}
 if(hayV&&!conMails()){estado(el,"El Informe de velocidades necesita mails habilitados: agregá al menos uno con permiso de control, o cargalo de nuevo después.","err");return;}
 if(!cc||!ca){estado(el,"Las contraseñas de Combustible y de administración tienen que estar completas.","err");return;}
 if(cc===ca){estado(el,"La contraseña de administración tiene que ser distinta de la del Informe de combustible.","err");return;}
 if(hayG&&!cg){estado(el,"Falta la contraseña del Informe de mantenimiento.","err");return;}
 if(hayG&&cg===ca){estado(el,"La contraseña de administración tiene que ser distinta de la del Informe de mantenimiento.","err");return;}
 var chk=[["cl-comb",cc,"del Informe de combustible"],["cl-adm",ca,"de administración"]];if(hayG)chk.push(["cl-gas",cg,"del Informe de mantenimiento"]);if(hayV)chk.push(["cl-vel",cv,"del Informe de velocidades"]);
 for(var ci=0;ci<chk.length;ci++){var fz=fuerza(chk[ci][1]);if(!fz.ok){estado(el,"La contraseña "+chk[ci][2]+" no sirve: "+esc(fz.motivo)+" No se publicó nada.","err");$(chk[ci][0]).focus();return;}}
 $("publicar").disabled=true;estado(el,"Cifrando y armando el archivo…");
 setTimeout(function(){
  if(conMails()){var u=ADM.usuarios,ok1=Object.keys(u).some(function(m){return u[m].indexOf("combustible")>=0;}),ok2=!hayG||Object.keys(u).some(function(m){return u[m].indexOf("gastos")>=0;});
   var ok3=!hayV||Object.keys(u).some(function(m){return u[m].indexOf("velocidades_control")>=0;});
   if(!ok1||!ok2||!ok3){estado(el,"Hay mails habilitados pero ninguno puede entrar al "+(!ok1?"Informe de combustible":!ok2?"Informe de mantenimiento":"Informe de velocidades (control)")+": agregá al menos uno o quitá todos para volver al acceso solo con contraseña.","err");$("publicar").disabled=false;return;}}
  var ROTA_C=rotaComb(cc);NUEVAS={};if(!conMails()){delete ADM.usuarios;}else if(!ROTA_C)NUEVAS.combustible=ADM.maestras.combustible;
  ADM.comb_carga=ADM.comb_carga||{};if(ROTA_C||!ADM.comb_carga.kb)ADM.comb_carga.kb=a64(azar(64));var CBASE=null;
  var ORIG=null,CACC=null,CFL={};
  originalesNuevos(cg).then(function(o){ORIG=o;return cajaGastos(cg);}).then(function(cgx){ADM.claves.combustible=cc;ADM.claves.admin=ca;if(hayG)ADM.claves.gastos=cg;
   return cifrar(RES.html,llaveDe("combustible",cc)).then(function(c1){return (ADM.acciones?cifrar(JSON.stringify(ADM.acciones),llaveDe("combustible",cc)):Promise.resolve(null)).then(function(cx){CACC=cx;return c1;});}).then(function(c1){return flotaSellar({combustible:llaveDe("combustible",cc),gastos:cgx?llaveDe("gastos",cg):null}).then(function(f){CFL=f;return c1;});}).then(function(c1){
    var acc={},VS=null;return (conMails()?accesos("combustible",cc).then(function(a){acc.combustible=a;return hayG&&cgx?accesos("gastos",cg).then(function(b){acc.gastos=b;}):null;}):Promise.resolve()).then(function(){return hayV?velSellar(cv):null;}).then(function(vs){VS=vs;if(vs){ADM.claves.velocidades=cv;ADM.maestras=ADM.maestras||{};ADM.maestras.velocidades=vs.maestras.velocidades;ADM.maestras.vel_descargos=vs.maestras.vel_descargos;acc.velocidades=vs.accesos.velocidades;acc.vel_descargos=vs.accesos.vel_descargos;}if(conMails())fijarMaestras();else delete ADM.maestras;return cifrar(baseTexto(),b64(ADM.comb_carga.kb),true);}).then(function(cb){CBASE=cb;return cifrar(admTexto(),ca);}).then(function(c2){
    var cajas={},k;for(k in (LYSI.cajas||{}))cajas[k]=LYSI.cajas[k];cajas.combustible=c1;cajas.comb_base=CBASE;if(cgx)cajas.gastos=cgx;if(CACC)cajas.acciones=CACC;else delete cajas.acciones;["combustible","gastos"].forEach(function(id){if(CFL[id])cajas["flota_"+id]=CFL[id];else delete cajas["flota_"+id];});if(VS){cajas.velocidades=VS.cajas.velocidades;cajas.vel_descargos=VS.cajas.vel_descargos;}
    var nuevo={v:conMails()?3:2,iter:ITER_APP,pyodide:LYSI.pyodide,cajas:cajas,admin:c2,info:{meses:RES.meses.map(function(m){return m.nombre;}),ids:RES.meses.filter(function(m){return !m.importado;}).map(function(m){return m.id;}),generado:RES.generado,reglas:RES.reglas}};
    if(hayV&&LYSI.info&&LYSI.info.velocidades)nuevo.info.velocidades=LYSI.info.velocidades;
    var rids=(RES.ralenti&&RES.ralenti.ids)||[];if(rids.length)nuevo.info.ralenti={semanas:rids,ultima:rids[rids.length-1],generado:RES.generado};
    var dg=(RES.gastos&&RES.gastos.html)?RES.gastos.descripcion:(LYSI.info&&LYSI.info.gastos);if(cgx&&dg){nuevo.info.gastos=dg;var df=(RES.gastos&&RES.gastos.html)?RES.generado:(LYSI.info&&LYSI.info.gastos_fecha);if(df)nuevo.info.gastos_fecha=df;if(!(RES.gastos&&RES.gastos.html)&&LYSI.info&&LYSI.info.gastos_orig)nuevo.info.gastos_orig=LYSI.info.gastos_orig;}
    var AVISO="";if(ORIG&&ORIG._sin){var sin=ORIG._sin;delete ORIG._sin;delete ORIG._err;var quedan=(nuevo.info.gastos_orig||[]).filter(function(t){return sin.indexOf(t)<0;});
     if(quedan.length)nuevo.info.gastos_orig=quedan;else delete nuevo.info.gastos_orig;if(!Object.keys(ORIG).length)ORIG=null;
     AVISO=" Aviso: los Excel originales del Informe de mantenimiento ("+sin.join(", ")+") no se pudieron abrir con la contraseña guardada y quedaron fuera; para volver a ofrecerlos hay que cargarlos de nuevo con cargar_gastos.py.";}
    if(conMails())nuevo.accesos=acc;if(LYSI.remoto)nuevo.remoto=LYSI.remoto;var g=gh();
    function hecho(txt){LYSI=nuevo;ADM_CAJA=JSON.stringify(nuevo.admin);CC_PUB=cc;window.LYSI=nuevo;pintarInfo();pintarGastos();pintarMeses();GAS=[];$("gas-arch").value="";pintarGas();sucio(false);pintarVelAdm();$("publicar").disabled=false;$("copia").disabled=false;pintarLlaveComb();estado(el,txt+(VS&&VS.rota?" Cambió la contraseña del Informe de velocidades: bajá la llave de carga nueva (sección Informe de velocidades).":"")+(ROTA_C&&conMails()?" Cambió la llave de Combustible: bajá la llave de carga nueva (botón de arriba).":""));}
    if(g){estado(el,"Subiendo al sitio…");return subirGitHub(g,nuevo,ORIG).then(function(){hecho("Publicado en el sitio. En uno o dos minutos lo ve todo el que entre al link."+AVISO);});}
    return guardarArchivo(archivoCompleto(nuevo)).then(function(como){
     hecho((como==="guardado"?"Publicado y guardado.":"Publicado. El archivo nuevo quedó en Descargas como LYSI_Reportes.html.")+" Reemplazá con ese archivo el que abren todos; el anterior queda desactualizado."+AVISO);});});});})
  .catch(function(e){$("publicar").disabled=false;estado(el,e&&e.name==="AbortError"?"No se guardó: cancelaste la ventana de guardado.":"No se pudo publicar: "+esc(String(e&&e.message==="clave"?"una contraseña guardada no abre lo publicado (clave)":(e&&e.message||e))),"err");});},40);}
$("publicar").addEventListener("click",publicar);
// ───────────── Herramienta: control de declaraciones RENPRE (corre en el navegador, no guarda nada) ─────────────
var herr=$("herr"),HERR={rem:null,dec:null,res:null},XLRD=false;
function abrirHerr(){actividad();acceso.hidden=true;app.hidden=true;adm.hidden=true;$("noct").hidden=true;$("gom").hidden=true;herr.hidden=false;$("herr-barra").hidden=true;pintarHerr();window.scrollTo(0,0);medir();}
function pintarHerr(){[["herr-rem-e",HERR.rem],["herr-dec-e",HERR.dec]].forEach(function(x){var el=$(x[0]),f=x[1];el.textContent=f?f.n+" ("+num(f.b.length*0.75/1024)+" KB)":"Sin cargar";el.className="e"+(f?" si":"");});
 $("herr-procesar").disabled=!(HERR.rem&&HERR.dec);$("herr-ver").disabled=!HERR.res;}
$("abrir-renpre").addEventListener("click",abrirHerr);
$("salir-herr").addEventListener("click",cerrarTodo);
$("herr-otros").addEventListener("click",function(){terminarImp();menuImp(false);cerrarFicha();barraBus(false);app.hidden=true;$("herr-barra").hidden=true;cont.innerHTML="";$("tabs").innerHTML="";herr.hidden=false;document.title=TITULO;window.scrollTo(0,0);medir();});
["herr-rem","herr-dec"].forEach(function(id){$(id).addEventListener("change",function(ev){var f=ev.target.files&&ev.target.files[0];if(!f)return;
 leer(f).then(function(x){if(id==="herr-rem")HERR.rem=x;else HERR.dec=x;HERR.res=null;$("herr-estado").innerHTML="";pintarHerr();});});});
function extension(n){var m=/\.([A-Za-z0-9]+)$/.exec(n||"");return m?m[1].toLowerCase():"xls";}
function procesarHerr(){var el=$("herr-estado");$("herr-procesar").disabled=true;estado(el,"Preparando el motor de cálculo… la primera vez tarda unos segundos.");
 cargarPyodide().then(function(p){if(XLRD)return p;estado(el,"Bajando el lector de archivos .xls…");return p.runPythonAsync("import micropip\nawait micropip.install('xlrd')").then(function(){XLRD=true;return p;});})
  .then(function(p){estado(el,"Cruzando remitos contra declaraciones…");return new Promise(function(ok){setTimeout(ok,60);}).then(function(){
    p.runPython("import shutil,os\nshutil.rmtree('/renpre',ignore_errors=True)\nos.makedirs('/renpre')");
    var rd="/renpre/remitos."+extension(HERR.rem.n),dd="/renpre/declaraciones."+extension(HERR.dec.n);
    p.FS.writeFile(rd,b64(HERR.rem.b));p.FS.writeFile(dd,b64(HERR.dec.b));
    p.globals.set("RENPRE_ARGS",p.toPy([rd,dd,HERR.rem.n,HERR.dec.n]));
    return JSON.parse(p.runPython("from motor import renpre\nrenpre.procesar_json(*RENPRE_ARGS)"));});})
  .then(function(r){$("herr-procesar").disabled=false;
    if(r.errores&&r.errores.length){estado(el,r.errores.map(esc).join("<br>"),"err");HERR.res=null;pintarHerr();return;}
    HERR.res=r;pintarHerr();verHerr();})
  .catch(function(err){$("herr-procesar").disabled=false;var m=String(err&&err.message||err);
   estado(el,m.indexOf("sin conexión")>=0||m.indexOf("fetch")>=0||m.indexOf("Failed")>=0?"No se pudo descargar el motor de cálculo. Revisá la conexión a internet y probá de nuevo.":"No se pudo procesar: "+esc(m.slice(-600)),"err");});}
function verHerr(){var r=HERR.res;if(!r)return;verReporte(r.html,"Declaraciones RENPRE",false);
 $("herr-barra-t").textContent=(r.mes?mayus(r.mes)+" · ":"")+"remitos: "+HERR.rem.n+" · declaraciones: "+HERR.dec.n;$("herr-barra").hidden=false;medir();}
$("herr-procesar").addEventListener("click",procesarHerr);$("herr-ver").addEventListener("click",verHerr);
window.__lysi.herr=HERR;
// ───────────── Herramienta: circulación nocturna (completa la planilla en el navegador, no guarda nada) ─────────────
var noct=$("noct"),NOCT={arch:null,res:null};
function abrirNoct(){actividad();acceso.hidden=true;app.hidden=true;adm.hidden=true;herr.hidden=true;$("gom").hidden=true;$("herr-barra").hidden=true;noct.hidden=false;pintarNoct();window.scrollTo(0,0);medir();}
function pintarNoct(){var el=$("noct-arch-e"),f=NOCT.arch;el.textContent=f?f.n+" ("+num(f.b.length*0.75/1024)+" KB)":"Sin cargar";el.className="e"+(f?" si":"");
 $("noct-procesar").disabled=!NOCT.arch;$("noct-bajar").disabled=!NOCT.res;}
$("abrir-nocturna").addEventListener("click",abrirNoct);
$("salir-noct").addEventListener("click",cerrarTodo);
$("noct-arch").addEventListener("change",function(ev){var f=ev.target.files&&ev.target.files[0];if(!f)return;
 leer(f).then(function(x){NOCT.arch=x;NOCT.res=null;$("noct-estado").innerHTML="";pintarNoct();});});
function procesarNoct(){var el=$("noct-estado");$("noct-procesar").disabled=true;NOCT.res=null;pintarNoct();estado(el,"Preparando el motor de cálculo… la primera vez tarda unos segundos.");
 cargarPyodide().then(function(p){estado(el,"Completando la planilla…");return new Promise(function(ok){setTimeout(ok,60);}).then(function(){
    p.runPython("import shutil,os\nshutil.rmtree('/nocturna',ignore_errors=True)\nos.makedirs('/nocturna')");
    var rd="/nocturna/entrada."+extension(NOCT.arch.n);p.FS.writeFile(rd,b64(NOCT.arch.b));
    p.globals.set("NOCT_ARGS",p.toPy([rd,NOCT.arch.n]));
    return JSON.parse(p.runPython("from motor import nocturna\nnocturna.procesar_json(*NOCT_ARGS)"));});})
  .then(function(r){$("noct-procesar").disabled=false;
    if(r.errores&&r.errores.length){estado(el,r.errores.map(esc).join("<br>"),"err");NOCT.res=null;pintarNoct();return;}
    NOCT.res=r;pintarNoct();estado(el,r.mensaje.map(esc).join("<br>")+"<br>Se descarga como <b>"+esc(r.nombre)+"</b>.","ok");bajarNoct();})
  .catch(function(err){$("noct-procesar").disabled=false;var m=String(err&&err.message||err);
   estado(el,m.indexOf("sin conexión")>=0||m.indexOf("fetch")>=0||m.indexOf("Failed")>=0?"No se pudo descargar el motor de cálculo. Revisá la conexión a internet y probá de nuevo.":"No se pudo procesar: "+esc(m.slice(-600)),"err");});}
function bajarNoct(){var r=NOCT.res;if(!r)return;var a=document.createElement("a");a.href=URL.createObjectURL(new Blob([b64(r.b64)],{type:"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}));a.download=r.nombre;document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},2000);}
$("noct-procesar").addEventListener("click",procesarNoct);$("noct-bajar").addEventListener("click",bajarNoct);
window.__lysi.noct=NOCT;
// ───────────── Herramienta: uso de gomería (corre en el navegador, no guarda nada) ─────────────
var gom=$("gom"),GOM={tal:null,ser:null,res:null};
function abrirGom(){actividad();acceso.hidden=true;app.hidden=true;adm.hidden=true;herr.hidden=true;noct.hidden=true;$("herr-barra").hidden=true;$("gom-barra").hidden=true;gom.hidden=false;pintarGom();window.scrollTo(0,0);medir();}
function pintarGom(){[["gom-tal-e",GOM.tal],["gom-ser-e",GOM.ser]].forEach(function(x){var el=$(x[0]),f=x[1];el.textContent=f?f.n+" ("+num(f.b.length*0.75/1024)+" KB)":"Sin cargar";el.className="e"+(f?" si":"");});
 $("gom-procesar").disabled=!(GOM.tal||GOM.ser);$("gom-ver").disabled=!GOM.res;}
$("abrir-gomeria").addEventListener("click",abrirGom);
$("salir-gom").addEventListener("click",cerrarTodo);
$("gom-otros").addEventListener("click",function(){terminarImp();menuImp(false);cerrarFicha();barraBus(false);app.hidden=true;$("gom-barra").hidden=true;cont.innerHTML="";$("tabs").innerHTML="";gom.hidden=false;document.title=TITULO;window.scrollTo(0,0);medir();});
["gom-tal","gom-ser"].forEach(function(id){$(id).addEventListener("change",function(ev){var f=ev.target.files&&ev.target.files[0];if(!f)return;
 leer(f).then(function(x){if(id==="gom-tal")GOM.tal=x;else GOM.ser=x;GOM.res=null;$("gom-estado").innerHTML="";pintarGom();});});});
function procesarGom(){var el=$("gom-estado");$("gom-procesar").disabled=true;estado(el,"Preparando el motor de cálculo… la primera vez tarda unos segundos.");
 cargarPyodide().then(function(p){estado(el,"Leyendo las planillas de gomería…");return new Promise(function(ok){setTimeout(ok,60);}).then(function(){
    p.runPython("import shutil,os\nshutil.rmtree('/gomeria',ignore_errors=True)\nos.makedirs('/gomeria')");
    var rutas=[],nombres=[];[["taller",GOM.tal],["servicios",GOM.ser]].forEach(function(x){if(!x[1])return;var r="/gomeria/"+x[0]+"."+extension(x[1].n);p.FS.writeFile(r,b64(x[1].b));rutas.push(r);nombres.push(x[1].n);});
    p.globals.set("GOM_ARGS",p.toPy([rutas,nombres]));
    return JSON.parse(p.runPython("from motor import gomeria\ngomeria.procesar_json(*GOM_ARGS)"));});})
  .then(function(r){$("gom-procesar").disabled=false;
    if(r.errores&&r.errores.length){estado(el,r.errores.map(esc).join("<br>"),"err");GOM.res=null;pintarGom();return;}
    GOM.res=r;pintarGom();el.innerHTML="";verGom();})
  .catch(function(err){$("gom-procesar").disabled=false;var m=String(err&&err.message||err);
   estado(el,m.indexOf("sin conexión")>=0||m.indexOf("fetch")>=0||m.indexOf("Failed")>=0?"No se pudo descargar el motor de cálculo. Revisá la conexión a internet y probá de nuevo.":"No se pudo procesar: "+esc(m.slice(-600)),"err");});}
function verGom(){var r=GOM.res;if(!r)return;verReporte(r.html,"Uso de gomería",false);
 $("gom-barra-t").textContent=(r.periodo?r.periodo+" · ":"")+[GOM.tal,GOM.ser].filter(Boolean).map(function(f){return f.n;}).join(" · ");$("gom-barra").hidden=false;medir();}
$("gom-procesar").addEventListener("click",procesarGom);$("gom-ver").addEventListener("click",verGom);
window.__lysi.gom=GOM;
/*VEL*/
})();
"""


def fuentes_py():
    """Código del motor que viaja dentro de la aplicación para correr en el navegador."""
    base = os.path.dirname(__file__)
    out = {}
    for n in ["__init__", "config", "fuentes", "calculo", "render", "armado", "gastos", "renpre", "nocturna", "gomeria", "velocidades", "ralenti"]:
        out[f"motor/{n}.py"] = open(os.path.join(base, n + ".py"), encoding="utf-8").read()
    return out


def construir(datos):
    """datos: dict con cajas, admin, info (ya cifrado lo que corresponde)."""
    cripto = P.JS.split("window.__lysi=")[0]
    cripto = cripto.replace('function b64(s){var bin=atob(s),o=new Uint8Array(bin.length),i;for(i=0;i<bin.length;i++)o[i]=bin.charCodeAt(i);return o;}', "")
    py = json.dumps(fuentes_py(), ensure_ascii=False).replace("</", "<\\/")
    d = json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
    return f'''<!doctype html>
<html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>LYSI Reportes</title>
<link rel="manifest" href="manifest.webmanifest"><link rel="icon" type="image/png" sizes="192x192" href="icono-192.png"><link rel="apple-touch-icon" href="icono-180.png"><meta name="theme-color" content="#1A1A1A">
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='-60 -80 1080 1080'%3E%3Crect x='-60' y='-80' width='1080' height='1080' rx='190' fill='%23fff'/%3E%3Cpath fill='%231A1A1A' fill-rule='evenodd' d='M385 689C384 688 385 686 392 673C395 669 398 663 400 660C411 640 437 601 439 600C440 600 449 600 484 600C538 600 545 599 558 597C611 588 642 548 629 500C625 484 615 468 602 456C597 453 598 452 611 446C638 435 667 429 693 429C702 429 701 428 706 438C724 476 730 519 721 560C707 622 654 670 585 683C582 684 580 684 579 684C569 686 547 689 529 689C513 690 386 690 385 689ZM118 587C118 587 118 531 118 462C118 394 118 271 118 188C118 38 118 38 119 37C120 36 215 36 216 38C217 38 217 477 216 480C216 480 213 484 209 488C178 517 152 546 126 580C120 588 119 588 119 588C118 588 118 588 118 587ZM520 410C512 405 512 405 528 400C544 394 555 391 573 388C586 385 592 384 604 383C615 382 616 382 617 382C617 382 617 383 616 383C615 383 606 385 603 386C580 390 561 396 546 402C544 403 541 404 538 405C535 406 531 408 529 409C524 411 524 411 520 410ZM406 356C384 343 372 335 356 320C333 298 313 267 306 238C284 151 336 68 427 45C442 41 453 39 472 37C484 36 691 36 692 38C693 39 693 126 692 127C691 128 691 128 587 128C472 128 474 128 462 130C412 138 386 175 400 216C406 235 422 252 447 266C449 267 453 269 454 270C457 271 473 280 489 288C494 290 508 298 520 304C568 328 564 325 549 326C544 326 538 327 536 327C533 328 528 328 525 329C493 332 451 343 416 356C411 358 410 358 406 356Z'/%3E%3Cpath fill='%2394C337' fill-rule='evenodd' d='M291 897C289 896 283 886 278 880C277 878 274 874 273 872C271 870 269 867 269 866C268 865 266 863 266 862C264 860 263 858 262 856C260 854 257 850 255 846C252 843 250 839 250 838C249 837 248 836 247 835C247 834 244 831 242 827C238 821 235 817 231 811C230 810 227 806 225 802C222 799 220 795 219 793C216 790 216 789 217 786C218 784 219 780 220 778C220 777 221 775 222 773C222 772 223 770 224 769C224 768 225 766 225 765C226 764 226 763 226 763C226 763 227 761 228 759C228 757 230 754 230 753C231 751 232 748 234 746C240 732 244 724 246 719C250 711 254 704 256 701C257 699 259 695 260 692C262 688 264 686 264 685C264 684 266 682 267 680C268 678 270 675 271 673C272 671 274 668 275 666C276 664 277 663 277 662C278 662 278 660 279 658C280 657 282 653 284 650C286 647 289 643 289 642C293 637 309 613 314 605C318 600 333 580 337 575C338 573 340 571 341 570C342 568 344 566 345 564C347 563 348 561 349 560C350 559 352 557 354 554C356 552 358 549 359 548C361 546 366 541 370 536C372 535 375 531 378 528C392 513 406 499 416 491C418 489 421 486 422 485C423 484 426 482 428 480C429 479 433 476 436 474C450 463 462 454 475 446C477 444 480 442 482 441C483 440 486 439 487 438C488 438 491 436 493 435C497 433 500 431 508 427C511 425 527 417 530 416C531 415 534 414 537 413C540 412 543 410 544 410C545 409 548 408 550 408C552 407 554 406 556 406C557 405 559 404 561 404C562 403 565 402 566 402C568 401 570 401 572 400C573 400 576 399 576 399C580 398 588 395 594 394C596 394 598 393 600 393C601 393 604 392 606 392C609 391 611 391 612 390C613 390 615 390 616 390C618 390 626 389 628 389C635 387 678 387 686 389C687 389 692 390 695 390C696 390 698 390 700 391C702 391 705 392 707 392C710 393 715 394 719 394C721 395 727 396 728 397C728 397 729 397 730 398C732 398 734 399 737 400C739 400 742 401 744 402C746 402 748 403 750 404C752 405 755 406 757 407C764 410 780 417 785 420C786 421 789 422 791 423C796 426 811 436 817 440C819 442 822 444 824 445C826 447 830 450 838 458C849 467 868 486 875 494C876 496 878 498 879 499C882 503 888 510 890 511C890 512 892 514 893 516C894 517 896 520 897 522C899 523 900 526 901 527C903 529 908 536 912 542C913 544 915 547 916 548C918 551 919 553 919 554C919 555 914 550 910 545C909 543 906 540 901 534C888 517 869 498 852 483C850 482 848 480 847 480C847 479 845 478 843 476C841 475 838 472 835 470C833 469 829 466 828 465C824 462 818 459 808 453C800 448 787 441 784 440C783 440 782 440 781 439C780 439 779 438 778 438C777 438 775 437 774 436C772 436 770 435 768 434C767 434 764 433 762 432C754 430 745 427 740 426C739 426 736 426 735 425C733 425 730 424 724 424C723 424 721 423 719 423C711 421 681 422 672 423C670 423 667 424 665 424C662 424 659 425 658 425C656 426 654 426 652 426C651 427 649 427 648 427C648 428 646 428 644 428C643 428 640 429 637 430C635 431 632 432 631 432C629 432 628 433 627 433C626 434 623 435 621 436C618 436 615 438 614 438C612 439 610 440 608 441C597 445 576 456 563 465C548 475 544 478 532 488C531 489 528 491 527 492C515 502 493 524 482 536C480 539 476 542 475 544C474 545 471 548 469 551C467 553 464 556 463 558C461 560 458 564 456 566C455 568 452 571 451 572C447 578 441 586 438 589C437 591 436 593 435 594C434 595 431 600 421 614C416 622 414 625 410 630C410 631 407 635 406 638C404 640 402 643 402 643C401 645 395 655 393 658C391 661 390 664 388 668C385 673 383 677 381 680C380 682 377 686 376 690C374 693 372 696 371 697C368 703 344 750 344 752C344 752 342 756 340 760C338 765 336 769 336 770C336 770 335 772 334 775C333 777 332 780 331 782C331 783 330 784 329 786C329 787 328 788 328 789C328 790 327 792 326 794C325 796 324 798 324 799C324 799 324 800 323 801C323 802 322 804 322 804C322 805 321 807 320 809C320 811 318 814 317 817C316 820 315 824 314 825C314 827 313 830 312 831C312 832 311 834 311 834C311 835 310 836 310 836C310 837 310 838 310 839C308 844 305 854 304 857C304 858 303 860 303 861C303 861 302 863 302 865C301 868 298 879 297 883C297 884 297 886 296 887C296 888 296 890 296 891C295 893 295 894 294 895C294 898 292 899 291 897ZM177 736C177 735 175 733 174 730C172 728 170 726 170 725C168 721 163 714 162 712C161 711 157 705 152 698C147 691 142 682 139 679C137 676 134 671 132 668C128 663 126 660 123 654C120 650 107 631 104 627C102 623 101 625 116 604C118 601 122 596 123 594C125 591 128 588 129 586C131 584 133 582 134 580C137 576 139 573 142 570C143 568 146 565 147 563C149 561 152 558 153 556C155 554 158 551 160 548C162 545 164 543 164 543C164 543 166 542 168 540C180 525 204 501 219 487C230 477 232 476 234 473C236 472 238 470 240 469C242 467 245 465 247 463C249 461 253 458 256 456C258 454 261 451 262 450C263 450 267 447 271 444C275 441 280 437 283 435C285 434 288 431 290 430C294 427 315 413 321 410C323 409 326 406 329 405C332 404 335 402 336 401C337 400 340 398 343 397C347 394 376 380 382 377C384 376 387 375 389 374C392 373 394 372 395 372C396 371 397 370 399 370C404 368 407 366 412 365C414 364 418 362 421 361C423 360 427 359 429 358C431 358 435 356 437 356C439 355 442 354 443 354C444 354 446 353 447 353C449 352 455 350 456 350C457 350 459 349 462 348C464 348 467 347 469 346C476 345 480 344 483 343C485 342 487 342 488 342C488 342 490 342 492 341C497 340 504 338 508 338C510 338 513 337 514 337C516 337 518 336 520 336C522 336 525 335 527 335C529 335 533 334 536 334C540 334 544 333 545 333C554 332 554 332 584 332C609 332 613 332 615 332C619 333 620 333 627 334C630 334 635 335 636 335C638 335 641 336 643 336C645 336 647 336 648 337C649 337 651 338 653 338C655 338 657 338 659 339C660 339 663 340 664 340C666 340 668 341 670 341C671 341 674 342 676 343C679 343 682 344 683 344C684 345 687 345 688 346C691 346 696 348 699 349C700 350 704 351 707 352C713 354 722 357 732 361C735 362 738 364 738 364C742 365 773 382 776 384C777 385 778 386 778 386C782 388 801 401 806 405C807 406 809 408 810 408C812 409 814 411 815 412C816 413 818 415 820 416C821 417 824 420 826 422C828 424 831 427 833 428C835 430 848 443 852 448C854 449 856 452 857 453C860 456 864 461 866 464C867 464 869 467 871 469C874 474 881 483 884 487C885 489 886 491 887 492C888 492 889 495 890 496C891 498 893 502 895 504C899 510 903 517 905 522C906 524 908 526 908 527C910 529 914 537 914 537C914 539 912 538 910 535C908 531 903 522 902 521C902 520 901 519 900 518C899 517 897 513 894 510C892 507 890 503 889 502C888 502 887 499 885 497C884 496 882 493 880 491C879 490 876 486 874 484C873 482 869 478 867 476C861 469 847 455 842 450C838 446 834 443 831 441C830 440 828 438 826 437C824 435 818 430 811 425C805 421 793 413 787 410C772 402 771 401 769 400C768 400 766 399 764 398C762 397 760 396 759 396C758 395 755 394 753 394C746 391 735 387 732 386C730 386 729 385 728 385C728 385 727 385 725 384C724 384 722 384 721 383C720 383 718 382 717 382C716 382 714 381 713 381C712 381 710 380 708 380C707 380 705 380 704 379C703 379 700 378 699 378C696 378 694 378 689 377C688 377 684 376 682 376C679 376 675 375 673 375C659 374 618 374 610 375C609 376 606 376 604 376C600 376 596 377 592 378C590 378 588 378 588 378C586 378 580 379 568 382C564 382 561 383 546 387C543 388 537 390 526 394C520 396 512 398 510 399C508 400 507 400 507 400C507 400 505 401 503 402C501 403 499 404 498 404C497 404 495 405 494 406C492 407 490 408 489 408C488 408 483 411 478 413C473 415 468 417 468 417C468 417 444 430 441 432C440 432 439 433 437 434C435 435 416 446 412 449C411 450 410 451 409 451C406 453 405 454 400 458C397 460 392 463 390 464C387 466 384 468 382 470C381 471 378 473 376 474C374 476 371 478 369 480C368 481 365 483 364 484C362 485 359 488 357 490C355 492 352 494 352 494C350 495 349 497 340 504C327 516 302 541 294 550C293 552 291 554 289 556C288 558 285 561 284 562C283 564 281 566 280 566C276 571 275 573 273 575C272 577 270 579 269 581C262 590 251 604 241 620C237 625 234 631 232 632C231 634 230 636 229 637C226 643 221 651 216 660C207 676 206 680 200 693C196 701 195 703 193 707C193 708 192 710 191 711C191 712 190 715 189 717C186 726 181 736 181 737C180 738 178 737 177 736Z'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600;700&family=Jost:wght@400;500;600&display=swap" rel="stylesheet">
<style>{P.CSS}{CSS_ADM}{CSS_GAS}{CSS_HOJAS}{CSS_ACN}{CAMION.CSS}{VEL.CSS}</style></head><body>{HTML_CUERPO.replace("<!--HOJAS-->", inicio_html())}{HTML_APP.replace("<!--VEL-ADM-->", VEL.HTML_ADM)}{HTML_HERR}{HTML_NOCT}{HTML_GOM}<template id="lc-tpl">{CAMION.SVG}</template>
<script id="py" type="application/json">{py}</script>
<script id="datos">window.LYSI=/*D0*/{d}/*D1*/;</script>
<script>var PLANTILLA=document.documentElement.outerHTML;var LYSI=window.LYSI;
{cripto}{JS_UI.replace("/*VEL*/", "var PY_VEL=" + json.dumps(VEL.PY_CARGA) + ";" + VEL.JS)}</script></body></html>'''


def semilla(base_datos, claves):
    """Primera versión del archivo: calcula con lo que hay en la carpeta y deja las fuentes guardadas para administración."""
    from . import armado, config as C
    r = json.loads(armado.procesar(base_datos))
    adm = {"claves": claves, "fuentes": {}, "ajustes": {}, "importados": {}}
    for a, m, p in armado.meses_disponibles(base_datos):
        mid = f"{a}-{m:02d}"
        imp = os.path.join(p, "importado.json")
        if os.path.exists(imp):
            adm["importados"][mid] = json.load(open(imp, encoding="utf-8"))
        if not os.path.exists(os.path.join(p, "cargas.xlsx")):
            continue
        adm["fuentes"][mid] = {}
        for t in ["cargas", "filarus", "malla", "resumen"]:
            ruta = os.path.join(p, t + ".xlsx")
            if os.path.exists(ruta):
                nom = open(ruta + ".nombre", encoding="utf-8").read().strip() if os.path.exists(ruta + ".nombre") else t + ".xlsx"
                adm["fuentes"][mid][t] = {"n": nom, "b": base64.b64encode(open(ruta, "rb").read()).decode()}
        aj = os.path.join(p, "ajustes.json")
        if os.path.exists(aj):
            adm["ajustes"][mid] = json.load(open(aj, encoding="utf-8"))
    datos = {"v": 2, "iter": P.ITER, "pyodide": PYODIDE,
             "cajas": {"combustible": P.cifrar(r["html"], claves["combustible"])},
             "admin": P.cifrar(json.dumps(adm, ensure_ascii=False), claves["admin"]),
             "info": {"meses": [m["nombre"] for m in r["meses"]], "ids": [m["id"] for m in r["meses"] if not m["importado"]], "generado": r["generado"], "reglas": r["reglas"]}}
    return construir(datos), r


def sitio(base_datos, claves, carpeta):
    """Versión para alojar: index.html sin datos + datos.json. Publicar desde administración reemplaza solo datos.json."""
    html, r = semilla(base_datos, claves)
    a, b = html.index("/*D0*/") + 6, html.index("/*D1*/")
    datos = html[a:b]
    cascara = json.dumps({"v": 2, "iter": P.ITER, "pyodide": PYODIDE, "remoto": "datos.json"})
    os.makedirs(carpeta, exist_ok=True)
    open(os.path.join(carpeta, "index.html"), "w", encoding="utf-8").write(html[:a] + cascara + html[b:])
    open(os.path.join(carpeta, "datos.json"), "w", encoding="utf-8").write(datos)
    open(os.path.join(carpeta, ".nojekyll"), "w").write("")
    return html, r


def cascara():
    """Solo index.html (la app sin datos). Para actualizar el software sin tocar datos.json."""
    return construir({"v": 2, "iter": P.ITER, "pyodide": PYODIDE, "remoto": "datos.json"})
