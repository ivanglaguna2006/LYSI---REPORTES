# -*- coding: utf-8 -*-
"""Informe de velocidades dentro de la app: tarjeta, pantalla semanal, carga desde Administración.

Se inyecta en ``motor/app.py`` (``construir``): CSS en la hoja de estilos, HTML_ADM en la pantalla de
Administración y JS dentro del cierre de JS_UI (comparte ``$``, ``estado``, ``abrir``, ``cifrar``, etc.).
El cálculo vive en ``motor/velocidades.py`` (Pyodide en el navegador para la carga; la vista semanal ya
viene armada dentro de la caja «velocidades»). Especificación: proyecto «LYSI app», documento «Informe
semanal de velocidades — Especificación para la app».
"""

CSS = r"""
.vel-g{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 14px;margin:26px 0 8px}
.vel-g h3{margin:0}
.vel-g .vp{display:inline-block;border-radius:14px;padding:2px 11px;font:600 13px var(--ti);white-space:nowrap}
.vp.alta{background:#FBE4E1;color:#8A1F11}.vp.seg{background:#FFF1D6;color:#7A4A00}.vp.prev{background:#E8EEF5;color:#274562}.vp.sin{background:var(--bg2);color:var(--tx2)}
.vel-g .vd{color:var(--tx2);font-size:14px}
.vel-g .vr{font:600 12px var(--cu);background:var(--ink);color:#fff;border-radius:3px;padding:1px 6px}
.vel-mk{display:inline-block;font-size:11.5px;font-weight:600;color:#7A4A00;background:#FFF1D6;border-radius:3px;padding:0 5px;margin-left:6px;vertical-align:middle}
.vel-ok{display:inline-flex;align-items:center;gap:8px;background:var(--lima0);color:#2C3A14;border-radius:20px;padding:5px 14px;font:600 14px var(--ti);margin:0 8px 6px 0}
.vel-ok.pend{background:#FFF1D6;color:#7A4A00}
.vel-ok.hecho{background:var(--lima0);color:#2C3A14}
.vel-ok.cerr{background:#E8EEF5;color:#274562}
.vel-est{display:flex;flex-wrap:wrap;gap:4px 6px;margin:14px 0 0}
td.vel-c{white-space:normal;min-width:150px}
td.vel-c select,td.vel-c input{font:14px var(--cu);border:1px solid #B7BBB1;border-radius:5px;padding:4px 7px;background:#fff;color:var(--tx);max-width:100%}
td.vel-c input{width:260px;max-width:100%}
td.vel-c input[aria-invalid=true],td.vel-c select[aria-invalid=true]{border-color:#C62828;background:#FFF5F4}
td.vel-c .vh{color:var(--tx2);font-size:13px;white-space:normal;min-width:180px;display:inline-block}
td.lug{white-space:normal;min-width:220px;max-width:420px;color:var(--tx2);font-size:13px;line-height:1.35}
.vel-acc{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:18px 0 6px}
.vel-nota{color:var(--tx2);font-size:14px;margin:6px 0 0}
.vel-list{margin:6px 0 0;padding-left:20px}
.vel-list li{margin:3px 0}
.vel-bar{position:sticky;bottom:0;z-index:25;background:#fff;border-top:1px solid var(--ln);padding:10px 0;margin-top:30px;display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.vel-bar .vt{color:var(--tx2);font-size:14px;flex:1;min-width:200px}
.vel-sin{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:12px 0 0}
.vel-sin .kpi .kv{font-size:30px}
.vel-una{font-weight:400;color:var(--tx2);font-size:.88em}
table.vel-rk tr.vel-c80 td:nth-child(3){color:#8A1F11}
td.vel-dias{white-space:normal;min-width:170px;max-width:320px;font-size:13px;line-height:1.35}
.vel-det{border-top:1px solid var(--ln);padding:8px 0}
.vel-det summary{cursor:pointer;font-size:15px}
.vel-det summary span{color:var(--tx2);font-size:13.5px;margin-left:6px}
.vel-det .tw{margin:8px 0 4px}
.vel-mods{display:grid;gap:12px;margin:12px 0}
.vel-mod{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px 20px;border:1px solid var(--ln);border-radius:10px;padding:14px 18px;background:#fff}
.vel-mod p{margin:4px 0 0;color:var(--tx2);font-size:14px;max-width:70ch}
.vel-prog{font-size:15.5px;margin:6px 0 12px}
.vel-lbl{display:block;font-weight:600;margin:10px 0 4px}.vel-lbl small{font-weight:400;color:var(--tx2)}
.vel-ta{width:100%;max-width:820px;min-height:70px;font:14.5px var(--cu);border:1px solid #B7BBB1;border-radius:6px;padding:8px 10px}
.vel-reab,.vel-quitar,.vel-agr{display:inline-flex;flex-wrap:wrap;gap:6px;align-items:center}
.vel-reab input,.vel-quitar input,.vel-agr input,.vel-agr select{font:14px var(--cu);border:1px solid #B7BBB1;border-radius:5px;padding:4px 7px}
.vel-reab input[aria-invalid=true],.vel-quitar input[aria-invalid=true],.vel-agr input[aria-invalid=true]{border-color:#C62828;background:#FFF5F4}
.vel-agr{margin:16px 0 4px}.vel-agr label{font-weight:600}
.vel-quitar input{width:110px}
.vel-ok.env{background:#E8EEF5;color:#274562}
.vel-nota.err{color:#8A1F11}
td.vel-c input[type=date]{width:150px}
table.vd-tab td.vel-c input[type=text]{width:170px}
table.vd-tab td.vd-exc{min-width:230px}
table.vd-tab td:first-child{min-width:150px;max-width:230px}
table.vd-tab td.vel-c select{max-width:120px}
table.vd-tab td.vel-c select[data-vd=prioD]{max-width:none;width:150px}
.vd-sem{margin-top:20px}
.vc-tit{cursor:text;border-bottom:1px dashed transparent;border-radius:4px;padding:0 4px;margin-left:-4px;outline:none}
.vc-tit[contenteditable]:hover{border-bottom-color:#8A8F86;background:#F4F5F1}
.vc-tit[contenteditable]::after{content:"✎";font-size:.7em;color:#8A8F86;margin-left:8px;font-weight:400}
.vc-tit[contenteditable]:focus{background:#fff;box-shadow:0 0 0 2px var(--lima,#8DC63F)}
.vc-tit[contenteditable]:focus::after{content:""}
.vc-tit.corr{background:#FFF6E5;color:#8A4B00}
.vc-fil{font-size:12.5px;color:#8A4B00;background:#FFF6E5;border:1px solid #F0C98A;border-radius:999px;padding:1px 9px;margin-right:4px}
.vd-nsem{border-left:4px solid var(--lima,#8DC63F);background:#F6F8F1;border-radius:0 8px 8px 0;padding:10px 14px;margin:14px 0 4px;max-width:900px}
.vd-nsem p{margin:4px 0 2px;font-size:15px;line-height:1.45}.vd-nsem small{color:var(--tx2);font-size:12.5px}
table.vd-tab td.vel-c textarea{font:13.5px var(--cu);border:1px solid #B7BBB1;border-radius:5px;padding:4px 7px;width:190px;max-width:100%;min-height:46px;resize:vertical;background:#fff;color:var(--tx);display:block}
table.vd-tab .vd-ctl{display:block;color:var(--tx2);font-size:12.5px;line-height:1.35;margin:0 0 4px;white-space:normal;max-width:230px}
table.vd-tab td.vel-c .vd-ctl{min-width:0}
.vdh-dos{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px 28px;margin:4px 0 0}
.vdh-dos h3{margin:14px 0 4px}.vdh-dos ol{margin:4px 0 0;padding-left:22px}.vdh-dos li{margin:4px 0}.vdh-dos li span{color:var(--tx2);font-size:13.5px}
.vdh-sec{margin-top:8px}
#vc-toast{position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:90;background:#1A1A1A;color:#fff;border-radius:8px;padding:9px 16px;font:500 14.5px var(--cu);box-shadow:0 4px 18px rgba(0,0,0,.18)}
#vc-toast.err{background:#8A1F11}
.vel-olv{background:none;border:0;padding:0;margin:6px 0 0;color:var(--tx2);font:13.5px var(--cu);text-decoration:underline;cursor:pointer}
"""

HTML_ADM = r"""<section id="vel-adm"><h2>Informe de velocidades</h2>
<p class="nota" id="vel-nota"></p>
<div class="slot"><div class="q">Detalle de Infracciones de Filarus<small>DetInfracciones-AAAA-MM-DD-ADMIN.xlsx · una semana, de lunes a domingo, toda la flota</small></div><div class="e" id="vel-arch-e">Sin cargar</div><input type="file" accept=".xlsx" id="vel-arch" aria-label="Export de Detalle de Infracciones"><span></span></div>
<div class="fila"><label for="vel-sem">Semana (lunes)</label><input type="date" id="vel-sem" autocomplete="off"><span class="nota" style="margin:0">Con la semana cargada, un evento de otra fecha corta la carga. Dejala vacía para cargar historia (se reparte por semana).</span></div>
<div class="fila"><button type="button" class="btn pri" id="vel-control" disabled>Controlar</button><button type="button" class="btn" id="vel-publicar" disabled>Publicar la semana</button><button type="button" class="btn" id="vel-llave" disabled>Bajar la llave de carga</button></div>
<p class="nota" id="vel-llave-nota">La llave de carga es lo que usa Claude los lunes para sumar la semana sin la contraseña de administración. Solo sirve para Velocidades. Si cambiás la contraseña del informe, bajá la nueva: queda en Descargas y la carga de los lunes la toma sola.</p>
<div id="vel-estado" role="status"></div><pre id="vel-res" hidden style="white-space:pre-wrap;font:13px/1.45 ui-monospace,Consolas,monospace;background:var(--bg2);border:1px solid var(--ln);border-radius:8px;padding:12px 14px;max-height:420px;overflow:auto"></pre></section>
"""

PY_CARGA = r"""
import json
from motor import velocidades as V
sem, nombre, params, corr = VEL_ARGS
params = json.loads(params) if params else None
corr = json.loads(corr) if corr else None
base = json.load(open('/vel/base.json', encoding='utf-8'))
out = {"ok": False, "texto": [], "confirmar": False}
try:
    evs, prob = V.leer('/vel/entrada.xlsx')
    res = V.controlar(evs, base, sem or None, prob)
    out["texto"] = V.texto_control(res)
    if res["ok"] and not res["confirmar"] and not res["nuevos"]:
        out["texto"].append("Nada nuevo para publicar: todos los eventos ya estaban cargados.")
    elif res["ok"] and not res["confirmar"]:
        V.incorporar(base, res["nuevos"], nombre)
        out["ok"] = True
        out["nuevos"] = len(res["nuevos"])
        for s in res["por_semana"]:
            out["texto"] += V.texto_semana(V.armar_semana(base, s, {}, params))
        out["base"] = json.dumps(base, ensure_ascii=False, separators=(",", ":"))
        out["vista"] = V.vista(base, params, corr)
        out["semanas"] = sorted(base["semanas"])
        out["eventos"] = sum(len(s["eventos"]) for s in base["semanas"].values())
    elif res["confirmar"]:
        out["confirmar"] = True
except V.ErrorVelocidades as e:
    out["texto"] = ["No se carga: " + str(e)]
json.dumps(out, ensure_ascii=False)
"""

JS = r"""
// ───────────── Informe de velocidades ─────────────
// Control y Administración abren la caja «velocidades» (vista semanal + conexión al repositorio privado);
// Descargos abre «vel_descargos» (solo la conexión y su llave). Misma contraseña, maestras distintas.
var VEL=null,VELA={arch:null,res:null};
var VEL_MESES=MESES;
function velD(iso){var p=iso.slice(0,10).split("-");return{y:Number(p[0]),m:Number(p[1]),d:Number(p[2])};}
function velDM(iso){var x=velD(iso);return("0"+x.d).slice(-2)+"/"+("0"+x.m).slice(-2);}
function velDMY(iso){return velDM(iso)+"/"+velD(iso).y;}
function velHasta(lunes){var d=new Date(lunes.slice(0,10)+"T12:00:00");d.setDate(d.getDate()+6);return d.getFullYear()+"-"+("0"+(d.getMonth()+1)).slice(-2)+"-"+("0"+d.getDate()).slice(-2);}
function velTitulo(s){var a=velD(s),b=velD(velHasta(s));
 if(a.m===b.m)return"Semana del "+a.d+" al "+b.d+" de "+VEL_MESES[b.m]+" de "+b.y;
 return"Semana del "+a.d+" de "+VEL_MESES[a.m]+" al "+b.d+" de "+VEL_MESES[b.m]+" de "+b.y;}
function velTab(s){var a=velD(s),b=velD(velHasta(s));return a.d+"–"+b.d+"/"+("0"+b.m).slice(-2)+(a.m!==b.m?" ("+("0"+a.m).slice(-2)+")":"");}
function velHora(f){return velDM(f)+" "+f.slice(11,16);}
function velDur(s){if(s==null)return"—";return s>=60?Math.floor(s/60)+" min "+("0"+(s%60)).slice(-2)+" s":s+" s";}
function velLugar(e){var l=(e.lug||"").split(",")[0].trim(),p=[];if(e.ref)p.push(e.ref);if(l)p.push(l);return p.join(" · ");}
function velPrioCls(p){return p==="Prioridad alta"?"alta":p==="Seguimiento"?"seg":p==="Preventivo"?"prev":"sin";}
function velVar(a,b){if(b==null)return'<div class="kn">sin semana anterior</div>';var d=a-b;return'<div class="kn">semana anterior: '+b+(d?" ("+(d>0?"+":"−")+Math.abs(d)+")":"")+"</div>";}
function velKpi(v,l,ant,e){return'<div class="kpi"'+(e?' data-e="'+e+'"':"")+'><div class="kv">'+v+'</div><div class="kl">'+l+'</div>'+velVar(v,ant)+"</div>";}
// Campos de control (disco y detalle). Se habilitan cuando hay conexión con el repositorio privado (paso de control).
var VEL_DISCO=["","Coincide","No coincide","Sin disco","Disco ilegible"];
function velCampos(clave,ed){if(!ed)return'<td class="vel-c"><span class="vh">—</span></td><td class="vel-c"><span class="vh">—</span></td>';
 var o=VEL_DISCO.map(function(x){return'<option value="'+esc(x)+'">'+(x||"Elegí…")+"</option>";}).join("");
 return'<td class="vel-c"><select data-vk="'+esc(clave)+'" data-vc="disco" aria-label="Disco tacógrafo">'+o+'</select></td><td class="vel-c"><input type="text" maxlength="300" data-vk="'+esc(clave)+'" data-vc="detalle" placeholder="Detalle" aria-label="Detalle"></td>';}
function velSemanaHtml(d,s,ed){var w=d.semanas[s],c=w.cuenta,a=w.cuenta_ant,pid="v"+s.replace(/-/g,""),h="";
 h+='<article class="apartado" id="'+pid+'" data-ap="'+pid+'" data-vsem="'+s+'" data-vel="1" hidden><header class="aph"><h1>'+esc(velTitulo(s))+'</h1><p>Excesos de velocidad registrados por Filarus, de lunes a domingo. Se controla cada +80 contra el disco del tacógrafo.</p><div class="vel-est" id="'+pid+'-est"></div></header>';
 h+='<section id="'+pid+'-resumen" data-kpis="resumen"><h2>Excesos de la semana</h2><div class="kpis">'+velKpi(c["80"],"excesos +80",a?a["80"]:null,"c")+velKpi(c["60"],"excesos +60",a?a["60"]:null,"a")+velKpi(c["40"],"excesos +40",a?a["40"]:null)+"</div></section>";
 h+='<section id="'+pid+'-80"><h2>Excesos +80 a controlar</h2>';
 if(!w.grupos80.length)h+='<p class="nota">No hubo excesos +80 esta semana.</p>';
 w.grupos80.forEach(function(g){var pc=velPrioCls(g.prioridad);
  var fil=g.eventos.map(function(e){return e.ch0||g.chofer;}).filter(function(n,i,a){return a.indexOf(n)===i;});
  h+='<div class="vel-g"><h3'+(ed?' class="vc-tit" data-vgk="'+esc(g.eventos.map(function(e){return e.k;}).join(","))+'" data-chf="'+esc(fil.join(" / "))+'" data-ch="'+esc(g.chofer)+'" spellcheck="false" title="Tocá el nombre para corregirlo según el disco"':"")+">"+esc(g.chofer)+"</h3>"+(ed?'<span class="vc-fil" hidden></span>':(fil.join()!==g.chofer?'<span class="vc-fil">Filarus: '+esc(fil.join(" / "))+"</span>":""))+'<span class="vp '+pc+'" data-vp="'+esc(g.chofer)+'">'+esc(g.prioridad)+'</span>'+(g.reincidente?'<span class="vr">reincidente</span>':"")+'<span class="vd">'+g.cantidad+(g.cantidad===1?" evento":" eventos")+" · máx. "+(g.vmax==null?"—":g.vmax+" km/h")+(g.dmax!=null?" · más largo "+velDur(g.dmax):"")+" · "+esc(g.moviles.join(", "))+"</span></div>";
  h+='<div class="tw"><table><thead><tr><th>Fecha y hora</th><th>Móvil</th><th class="r">Vel. máx.</th><th class="r">Duración</th><th>Lugar</th><th>Disco tacógrafo</th><th>Detalle</th></tr></thead><tbody>';
  g.eventos.forEach(function(e){h+="<tr><td>"+esc(velHora(e.f))+"</td><td>"+esc(e.m)+'</td><td class="r">'+(e.v==null?"—":e.v+" km/h")+(e.mk.indexOf("dato a revisar")>=0?'<span class="vel-mk">revisar</span>':"")+'</td><td class="r">'+velDur(e.s)+'</td><td class="lug">'+esc(velLugar(e))+"</td>"+velCampos(e.k,ed)+"</tr>";});
  h+="</tbody></table></div>";});
 h+="</section>";
 h+='<section id="'+pid+'-top"><h2>Unidades con más +60 y +40</h2><p class="nota">Las '+(d.parametros.top_unidades||2)+' primeras de cada nivel. Una fila por unidad; el lugar es el que más se repite.</p>';
 [["60","Más excesos +60"],["40","Más excesos +40"]].forEach(function(x){var xs=w.top[x[0]]||[];h+="<h3>"+x[1]+"</h3>";
  if(!xs.length){h+='<p class="nota">Sin eventos de este nivel.</p>';return;}
  h+='<div class="tw"><table><thead><tr><th>Unidad</th><th>Chofer</th><th class="r">Eventos</th><th class="r">Vel. máx.</th><th>Lugar más repetido</th><th>Disco tacógrafo</th><th>Detalle</th></tr></thead><tbody>';
  xs.forEach(function(u){var ch=u.choferes.map(function(p){return esc(p[0])+(u.choferes.length>1?" ("+p[1]+")":"");}).join(", ");
   h+="<tr><td>"+esc(u.movil)+"</td><td>"+ch+'</td><td class="r">'+u.cantidad+'</td><td class="r">'+(u.vmax==null?"—":u.vmax+" km/h")+'</td><td class="lug">'+esc(u.lugar||"—")+(u.lugar_veces>1?" ("+u.lugar_veces+")":"")+"</td>"+velCampos("u:"+x[0]+":"+u.interno,ed)+"</tr>";});
  h+="</tbody></table></div>";});
 h+="</section>";
 var r=w.revisar;h+='<section id="'+pid+'-rev"><h2>Datos a revisar</h2><div class="vel-sin">'
  +'<div class="kpi"><div class="kv">'+r.sin_chofer_total+'</div><div class="kl">eventos sin chofer</div><div class="kn">'+(r.sin_chofer.length?esc(r.sin_chofer.map(function(x){return x.interno+" ("+x.eventos+")";}).join(", ")):"—")+"</div></div>"
  +'<div class="kpi"><div class="kv">'+r["80_bajo"].length+'</div><div class="kl">+80 con vel. máx. de 80 o menos</div><div class="kn">'+(r["80_bajo"].length?esc(r["80_bajo"].map(function(e){return e.m+" "+velHora(e.f)+" ("+e.v+" km/h)";}).join(", ")):"—")+"</div></div>"
  +'<div class="kpi"><div class="kv">'+r.sin_eventos.length+'</div><div class="kl">unidades sin eventos esta semana</div><div class="kn">'+(a?(r.sin_eventos.length?"Tenían la semana anterior: "+esc(r.sin_eventos.map(function(x){return x.movil+" ("+x.eventos_ant+")";}).join(", ")):"—"):"sin semana anterior cargada")+"</div></div></div>";
 h+='<p class="vel-nota">Nada de esto se corrige: queda como vino de Filarus, marcado para que se revise.</p></section>';
 if(ed)h+='<section id="'+pid+'-ctls"><h2>Control de la semana</h2><div id="'+pid+'-ctl"><p class="vel-nota">Leyendo el control guardado…</p></div></section><section id="'+pid+'-res" hidden><h2>Resumen de prioridades</h2><div id="'+pid+'-resc"></div></section>';
 h+="</article>";return h;}
// ── Historial: ranking de choferes por mes y por año (primero +80, después +60 y +40) ──
function velVarM(a,b){if(b==null)return'<div class="kn">sin mes anterior cargado</div>';var dd=a-b;return'<div class="kn">mes anterior: '+num(b)+(dd?" ("+(dd>0?"+":"−")+num(Math.abs(dd))+")":"")+"</div>";}
var VEL_DIAS_SEM=["dom","lun","mar","mié","jue","vie","sáb"];
function velDia(f){var d=new Date(f.slice(0,10)+"T12:00:00");return VEL_DIAS_SEM[d.getDay()]+" "+velDM(f)+" "+f.slice(11,16);}
function velDias(xs){if(!xs||!xs.length)return"—";return xs.map(function(x){return velDM(x[0])+(x[1]>1?" ("+x[1]+")":"");}).join(", ");}
function velRanking(r,tit){var h="";
 if(!r.filas.length)return'<p class="nota">No hay eventos con chofer en este período.</p>';
 h+='<div class="tw"><table class="vel-rk"><thead><tr><th class="r">Puesto</th><th>Chofer</th><th class="r">+80</th><th class="r">+60</th><th class="r">+40</th><th class="r">Total</th><th class="r">Vel. máx.</th><th>Días con +80</th><th class="r">Días con excesos</th><th>Unidades</th></tr></thead><tbody>';
 r.filas.forEach(function(f){h+='<tr'+(f.n80?' class="vel-c80"':"")+'><td class="r">'+f.puesto+"</td><td><b>"+esc(f.chofer)+'</b></td><td class="r">'+(f.n80?"<b>"+f.n80+"</b>":"0")+'</td><td class="r">'+f.n60+'</td><td class="r">'+f.n40+'</td><td class="r">'+f.total+'</td><td class="r">'+(f.vmax==null?"—":f.vmax+" km/h")+'</td><td class="vel-dias">'+velDias(f.dias80)+'</td><td class="r">'+f.dias+"</td><td>"+esc(f.moviles.join(", "))+"</td></tr>";});
 h+="</tbody></table></div>";
 var con=r.filas.filter(function(f){return f.n80;});
 h+='<h3>Detalle por chofer</h3><p class="nota">Cada +80 con su día y hora, y los días en que tuvo excesos +60 o +40 (entre paréntesis, cuántos ese día).</p>';
 r.filas.forEach(function(f){h+='<details class="vel-det"><summary><b>'+esc(f.chofer)+'</b> <span>'+f.n80+" de +80 · "+f.n60+" de +60 · "+f.n40+" de +40 · "+f.dias+(f.dias===1?" día":" días")+"</span></summary>";
  if(f.ev80.length){h+='<div class="tw"><table><thead><tr><th>Día y hora</th><th>Móvil</th><th class="r">Vel. máx.</th><th class="r">Duración</th><th>Lugar</th></tr></thead><tbody>';
   f.ev80.forEach(function(e){h+="<tr><td>"+esc(velDia(e.f))+"</td><td>"+esc(e.m)+'</td><td class="r">'+(e.v==null?"—":e.v+" km/h")+(e.mk.indexOf("dato a revisar")>=0?'<span class="vel-mk">revisar</span>':"")+'</td><td class="r">'+velDur(e.s)+'</td><td class="lug">'+esc(e.l)+"</td></tr>";});
   h+="</tbody></table></div>";}else h+='<p class="vel-nota">Sin excesos +80 en el período.</p>';
  h+='<p class="vel-nota"><b>Días con +60 o +40:</b> '+(f.dias6040.length?velDias(f.dias6040):"ninguno")+"</p></details>";});
 if(!con.length)h+='<p class="vel-nota">Nadie tuvo excesos +80 en el período.</p>';
 if(r.sin_chofer)h+='<p class="vel-nota">Además hubo <b>'+num(r.sin_chofer)+"</b> eventos sin chofer asignado en Filarus, que no entran al ranking: "+esc(r.sin_chofer_unidades.slice(0,10).map(function(x){return x[0]+" ("+x[1]+")";}).join(", "))+(r.sin_chofer_unidades.length>10?" y "+(r.sin_chofer_unidades.length-10)+" unidades más":"")+".</p>";
 return h;}
function velMesHtml(d,m,ant){var x=d.historial.meses[m],a=ant?d.historial.meses[ant]:null,c=x.cuenta,pid="vm"+m.replace(/-/g,"");
 var h='<article class="apartado" id="'+pid+'" data-ap="'+pid+'" data-vel="1" hidden><header class="aph"><h1>'+esc(mayus(x.nombre))+'</h1><p>Historial del mes: todos los excesos de velocidad registrados por Filarus'+(x.parcial?", <b>cargado hasta el "+esc(velDMY(x.hasta))+"</b> (el mes todavía no está completo)":"")+'. Ranking de choferes: primero los +80, después los +60 y los +40.</p></header>';
 h+='<section id="'+pid+'-resumen" data-kpis="resumen"><h2>Excesos del mes</h2><div class="kpis">'
  +'<div class="kpi" data-e="c"><div class="kv">'+num(c["80"])+'</div><div class="kl">excesos +80</div>'+velVarM(c["80"],a?a.cuenta["80"]:null)+"</div>"
  +'<div class="kpi" data-e="a"><div class="kv">'+num(c["60"])+'</div><div class="kl">excesos +60</div>'+velVarM(c["60"],a?a.cuenta["60"]:null)+"</div>"
  +'<div class="kpi"><div class="kv">'+num(c["40"])+'</div><div class="kl">excesos +40</div>'+velVarM(c["40"],a?a.cuenta["40"]:null)+"</div>"
  +'<div class="kpi"><div class="kv">'+x.ranking.filas.filter(function(f){return f.n80;}).length+'</div><div class="kl">choferes con +80</div><div class="kn">de '+x.ranking.filas.length+" con algún exceso</div></div></div>"
  +(a&&a.parcial===false&&x.parcial?'<p class="vel-nota">La comparación con el mes anterior es con el mes completo: este todavía está en curso.</p>':"")+"</section>";
 h+='<section id="'+pid+'-rk"><h2>Ranking de choferes</h2>'+velRanking(x.ranking)+"</section></article>";return h;}
function velAnioHtml(d,y){var x=d.historial.anios[y],c=x.cuenta,pid="va"+y,h="";
 h+='<article class="apartado" id="'+pid+'" data-ap="'+pid+'" data-vel="1" hidden><header class="aph"><h1>Año '+esc(y)+'</h1><p>Acumulado del año con los meses cargados ('+esc(x.meses.map(function(m){return d.historial.meses[m].nombre+(d.historial.meses[m].parcial?" (en curso)":"");}).join(", "))+'). Ranking de choferes: primero los +80, después los +60 y los +40.</p></header>';
 h+='<section id="'+pid+'-resumen" data-kpis="resumen"><h2>Excesos del año</h2><div class="kpis">'
  +'<div class="kpi" data-e="c"><div class="kv">'+num(c["80"])+'</div><div class="kl">excesos +80</div></div>'
  +'<div class="kpi" data-e="a"><div class="kv">'+num(c["60"])+'</div><div class="kl">excesos +60</div></div>'
  +'<div class="kpi"><div class="kv">'+num(c["40"])+'</div><div class="kl">excesos +40</div></div>'
  +'<div class="kpi"><div class="kv">'+x.ranking.filas.filter(function(f){return f.n80;}).length+'</div><div class="kl">choferes con +80</div><div class="kn">de '+x.ranking.filas.length+" con algún exceso</div></div></div>";
 h+='<h3>Mes a mes</h3><div class="tw"><table><thead><tr><th>Mes</th><th class="r">+80</th><th class="r">+60</th><th class="r">+40</th><th class="r">Total</th><th class="r">Choferes con +80</th><th>Primero del ranking</th></tr></thead><tbody>';
 x.meses.forEach(function(m){var mm=d.historial.meses[m],f=mm.ranking.filas[0];h+="<tr><td>"+esc(mayus(mm.nombre))+(mm.parcial?' <span class="vel-mk">hasta el '+esc(velDM(mm.hasta))+"</span>":"")+'</td><td class="r"><b>'+mm.cuenta["80"]+'</b></td><td class="r">'+num(mm.cuenta["60"])+'</td><td class="r">'+num(mm.cuenta["40"])+'</td><td class="r">'+num(mm.total)+'</td><td class="r">'+mm.ranking.filas.filter(function(z){return z.n80;}).length+"</td><td>"+(f?esc(f.chofer)+" ("+f.n80+" de +80)":"—")+"</td></tr>";});
 h+="</tbody></table></div></section>";
 h+='<section id="'+pid+'-rk"><h2>Ranking de choferes del año</h2>'+velRanking(x.ranking)+"</section></article>";return h;}
// ── Modelos de descargo (Word, formulario V029-R00): se bajan desde la app ──
var VEL_MOD_TXT={"80":"Falta grave: pide el descargo, menciona la verificación con el disco del tacógrafo y el límite de 80 km/h para sustancias peligrosas.","60":"Pide los motivos por superar 60 km/h en avenidas y rutas que atraviesan zonas urbanas, con la cantidad de excesos de la semana.","40":"Aviso preventivo por superar 40 km/h en calles urbanas; pide los motivos."};
function velModelosHtml(mods){var ks=Object.keys(mods||{}).sort().reverse(),h="";
 if(!ks.length)return'<p class="nota">Todavía no hay modelos cargados.</p>';
 h+='<p class="nota">Formulario V029-R00, uno por nivel de exceso. Lo resaltado en amarillo es lo que se completa para cada chofer: nombre, días, unidad, velocidades y lugares (salen del control de la semana).</p><div class="vel-mods">';
 ks.forEach(function(k){h+='<div class="vel-mod"><div><b>Exceso de más de '+esc(k)+' km/h</b><p>'+esc(VEL_MOD_TXT[k]||"")+'</p></div><button type="button" class="btn" data-vmod="'+esc(k)+'">Descargar el modelo (Word)</button></div>';});
 return h+"</div>";}
function velBajarModelo(k){var m=VEL&&VEL.mods&&VEL.mods[k];if(!m)return;var a=document.createElement("a");a.href=URL.createObjectURL(new Blob([b64(m.b)],{type:"application/vnd.openxmlformats-officedocument.wordprocessingml.document"}));a.download=m.n;document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},2000);}
document.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest("[data-vmod]");if(b)velBajarModelo(b.getAttribute("data-vmod"));});
function velHtml(d,ed){var ss=Object.keys(d.semanas).sort().reverse(),tabs="",partes="";
 ss.forEach(function(s,i){tabs+='<button type="button" data-ir="v'+s.replace(/-/g,"")+'">'+esc(velTab(s))+"</button>";partes+=velSemanaHtml(d,s,ed);});
 var hi=d.historial||{meses:{},anios:{}},ms=Object.keys(hi.meses).sort(),ys=Object.keys(hi.anios).sort().reverse();
 if(ms.length){tabs+='<span class="sep"></span>';
  ys.forEach(function(y){tabs+='<button type="button" data-ir="va'+y+'">Año '+esc(y)+"</button>";partes+=velAnioHtml(d,y);});
  ms.slice().reverse().forEach(function(m,i){var k=ms.indexOf(m);tabs+='<button type="button" data-ir="vm'+m.replace(/-/g,"")+'">'+esc(mayus(hi.meses[m].nombre))+"</button>";partes+=velMesHtml(d,m,k>0?ms[k-1]:null);});}
 if(d.modelos&&Object.keys(d.modelos).length){tabs+='<span class="sep"></span><button type="button" data-ir="vmod">Modelos de descargo</button>';
  partes+='<article class="apartado" id="vmod" data-ap="vmod" data-vel="1" hidden><header class="aph"><h1>Modelos de descargo</h1><p>Los formatos base para avisos y descargos por exceso de velocidad, según el nivel.</p></header><section id="vmod-l"><h2>Descargar</h2>'+velModelosHtml(d.modelos)+"</section></article>";}
 if(!ss.length)return'<template data-tabs></template><div data-inicio=""></div><article class="apartado" id="v0"><header class="aph"><h1>Informe de velocidades</h1><p>Todavía no hay ninguna semana cargada.</p></header></article>';
 return'<template data-tabs>'+tabs+'</template><div data-inicio="v'+ss[0].replace(/-/g,"")+'"></div>'+partes;}
function velPintarEstados(){if(!VEL||!VEL.d)return;Object.keys(VEL.d.semanas).forEach(function(s){var pid="v"+s.replace(/-/g,""),el=$(pid+"-est");if(!el)return;
 el.innerHTML='<span class="vel-ok pend">En control</span>'+(VEL.d.generado?'<span class="vel-ok cerr">Publicada el '+esc(VEL.d.generado)+"</span>":"");});}
// Equipo recordado: después de entrar una vez con mail + contraseña, este navegador guarda la llave del informe
// (no la contraseña) y alcanza con el mail. Deja de servir cuando cambia la contraseña (rota la maestra).
var VEL_REC="lysi-velocidades-equipo";
function velRec(){try{return JSON.parse(localStorage.getItem(VEL_REC)||"{}")||{};}catch(e){return {};}}
function velRecGuardar(r){try{if(Object.keys(r).length)localStorage.setItem(VEL_REC,JSON.stringify(r));else localStorage.removeItem(VEL_REC);}catch(e){}}
function velRecordado(mail){return !!velRec()[idMail(mailPlano(mail))];}
function velRecordar(mail,caja,k){if(!(k instanceof Uint8Array))return;var r=velRec();r[idMail(mail)]={c:caja,k:a64(k)};velRecGuardar(r);pintarOlvidar();}
function pintarOlvidar(){var b=$("vel-olvidar");if(b)b.hidden=!Object.keys(velRec()).length;}
function velAbrirCaja(caja,mail,pw){
 if(pw)return abrirReporte(LYSI,caja,mail,pw).then(function(r){velRecordar(mail,caja,r.k);return r;});
 var x=velRec()[idMail(mail)];if(!x||x.c!==caja)return Promise.reject(new Error("clave"));var k=b64(x.k);
 return abrir(LYSI.cajas[caja],k).then(function(h){return{h:h,k:k};},function(e){if(e&&e.message==="clave"){var r=velRec();delete r[idMail(mail)];velRecGuardar(r);pintarOlvidar();throw new Error("recordar");}throw e;});}
function abrirVel(fm,pw,mail){var accC=LYSI.accesos&&LYSI.accesos.velocidades,accD=LYSI.accesos&&LYSI.accesos.vel_descargos,id=idMail(mail);
 if(!LYSI.cajas||!LYSI.cajas.velocidades)return Promise.reject(new Error("todavía no hay reportes publicados"));
 if(accC&&accC[id])return velAbrirCaja("velocidades",mail,pw).then(function(r){var d=JSON.parse(r.h);VEL={rol:"control",d:d,mail:mailPlano(mail),con:d.conexion,ed:!!(d.conexion&&d.conexion.t),mods:d.modelos||{}};CLAVE={id:"velocidades",k:r.k};ORIGEN=fm;
  var html=velHtml(d,VEL.ed);if(VEL.ed)html=html.replace("</template>",'<span class="sep"></span><button type="button" data-ir="vdes">Descargos</button><button type="button" data-ir="vdh">Historial de descargos</button></template>')+VC_HIST_ART+'<article class="apartado" id="vdes" data-ap="vdes" data-vel="1" hidden><header class="aph"><h1>Descargos</h1><p>Lo que Control envió a Descargos, semana por semana, con el estado de cada chofer.'+(vcAdmin()?"":" Solo lectura: lo completa Descargos.")+'</p></header><div id="vdes-c"><p class="vel-nota">Leyendo…</p></div></article>';
  verReporte(html,"Informe de velocidades",false);velPintarEstados();actividad();vcIniciar();});
 if(accD&&accD[id])return velAbrirCaja("vel_descargos",mail,pw).then(function(r){var d=JSON.parse(r.h);VEL={rol:"descargos",d:null,mail:mailPlano(mail),con:d.conexion,ed:false,mods:d.modelos||{}};CLAVE={id:"vel_descargos",k:r.k};ORIGEN=fm;
  verReporte('<template data-tabs><button type="button" data-ir="vd0">Descargos</button><button type="button" data-ir="vdh">Historial</button><button type="button" data-ir="vmod">Modelos de descargo</button></template><div data-inicio="vd0"></div><article class="apartado" id="vd0" data-vel="1"><header class="aph"><h1>Descargos</h1><p>La lista de choferes que Control envía cada semana para avisar o descargar. Registrá el estado, la fecha y el resultado de cada uno, y si hace falta cambiá la prioridad o sumá notas y antecedentes: se guarda solo. Cuando todos quedan en Cerrado, la semana se cierra y pasa al Historial.</p></header><div id="vd0-c"><p class="vel-nota">Leyendo la lista…</p></div><section id="vd0-mod"><h2>Modelos de descargo</h2>'+velModelosHtml(VEL.mods)+'</section></article>'+VC_HIST_ART+'<article class="apartado" id="vmod" data-ap="vmod" data-vel="1" hidden><header class="aph"><h1>Modelos de descargo</h1><p>Los formatos base para avisos y descargos por exceso de velocidad, según el nivel.</p></header><section id="vmod-l"><h2>Descargar</h2>'+velModelosHtml(VEL.mods)+"</section></article>","Informe de velocidades · Descargos",false);actividad();vcIniciar();});
 return Promise.reject(new Error("mail"));}
(function(){var fm=document.querySelector('[data-caja="velocidades"]');if(!fm)return;
 puerta($("pw-velocidades"),fm.querySelector(".entrar"),$("msj-velocidades"),function(pw,mail){return abrirVel(fm,pw,mail);},$("ml-velocidades"),velRecordado);
 $("vel-olvidar").addEventListener("click",function(){velRecGuardar({});pintarOlvidar();var m=$("msj-velocidades");m.style.color="var(--tx2)";m.textContent="Listo: este equipo ya no entra solo con el mail.";});
 pintarOlvidar();})();
// Tarjeta del inicio: aparece cuando hay una caja publicada; muestra la última semana cargada.
function pintarVel(){var hay=!!(LYSI.cajas&&LYSI.cajas.velocidades),inf=(LYSI.info||{}).velocidades,pr=$("pronto-velocidades"),fmv=$("fm-velocidades");if(!pr||!fmv)return;
 fmv.hidden=!hay;pr.hidden=hay;pr.textContent=CARGADO?"En preparación":(FALLO?"Sin cargar":"Cargando…");
 periodo("velocidades",hay&&inf&&inf.ultima?"Última semana: "+velDM(inf.ultima)+" al "+velDMY(velHasta(inf.ultima)):"");}
// Fila del tablero de estado: semanas cargadas por mes (por el lunes de cada semana).
function velEstadoFila(nom,act,ant){var inf=(LYSI.info||{}).velocidades,hay=!!(LYSI.cajas&&LYSI.cajas.velocidades&&inf);
 function celda(c){return'<td><span class="estc '+c[0]+'">'+esc(c[1])+"</span>"+(c[2]?"<small>"+esc(c[2])+"</small>":"")+"</td>";}
 function lunes(i){var yy=Math.floor((i-1)/12),mm=i-yy*12,hoy=new Date(),out=[],d=new Date(yy,mm-1,1);while(d.getDay()!==1)d.setDate(d.getDate()+1);
  for(;d.getMonth()===mm-1;d.setDate(d.getDate()+7)){var fin=new Date(d);fin.setDate(fin.getDate()+7);if(fin<=hoy)out.push(d.getFullYear()+"-"+("0"+(d.getMonth()+1)).slice(-2)+"-"+("0"+d.getDate()).slice(-2));}return out;}
 function e(i){if(!hay)return["prep","En preparación",""];var ls=lunes(i),ok=ls.filter(function(s){return inf.semanas.indexOf(s)>=0;}).length;
  if(!ls.length)return["curso","En curso","La primera semana cierra el domingo"];if(ok===ls.length)return["ok",ok+(ok===1?" semana":" semanas"),i===act?"Al día":""];
  return[ok?"curso":"pend",ok+" de "+ls.length+" semanas",ok?"Faltan "+(ls.length-ok):"Falta cargarlas"];}
 return'<tr><th scope="row">Informe de velocidades<small>Semanal</small></th>'+celda(e(ant))+celda(e(act))+"</tr>";}
// ── Administración: subir un export a mano y publicar solo Velocidades ──
function velBase(){var c=LYSI.cajas&&LYSI.cajas.vel_base,kb=ADM&&ADM.velocidades&&ADM.velocidades.kb;if(!c||!kb)return Promise.resolve({v:1,semanas:{}});return abrir(c,b64(kb)).then(function(t){return JSON.parse(t);});}
function pintarVelAdm(){var el=$("vel-arch-e"),f=VELA.arch,inf=(LYSI.info||{}).velocidades,hay=!!(LYSI.cajas&&LYSI.cajas.velocidades);if(!el)return;
 el.textContent=f?f.n+" ("+num(f.b.length*0.75/1024)+" KB)":"Sin cargar";el.className="e"+(f?" si":"");
 $("vel-control").disabled=!f;$("vel-publicar").disabled=!(VELA.res&&VELA.res.ok);$("vel-llave").disabled=SUCIO||!velLlave();
 $("vel-nota").textContent=hay&&inf?"Publicado: "+inf.semanas.length+(inf.semanas.length===1?" semana":" semanas")+", "+num(inf.eventos)+" eventos; última, la del "+velDM(inf.ultima)+". Los lunes la carga la hace Claude sola; acá se sube un export a mano. Lo cargado no se pisa: solo se suman eventos nuevos.":"Todavía no hay nada publicado. Para la primera carga hacen falta la contraseña del Informe (abajo), al menos un mail con permiso de control y la conexión al repositorio privado de las acciones.";}
function velLlave(){var v=ADM&&ADM.velocidades,m=ADM&&ADM.maestras&&ADM.maestras.velocidades;if(!v||!v.kb||!m||!(LYSI.cajas&&LYSI.cajas.velocidades))return null;
 return"LYSI-VELOCIDADES-CARGA:"+btoa(JSON.stringify({v:1,kb:v.kb,mv:m}))+"\n";}
function bajarLlave(){var t=velLlave(),el=$("vel-estado");if(!t)return;var a=document.createElement("a");a.href=URL.createObjectURL(new Blob([t],{type:"text/plain"}));a.download="llave-carga-velocidades.txt";document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove();},2000);
 estado(el,"Llave bajada a Descargas como llave-carga-velocidades.txt. La carga de los lunes la toma de ahí.","ok");}
if($("vel-arch")){$("vel-llave").addEventListener("click",bajarLlave);$("vel-arch").addEventListener("change",function(ev){var f=ev.target.files&&ev.target.files[0];if(!f)return;leer(f).then(function(x){VELA.arch=x;VELA.res=null;$("vel-res").hidden=true;$("vel-estado").innerHTML="";pintarVelAdm();});});
 $("vel-sem").addEventListener("change",function(){VELA.res=null;pintarVelAdm();});
 $("vel-control").addEventListener("click",function(){procesarVel();});
 $("vel-publicar").addEventListener("click",function(){publicarVel();});}
// Choferes corregidos por Control ({clave: chofer}), del archivo de control. false = no se pudo leer (se avisa y se sigue).
function velCorrecciones(){var con=ADM.acciones,kc=ADM.velocidades&&ADM.velocidades.kc;if(!(con&&con.o&&con.r&&con.t&&kc))return Promise.resolve(null);
 return ghApi({o:con.o,r:con.r,t:con.t},"/contents/velocidades-control.json?t="+Date.now(),{cache:"no-store"}).then(function(r){if(r.status===404)return null;if(!r.ok)throw new Error(String(r.status));
  return r.json().then(function(j){if(!j.content)throw new Error("grande");return abrir(JSON.parse(new TextDecoder().decode(b64(j.content.replace(/\s/g,"")))),b64(kc));}).then(function(t){
   var d=JSON.parse(t),o={};Object.keys(d.semanas||{}).forEach(function(s){var ev=d.semanas[s].ev||{};Object.keys(ev).forEach(function(k){var n=ev[k]&&ev[k].ch&&String(ev[k].ch.n||"").trim();if(n)o[k]=n;});});return o;});})
  .catch(function(){return false;});}
function procesarVel(){var el=$("vel-estado"),sem=$("vel-sem").value;VELA.res=null;pintarVelAdm();
 if(sem&&new Date(sem+"T12:00:00").getDay()!==1){estado(el,"La semana tiene que ser un lunes.","err");return;}
 $("vel-control").disabled=true;estado(el,"Preparando el motor de cálculo… la primera vez tarda unos segundos.");
 var corr=null;cargarPyodide().then(function(p){estado(el,"Leyendo los choferes corregidos por Control…");return velCorrecciones().then(function(c){corr=c;estado(el,"Abriendo lo publicado…");return velBase();}).then(function(base){estado(el,"Controlando el archivo…");return new Promise(function(ok){setTimeout(ok,60);}).then(function(){
    p.runPython("import shutil,os\nshutil.rmtree('/vel',ignore_errors=True)\nos.makedirs('/vel')");
    p.FS.writeFile("/vel/base.json",JSON.stringify(base));p.FS.writeFile("/vel/entrada.xlsx",b64(VELA.arch.b));
    p.globals.set("VEL_ARGS",p.toPy([sem,VELA.arch.n,JSON.stringify((ADM.velocidades||{}).parametros||null),corr?JSON.stringify(corr):null]));
    return JSON.parse(p.runPython(PY_VEL));});});})
  .then(function(r){VELA.res=r;if(corr===false)r.texto.push("AVISO: no se pudo leer el control: los rankings salen con los nombres de Filarus.");$("vel-res").textContent=r.texto.join("\n");$("vel-res").hidden=false;pintarVelAdm();
    if(r.ok)estado(el,r.nuevos+" eventos nuevos para publicar. Revisá el control y tocá «Publicar la semana».","ok");
    else estado(el,r.confirmar?"El archivo no tiene eventos: no hay nada para cargar.":"No se carga: revisá el control.","err");})
  .catch(function(err){pintarVelAdm();var m=String(err&&err.message||err);
   estado(el,m.indexOf("sin conexión")>=0||m.indexOf("fetch")>=0||m.indexOf("Failed")>=0?"No se pudo descargar el motor de cálculo. Revisá la conexión a internet y probá de nuevo.":"No se pudo procesar: "+esc(m.slice(-600)),"err");});}
// Sella las cajas de Velocidades con maestras nuevas y arma los accesos. vistaTxt/descTxt: contenido nuevo, o null para re-sellar lo publicado.
function velSellar(cv,vistaTxt,descTxt){var u=ADM.usuarios||{},ks=Object.keys(u),ctrl=ks.filter(function(m){return(u[m]||[]).indexOf("velocidades_control")>=0;}),des=ks.filter(function(m){return(u[m]||[]).indexOf("velocidades_descargos")>=0;});
 if(!ctrl.length)return Promise.reject(new Error("ningún mail tiene permiso de control del Informe de velocidades: nadie podría entrar"));
 // las maestras de Velocidades rotan solo cuando cambia la contraseña del informe (así se da de baja a alguien);
 // mientras tanto la llave de carga de los lunes sigue sirviendo
 var mm=ADM.maestras||{},igual=cv===ADM.claves.velocidades,M1=(igual&&mm.velocidades)||a64(azar(64)),M2=(igual&&mm.vel_descargos)||a64(azar(64)),out={cajas:{},accesos:{velocidades:{},vel_descargos:{}},maestras:{velocidades:M1,vel_descargos:M2},rota:!(igual&&mm.velocidades)};
 function txt(id,t){if(t!=null)return Promise.resolve(t);var c=LYSI.cajas&&LYSI.cajas[id],k=maestraActual(id);if(!c||!k)return Promise.reject(new Error("no se puede abrir lo publicado del Informe de velocidades con las llaves guardadas"));return abrir(c,k);}
 function envolver(ms,M,dest){return ms.reduce(function(pr,m){return pr.then(function(){return cifrar(M,mailPlano(m)+"\n"+cv).then(function(c){dest[idMail(m)]=c;});});},Promise.resolve());}
 return txt("velocidades",vistaTxt).then(function(t){return cifrar(t,b64(M1),true);}).then(function(c){out.cajas.velocidades=c;return txt("vel_descargos",descTxt);}).then(function(t){return cifrar(t,b64(M2),true);}).then(function(c){out.cajas.vel_descargos=c;
  return envolver(ctrl,M1,out.accesos.velocidades);}).then(function(){return envolver(des,M2,out.accesos.vel_descargos);}).then(function(){return out;});}
function publicarVel(){var el=$("vel-estado"),r=VELA.res,cv=$("cl-vel").value.trim(),g=gh(),con=ADM.acciones;
 if(!r||!r.ok)return;
 if(SUCIO){estado(el,"Hay cambios sin publicar arriba (mes, mails o contraseñas). Publicalos primero con «Publicar», y después publicá la semana.","err");return;}
 if(!g){estado(el,"Para publicar la semana hace falta el sitio conectado (sección «Dónde se publica»).","err");return;}
 if(!conMails()){estado(el,"El Informe de velocidades necesita mails habilitados: agregá al menos uno con permiso de control.","err");return;}
 if(!(con&&con.o&&con.r&&con.t)){estado(el,"Falta la conexión al repositorio privado (sección «Dónde se guardan las acciones»): ahí se guardan el control y los descargos.","err");return;}
 if(!cv){estado(el,"Falta la contraseña del Informe de velocidades (sección Publicá).","err");$("cl-vel").focus();return;}
 var fz=fuerza(cv);if(!fz.ok){estado(el,"La contraseña del Informe de velocidades no sirve: "+esc(fz.motivo),"err");$("cl-vel").focus();return;}
 if([ADM.claves.admin,ADM.claves.combustible,ADM.claves.gastos].indexOf(cv)>=0){estado(el,"La contraseña del Informe de velocidades tiene que ser distinta de las demás.","err");return;}
 $("vel-publicar").disabled=true;estado(el,"Cifrando…");
 var v=ADM.velocidades=ADM.velocidades||{};["kb","kc","kd"].forEach(function(k){if(!v[k])v[k]=a64(azar(64));});
 var gen=new Date(),generado=("0"+gen.getDate()).slice(-2)+"/"+("0"+(gen.getMonth()+1)).slice(-2)+"/"+gen.getFullYear()+" "+("0"+gen.getHours()).slice(-2)+":"+("0"+gen.getMinutes()).slice(-2);
 var vista=r.vista;vista.conexion={o:con.o,r:con.r,t:con.t,kc:v.kc,kd:v.kd};vista.generado=generado;vista.modelos=v.modelos||{};
 var desc={v:1,conexion:{o:con.o,r:con.r,t:con.t,kd:v.kd},modelos:v.modelos||{},generado:generado},VS=null;
 cifrar(r.base,b64(v.kb),true).then(function(cb){return velSellar(cv,JSON.stringify(vista),JSON.stringify(desc)).then(function(vs){VS=vs;VS.cajas.vel_base=cb;});})
  .then(function(){ADM.claves.velocidades=cv;ADM.maestras=ADM.maestras||{};ADM.maestras.velocidades=VS.maestras.velocidades;ADM.maestras.vel_descargos=VS.maestras.vel_descargos;return cifrar(admTexto(),ADM.claves.admin);})
  .then(function(c2){var nuevo={},k;for(k in LYSI)nuevo[k]=LYSI[k];nuevo.v=3;nuevo.cajas={};for(k in (LYSI.cajas||{}))nuevo.cajas[k]=LYSI.cajas[k];for(k in VS.cajas)nuevo.cajas[k]=VS.cajas[k];
    nuevo.accesos={};for(k in (LYSI.accesos||{}))nuevo.accesos[k]=LYSI.accesos[k];nuevo.accesos.velocidades=VS.accesos.velocidades;nuevo.accesos.vel_descargos=VS.accesos.vel_descargos;
    nuevo.admin=c2;nuevo.info={};for(k in (LYSI.info||{}))nuevo.info[k]=LYSI.info[k];nuevo.info.velocidades={semanas:r.semanas,ultima:r.semanas[r.semanas.length-1],generado:generado,eventos:r.eventos};
    estado(el,"Subiendo al sitio…");return subirArchivo(g,g.p||"datos.json",JSON.stringify(nuevo),"Velocidades "+generado+": "+r.nuevos+" eventos nuevos").then(function(){LYSI=nuevo;window.LYSI=nuevo;});})
  .then(function(){VELA.arch=null;VELA.res=null;$("vel-arch").value="";$("vel-res").hidden=true;pintarInfo();pintarGastos();pintarVelAdm();estado(el,"Publicado en el sitio. En uno o dos minutos lo ve todo el que entre al link."+(VS.rota?" Como cambió la contraseña del informe, bajá la llave de carga nueva.":""),"ok");})
  .catch(function(e){pintarVelAdm();estado(el,"No se pudo publicar: "+esc(String(e&&e.message==="clave"?"una llave guardada no abre lo publicado":(e&&e.message||e))),"err");});}
// ───────────── Control con tacógrafos, resumen de prioridades y descargos ─────────────
// Todo lo que escriben Control y Descargos vive en el repositorio privado de las acciones, en dos archivos:
//  velocidades-control.json   (cifrado con kc: solo Control y Administración)
//  velocidades-descargos.json (cifrado con kd: Control, Descargos y Administración)
// Cada cambio queda firmado (mail y fecha) y lo anterior pasa al historial del registro: nada se borra.
var VC=null;
var VC_ARCH={c:"velocidades-control.json",d:"velocidades-descargos.json"};
function vcG(){return{o:VEL.con.o,r:VEL.con.r,t:VEL.con.t};}
function vcK(t){return b64(t==="c"?VEL.con.kc:VEL.con.kd);}
function vcAhora(){return new Date().toISOString();}
function vcFirma(){return{por:VEL.mail,en:vcAhora()};}
function vcFecha(s){var d=new Date(s);return s&&!isNaN(d)?("0"+d.getDate()).slice(-2)+"/"+("0"+(d.getMonth()+1)).slice(-2)+"/"+d.getFullYear()+" "+("0"+d.getHours()).slice(-2)+":"+("0"+d.getMinutes()).slice(-2):"";}
function vcQuien(m){return acnNombre(m);}
function vcLeer(t){return ghApi(vcG(),"/contents/"+VC_ARCH[t]+"?t="+Date.now(),{cache:"no-store"}).then(function(r){
  if(r.status===404)return{d:{v:1,semanas:{}},sha:null};if(!r.ok)throw acnFallo(r);
  return r.json().then(function(j){if(!j.content)throw new Error("grande");var txt=new TextDecoder().decode(b64(j.content.replace(/\s/g,"")));
   return abrir(JSON.parse(txt),vcK(t)).then(function(s){var d=JSON.parse(s);if(!d||typeof d!=="object"||!d.semanas)d={v:1,semanas:{}};return{d:d,sha:j.sha};});});});}
// Escribe releyendo antes: si dos personas guardan a la vez, reintenta sobre lo nuevo. fn(d) devuelve false para no guardar.
function vcEscribir(t,fn,msg){var v=VC;
 function intento(n){return vcLeer(t).then(function(x){if(fn(x.d)===false)return x.d;
   return cifrar(JSON.stringify(x.d),vcK(t),true).then(function(c){var b={message:msg||"Velocidades",content:a64(utf8(JSON.stringify(c)))};if(x.sha)b.sha=x.sha;
    return ghApi(vcG(),"/contents/"+VC_ARCH[t],{method:"PUT",body:JSON.stringify(b)});}).then(function(r){
    if(r&&(r.status===409||r.status===422)&&n<4)return intento(n+1);if(r&&!r.ok)throw acnFallo(r);if(VC===v){if(t==="c")v.ctrl=x.d;else v.desc=x.d;}return x.d;});});}
 var pr=v.cola.then(function(){return intento(1);});v.cola=pr.catch(function(){});return pr;}
function vcAviso(t,err){var el=$("vc-toast");if(!el){el=document.createElement("div");el.id="vc-toast";el.setAttribute("role","status");document.body.appendChild(el);}
 el.textContent=t;el.className=err?"err":"";el.hidden=false;clearTimeout(vcAviso.t);vcAviso.t=setTimeout(function(){el.hidden=true;},err?9000:2500);}
function vcSem(s){return(VC&&VC.ctrl&&VC.ctrl.semanas[s])||{};}
function vcDes(s){return(VC&&VC.desc&&VC.desc.semanas[s])||null;}
// Estado de una semana (los cinco de la especificación; «Esperando OK» es antes de publicar).
function vcEstado(s){var C=vcSem(s),D=vcDes(s);
 if(D&&D.enviado&&!D.retirado&&!(D.filas||[]).length)return["env","Enviado sin choferes"];
 if(vcTerminada(D))return["cerr","Cerrada"];
 if(C.res&&C.res.enviado)return["env","Enviado a descargos"];
 if(C.ok)return["ok","Controlado"];return["pend","En control"];}
function vcAdmin(){var a=LYSI.accesos||{},id=idMail(VEL.mail);return!!(a.velocidades&&a.velocidades[id]&&a.vel_descargos&&a.vel_descargos[id]);}
// +80 de la semana (con sus claves) y unidades top
function vcEventos80(s){var w=VEL.d.semanas[s],ev=vcSem(s).ev||{},o=[];(w.grupos80||[]).forEach(function(g){g.eventos.forEach(function(e){var r=ev[e.k],n=r&&r.ch&&String(r.ch.n||"").trim(),ch0=e.ch0||g.chofer;
  o.push({e:e,ch:n||ch0,ch0:ch0,vista:g.chofer});});});return o;}
// Nombres de choferes conocidos (todas las semanas y el historial), para sugerir al corregir.
function vcNombres(){if(vcNombres.l&&vcNombres.d===VEL.d)return vcNombres.l;var m={};function a(n){n=String(n||"").trim();if(n&&n!=="Sin chofer")m[n.toUpperCase()]=m[n.toUpperCase()]||n;}
 Object.keys(VEL.d.semanas).forEach(function(s){var w=VEL.d.semanas[s];(w.grupos80||[]).forEach(function(g){a(g.chofer);g.eventos.forEach(function(e){a(e.ch0);});});
  [60,40].forEach(function(n){((w.top||{})[n]||[]).forEach(function(u){(u.choferes||[]).forEach(function(c){a(c[0]);});});});});
 var hi=VEL.d.historial||{};Object.keys(hi.anios||{}).forEach(function(y){((hi.anios[y].ranking||{}).filas||[]).forEach(function(f){a(f.chofer);});});
 Object.keys((VC&&VC.ctrl&&VC.ctrl.semanas)||{}).forEach(function(s){var ev=VC.ctrl.semanas[s].ev||{};Object.keys(ev).forEach(function(k){if(ev[k].ch)a(ev[k].ch.n);});});
 vcNombres.d=VEL.d;vcNombres.l=Object.keys(m).map(function(k){return m[k];}).sort(function(x,y){return x.localeCompare(y);});return vcNombres.l;}
// Título del chofer editable: lo que se escribe vale para todos los +80 del grupo. Vacío o igual al de Filarus = sin corrección.
function vcCambioTit(t){var art=t.closest("[data-vsem]");if(!art)return;var s=art.getAttribute("data-vsem"),ks=t.getAttribute("data-vgk").split(","),ev=vcSem(s).ev||{},w=VEL.d.semanas[s];
 var v=(t.textContent||"").replace(/\s+/g," ").trim(),nuevo=false,antes=t.getAttribute("data-mostrado")||"";
 if(v){var ya=vcNombres().filter(function(n){return n.toUpperCase()===v.toUpperCase();})[0];if(ya)v=ya;else nuevo=true;}
 if(v===antes){t.textContent=antes;return;}
 var fil={};(w.grupos80||[]).forEach(function(g){g.eventos.forEach(function(e){fil[e.k]=e.ch0||g.chofer;});});
 function quiere(k){return!v||v.toUpperCase()===String(fil[k]).toUpperCase()?"":v;}
 vcEscribir("c",function(d){var C=d.semanas[s]=d.semanas[s]||{};if(C.ok)return false;C.ev=C.ev||{};var f=vcFirma(),cambio=false;
   ks.forEach(function(k){var r=C.ev[k]||{},cur=(r.ch&&r.ch.n)||"",q=quiere(k);if(cur===q)return;r.chist=r.chist||[];if(r.ch)r.chist.push(r.ch);r.ch={n:q,de:fil[k],por:f.por,en:f.en};C.ev[k]=r;cambio=true;});
   return cambio?undefined:false;},"Chofer corregido por Control")
  .then(function(){vcNombres.l=null;vcAplicar(s);var dest=v||t.getAttribute("data-chf");vcAviso(!v||quiere(ks[0])===""&&ks.every(function(k){return quiere(k)==="";})?"Vuelve al chofer de Filarus.":nuevo?"Guardado. «"+v+"» no figura en Filarus: revisá que esté bien escrito.":"Guardado: los +80 pasan a "+dest+".",!!(v&&nuevo));},
   function(e){vcAviso(acnError(e),true);vcAplicar(s);});}
function vcFaltan(s){var C=vcSem(s),ev=C.ev||{},f=0,det=0;vcEventos80(s).forEach(function(x){var r=ev[x.e.k];if(!r||!r.disco)f++;else if(r.disco!=="Coincide"&&!String(r.detalle||"").trim())det++;});return{sin:f,det:det,total:vcEventos80(s).length};}
// ── Reincidencia y prioridad (mismas reglas que motor/velocidades.py) ──
function vcPrio(n,vmax,reinc){var p=VEL.d.parametros||{};if(reinc||(vmax!=null&&vmax>p.alta_mas_de))return"Prioridad alta";if(n===1&&vmax!=null&&vmax<=p.preventivo_hasta)return"Preventivo";return"Seguimiento";}
function vcReinc(s){var p=VEL.d.parametros||{},N=Number(p.reincidencia_semanas||4),out={},ini=new Date(s+"T12:00:00"),k;
 for(k=1;k<=N;k++){var d=new Date(ini);d.setDate(d.getDate()-7*k);var w=d.getFullYear()+"-"+("0"+(d.getMonth()+1)).slice(-2)+"-"+("0"+d.getDate()).slice(-2);
  if(!VEL.d.semanas[w])continue;var ev=(vcSem(w).ev)||{};vcEventos80(w).forEach(function(x){if(ev[x.e.k]&&ev[x.e.k].disco==="Coincide"&&x.ch!=="Sin chofer")out[x.ch]=1;});}
 return out;}
function vcPropuesta(s){var C=vcSem(s),ev=C.ev||{},por={},sin={},reinc=vcReinc(s);
 vcEventos80(s).forEach(function(x){var r=ev[x.e.k],d=r&&r.disco;if(x.ch==="Sin chofer")return;
  var e=x.ch!==x.ch0?Object.assign({},x.e,{o:x.ch0}):x.e;if(d==="Coincide")(por[x.ch]=por[x.ch]||[]).push(e);else if(d==="Sin disco")(sin[x.ch]=sin[x.ch]||[]).push(e);});
 function fila(ch,es,extra){var vmax=null,dmax=null,ms={};es.forEach(function(e){if(e.v!=null&&(vmax==null||e.v>vmax))vmax=e.v;if(e.s!=null&&(dmax==null||e.s>dmax))dmax=e.s;ms[e.i||e.m]=1;});
  var sug=vcPrio(es.length,vmax,!!reinc[ch]);var f={chofer:ch,moviles:Object.keys(ms),n80:es.length,vmax:vmax,dmax:dmax,reinc:!!reinc[ch],sugerida:sug,prioridad:sug,accion:sug==="Prioridad alta"?"Descargo":"Aviso",nota:"",
   dias:es.map(function(e){return e.f;}),ev:es.map(function(e){var o={f:e.f,m:e.m,v:e.v,s:e.s,l:velLugar(e)};if(e.o)o.o=e.o;return o;})};for(var k in (extra||{}))f[k]=extra[k];return f;}
 var filas=Object.keys(por).map(function(ch){return fila(ch,por[ch]);});
 var ant=(C.resAnts||[]).slice(-1)[0],quit=[];
 if(ant){var pa={},ya={};(ant.filas||[]).forEach(function(f){pa[f.chofer]=f;});
  filas.forEach(function(f){var q=pa[f.chofer];ya[f.chofer]=1;if(q){f.prioridad=q.prioridad||f.prioridad;f.accion=q.accion||f.accion;f.nota=q.nota||"";if(q.agregado)f.agregado=q.agregado;}});
  (ant.filas||[]).forEach(function(q){if(q.agregado&&!ya[q.chofer]){filas.push(q);ya[q.chofer]=1;}});
  (ant.quitados||[]).forEach(function(q){for(var j=filas.length-1;j>=0;j--)if(filas[j].chofer===q.chofer){filas.splice(j,1);quit.push(q);}});}
 var orden={"Prioridad alta":0,"Seguimiento":1,"Preventivo":2};filas.sort(function(a,b){return((orden[a.prioridad]||0)-(orden[b.prioridad]||0))||((b.vmax||0)-(a.vmax||0))||a.chofer.localeCompare(b.chofer);});
 return{filas:filas,quitados:quit,sinDisco:Object.keys(sin).map(function(ch){return fila(ch,sin[ch],{sinDisco:true});}),fila:fila};}
// +80 de la semana que no entraron a la lista (el disco no los confirmó, o Control no los pasó): los ve Descargos.
function vcPendientes(s,R){if(!VEL||!VEL.d||!VEL.d.semanas[s])return[];var ev=vcSem(s).ev||{},en={},por={},o=[];((R&&R.filas)||[]).forEach(function(f){en[f.chofer]=1;});
 vcEventos80(s).forEach(function(x){if(en[x.ch])return;var r=ev[x.e.k]||{},d=r.disco||"Sin resultado";if(d==="Coincide"&&x.ch!=="Sin chofer")d="Coincide (Control no lo pasó)";
  var p=por[x.ch];if(!p){p=por[x.ch]={chofer:x.ch,ev:[]};o.push(p);}p.ev.push({f:x.e.f,v:x.e.v,l:velLugar(x.e),disco:d,det:r.detalle||""});});
 return o;}
// ── Pintado de una semana (Control / Administración) ──
var VC_OPC=["","Coincide","No coincide","Sin disco","Disco ilegible"];
function vcAplicar(s){var pid="v"+s.replace(/-/g,""),art=$(pid);if(!art||!VC)return;var C=vcSem(s),ev=C.ev||{},bloq=!!C.ok||!VC.ok,est=vcEstado(s);
 Array.prototype.forEach.call(art.querySelectorAll("[data-vk]"),function(el){var r=ev[el.getAttribute("data-vk")]||{},c=el.getAttribute("data-vc");
  if(document.activeElement!==el)el.value=(c==="disco"?r.disco:r.detalle)||"";el.disabled=bloq;
  if(c==="detalle"){var falta=r.disco&&r.disco!=="Coincide"&&!String(r.detalle||"").trim();if(falta)el.setAttribute("aria-invalid","true");else el.removeAttribute("aria-invalid");
   el.placeholder=r.disco&&r.disco!=="Coincide"?"Obligatorio: qué se vio en el disco":"Detalle (opcional)";
   el.title=r.por?"Último cambio: "+vcQuien(r.por)+" el "+vcFecha(r.en):"";}});
 var pendR=0,x80={};vcEventos80(s).forEach(function(x){x80[x.e.k]=x;if(x.ch!==x.vista)pendR++;});
 Array.prototype.forEach.call(art.querySelectorAll("[data-vgk]"),function(el){var ks=el.getAttribute("data-vgk").split(","),xs=ks.map(function(k){return x80[k];}).filter(Boolean);if(!xs.length)return;
  var nom=xs[0].ch,corr=xs.some(function(x){return x.ch!==x.ch0;}),fils=xs.map(function(x){return x.ch0;}).filter(function(n,i,a){return a.indexOf(n)===i;}),ult=null;
  ks.forEach(function(k){var r=ev[k];if(r&&r.ch&&r.ch.en&&(!ult||r.ch.en>ult.en))ult=r.ch;});
  if(document.activeElement!==el){el.textContent=nom;el.setAttribute("data-mostrado",nom);}
  if(bloq)el.removeAttribute("contenteditable");else el.setAttribute("contenteditable","plaintext-only");
  el.classList.toggle("corr",corr);el.title=bloq?"El control está cerrado: para corregir el chofer, reabrilo.":"Tocá el nombre para corregirlo según el disco"+(ult&&ult.por?" · último cambio: "+vcQuien(ult.por)+" el "+vcFecha(ult.en):"");
  var fl=el.nextElementSibling;if(fl&&fl.classList.contains("vc-fil")){fl.hidden=!corr;fl.textContent="Filarus: "+fils.join(" / ");}});
 // chips de estado
 var h='<span class="vel-ok '+est[0]+'">'+esc(est[1])+"</span>";
 if(pendR)h+='<span class="vel-ok pend">'+pendR+(pendR===1?" chofer corregido":" choferes corregidos")+": ya cuentan para la lista y las reincidencias; el ranking y el historial los toman en la próxima carga</span>";
 if(C.ok)h+='<span class="vel-ok cerr">Controlado por '+esc(vcQuien(C.ok.por))+" el "+esc(vcFecha(C.ok.en))+"</span>";
 if(C.res&&C.res.enviado)h+='<span class="vel-ok cerr">Enviado por '+esc(vcQuien(C.res.enviado.por))+" el "+esc(vcFecha(C.res.enviado.en))+"</span>";
 if(VEL.d.generado)h+='<span class="vel-ok cerr">Publicada el '+esc(VEL.d.generado)+"</span>";
 $(pid+"-est").innerHTML=h;
 vcPintarControl(s);vcPintarResumen(s);if($("vdes"))vcPintarDescargos($("vdes-c"),vcAdmin());}
function vcPintarControl(s){var pid="v"+s.replace(/-/g,""),el=$(pid+"-ctl");if(!el)return;var C=vcSem(s),f=vcFaltan(s),adm=vcAdmin(),puede=adm||!!(VEL&&VEL.rol==="control"&&VEL.ed),h="";
 if(!VC.ok){el.innerHTML='<p class="vel-nota err">'+esc(VC.err||"No se pudo leer el control guardado.")+' <button type="button" class="btn mini" data-vc-a="reintentar">Reintentar</button></p>';return;}
 var listos=f.total-f.sin;h+='<p class="vel-prog"><b>'+listos+" de "+f.total+"</b> excesos +80 con resultado del disco"+(f.det?" · <b>"+f.det+"</b> sin el detalle obligatorio":"")+".</p>";
 var n=C.nota||{};h+='<label class="vel-lbl" for="'+pid+'-nota">Detalle de la semana <small>(lo que no es de un evento)</small></label><textarea id="'+pid+'-nota" class="vel-ta" data-vc-nota="'+s+'" maxlength="1500"'+(C.ok?" disabled":"")+">"+esc(n.t||"")+"</textarea>"+(n.por?'<p class="vel-nota">Último cambio: '+esc(vcQuien(n.por))+" el "+esc(vcFecha(n.en))+"</p>":"");
 h+='<div class="vel-acc">';
 if(!C.ok){var listo=f.total===0||(f.sin===0&&f.det===0);h+='<button type="button" class="btn pri" data-vc-a="ok" data-s="'+s+'"'+(listo?"":" disabled")+">Informe controlado</button>"+(listo?'<span class="vel-nota">Al confirmar, los resultados quedan bloqueados y se arma el resumen de prioridades. Si hace falta corregir, se puede reabrir con un motivo.</span>':'<span class="vel-nota">Se habilita cuando todos los +80 tienen resultado del disco (y detalle si no coincide).</span>');}
 else{h+='<span class="vel-nota">Resultados bloqueados.'+(puede?(C.res&&C.res.enviado?" Para cambiar algo, retirá el envío con un motivo: Descargos lo ve «En revisión por Control» y se conservan sus estados.":" Para corregir algo, reabrí el control con un motivo."):" Solo Control o Administración pueden reabrir la semana.")+"</span>";}
 if(puede&&(C.ok||(C.res&&C.res.enviado)))h+='<span class="vel-reab"><input type="text" maxlength="200" placeholder="Motivo para reabrir" data-vc-motivo="'+s+'" aria-label="Motivo para reabrir"><button type="button" class="btn mini" data-vc-a="reabrir" data-s="'+s+'">'+(C.res&&C.res.enviado?"Retirar el envío a Descargos":"Reabrir el control")+"</button></span>";
 h+="</div>";
 if(C.reab&&C.reab.length)h+='<p class="vel-nota">Reaperturas: '+C.reab.map(function(r){return esc(vcFecha(r.en))+" por "+esc(vcQuien(r.por))+" («"+esc(r.motivo)+"»)";}).join(" · ")+"</p>";
 el.innerHTML=h;}
function vcPintarResumen(s){var pid="v"+s.replace(/-/g,""),sec=$(pid+"-res");if(!sec)return;var C=vcSem(s),D=vcDes(s);if(!C.ok){sec.hidden=true;return;}sec.hidden=false;
 var el=$(pid+"-resc"),R=C.res,prop=vcPropuesta(s),ed=!(R&&R.enviado),h="";
 var filas=R?R.filas:prop.filas,quit=R?(R.quitados||[]):(prop.quitados||[]);
 h+='<p class="nota">'+(ed?"Propuesta armada con los +80 que el disco confirmó (Coincide). Podés cambiar la prioridad, elegir la acción, sacar o agregar choferes (con motivo) y escribir una nota para Descargos. Los cambios se guardan solos.":"Enviado a Descargos: la lista quedó bloqueada.")+"</p>";
 if(!filas.length)h+='<p class="vel-nota">No hay choferes con +80 confirmado esta semana.</p>';
 else{h+='<div class="tw"><table class="vc-res"><thead><tr><th>Chofer</th><th>Móviles</th><th class="r">+80 conf.</th><th class="r">Vel. máx.</th><th class="r">Más largo</th><th>Reincidente</th><th>Sugerida</th><th>Prioridad</th><th>Acción</th><th>Nota para Descargos</th>'+(D&&D.enviado?"<th>Estado en Descargos</th>":"")+(ed?"<th></th>":"")+"</tr></thead><tbody>";
  filas.forEach(function(f,i){var df=D&&(D.filas||[]).filter(function(x){return x.chofer===f.chofer;})[0];
   h+="<tr><td><b>"+esc(f.chofer)+"</b>"+(f.agregado?'<br><small class="vel-nota">Agregado: '+esc(f.agregado.motivo)+"</small>":"")+(f.sinDisco?'<br><small class="vel-nota">Sin disco</small>':"")+"</td><td>"+esc((f.moviles||[]).join(", "))+'</td><td class="r">'+f.n80+'</td><td class="r">'+(f.vmax==null?"—":f.vmax+" km/h")+'</td><td class="r">'+velDur(f.dmax)+"</td><td>"+(f.reinc?"Sí":"No")+"</td><td>"+esc(f.sugerida||"—")+"</td>";
   if(ed){h+='<td class="vel-c"><select data-vr="prioridad" data-i="'+i+'">'+["Prioridad alta","Seguimiento","Preventivo"].map(function(p){return"<option"+(p===f.prioridad?" selected":"")+">"+p+"</option>";}).join("")+'</select></td><td class="vel-c"><select data-vr="accion" data-i="'+i+'">'+["Descargo","Aviso","Sin acción"].map(function(p){return"<option"+(p===f.accion?" selected":"")+">"+p+"</option>";}).join("")+'</select></td><td class="vel-c"><input type="text" maxlength="300" data-vr="nota" data-i="'+i+'" value="'+esc(f.nota||"")+'" placeholder="Opcional"></td>'
    +(D&&D.enviado?"<td>"+esc(df?df.estado:"—")+"</td>":"")+'<td class="vel-c"><span class="vel-quitar"><input type="text" maxlength="200" placeholder="Motivo" data-vq="'+i+'" aria-label="Motivo para sacarlo"><button type="button" class="btn mini" data-vc-a="quitar" data-s="'+s+'" data-i="'+i+'">Sacar</button></span></td>';}
   else h+="<td>"+esc(f.prioridad)+(f.prioridad!==f.sugerida?' <small class="vel-nota">(cambiada)</small>':"")+"</td><td>"+esc(f.accion)+"</td><td>"+esc(f.nota||"")+"</td>"+(D&&D.enviado?"<td>"+esc(df?df.estado+(df.fecha?" · "+velDMY(df.fecha):""):"—")+"</td>":"");
   h+="</tr>";});
  h+="</tbody></table></div>";}
 if(quit.length)h+='<p class="vel-nota">Sacados de la lista: '+quit.map(function(q){return esc(q.chofer)+" («"+esc(q.motivo)+"», "+esc(vcQuien(q.por))+")";}).join(" · ")+"</p>";
 if(prop.sinDisco.length){h+='<h3>+80 con «Sin disco»</h3><p class="nota">No entran solos al resumen. Si corresponde, agregalos con el motivo.</p><ul class="vel-list">'+prop.sinDisco.map(function(f){return"<li><b>"+esc(f.chofer)+"</b>: "+f.n80+" evento"+(f.n80===1?"":"s")+" ("+esc(f.dias.map(velDM).join(", "))+")</li>";}).join("")+"</ul>";}
 if(ed){var ya={};filas.forEach(function(f){ya[f.chofer]=1;});var cand={},w=VEL.d.semanas[s];
  prop.sinDisco.forEach(function(f){cand[f.chofer]="Sin disco";});
  [60,40].forEach(function(n){(w.top[n]||[]).forEach(function(u){u.choferes.forEach(function(c){if(c[0]!=="Sin chofer"&&!cand[c[0]])cand[c[0]]="Unidad top +"+n+" ("+u.movil+")";});});});
  vcEventos80(s).forEach(function(x){if(x.ch!=="Sin chofer"&&!cand[x.ch])cand[x.ch]="+80 de la semana";});
  var ks=Object.keys(cand).filter(function(c){return!ya[c];}).sort();
  h+='<div class="vel-agr"><label for="'+pid+'-agr">Agregar chofer</label><select id="'+pid+'-agr"><option value="">Elegí…</option>'+ks.map(function(c){return'<option value="'+esc(c)+'">'+esc(c)+" — "+esc(cand[c])+"</option>";}).join("")+'</select><input type="text" maxlength="200" id="'+pid+'-agrm" placeholder="Motivo (obligatorio)"><button type="button" class="btn mini" data-vc-a="agregar" data-s="'+s+'">Agregar</button></div>';
  if(R){var en={};filas.forEach(function(f){en[f.chofer]=1;});quit.forEach(function(q){en[q.chofer]=1;});
   var nuevos=vcEventos80(s).filter(function(x){var r=(C.ev||{})[x.e.k];return r&&r.disco==="Coincide"&&x.ch!=="Sin chofer"&&!en[x.ch];}).map(function(x){return x.ch;}).filter(function(c,i,a){return a.indexOf(c)===i;});
   if(nuevos.length)h+='<p class="vel-nota err">El disco confirmó +80 de <b>'+esc(nuevos.join(", "))+'</b>, que no están en esta lista: se armó antes de ese resultado. <button type="button" class="btn mini" data-vc-a="rearmar" data-s="'+s+'">Rearmar la lista</button> (conserva prioridades, acciones, notas, agregados y sacados).</p>';}
  h+='<div class="vel-acc"><button type="button" class="btn pri" data-vc-a="enviar" data-s="'+s+'">Enviar a Descargos</button><span class="vel-nota">'+(filas.length?"La lista queda firmada con tu mail y la fecha, y pasa a Descargos. Si hace falta corregirla, se puede retirar el envío con un motivo.":"<b>La lista está vacía:</b> Descargos va a recibir la semana sin choferes para gestionar (solo verá tu nota y los +80 sin confirmar). Si alguno corresponde, agregalo antes con el motivo.")+"</span></div>";}
 el.innerHTML=h;}
function vcPintarTodo(){if(!VEL||!VEL.d)return;Object.keys(VEL.d.semanas).forEach(vcAplicar);if($("vdes"))vcPintarDescargos($("vdes-c"),vcAdmin());vcPintarHistorial();}
// ── Acciones ──
function vcGuardarResumen(s,fn,msg){var prop=null;return vcEscribir("c",function(d){var C=d.semanas[s]=d.semanas[s]||{};if(!C.ok||(C.res&&C.res.enviado))return false;
  if(!C.res){prop=prop||vcPropuesta(s);C.res={filas:prop.filas,quitados:prop.quitados||[],creado:vcFirma()};}fn(C.res);C.res.mod=vcFirma();},msg||"Resumen de velocidades").then(function(){vcAplicar(s);});}
function vcCambio(el){var s=el.closest("[data-vsem]").getAttribute("data-vsem"),k=el.getAttribute("data-vk"),c=el.getAttribute("data-vc"),v=el.value;
 vcEscribir("c",function(d){var C=d.semanas[s]=d.semanas[s]||{};if(C.ok)return false;C.ev=C.ev||{};var r=C.ev[k]||{};if((r[c]||"")===v)return false;
   var ant={disco:r.disco||"",detalle:r.detalle||"",por:r.por,en:r.en};r.hist=(r.hist||[]);if(r.por)r.hist.push(ant);r[c]=v;var f=vcFirma();r.por=f.por;r.en=f.en;C.ev[k]=r;},"Control de velocidades")
  .then(function(){vcAplicar(s);vcAviso("Guardado.");},function(e){vcAviso(acnError(e),true);vcAplicar(s);});}
document.addEventListener("focusout",function(ev){var t=ev.target;if(VC&&t&&t.matches&&t.matches("[data-vgk][contenteditable]"))vcCambioTit(t);});
document.addEventListener("keydown",function(ev){var t=ev.target;if(!t||!t.matches||!t.matches("[data-vgk][contenteditable]"))return;t._recien=false;
 if(ev.key==="Enter"){ev.preventDefault();t.blur();}else if(ev.key==="Escape"){ev.preventDefault();t.textContent=t.getAttribute("data-mostrado")||"";t.blur();}});
// Al entrar al título se selecciona todo (así se escribe encima); si se entró con el mouse, otra vez al soltar el clic.
function vcSelTodo(t){var r=document.createRange();r.selectNodeContents(t);var sel=getSelection();sel.removeAllRanges();sel.addRange(r);}
document.addEventListener("focusin",function(ev){var t=ev.target;if(t&&t.matches&&t.matches("[data-vgk][contenteditable]")){t._recien=true;vcSelTodo(t);}});
document.addEventListener("mouseup",function(ev){var t=ev.target&&ev.target.closest&&ev.target.closest("[data-vgk][contenteditable]");if(t&&t._recien){t._recien=false;vcSelTodo(t);}});
document.addEventListener("change",function(ev){var t=ev.target;if(!VC||!t.closest)return;
 if(t.matches("[data-vk]")){vcCambio(t);return;}
 if(t.matches("[data-vc-nota]")){var s=t.getAttribute("data-vc-nota"),v=t.value;vcEscribir("c",function(d){var C=d.semanas[s]=d.semanas[s]||{};if(C.ok)return false;var n=C.nota||{};if((n.t||"")===v)return false;n.hist=n.hist||[];if(n.por)n.hist.push({t:n.t,por:n.por,en:n.en});n.t=v;var f=vcFirma();n.por=f.por;n.en=f.en;C.nota=n;},"Control de velocidades").then(function(){vcAplicar(s);vcAviso("Guardado.");},function(e){vcAviso(acnError(e),true);});return;}
 if(t.matches("[data-vr]")){var s2=t.closest("[data-vsem]").getAttribute("data-vsem"),i=Number(t.getAttribute("data-i")),c=t.getAttribute("data-vr"),v2=t.value;
  vcGuardarResumen(s2,function(R){if(R.filas[i])R.filas[i][c]=v2;}).then(function(){vcAviso("Guardado.");},function(e){vcAviso(acnError(e),true);});return;}
 if(t.matches("[data-vd]")){vcCambioDesc(t);}});
document.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest("[data-vc-a]");if(!b||!VC)return;var a=b.getAttribute("data-vc-a"),s=b.getAttribute("data-s");
 if(a==="reintentar"){vcIniciar();return;}
 if(a==="rearmar"){b.disabled=true;vcEscribir("c",function(d){var C=d.semanas[s];if(!C||!C.ok||!C.res||C.res.enviado)return false;C.resAnts=C.resAnts||[];C.resAnts.push(C.res);C.res=null;},"Resumen rearmado")
  .then(function(){vcAplicar(s);vcAviso("Lista rearmada con el control del disco.");},function(e){b.disabled=false;vcAviso(acnError(e),true);});return;}
 if(a==="ok"){var f=vcFaltan(s);if(f.sin||f.det)return;b.disabled=true;vcEscribir("c",function(d){var C=d.semanas[s]=d.semanas[s]||{};if(C.ok)return false;C.ok=vcFirma();},"Informe controlado").then(function(){vcAplicar(s);vcAviso("Semana controlada. Ahora podés armar el resumen de prioridades.");},function(e){b.disabled=false;vcAviso(acnError(e),true);});return;}
 if(a==="quitar"){var i=Number(b.getAttribute("data-i")),inp=b.parentNode.querySelector("[data-vq]"),m=(inp.value||"").trim();if(!m){inp.setAttribute("aria-invalid","true");inp.focus();vcAviso("Escribí el motivo para sacarlo de la lista.",true);return;}
  vcGuardarResumen(s,function(R){var f=R.filas.splice(i,1)[0];if(f){var x=vcFirma();R.quitados=R.quitados||[];R.quitados.push({chofer:f.chofer,motivo:m,fila:f,por:x.por,en:x.en});}}).then(function(){vcAviso("Sacado de la lista.");},function(e){vcAviso(acnError(e),true);});return;}
 if(a==="agregar"){var pid="v"+s.replace(/-/g,""),sel=$(pid+"-agr"),mo=$(pid+"-agrm"),ch=sel.value,mt=(mo.value||"").trim();if(!ch){sel.focus();return;}if(!mt){mo.setAttribute("aria-invalid","true");mo.focus();vcAviso("El motivo es obligatorio.",true);return;}
  var prop=vcPropuesta(s),sd=prop.sinDisco.filter(function(f){return f.chofer===ch;})[0],fila;
  if(sd)fila=sd;else{var es=[];vcEventos80(s).forEach(function(x){if(x.ch===ch)es.push(x.ch!==x.ch0?Object.assign({},x.e,{o:x.ch0}):x.e);});fila=prop.fila(ch,es,{});if(!es.length){fila.prioridad="Preventivo";fila.sugerida="—";fila.accion="Aviso";var ms={},tx=[],w2=VEL.d.semanas[s];
   [60,40].forEach(function(n){(w2.top[n]||[]).forEach(function(u){u.choferes.forEach(function(c){if(c[0]===ch){ms[u.interno]=1;tx.push("+"+n+": "+c[1]+" en "+u.movil+(u.lugar?" (más repetido: "+u.lugar+")":""));}});});});
   fila.moviles=Object.keys(ms);fila.otros=tx.join(" · ");}}
  var x=vcFirma();fila.agregado={motivo:mt,por:x.por,en:x.en};
  vcGuardarResumen(s,function(R){if(R.filas.some(function(f){return f.chofer===ch;}))return;R.filas.push(fila);}).then(function(){vcAviso("Agregado a la lista.");},function(e){vcAviso(acnError(e),true);});return;}
 if(a==="enviar"){b.disabled=true;var C0=vcSem(s),prop2=vcPropuesta(s),R0=C0.res||{filas:prop2.filas,quitados:prop2.quitados||[]},env=vcFirma();
  vcEscribir("c",function(d){var C=d.semanas[s]=d.semanas[s]||{};if(!C.ok||(C.res&&C.res.enviado))return false;if(!C.res)C.res={filas:R0.filas,quitados:R0.quitados||[],creado:env};C.res.enviado=env;},"Resumen enviado a Descargos")
   .then(function(dc){var R=dc.semanas[s].res;return vcEscribir("d",function(d){var D=d.semanas[s]||{filas:[]},prev={};(D.filas||[]).forEach(function(f){prev[f.chofer]=f;});
     if(D.enviado){D.hist=D.hist||[];D.hist.push({enviado:D.enviado,retirado:D.retirado||null,filas:D.filas});}
     D.filas=R.filas.map(function(f){var p=prev[f.chofer]||{};return{chofer:f.chofer,moviles:f.moviles,otros:f.otros||"",n80:f.n80,vmax:f.vmax,dmax:f.dmax,reinc:f.reinc,prioridad:f.prioridad,accion:f.accion,notaControl:f.nota||"",dias:f.dias||[],ev:f.ev||[],agregado:f.agregado||null,estado:p.estado||"Pendiente",fecha:p.fecha||"",nota:p.nota||"",prioD:p.prioD||"",notaD:p.notaD||"",antD:p.antD||"",por:p.por,en:p.en,hist:p.hist||[]};});
     D.enviado=env;delete D.retirado;var nS=vcNotaSem(dc.semanas[s]);if(nS)D.notaSem=nS;else delete D.notaSem;D.pend=vcPendientes(s,R);vcCierre(D);d.semanas[s]=D;},"Resumen enviado a Descargos");})
   .then(function(){vcAplicar(s);vcAviso("Enviado a Descargos.");},function(e){b.disabled=false;vcAviso(acnError(e),true);vcIniciar();});return;}
 if(a==="reabrir"){var mi=b.parentNode.querySelector("[data-vc-motivo]"),mot=(mi.value||"").trim();if(!mot){mi.setAttribute("aria-invalid","true");mi.focus();vcAviso("Escribí el motivo para reabrir.",true);return;}
  var C1=vcSem(s),reRes=!!(C1.res&&C1.res.enviado),x2=vcFirma();
  vcEscribir("c",function(d){var C=d.semanas[s]=d.semanas[s]||{};C.reab=C.reab||[];
    if(C.res&&C.res.enviado){C.reab.push({por:x2.por,en:x2.en,motivo:mot,desde:"Enviado a descargos",hacia:"Controlado"});C.res.envios=C.res.envios||[];C.res.envios.push(C.res.enviado);C.res.enviado=null;}
    else if(C.ok){C.reab.push({por:x2.por,en:x2.en,motivo:mot,desde:"Controlado",hacia:"En control"});C.oks=C.oks||[];C.oks.push(C.ok);C.ok=null;if(C.res){C.resAnts=C.resAnts||[];C.resAnts.push(C.res);C.res=null;}}else return false;},"Semana reabierta")
   .then(function(){return reRes?vcEscribir("d",function(d){var D=d.semanas[s];if(!D)return false;D.retirado={por:x2.por,en:x2.en,motivo:mot};}):null;})
   .then(function(){vcAplicar(s);vcAviso("Semana reabierta.");},function(e){vcAviso(acnError(e),true);});}});
// ── Descargos (Natalia; también Administración desde su pestaña) ──
// Nota general de la semana que escribe Control («Detalle de la semana»): Descargos no puede leer el archivo de control,
// así que viaja en su archivo como notaSem {t, por, en}. Se copia al enviar y, para lo ya enviado, al abrir Control/Administración.
function vcNotaSem(C){var n=C&&C.nota;return n&&String(n.t||"").trim()?{t:n.t,por:n.por,en:n.en}:null;}
function vcPasarNotas(){if(!VC||!VC.ok||!VC.okD)return;
 function dif(D,s){var C=vcSem(s),n=vcNotaSem(C);return JSON.stringify(n?n.t:null)!==JSON.stringify(D.notaSem?D.notaSem.t:null)||JSON.stringify(vcPendientes(s,C.res))!==JSON.stringify(D.pend||[]);}
 var falta=Object.keys(VC.desc.semanas).filter(function(s){var D=VC.desc.semanas[s],C=vcSem(s);return D.enviado&&!D.retirado&&C.res&&C.res.enviado&&VEL.d&&VEL.d.semanas[s]&&dif(D,s);});
 if(!falta.length)return;
 vcEscribir("d",function(d){var cambio=false;falta.forEach(function(s){var D=d.semanas[s];if(!D||!dif(D,s))return;var C=vcSem(s),n=vcNotaSem(C);
   if(n)D.notaSem=n;else delete D.notaSem;D.pend=vcPendientes(s,C.res);cambio=true;});return cambio?undefined:false;},"Nota y +80 sin confirmar para Descargos")
  .then(function(){if($("vdes"))vcPintarDescargos($("vdes-c"),vcAdmin());},function(){});}
function vcAntecedentes(ch,s){var o=[];Object.keys((VC.desc||{}).semanas||{}).sort().forEach(function(w){if(w===s)return;var D=VC.desc.semanas[w];(D.filas||[]).forEach(function(f){if(f.chofer===ch)o.push(velDM(w)+": "+f.accion+" ("+f.estado+")");});});return o;}
function vcArea(c,s,i,v,ph,mx,lbl){return'<textarea data-vd="'+c+'" data-s="'+s+'" data-i="'+i+'" maxlength="'+mx+'" rows="2" placeholder="'+esc(ph)+'" aria-label="'+esc(lbl)+'">'+esc(v||"")+"</textarea>";}
function vcPintarDescargos(el,ed){if(!el)return;if(!VC.okD){el.innerHTML='<p class="vel-nota err">'+esc(VC.err||"No se pudo leer la lista de descargos.")+' <button type="button" class="btn mini" data-vc-a="reintentar">Reintentar</button></p>';return;}
 var ss=Object.keys(VC.desc.semanas).filter(function(w){return VC.desc.semanas[w].enviado;}).sort().reverse(),h="";
 if(!ss.length){el.innerHTML='<p class="nota">Todavía no hay ninguna semana enviada por Control.</p>';return;}
 ss.forEach(function(s){var D=VC.desc.semanas[s],fs=D.filas||[],cerr=vcTerminada(D),bloq=!!D.retirado||!ed;
  h+='<section class="vd-sem" data-vdsem="'+s+'"><h2>'+esc(velTitulo(s))+'</h2><div class="vel-est"><span class="vel-ok '+(D.retirado?"pend":cerr?"cerr":"env")+'">'+(D.retirado?"En revisión por Control":cerr?"Cerrada":!fs.length?"Sin choferes para gestionar":"Enviado a descargos")+'</span><span class="vel-ok cerr">Enviado por '+esc(vcQuien(D.enviado.por))+" el "+esc(vcFecha(D.enviado.en))+"</span></div>";
  if(D.notaSem&&D.notaSem.t)h+='<div class="vd-nsem"><b>Nota de Control para la semana</b><p>'+esc(D.notaSem.t).replace(/\n/g,"<br>")+"</p>"+(D.notaSem.por?"<small>"+esc(vcQuien(D.notaSem.por))+(D.notaSem.en?" · "+esc(vcFecha(D.notaSem.en)):"")+"</small>":"")+"</div>";
  if(D.retirado)h+='<p class="vel-nota">Control reabrió el resumen («'+esc(D.retirado.motivo)+'»): esperá a que lo vuelva a enviar.</p>';
  if(D.pend&&D.pend.length)h+='<details class="vel-det vd-pend"'+(fs.length?"":" open")+'><summary><b>+80 que no entraron a la lista</b> <span>'+D.pend.length+(D.pend.length===1?" chofer":" choferes")+' · el disco no los confirmó o Control no los pasó</span></summary><ul class="vel-list">'+D.pend.map(function(p){return"<li><b>"+esc(p.chofer)+"</b>: "+p.ev.map(function(e){return esc(velDia(e.f)+" · "+(e.v==null?"":e.v+" km/h · ")+e.disco+(e.det?" ("+e.det+")":""));}).join("; ")+"</li>";}).join("")+"</ul></details>";
  if(!fs.length){h+='<p class="vel-nota">Control envió esta semana <b>sin choferes para avisar o descargar</b>'+(D.pend&&D.pend.length?": los +80 de arriba no tienen el disco confirmado. Si se confirman, Control los agrega y la vuelve a enviar.":".")+"</p></section>";return;}
  h+='<div class="tw"><table class="vd-tab"><thead><tr><th>Chofer</th><th>Acción</th><th>Estado</th><th>Fecha</th><th>Resultado</th><th>Excesos</th><th>Prioridad</th><th>Notas</th><th>Antecedentes</th><th>Móviles</th></tr></thead><tbody>';
  fs.forEach(function(f,i){var an=vcAntecedentes(f.chofer,s);
   var exc=(f.ev&&f.ev.length?f.ev.map(function(e){return"+80 "+velDia(e.f)+" · "+e.v+" km/h"+(e.l?" · "+e.l:"")+(e.o?" · en Filarus: "+e.o:"");}).join("\n"):"")+(f.otros?(f.ev&&f.ev.length?"\n":"")+f.otros:"");
   h+='<tr><td class="vel-dias"><b>'+esc(f.chofer)+"</b>"+(f.agregado?'<br><small class="vel-nota">Agregado por Control: '+esc(f.agregado.motivo)+"</small>":"")+"</td><td><b>"+esc(f.accion)+"</b></td>";
   if(bloq)h+="<td>"+esc(f.estado)+"</td><td>"+esc(f.fecha?velDMY(f.fecha):"—")+'</td><td class="vel-dias">'+esc(f.nota||"—")+"</td>";
   else h+='<td class="vel-c"><select data-vd="estado" data-s="'+s+'" data-i="'+i+'" aria-label="Estado">'+["Pendiente","En curso","Cerrado"].map(function(e){return"<option"+(e===f.estado?" selected":"")+">"+e+"</option>";}).join("")+'</select></td><td class="vel-c"><input type="date" data-vd="fecha" data-s="'+s+'" data-i="'+i+'" value="'+esc(f.fecha||"")+'" aria-label="Fecha"></td><td class="vel-c">'+vcArea("nota",s,i,f.nota,"Qué se hizo",400,"Resultado")+"</td>";
   var pr=f.prioD||f.prioridad,ctlPr=f.prioD&&f.prioD!==f.prioridad?'<span class="vd-ctl">Control: '+esc(f.prioridad)+"</span>":"",ctlNo=f.notaControl?'<span class="vd-ctl">Control: '+esc(f.notaControl)+"</span>":"",auto=an.length?'<span class="vd-ctl">'+esc(an.join(" · "))+"</span>":"";
   h+='<td class="vel-dias vd-exc">'+(exc?esc(exc).replace(/\n/g,"<br>"):"—")+"</td>";
   if(bloq)h+="<td>"+esc(pr)+ctlPr+'</td><td class="vel-dias">'+ctlNo+(f.notaD?esc(f.notaD):ctlNo?"":"—")+'</td><td class="vel-dias">'+auto+(f.antD?esc(f.antD):auto?"":"—")+"</td>";
   else h+='<td class="vel-c">'+ctlPr+'<select data-vd="prioD" data-s="'+s+'" data-i="'+i+'" aria-label="Prioridad">'+["Prioridad alta","Seguimiento","Preventivo"].map(function(p){return"<option"+(p===pr?" selected":"")+">"+p+"</option>";}).join("")+'</select></td><td class="vel-c">'+ctlNo+vcArea("notaD",s,i,f.notaD,"Notas",600,"Notas")+'</td><td class="vel-c">'+auto+vcArea("antD",s,i,f.antD,"Agregar antecedentes",600,"Antecedentes")+"</td>";
   h+="<td>"+esc((f.moviles||[]).join(", ")||"—")+"</td></tr>";});
  h+="</tbody></table></div></section>";});
 var ae=document.activeElement,foco=ae&&el.contains(ae)&&ae.getAttribute("data-vd")?{s:ae.getAttribute("data-s"),i:ae.getAttribute("data-i"),c:ae.getAttribute("data-vd"),v:ae.value,a:ae.selectionStart,b:ae.selectionEnd}:null;
 el.innerHTML=h;
 if(foco){var n=el.querySelector('[data-vd="'+foco.c+'"][data-s="'+foco.s+'"][data-i="'+foco.i+'"]');if(n){if(n.tagName!=="SELECT")n.value=foco.v;try{n.focus({preventScroll:true});if(foco.a!=null&&n.setSelectionRange)n.setSelectionRange(foco.a,foco.b);}catch(e){}}}}
// Semana terminada en Descargos: enviada, sin retirar y todos en Cerrado. Al cerrarse queda firmada (cerrada) y entra
// al Historial; si después se reabre un chofer, la firma pasa a «cierres» y sale del Historial hasta que se cierre de nuevo.
function vcTerminada(D){return!!(D&&D.enviado&&!D.retirado&&(D.filas||[]).length&&D.filas.every(function(f){return f.estado==="Cerrado";}));}
function vcCierre(D){var t=vcTerminada(D);if(t&&!D.cerrada)D.cerrada=vcFirma();else if(!t&&D.cerrada&&!D.retirado){D.cierres=D.cierres||[];D.cierres.push(D.cerrada);delete D.cerrada;}}
// Lo que Descargos puede escribir: estado, fecha, resultado (nota), prioridad propia (prioD), notas (notaD) y antecedentes (antD).
var VC_DESC_CAMPOS=["estado","fecha","nota","prioD","notaD","antD"];
function vcCambioDesc(t){var s=t.getAttribute("data-s"),i=Number(t.getAttribute("data-i")),c=t.getAttribute("data-vd"),v=t.value;if(VC_DESC_CAMPOS.indexOf(c)<0)return;
 vcEscribir("d",function(d){var D=d.semanas[s];if(!D||D.retirado||!D.filas||!D.filas[i])return false;var f=D.filas[i];if(c==="prioD"&&v===f.prioridad)v="";if((f[c]||"")===v)return false;
   f.hist=f.hist||[];if(f.por){var ant={por:f.por,en:f.en};VC_DESC_CAMPOS.forEach(function(k){ant[k]=f[k]||"";});f.hist.push(ant);}f[c]=v;if(c==="estado"&&v==="Cerrado"&&!f.fecha){var hoy=new Date();f.fecha=hoy.getFullYear()+"-"+("0"+(hoy.getMonth()+1)).slice(-2)+"-"+("0"+hoy.getDate()).slice(-2);}
   var x=vcFirma();f.por=x.por;f.en=x.en;var antes=!!D.cerrada;vcCierre(D);vcCambioDesc.cerro=!antes&&!!D.cerrada;},"Descargos de velocidades")
  .then(function(){var cerro=vcCambioDesc.cerro;setTimeout(function(){vcPintarDescargos($(VEL.rol==="descargos"?"vd0-c":"vdes-c"),VEL.rol==="descargos"||vcAdmin());vcPintarHistorial();if(VEL.rol!=="descargos")vcAplicar(s);vcAviso(cerro?"Semana cerrada: pasó al Historial.":"Guardado.");},0);},function(e){vcAviso(acnError(e),true);});}
// ── Historial de Descargos: lo que se terminó de gestionar (semanas cerradas), resumido por año ──
// Cada acción cuenta en el mes de su fecha (la que registra Descargos; si no tiene, el lunes de la semana).
function vcDias(a,b){var x=new Date(a),y=new Date(b);return isNaN(x)||isNaN(y)?null:Math.max(0,(y-x)/864e5);}
function vcHistorial(){var Ds=(VC&&VC.desc&&VC.desc.semanas)||{},anios={},abiertas=0;
 function anio(y){return anios[y]=anios[y]||{semanas:0,dias:[],meses:{},ch:{},filas:0,av:0,de:0,sa:0,alta:0};}
 Object.keys(Ds).sort().forEach(function(s){var D=Ds[s];if(!D.enviado)return;if(!vcTerminada(D)){abiertas++;return;}
  var fin=(D.cerrada&&D.cerrada.en)||(D.filas||[]).reduce(function(m,f){return f.en&&f.en>m?f.en:m;},D.enviado.en),Y=anio(s.slice(0,4));
  Y.semanas++;var dd=vcDias(D.enviado.en,fin);if(dd!=null)Y.dias.push(dd);
  (D.filas||[]).forEach(function(f){var ym=(f.fecha||s).slice(0,7),A=anio(ym.slice(0,4));
   var M=A.meses[ym]=A.meses[ym]||{av:0,de:0,sa:0,alta:0,n:0,sem:{},ch:{}},C=A.ch[f.chofer]=A.ch[f.chofer]||{chofer:f.chofer,av:0,de:0,sa:0,alta:0,n80:0,sem:{},ult:""};
   var k=f.accion==="Descargo"?"de":f.accion==="Aviso"?"av":"sa",alta=(f.prioD||f.prioridad)==="Prioridad alta";
   A.filas++;A[k]++;M[k]++;M.n++;C[k]++;M.sem[s]=1;M.ch[f.chofer]=1;C.sem[s]=1;C.n80+=f.n80||0;if(s>C.ult)C.ult=s;if(alta){A.alta++;M.alta++;C.alta++;}});});
 return{anios:anios,abiertas:abiertas};}
function vcPintarHistorial(){var el=$("vdh-c");if(!el||!VC)return;if(!VC.okD){el.innerHTML='<p class="vel-nota err">'+esc(VC.err||"No se pudo leer la lista de descargos.")+"</p>";return;}
 var H=vcHistorial(),ys=Object.keys(H.anios).sort().reverse(),h="";
 if(!ys.length){el.innerHTML='<p class="nota">Todavía no hay semanas cerradas. Cuando Descargos deja todos los choferes de una semana en Cerrado, la semana entra acá.</p>'+(H.abiertas?'<p class="vel-nota">Semanas enviadas todavía abiertas: <b>'+H.abiertas+"</b>.</p>":"");return;}
 function ordenar(a,b,k1,k2){return(b[k1]-a[k1])||(b[k2]-a[k2])||a.chofer.localeCompare(b.chofer);}
 function lista(xs,k,txt){if(!xs.length)return'<p class="vel-nota">Ninguno.</p>';return"<ol>"+xs.map(function(c){var n=Object.keys(c.sem).length;return"<li><b>"+esc(c.chofer)+"</b> · "+c[k]+" "+txt+(c[k]===1?"":"s")+" <span>("+n+(n===1?" semana":" semanas")+")</span></li>";}).join("")+"</ol>";}
 ys.forEach(function(y){var A=H.anios[y],chs=Object.keys(A.ch).map(function(k){return A.ch[k];}),ms=Object.keys(A.meses).sort(),pid="vdh"+y;
  var prom=A.dias.length?A.dias.reduce(function(a,b){return a+b;},0)/A.dias.length:null,reinc=chs.filter(function(c){return Object.keys(c.sem).length>=3;}).length;
  h+='<section class="vdh-sec" id="'+pid+'"><h2>Año '+esc(y)+'</h2><div class="kpis">'
   +'<div class="kpi"><div class="kv">'+A.semanas+'</div><div class="kl">semanas cerradas</div>'+(prom!=null?'<div class="kn">'+num(prom,1)+" días promedio desde el envío</div>":"")+"</div>"
   +'<div class="kpi" data-e="a"><div class="kv">'+A.av+'</div><div class="kl">avisos</div></div>'
   +'<div class="kpi" data-e="c"><div class="kv">'+A.de+'</div><div class="kl">descargos</div></div>'
   +'<div class="kpi"><div class="kv">'+chs.length+'</div><div class="kl">choferes gestionados</div><div class="kn">'+reinc+" en 3 semanas o más</div></div></div>";
  if(A.sa||A.alta)h+='<p class="vel-nota">'+(A.alta?"Con prioridad alta: <b>"+A.alta+"</b>. ":"")+(A.sa?"Sin acción: <b>"+A.sa+"</b>.":"")+"</p>";
  h+='<div class="vdh-dos"><div><h3>Más descargos</h3>'+lista(chs.filter(function(c){return c.de;}).sort(function(a,b){return ordenar(a,b,"de","av");}).slice(0,5),"de","descargo")+"</div>"
   +'<div><h3>Más avisos</h3>'+lista(chs.filter(function(c){return c.av;}).sort(function(a,b){return ordenar(a,b,"av","de");}).slice(0,5),"av","aviso")+"</div></div>";
  h+='<h3>Mes a mes</h3><div class="tw"><table><thead><tr><th>Mes</th><th class="r">Avisos</th><th class="r">Descargos</th><th class="r">Sin acción</th><th class="r">Total</th><th class="r">Prioridad alta</th><th class="r">Choferes</th><th class="r">Semanas</th></tr></thead><tbody>';
  ms.forEach(function(m){var M=A.meses[m];h+="<tr><td>"+esc(mayus(VEL_MESES[Number(m.slice(5,7))]))+'</td><td class="r">'+M.av+'</td><td class="r">'+M.de+'</td><td class="r">'+M.sa+'</td><td class="r"><b>'+M.n+'</b></td><td class="r">'+M.alta+'</td><td class="r">'+Object.keys(M.ch).length+'</td><td class="r">'+Object.keys(M.sem).length+"</td></tr>";});
  h+="</tbody></table></div>";
  h+='<details class="vel-det"><summary><b>Todos los choferes</b> <span>'+chs.length+"</span></summary>";
  h+='<div class="tw"><table><thead><tr><th>Chofer</th><th class="r">Avisos</th><th class="r">Descargos</th><th class="r">Sin acción</th><th class="r">Prioridad alta</th><th class="r">Semanas</th><th class="r">+80</th><th>Última semana</th></tr></thead><tbody>';
  chs.sort(function(a,b){return(b.de+b.av+b.sa-a.de-a.av-a.sa)||ordenar(a,b,"de","av");}).forEach(function(c){h+="<tr><td><b>"+esc(c.chofer)+'</b></td><td class="r">'+c.av+'</td><td class="r">'+c.de+'</td><td class="r">'+c.sa+'</td><td class="r">'+c.alta+'</td><td class="r">'+Object.keys(c.sem).length+'</td><td class="r">'+c.n80+"</td><td>"+esc(velDM(c.ult)+" al "+velDMY(velHasta(c.ult)))+"</td></tr>";});
  h+="</tbody></table></div></details></section>";});
 h+='<p class="vel-nota">Entran las semanas que Descargos cerró (todos los choferes en Cerrado). Cada acción cuenta en el mes de su fecha.'+(H.abiertas?" Semanas enviadas todavía abiertas: <b>"+H.abiertas+"</b>.":"")+"</p>";
 el.innerHTML=h;}
var VC_HIST_ART='<article class="apartado" id="vdh" data-ap="vdh" data-vel="1" hidden><header class="aph"><h1>Historial de descargos</h1><p>Resumen de lo que se terminó de gestionar: avisos y descargos por chofer y por mes. Una semana entra cuando todos sus choferes quedan en Cerrado.</p></header><div id="vdh-c"><p class="vel-nota">Leyendo…</p></div></article>';
// ── Inicio: lee los dos archivos ──
function vcIniciar(){if(!VEL||!VEL.con||!VEL.con.t)return;var v=VC={ctrl:{v:1,semanas:{}},desc:{v:1,semanas:{}},ok:false,okD:false,err:"",cola:Promise.resolve()};
 var pc=VEL.rol==="control"?vcLeer("c").then(function(x){v.ctrl=x.d;v.ok=true;},function(e){v.err=acnError(e);}):Promise.resolve();
 pc.then(function(){return vcLeer("d").then(function(x){v.desc=x.d;v.okD=true;},function(e){v.err=v.err||acnError(e);});}).then(function(){if(VC!==v)return;
  if(VEL.rol==="control"){vcPintarTodo();vcPasarNotas();}else vcPintarDescargos($("vd0-c"),true);vcPintarHistorial();});}

window.__lysi.vel=function(){return{VEL:VEL,VC:VC};};
"""
