# LYSI Reportes — instrucciones para Claude

Este repositorio aloja la app de reportes de LYSI (GitHub Pages):
https://ivanglaguna2006.github.io/LYSI---REPORTES/

- `index.html`: la app (pantalla de acceso, consulta y Administración). No tiene datos.
- La pantalla de inicio tiene una **hoja por área** (pestañas bajo el título): «Administración y control», con el Informe de combustible, el Informe de mantenimiento, el Informe de velocidades y, en «Herramientas», el procesador de Declaraciones RENPRE y la Circulación nocturna; y «Taller y mantenimiento» (desde el 11/12/2026), con la herramienta «Uso de gomería». Para sumar un área se agrega una entrada en `AREAS` (`motor/app.py`) y se regenera `index.html`; las tarjetas de reporte conservan sus ids porque el JavaScript los usa tal cual.
- `originales.json`: los dos Excel del Informe de mantenimiento, **cifrados**; lo escribe `cargar_gastos.py`. La app lo baja solo cuando alguien pide el Excel original.
- `datos.json`: los reportes y los archivos fuente, **cifrados**. Nunca editarlo a mano ni reemplazarlo por otra cosa: la app deja de abrir.
- `motor/`: el código de cálculo (reglas del Prompt Maestro v4.7). Es el mismo que la app lleva adentro.
- `cargar_mes.py`: carga un mes desde acá, con el mismo resultado que la pantalla de Administración.
- `cargar_gastos.py`: carga el apartado Informe de mantenimiento a partir de los dos Excel de gastos.
- `motor/gastos.py`: pasa esos dos Excel a página, tal como están (no recalcula nada), y arma con el detalle de OS del
  mensual las pestañas «Proveedores» y «Scania por camión» (ver «Proveedores y Scania por camión»).
- `regenerar.py`: vuelve a armar Combustible con los archivos ya cargados, sin sumar ninguno. Se usa después de un cambio de software en `motor/`.
- `motor/carga.py`: la llave de carga de Combustible y la caja de sus fuentes (ver «Llave de carga de Combustible»).
- `motor/renpre.py`: el cruce de remitos contra declaraciones RENPRE (herramienta «Declaraciones RENPRE» del inicio). Corre en el navegador con Pyodide (instala `xlrd` aparte para el .xls) y también desde la consola con `control_renpre.py`.
- `control_renpre.py`: `python3 control_renpre.py <remitos.xlsx> <declaraciones.xls>` imprime el control en texto (`--html x.html` guarda la pantalla). No publica nada.
- `motor/nocturna.py`: completa la planilla de circulación nocturna (herramienta «Circulación nocturna» del inicio). Corre en el navegador con Pyodide y desde la consola con `control_nocturna.py`.
- `control_nocturna.py`: `python3 control_nocturna.py <planilla.xlsx> [salida.xlsx]` guarda `<planilla>_procesado.xlsx` validado contra el original. No publica nada.
- `motor/gomeria.py`, `control_gomeria.py`: la herramienta «Uso de gomería» (ver su sección).
- `motor/velocidades.py`, `motor/velapp.py`, `control_velocidades.py`, `cargar_velocidades.py`: el Informe de velocidades (ver su sección).
- `motor/ralenti.py`, `cargar_ralenti.py`: la pestaña «Ralentí semanal» del Informe de combustible (ver su sección).

## Informe de velocidades (semanal)

Apartado «Informe de velocidades» de Administración y control: cada lunes se carga el Detalle de Infracciones de
Filarus de la semana anterior (lunes a domingo, sin flota ni móvil, toda la flota), se controla cada +80 contra el
disco del tacógrafo y de ahí salen los avisos y descargos. Especificación: proyecto «LYSI app», documento «Informe
semanal de velocidades — Especificación para la app». Código: `motor/velocidades.py` (lectura, controles, armado de
la semana; corre también en Pyodide), `motor/velapp.py` (tarjeta, pantalla y carga desde Administración; se inyecta
en `app.py`), `control_velocidades.py` (consola, sin publicar) y `cargar_velocidades.py` (publica).

- **Export**: hoja `FilarusXls`, encabezados exactos Movil, Chofer, Flota, Fecha/Hora, Riesgo, Descripcion,
  Referencia, Lugar. Interno = lo que va entre paréntesis de Movil (`215`, `T052`); se compara por interno. De
  Descripcion salen nivel (+40/+60/+80), velocidad máx. y, en +80, la duración. `[ Seleccione Chofer ]` o vacío =
  sin chofer. Clave de evento = Movil + Fecha/Hora + Descripcion; lo repetido se descarta, nada se pisa ni se corrige.
- **Referencias para validar**: octubre 2026 = 3 653 eventos (53 de +80, de 12 choferes); semana 16–22/11/2026 =
  739 eventos (2 de +80, 479 de +60, 258 de +40).
- **Dónde queda cada cosa en `datos.json`**: `cajas.vel_base` (todos los eventos, cifrados con `adm.velocidades.kb`,
  clave fija: solo la usan los scripts y la carga desde Administración); `cajas.velocidades` (la vista de cada
  semana ya armada + conexión al repositorio privado, maestra `velocidades`, para Control y Administración);
  `cajas.vel_descargos` (solo la conexión y la llave `kd`, maestra `vel_descargos`, para Descargos). Misma
  contraseña (`adm.claves.velocidades`) para las dos cajas; permisos en `adm.usuarios`: `velocidades_control`
  y `velocidades_descargos`. Con su mail, Descargos no puede descifrar los eventos. `info.velocidades` lleva la
  lista de semanas cargadas (lunes ISO) para el tablero del inicio.
- **Historial** (pedido de Ivo): pestañas «Año AAAA» y una por mes, después de las semanas. Ranking de choferes por
  excesos (orden: +80, después +60, después +40; sin chofer va aparte), con los días de los +80 y, por chofer, un
  detalle desplegable con cada +80 (día y hora, móvil, velocidad, duración, lugar) y los días con +60/+40: es para
  saber qué día buscar en el disco del tacógrafo. Mes = fecha de cada evento; el mes en curso dice hasta qué día está
  cargado. Se arma en `V.historial()` dentro de la vista. Después de un cambio de software:
  `LYSI_LLAVE_VEL=<llave> python3 cargar_velocidades.py --rearmar --publicar`.
- **Modelos de descargo** (Word, formulario V029-R00, uno por nivel +80/+60/+40): viven en `adm.velocidades.modelos`
  (`{"80": {n, b}}`) y viajan dentro de las cajas `velocidades` y `vel_descargos`; Natalia los baja desde su pantalla y
  Control/Ivo desde la pestaña «Modelos de descargo». `sellar_con_llave` los conserva. Para cambiarlos se edita el Word
  (copia en `Escritorio\LYSI\VELOCIDADES\Modelos de descargo`) y se republica con `LYSI_ADMIN`.
- Accesos actuales: Ivo (control y descargos), Laura Godoy (control), Natalia Di Lella (descargos).
- **Equipo recordado** (decisión de Ivo): la primera vez en cada computadora o celular se entra con mail + contraseña;
  después alcanza con el mail. El navegador guarda la llave del informe (no la contraseña) en `localStorage`
  (`lysi-velocidades-equipo`, por hash de mail); deja de servir cuando cambia la contraseña del informe (rota la
  maestra) y la tarjeta tiene «Olvidar este equipo». Solo Velocidades: Combustible y Mantenimiento piden siempre.
- **Llave de carga** (`llave-carga-velocidades.txt`, en `Escritorio\LYSI\VELOCIDADES` de Ivo): `{kb, mv}` para sumar
  semanas sin la contraseña de administración (`LYSI_LLAVE_VEL=<ruta>`). No cambia accesos ni Administración. Se baja
  de nuevo desde Administración («Bajar la llave de carga») cuando cambia la contraseña del informe.
- Lo que escriben las compañeras va al repositorio privado de las acciones (`adm.acciones`), en dos archivos propios:
  `velocidades-control.json` (cifrado con `kc`: disco y detalle por evento `ev[clave]`, nota de la semana, `ok`,
  reaperturas `reab`, resumen `res` con `filas`, `quitados` y `enviado`) y `velocidades-descargos.json` (cifrado con
  `kd`: por semana `enviado`, `filas` con estado/fecha/resultado por chofer, `retirado` si Control reabrió). Cada
  registro lleva `por`/`en` y lo anterior pasa a `hist`: nada se borra. Cada escritura relee antes de guardar
  (`vcEscribir`, reintenta si dos guardan a la vez). Código en `motor/velapp.py` (funciones `vc*`).
- Circuito en la app: Laura marca Disco tacógrafo (Coincide / No coincide / Sin disco / Disco ilegible; detalle
  obligatorio si no es Coincide) en cada +80 y en las unidades top; «Informe controlado» se habilita cuando todos los +80
  tienen resultado y bloquea. Se arma la propuesta de resumen con los +80 Coincide (prioridad por chofer con
  `PARAMETROS`, reincidente = Coincide en las N semanas anteriores; «Sin disco» aparte); Laura cambia prioridad/acción,
  saca o agrega choferes con motivo, nota, y «Enviar a Descargos». Natalia ve la lista por semana (con días, velocidades,
  lugares, nota de Control y antecedentes) y registra Estado (Pendiente / En curso / Cerrado), fecha y resultado; todos
  en Cerrado = semana Cerrada. Desde el 11/12/2026 (pedido de Ivo) Descargos también cambia la prioridad (`prioD`; la de
  Control queda en `prioridad` y se muestra «Control: …» si difiere), escribe sus notas (`notaD`, debajo de la nota de
  Control) y antecedentes (`antD`, debajo de los automáticos de semanas anteriores). Todo pasa por `vcCambioDesc`
  (`VC_DESC_CAMPOS`), con `hist`; el reenvío de Control los conserva. La nota general de la semana de Control («Detalle
  de la semana», `C.nota`) está en el archivo de control, que Descargos no puede leer: viaja a `velocidades-descargos.json`
  como `notaSem {t, por, en}` al enviar, y para lo ya enviado la copia `vcPasarNotas` cuando Laura o Ivo abren el informe.
  Natalia la ve arriba de la tabla de cada semana («Nota de Control para la semana»). Con la nota viaja `pend`
  (`vcPendientes`): los +80 de la semana que no entraron a la lista, con el resultado del disco, para que Descargos sepa
  por qué una semana llega vacía. Una semana enviada sin choferes dice «Sin choferes para gestionar» / «Enviado sin
  choferes» (no «Cerrada») y no entra al historial (`vcTerminada` pide al menos un chofer).
- **Reabrir el control rearma la lista** (arreglo del 18/12/2026): antes la lista guardada (`C.res`) quedaba vieja aunque
  cambiara el disco. Ahora «Reabrir el control» la pasa a `C.resAnts` y, al volver a controlar, `vcPropuesta` arma la
  lista nueva conservando lo que Control ya había decidido (prioridad, acción, nota, agregados y sacados). Si una lista sin
  enviar no tiene a un chofer con +80 Coincide, Control ve el aviso y el botón «Rearmar la lista». Control (Laura) y Administración (mail con los dos permisos, Ivo) pueden deshacer con
  motivo: «Retirar el envío a Descargos» (vuelve a Controlado; Natalia ve «En revisión por Control» hasta que se reenvía,
  y se conservan sus estados) y «Reabrir el control» (vuelve a En control y se pueden cambiar o borrar resultados del
  disco). Cada reapertura queda en `reab` con quién, cuándo y el motivo.
  Estados: En control → Controlado → Enviado a descargos → Cerrada.
- **Chofer según el disco** (pedido de Ivo, 21/12/2026): Filarus a veces pone un +80 a nombre de otro chofer o «Sin
  chofer». Control toca el **título con el nombre del chofer** de cada grupo de +80 (texto editable, sin lista
  desplegable; Enter guarda, Esc cancela; decisión de Ivo 21/12/2026) y escribe quién manejaba según el disco: vale para
  todos los +80 del grupo. Si coincide sin importar mayúsculas con un nombre conocido se usa el ya escrito; vacío o igual al
  de Filarus = sin corrección. El título corregido queda en naranja con «Filarus: …» al lado (`vcCambioTit`). Se guarda
  en `velocidades-control.json` como `ev[clave].ch = {n, de, por, en}` por evento (lo anterior en `chist`); solo En control.
  En la app vale al momento (`vcEventos80` usa el corregido): lista para Descargos, reincidencias, candidatos a agregar y
  +80 sin confirmar; Descargos ve «en Filarus: …» en el exceso. Rankings, grupos e historial se arman en Python: `vista(base,
  p, corr)` aplica `{clave: chofer}` sobre una copia (la base no cambia; el evento guarda `ch0` = el de Filarus).
  `leer_correcciones` lee el archivo de control del repositorio privado con la conexión de la caja (token + `kc`), en
  `sellar`, `sellar_con_llave` (carga de los lunes) y en «Publicar la semana» de Administración (`velCorrecciones` →
  `VEL_ARGS`). Si no se puede leer, se publica igual con los nombres de Filarus y sale un AVISO. Mientras tanto Control ve
  el chip «N choferes corregidos: … el ranking y el historial los toman en la próxima carga».
- **Historial de descargos** (pestaña «Historial» de Natalia; «Historial de descargos» para Control/Administración): al
  quedar todos en Cerrado, la semana se firma (`cerrada` en `velocidades-descargos.json`, `vcCierre`); si se reabre un
  chofer, la firma pasa a `cierres` y la semana sale del historial hasta cerrarse de nuevo. Retiradas por Control no
  cuentan. Resumen por año, calculado en la app (`vcHistorial`): semanas cerradas y días promedio desde el envío, avisos,
  descargos, choferes (y cuántos en 3+ semanas), top 5 con más descargos y más avisos, mes a mes (mes = fecha de la
  acción, si no tiene, el lunes de la semana) y la tabla de todos los choferes. No se publica nada: sale del archivo.
- Las dos maestras rotan en cada publicación (`velSellar` en la app, `V.sellar` en Python); `publicar()` de
  Combustible también las re-sella y re-envuelve los accesos, así que un mail nuevo con permiso entra al publicar.
- Parámetros de prioridad (`V.PARAMETROS`: alta > 90 km/h o reincidente; preventivo = un solo +80 de hasta 81 km/h;
  reincidencia 4 semanas; 2 unidades top) son provisorios; los definitivos se guardan en `adm.velocidades.parametros`.

### Carga de los lunes (o a mano)

1. `git pull`.
2. Bajar el export: Filarus → Reportes → Detalle de Infracciones, Fecha Desde = lunes, Fecha Hasta = domingo,
   flota y móvil vacíos, Generar Informe → Exportar a Excel. Baja solo a Descargas como
   `DetInfracciones-AAAA-MM-DD-ADMIN.xlsx` (fecha de descarga). Guardar una copia en
   `Escritorio\LYSI\VELOCIDADES\Semana AAAA-MM-DD al AAAA-MM-DD.xlsx` (carpeta de Ivo para los exports).
3. Control, sin publicar: `LYSI_LLAVE_VEL=<ruta de la llave> python3 cargar_velocidades.py <export.xlsx> --semana AAAA-MM-DD`
   (el lunes; la llave se toma de la carpeta de Ivo con las herramientas de su PC). Sin `--semana` el archivo se reparte
   por semana (historia). Para cambiar mails o la contraseña del informe se usa `LYSI_ADMIN` (+ `LYSI_VELOCIDADES`).
4. **Sin OK de Ivo** (decisión de Ivo, 09/12/2026): si el control dice «Resultado: se puede publicar», tiene eventos y
   todos son de la semana pedida, se publica directo. Si da error de archivo, otra semana, 0 eventos o «no se puede
   publicar», no se publica y se le avisa a Ivo con el texto tal como sale. Si la semana ya está en
   `info.velocidades.semanas`, no se hace nada.
5. Publicar: `git pull` (si cambió `datos.json` desde el control, se vuelve a correr el control), repetir con
   `--publicar`, commit y push de `datos.json`. Después avisar por mail a las compañeras (Gmail de Ivo): solo que hay
   una semana nueva y cuántos +80 tiene, con el link a la app; sin nombres ni detalles. A Ivo se le manda el control
   (eventos por nivel, +80 por chofer, unidades top, datos a revisar) avisando que ya quedó publicado.
6. Si Filarus pide iniciar sesión o no responde, no se publica: se le avisa a Ivo.
7. Notas de la tarea programada: un archivo recién bajado puede dar «hardlinked» al stagearlo; se espera unos segundos y
   se reintenta. Para verificar lo publicado no se baja `datos.json` entero en Chrome (pesa ~9 MB y cuelga la pestaña):
   `fetch` con `Range: bytes=-6000` y buscar `"ultima"` dentro de `"velocidades"`.

## Ralentí semanal (pestaña del Informe de combustible)

Pedido de Ivo (03/12/2026): una pestaña dentro del Informe de combustible, publicada **cada semana**, solo de ralentí de la
flota, con seguimiento específico por unidad y el progreso de cada una. Va después de «Evaluación AAAA» en la barra de
pestañas (`data-ir="ral"`). Código: `motor/ralenti.py` (lectura, cálculo y pantalla; corre también en Pyodide) y
`cargar_ralenti.py` (consola). Especificación: proyecto «LYSI app», documento «Ralentí semanal — Especificación».

- **Fuente**: el Resumen de rendimientos de My Scania (el mismo export del mes: hoja `Informe`, encabezados en la fila 4)
  bajado de **lunes a domingo**. `periodo_archivo()` lee las fechas del encabezado; si son de otra semana, no se carga.
  Se guarda en `adm["ralenti"]["semanas"][<lunes ISO>] = {n, b, en}` y se vuelca en `<base>/ralenti/<lunes>.xlsx` para
  armar (`RA.volcar`, que usan `regenerar.py`, `cargar_mes.py`, `cargar_ralenti.py` y la app al procesar en el navegador):
  **una carga mensual no pierde las semanas**.
- **Reglas** (las mismas del ralentí del mes): el ralentí ya está dentro de los litros del motor (no se suma); % del
  consumo = litros de ralentí × 100 / litros del motor; L/h = litros / horas de ralentí; excluidas de la Regla 5 fuera;
  AE162MR / AE162MN sin puesto, con fila del par. En la semana no hay Filarus para detectar telemetría parcial: con menos
  de `RALENTI_MIN_MOTOR_L_SEMANA` (120 L) de motor la unidad queda fuera del ranking. La toma de fuerza no se muestra.
- **Pantalla**: «Semana del …» (indicadores contra la semana anterior, % del tiempo de motor contra el ideal, y ranking por
  **litros de ralentí, de mayor a menor** — pedido de Ivo 04/12/2026), «Ralentí del año vs ideal» (ver abajo), «Seguimiento por unidad»,
  «Evolución de la flota» (semana a semana + el dato de cada mes ya publicado), «Por unidad» (tabla de las últimas 12
  semanas, borde naranja = por encima de la flota esa semana, «Última vs 4 anteriores», y un desplegable por unidad con su
  gráfico contra la flota, sus semanas y sus meses) y «Semanas anteriores». Tocar una patente en la pestaña lleva a su
  desplegable (`irHist` reconoce `ral`).
- **Seguimiento** (lo decide Ivo): `adm["ralenti"]["seguimiento"][patente] = {desde: <lunes>, motivo, alta, hasta?}`. Base =
  promedio ponderado (litros / motor) de hasta 4 semanas antes de `desde`; si no hay, su primera semana. Se compara con la
  última semana cargada; que baje es mejora. Terminar un seguimiento no lo borra: pasa a «Seguimientos terminados».
- **Para revisar en taller** (pedido de Ivo 04/12/2026; primera sección de la pestaña): unidades por encima del % del consumo
  de la flota (litros de ralentí × 100 / litros del motor, total de la flota esa semana) en `ALERTA_SEMANAS` = 2 semanas seguidas
  o más, contando hacia atrás desde la última cargada. Cortan la racha: una semana que falta en la carga, la unidad sin datos,
  menos de 120 L de motor, o quedar igual o por debajo. El par AE162MR / AE162MN se evalúa junto. `ALERTA_MARGEN_PP` (hoy 0)
  permite exigir un margen sobre la flota. Etiqueta «⚠ taller» en el ranking de la última semana, en la tabla «Por unidad» y en
  el desplegable (con un recuadro). Con noviembre 2026 dan 13 (12 unidades + el par).
- **Intervenciones** (pedido de Ivo 04/12/2026; sección después de «Semana del…»): `adm["ralenti"]["intervenciones"] = [{unidad,
  fecha, motivo, alta}]` -> `<base>/ralenti/intervenciones.json`. Varias por unidad; misma unidad y fecha reemplaza. Compara el
  **L/h** (litros / horas de ralentí, ponderado) de hasta `SEMANAS_INTERV` = 4 semanas antes contra hasta 4 después; la semana de
  la intervención no cuenta. Muestra la flota en las mismas semanas y el % del consumo. Estados: sin semanas antes, esperando,
  parcial (n de 4), completa. Par gemelo: se calcula junto. Tabla + un bloque por intervención (gráfico de L/h con la marca y sus
  semanas); en el desplegable de la unidad, la lista y el gráfico de L/h. La app (`app.py`, procesar en el navegador) también
  escribe `intervenciones.json`.
- `info.ralenti = {semanas, ultima, generado}` alimenta la fila «Ralentí de la flota» del tablero del inicio.
- **Ralentí del año vs ideal** (pedido de Ivo 04/12/2026): barras Ene–Dic con el **% del tiempo de motor** de toda la flota
  (horas de ralentí × 100 / horas de motor, el mismo indicador que My Scania llama «Ralentí, % del tiempo de funcionamiento del
  motor») contra el ideal `RALENTI_IDEAL_PCT_TIEMPO` = 20 % (`config.py`). Cada mes sale del informe mensual; un mes sin publicar
  se arma con las semanas cargadas (barra rayada). `RA.anual_html()`: va en la pestaña Ralentí semanal y también en
  «Evaluación AAAA», sección «Ralentí vs ideal» (`armado.html_combustible` lo pasa a `render.anual_html`). Los meses importados
  (enero a julio 2026) no tienen Resumen de My Scania: no tienen barra.
- **Consumo real del motor** (cada mes): columnas Ralentí L y Ralentí % del motor por unidad, solo para observar (no cambian
  ningún cálculo; salen de `R["ralenti_u"]`).

### Carga semanal (lunes, la hace el chat de combustible)

1. `git pull`.
2. Bajar de My Scania el **Resumen de rendimientos** de la semana anterior: Desde = lunes, Hasta = domingo, toda la flota.
   Guardar una copia en `Escritorio\LYSI\COMBUSTIBLE\RALENTI\Semana AAAA-MM-DD.xlsx` (lunes de la semana).
3. Control, sin publicar: `LYSI_LLAVE_COMB=<ruta de la llave> python3 cargar_ralenti.py <archivo.xlsx> --semana AAAA-MM-DD`
   (la llave está en `Escritorio\LYSI\COMBUSTIBLE\llave-carga-combustible.txt`; ver «Llave de carga de Combustible»).
   Con `LYSI_ADMIN='<contraseña>'` en lugar de la llave funciona igual.
4. Mostrarle a Ivo el control tal como sale (litros, % del consumo, horas, L/h, variación contra la semana anterior, las 5
   de más ralentí, cómo van las unidades en seguimiento, las unidades **para revisar en taller** y cómo van las
   **intervenciones**) y **esperar su OK**.
5. Con su OK: repetir con `--publicar`, commit y push de `datos.json`.
6. Seguimiento, cuando Ivo lo pida: `--seguir PATENTE --desde AAAA-MM-DD --motivo "…"`, `--terminar PATENTE [--hasta …]`;
   `--ver` lista semanas, seguimientos e intervenciones; `--quitar-semana AAAA-MM-DD` saca una semana mal cargada.
   Intervención, cuando Ivo la pase: `--intervencion PATENTE --fecha AAAA-MM-DD --motivo "qué se hizo"` (fecha = el día en que
   se hizo); `--quitar-intervencion PATENTE --fecha AAAA-MM-DD`. Siempre control primero y `--publicar` con el OK.
7. Si My Scania pide iniciar sesión, no responde o el archivo es de otro período, no se publica: se le avisa a Ivo.
8. Primera vez después de este cambio de software: `LYSI_ADMIN=… python3 regenerar.py` (control) y `--publicar`, para
   que la pestaña aparezca con los datos de cada mes aunque todavía no haya semanas.

## Circulación nocturna

La herramienta no guarda datos ni pide contraseña: la persona sube el Excel de circulaciones nocturnas (encabezados en la
fila 1: Fecha, Movil, Flota, Chofer, CNFechaHoraInicio, CNFechaHoraFin, Duración, Distancia KM, Autorizado, Observaciones,
MINUTOS AUTORIZADOS, MINUTOS NO AUTORIZADOS, MINUTOS OPERATIVOS, OBSERVACIONES2; se ubican por nombre normalizado), toca
«Procesar» y se descarga el mismo archivo con el sufijo `_procesado` y cinco columnas completadas. Reglas: Observaciones =
TRAFICO si el inicio está entre 23:00:00 y 03:29:59 (cruza la medianoche), INICIO DE JORNADA en el resto, corte 03:30 estricto;
Autorizado = SI; Duración < 29 → MINUTOS AUTORIZADOS, ≥ 29 → MINUTOS OPERATIVOS; MINUTOS NO AUTORIZADOS siempre vacía; la
duración se usa tal cual (nunca fin − inicio). Filas vacías, «NO HAY REPORTE» o sin inicio/duración válidos quedan intactas.
Fuera de esas columnas nada cambia (se abre y guarda con openpyxl; se rechazan .xlsm y hojas con gráficos o imágenes) y
`verificar()` compara el resultado con el original antes de entregarlo. Cada ~15 días Ivo vuelve a subir la planilla ya
procesada con filas nuevas: se recalcula completa. La especificación está en el proyecto «LYSI app» (documento «Circulación
nocturna — Especificación»). Si Ivo pasa la planilla por acá, se corre `control_nocturna.py` y se le devuelve el archivo.

### Carga quincenal automática (pedido de Ivo, 09/12/2026)

Una tarea programada los días 1 y 16 suma la quincena anterior a la planilla acumulada y la procesa, sin que Ivo baje nada.

- **Planilla acumulada** (una sola que crece): `Escritorio\LYSI\CIRCULACION NOCTURNA\Circulacion nocturna.xlsx` en la PC de Ivo.
  Arrancó de su `CN 1.xlsx` (12/06 a 17/09/2026, cargado a mano) con el 18/09 al 30/11/2026 sumado desde Filarus.
  Antes de reemplazarla se guarda la versión anterior en `…\CIRCULACION NOCTURNA\anteriores\Circulacion nocturna hasta AAAA-MM-DD.xlsx`.
- **Fuente**: Filarus → Reportes → Circulación Nocturna. Solo deja pedir un día por vez («Inicio de Jornada»); el día pedido
  es la mañana en que termina la noche (la noche del 01/11 al 02/11 sale pidiendo el 02/11) y es la columna **Fecha** de la
  planilla. Sin flota ni móvil, «Moviles con Circulación» tildado. Duración = `CNMinutosMovimiento` (el sistema descuenta las
  detenciones: nunca fin − inicio); Distancia KM = `CNKmRecorrido` redondeado al entero, igual que el Excel de Filarus.
  Comprobado contra el export de Filarus del 02/11 y contra lo cargado a mano el 16 y 17/09.
- `nocturna_filarus.js`: se corre con Claude in Chrome (`javascript_tool`) en una pestaña de Filarus ya iniciada,
  reemplazando `__DESDE__` y `__HASTA__`. Hace el pedido de cada día por la API de la página y baja a Descargas
  `CN_filarus_<desde>_al_<hasta>.json` (sin ventana de guardar). Un día sin circulaciones viene con `filas: []`.
- `sumar_nocturna.py <planilla.xlsx> <filarus.json> <salida.xlsx>`: agrega al final los días que la planilla todavía no tiene
  (un día ya presente no se toca; sale con código 3 si no había nada nuevo), con «NO HAY REPORTE» en los días sin
  circulaciones y el formato de la última fila con datos; después corre `nocturna.procesar` sobre la planilla entera y
  `nocturna.verificar` contra la planilla con las filas sumadas. Usa el mismo código que la herramienta de la app: el resultado es
  idéntico al que da «Circulación nocturna» con la misma planilla (comprobado celda por celda, valores y formato, 09/12/2026). Imprime el resumen del período (circulaciones, TRAFICO /
  INICIO DE JORNADA, minutos autorizados y operativos, días sin reporte, los 5 choferes con más minutos operativos).
- Período de cada corrida: el día 16 va del 1 al 15 del mes; el día 1, del 16 al último día del mes anterior.
- Referencia: 18/09 al 30/11/2026 = 403 circulaciones (257 TRAFICO, 146 INICIO DE JORNADA), 2 685 min autorizados y
  20 653 operativos, 7 días sin reporte (27/09, 12/10, 18/10, 01/11, 15/11, 22/11, 29/11).
- La planilla procesada se manda por mail desde el Gmail de Ivo, adjunta, a Natalia Di Lella
  (natalia.dilella@lservicios.com.ar), cada vez que se suma una quincena completa y pasa la validación (decisión de Ivo, 09/12/2026). Si Filarus pide iniciar sesión o falla un día, no se toca la planilla: se le avisa a Ivo.

## Control RENPRE

La herramienta no guarda datos ni pide contraseña: la persona sube el Excel de remitos del mes (hoja «Remitos»,
encabezados en la fila 6, filas pendientes en amarillo; el archivo original, porque Google Drive y las
conversiones pierden los colores) y el export de transacciones del RENPRE (.xls), toca «Procesar» y el
resultado se abre como un reporte con pestañas Resumen, Con problemas, Para revisar, Bien declarados y Sin
remito. Las reglas (origen esperado por cliente, familias de producto, stopwords, aliases, tolerancia de
cantidad) están en `REGLAS` dentro de `motor/renpre.py`; la especificación completa está en el chat del
proyecto «LYSI app» (documento «Control RENPRE — Especificación del cruce remitos vs. declaraciones»).
Si Ivo pasa los dos archivos por acá, se corre `control_renpre.py` y se le muestra el texto tal como sale;
no se corrigen datos ni se toca el archivo de remitos.

## Uso de gomería (hoja «Taller y mantenimiento», pedido de Ivo 11/12/2026)

Herramienta que no guarda datos ni pide contraseña (como RENPRE): la persona sube la planilla de neumáticos del taller
y, opcional, la de servicios que factura la gomería; el resultado se abre como un reporte. La usan Ivo, Romina y José (taller).
- **Planilla del taller** (`UBICACION_DE_NEUMATICOS_….xlsx`, la lleva el taller): hoja GOMERIA (FECHA, CANTIDAD, MOVIMIENTO,
  INTERNO, PATENTE, N° ORDEN; «ANULADA» en la columna sin título que sigue = no se cuenta), BASE DE DATOS (interno, patente,
  marca, interno anterior) e HISTORIA (una fila por cubierta: estado, fuego, medida, marca, interno, fecha de montaje, L/T).
  TRACKTORES (T-TR) y TANQUES (TK-C): una fila por unidad con los números de fuego por posición (delanteras, eje motriz,
  balancín, auxilio); **verde = cubierta puesta** (explicado por Ivo; se lee el color de la celda, `_es_verde()`). BAJAS: un
  bloque de columnas por fecha («NUMERO DE BAJA dd/mm/aa», «BAJAS dd/mm/aa»; «DESCARTES» sin fecha); en algunos bloques, más abajo,
  «UNIDAD» y una fila por unidad con sus cubiertas. GOMERIA = órdenes físicas de trabajo de gomería del parque; HISTORIA = cubiertas
  con número de fuego marcado en el taller y fecha de colocación; BASE DE DATOS = unidades de la flota.
- **Servicios de la gomería** (`Escritorio\LYSI\CONTROL DE TALLER\movimiento  gomeria DEL PARQUE.xlsx`, hoja «SERVICIO GOMERIA
  ESCURRA»: N° de remito, Nº orden, fecha, trabajo, cantidad, valor unitario, total, dominio, interno). Las líneas sin fecha ni
  remito son del remito de arriba (toman su fecha). Ese archivo trae también una hoja de órdenes vieja (ene 2025 – may 2026):
  si hay dos hojas de movimientos se usa la que llega más lejos, y las otras solo sirven para saber la unidad de cada orden.
  También existe `control ORDENES Y FACTURAS (gomeria) 2026.xlsx` (ene–mar 2026, mismas columnas): se procesa igual.
- Las hojas se reconocen por los encabezados, no por el nombre. Reglas en el docstring de `motor/gomeria.py`: visita = una
  unidad en un día; «volvió» = otra visita a ≤ 30 días (`DIAS_VUELTA`); «arreglo repetido» = reparación/parche/durol/entalonado
  en las dos; los trabajos se agrupan en `TIPOS` (`tipo_trabajo()`); internos sin letra en los servicios se buscan entre Tk y Tr
  y, si no, por el número de orden en las hojas del taller; fechas sueltas muy posteriores al resto (11/12/2026 tipeado en julio)
  no se cuentan. Nada se corrige: todo lo que no se pudo leer va a «Notas sobre los datos» en el Resumen.
- Pestañas: Resumen, Por unidad, Volvieron a gomería, Por tipo de trabajo y, con servicios, Gasto y gomerías y Control de
  órdenes (cruce por N° de orden: solo desarme y arme se compara en cantidad; las órdenes de los últimos 15 días no cuentan como
  sin facturar), Cubiertas (con HISTORIA) y Ubicación y bajas (con Tractores/Tanques/Bajas): cruce por número de fuego de lo
  puesto en verde contra HISTORIA y Bajas (puesta en dos unidades, puesta y dada de baja, HISTORIA dice otra unidad o stock,
  «Rodando» sin verde). En «Por unidad» cada unidad muestra sus cubiertas por posición, las puestas en verde.
- Referencia (planilla 08-25 + servicios Escurra, procesado 11/12/2026): 02/06/2025 al 17/11/2026, 869 visitas, 215 unidades,
  1 706 desarme y arme, 104 unidades volvieron; gasto $ 36 918 000 (09/12/2024 al 06/07/2026); control 02/06/2025 al
  06/07/2026: 527 órdenes en las dos, 427 coinciden, 100 difieren, 71 sin facturar, 3 facturadas sin orden del taller;
  cubiertas 729 rodando, 160 stock, 55 recapadas; ubicación 214 unidades, 1 194 en verde, 1 230 bajas (985 con fecha);
  para revisar 61 en dos unidades, 143 puestas y dadas de baja, 129 HISTORIA dice otra cosa, 112 rodando sin verde.
- Si Ivo pasa los archivos por acá: `python3 control_gomeria.py <planilla.xlsx> [servicios.xlsx]` imprime el resumen.

## Cargar un mes cuando Ivo pasa los archivos

Ivo adjunta los cuatro archivos del mes tal como bajan de cada plataforma:
ReporteConsumos (tarjeta YPF), KmRecorridos (Filarus), Informe de combustible y Resumen de rendimientos (My Scania).

1. `git pull` de este repositorio antes de empezar (Ivo también puede publicar desde la app).
2. Copiar los cuatro archivos a una carpeta vacía, sin renombrarlos.
3. Abrir con la llave de carga (`LYSI_LLAVE_COMB=<ruta>`, ver «Llave de carga de Combustible»); si no está, pedirle a
   Ivo la contraseña de administración (`LYSI_ADMIN`). Las dos solo como variable de entorno; nunca en un archivo ni en un commit.
4. Control, sin publicar:
   `LYSI_LLAVE_COMB=<ruta de la llave> python3 cargar_mes.py AAAA-MM <carpeta>` (o `LYSI_ADMIN='<contraseña>' …`)
5. Mostrarle a Ivo el control tal como sale: km, litros, coeficiente, estados, si cierra la conciliación con YPF y la lista de unidades a investigar con su motivo. Es el checkpoint: **esperar su OK antes de publicar**.
6. Con su OK: repetir el comando con `--publicar`, y después commit y push de `datos.json` a `main`. El sitio se actualiza en uno o dos minutos.
7. Confirmarle qué meses quedaron publicados.

Requisitos de Python: pandas, openpyxl, cryptography.

## Cargar el Informe de mantenimiento (gastos y mantenimiento)

En la app el apartado se llama «Informe de mantenimiento»; tiene su propia contraseña y no toca Combustible. La app muestra los dos Excel que Ivo ya genera:
el reporte mensual (una hoja por mes, `REPORTE_MENSUAL_LYSI_...xlsx`) y el de resultados del año
(`REPORTE_RESULTADOS_LYSI_...xlsx` o `REPORTE_GENERAL_LYSI_...xlsx`), más el Excel de flota para los modelos Scania
(ver «Proveedores y Scania por camión»). Cada carga reemplaza lo anterior: van siempre los tres archivos completos.

1. `git pull`.
2. Copiar los tres Excel (mensual, resultados y flota) a una carpeta vacía.
3. Control, sin publicar: `LYSI_ADMIN='<contraseña>' python3 cargar_gastos.py <carpeta>`
4. Mostrarle a Ivo el control (el resumen de cada mes tal como figura en el Excel) y **esperar su OK**.
5. Con su OK: repetir con `--publicar`, y después commit y push de `datos.json` y `originales.json` a `main`
   (`git add datos.json originales.json`). `originales.json` son los dos Excel cifrados con la contraseña del
   apartado: es lo que la app ofrece como «Excel original».
   La primera vez, o para cambiar la contraseña del Informe, agregar `LYSI_GASTOS='<contraseña de gastos>'`.
   Si hay mails habilitados, al menos uno tiene que tener permiso de «gastos» (si no, `sellar` corta con un aviso).
6. Si el control avisa que hay hojas sin contenido, el Excel se guardó sin valores calculados: pedirle a Ivo
   que lo abra y lo guarde en Excel, y volver a cargarlo. No se publica así.

### Proveedores y Scania por camión (pedido de Ivo, 09/12/2026)

Dos pestañas más del Informe de mantenimiento, después de «Resultados del año» (`gpv` y `gsc`), armadas en
`armar_proveedores_scania()` de `motor/gastos.py`:
- **Fuentes**: del reporte mensual, cada OS de los bloques «PROVEEDOR — n OS — $…» (columnas por nombre: FECHA, OS,
  EQUIPO, TRABAJO PEDIDO, DETALLE…, TOTAL, ESTADO, RUBRO = MANTENIMIENTO / SCANIA OS / GOMERÍA / RESIDUOS) y la tabla
  «MANTENIMIENTO SCANIA POR UNIDAD» de cada mes (PATENTE, EQUIPO, KM FACTURADOS, CONTRATO). El contrato va a nombre de
  Scania Argentina S.A.U. Modelo y año: un **tercer Excel, el de flota** (`flota 2025..xlsx` de Ivo, en
  `Escritorio\LYSI\PATENTES Y KM`; se reconoce por las columnas Patente y MODELO; solo filas de marca Scania). Se busca por
  patente y, si no, por interno. Si MODELO no es un Scania se toma la Potencia; si MODELO y Potencia no coinciden (P410 /
  P420) se avisa en el camión. Sin ese Excel la pestaña sale con «Sin dato» y un aviso. El de flota no va a `originales.json`.
- **Proveedores**: total por rubro (mantenimiento, OS unidades Scania, contrato, gomería, residuos), % y OS; y mes a mes.
- **Scania por camión**: por modelo, por camión (patente, interno, modelo, año, km, contrato, OS, total) y un desplegable
  por camión, agrupado por modelo, con el contrato mes a mes y cada OS (qué se le hizo).
- **Referencia** (mensual y general al 18/11/2026): 90 proveedores, 1 584 OS, $ 1 361 576 542; Scania 67 camiones
  + 2 renglones de factura sin identificar (grupo propio, no «Sin dato»), $ 510 276 449 (contrato $ 249 697 210 ene–sep
  + OS $ 260 579 239). Con `flota 2025` quedan 13 camiones sin modelo (AH743T…, AI…, T 055–T 057).
- Las notas de crédito (renglones con total negativo) restan su monto pero **no cuentan como OS**, igual que en el Excel.
- Para cargar: los tres Excel juntos en la carpeta de `cargar_gastos.py` o en Administración.

### Pantalla del Informe de mantenimiento (09/12/2026)

- Cada página lleva como título el nombre corto de la hoja (el mismo del botón); el título largo del Excel queda debajo,
  chico (`_titulo_corto` en `motor/gastos.py`). Los meses quedan «Enero 2026», «Noviembre 2026 (parcial)»: las
  Novedades del mes leen el mes de la primera palabra del título.
- Arriba de cada página, una franja (`_franja`, clase `gfranja`): fecha de los datos (sale del nombre del Excel,
  `…_AAAA-MM-DD.xlsx`), meses parciales y meses sin factura Scania. La app le agrega «(hace N días)».
- Tablas de más de 15 filas (sin contar las de total): muestran 10 y un botón «Ver las N filas» (`plegar` en
  `motor/app.py`; solo en `.gst`). Con texto en el filtro, o abierta, se ven todas; la fila TOTAL del final siempre.
- El filtro de las tablas busca cada palabra por separado («TR 226 frenos»), en todos los informes.
- Propuesta de reorganización completa del informe (críticas y destino de cada hoja): doc «Informe de mantenimiento —
  Crítica y nueva distribución».

## Acciones por unidad y por chofer (Informe de combustible)

En «Consumo por unidad vs ideal» y en «Choferes» de cada mes hay una columna Acciones, y en la ficha de cada unidad un bloque con sus pendientes, seguimientos y hechas por mes. Todo el que entra al informe puede escribir, editar, borrar y cambiar el estado; queda firmado con su mail. Al final de las pestañas hay una hoja «Acciones» que junta todas por mes, con filtro por estado (Todas / Pendientes y seguimiento / Hechas), por tipo (Todo / Unidades / Choferes) y por mes (`acnHoja`).

- **Estados** (pedido de Ivo, 10/12/2026): Pendiente, **Seguimiento** y Hecha. Seguimiento es una anotación que acompaña a la unidad o al chofer con el paso de los meses, no algo puntual para hacer: tocar su etiqueta abre el editor (no se marca hecha con un toque) y en la hoja «Acciones» va junto con las pendientes. Las pendientes y las de seguimiento de un mes siguen apareciendo en los meses siguientes.
- **Choferes**: la acción es del chofer (`{tipo:"chofer", chofer:"APELLIDO NOMBRE"}` en lugar de `unidad`), no de la fila chofer + unidad: sale en todas sus filas y en todos los meses. Se compara el nombre en mayúsculas y sin espacios dobles (`acnCk`). «Sin ID conductor» no lleva acciones.
- Lo que una versión de la app no entiende (por ejemplo un estado nuevo) se conserva tal cual al guardar (`otros` en `acnLeer`): no se borra.

- La app es estática, así que las acciones **no** están en `datos.json`: viven en `acciones.json`, en un repositorio **privado aparte** (lo elige Ivo), cifradas con una clave propia (`k`, 64 bytes, nunca rota). La columna se agrega por JavaScript en pantalla (`acnColumna`): no cambia el HTML cifrado del informe ni hace falta regenerar nada.
- La conexión es `adm["acciones"] = {o, r, t, k}` y se configura en Administración → «Dónde se guardan las acciones». Viaja en `datos["cajas"]["acciones"]`, sellada con la llave vigente de Combustible, y **hay que re-sellarla cada vez que esa llave cambia**: lo hacen `P.sellar` (scripts) y `publicar()` (app). Sin esa caja la columna no aparece.
- El token lo reciben todos los que abren el informe, por eso tiene que servir **solo** para ese repositorio privado (fine-grained, Contents lectura y escritura). La app rechaza el repositorio de la app y los repositorios públicos.
- Cada escritura relee el archivo antes de guardar: si no abre no lo pisa, y si dos personas guardan a la vez reintenta sobre lo nuevo. La versión anterior queda en el historial del repositorio privado.
- Dar de baja a alguien de Combustible también implica **cambiar este token**, porque pudo quedárselo. Si el token vence, la app avisa y se carga uno nuevo en Administración.

## Interno al lado de la patente (pedido de Ivo, 10/12/2026)

En las oficinas se manejan con patente y número de interno: en los informes de combustible y de mantenimiento, al lado de
cada patente se ve su interno (y al lado de cada interno, su patente), salvo que la fila ya muestre los dos.

- **La lista** (Interno ↔ Patente, 188 unidades al 10/12/2026, incluye autos como AGILE, LOGAN, POLO, VW TIGUAN y PARTICULAR)
  se pega desde Excel en Administración → «Internos de la flota» y vive en `adm["flota"] = {v, l: [[interno, patente], …], en}`.
  Los internos se normalizan como `unidadDe` («Tr  160» → «TR 160», «T055» → «T 055», «Tk 043» → «TK 043»); las patentes,
  sin espacios. Patente o interno repetidos, o un renglón sin patente, frenan el guardado.
- **No es pública**: viaja en `cajas.flota_combustible` y `cajas.flota_gastos`, cifradas con la llave vigente de cada informe
  (`P.sellar_flota` en Python, `flotaSellar` en la app). Se re-sellan en cada `sellar()`/`publicar()`; la llave de carga de
  Combustible no rota la maestra, así que no las toca. «Guardar y publicar la lista» publica solo la lista (caja admin + las dos
  cajas, con las llaves vigentes), leyendo `datos.json` de GitHub en el momento (`/git/blobs`) y sin publicar si la caja admin
  cambió desde que se entró a Administración; si hay otros cambios sin publicar, la lista sale con «Publicar».
- **En pantalla** (`marcarInt`, `otroDe`, `conInt` en `motor/app.py`): atributo `data-int` en la celda (o en el `<b>` de la
  celda o del `summary`) y el interno se dibuja con `::after`, así el texto de la celda no cambia (orden, ficha, clics y
  `unidadDe` siguen igual). El buscador, el filtro de las tablas, el Excel («AE621GH · TR 226») y el título de la ficha lo
  incluyen; la ficha de una unidad junta también las filas por su interno. Velocidades no lleva la lista: su Movil ya trae los dos.

## Llave de carga de Combustible (pedido de Ivo, 09/12/2026)

Para que la carga semanal de ralentí y la del mes corran como tarea programada sin la contraseña de administración.
Código: `motor/carga.py` (Python) y `abrirBaseComb`, `admTexto`, `baseTexto`, `rotaComb`, `combLlave` en `motor/app.py`.

- **Caja de fuentes**: `adm["fuentes"]`, `adm["ajustes"]`, `adm["importados"]` y `adm["ralenti"]` ya no viven en la caja
  admin: van en `cajas.comb_base`, cifrada (gzip) con la clave fija `adm["comb_carga"]["kb"]`. La app y los scripts las
  pasan a `adm` en memoria al abrir y las separan al guardar. Si `comb_base` no existe (lo publicado antes de este cambio),
  se leen de `adm` como siempre; la primera publicación con `LYSI_ADMIN` o desde la app las pasa a la caja propia.
- **La llave** (`llave-carga-combustible.txt`, `LYSI-COMBUSTIBLE-CARGA:` + base64 de `{v, kb, mc}`): `kb` + la maestra vigente
  de Combustible. Con `LYSI_LLAVE_COMB=<ruta>`, `cargar_ralenti.py`, `cargar_mes.py` y `regenerar.py` abren las fuentes,
  arman y re-cifran Combustible con **la misma maestra**; no tocan `admin`, `accesos`, `acciones` ni los otros informes.
  No puede cambiar mails, contraseñas ni decisiones de Administración (sí las fuentes: semanas, seguimientos, meses).
  Se baja desde Administración → «Publicá» → «Bajar la llave de carga de Combustible», o con
  `LYSI_ADMIN=… python3 regenerar.py --publicar --llave-salida <ruta>`. Vive en la PC de Ivo:
  `Escritorio\LYSI\COMBUSTIBLE\llave-carga-combustible.txt`. Nunca al repositorio.
- **Rotación**: la maestra de Combustible (y `kb`) ya **no rota en cada publicación**: rota solo cuando cambia la contraseña
  del Informe de combustible o cuando se quita un mail con acceso a Combustible (`rotaComb` en la app, `carga.debe_rotar`
  en Python), que es lo que hace falta para dar de baja a alguien. Entonces la llave vieja deja de servir (el script lo
  dice) y hay que bajar la nueva. Mantenimiento sigue rotando en cada publicación; Velocidades, solo con su contraseña.
- Primera vez después de este cambio: `LYSI_ADMIN=… python3 regenerar.py` (control), después `--publicar --llave-salida <ruta>`,
  commit y push de `datos.json`, y guardar la llave en la carpeta de Ivo.

## Informe de combustible: criterios de pantalla

- **Ralentí** (`R["ralenti_u"]`, `R["ralenti"]`): todo el Resumen de My Scania del mes calendario, también unidades sin cargas de tarjeta. L/h = litros / horas de ralentí (no la columna L/h del Resumen). Ya está dentro del consumo del motor: no se suma. Telemetría parcial (criterio Regla 20) fuera de los totales y del ranking; menos de `RALENTI_MIN_MOTOR_L` (500 L) de motor fuera del ranking; AE162MR / AE162MN sin puesto, con una fila del par. Toma de fuerza no se muestra. Referencia: octubre 2026 = 5 685 L, 3,5 %, 2 566 h, 2,22 L/h; septiembre 6 087 L (sin AG812TK, parcial).
- **Choferes**: una fila por chofer y unidad. Cada tramo queda a nombre del chofer de la carga que lo cierra; coef = litros de sus tramos × 100 / km de sus tramos. Un tramo sin km suma sus litros al siguiente medido. Sin mínimo de km para rankear (decisión de Ivo). La Evaluación anual por chofer usa los mismos km y litros de tramos.
- **Historial de cargas**: todas las unidades (críticas arriba). Tocar una patente dentro de un mes lleva a su bloque (`irHist` en `motor/app.py`); el botón «Ver todos los meses» abre la ficha. Fuera de un mes se abre la ficha como siempre.

## Seguridad

- GitHub Pages sirve solo texto cifrado: `datos.json` y `originales.json` van con AES-256-CTR + HMAC-SHA256 (`motor/portal.py`). Cada caja guarda sus iteraciones en `n`; `n = 0` significa que la caja está cifrada con una **clave maestra** (64 bytes al azar), no con una contraseña.
- **Accesos por mail** (`datos.json` v3): cada reporte se cifra con su clave maestra, y en `datos["accesos"][reporte]` esa clave va envuelta, por cada mail habilitado, con PBKDF2(600 000) de `mail + "\n" + contraseña del reporte`. El id de cada acceso es un hash del mail (no queda el mail legible). El mail es parte de la llave, no un chequeo: sin mail + contraseña válidos no hay forma de descifrar nada. Los mails y permisos viven en la caja admin (`adm["usuarios"] = {mail: ["combustible","gastos"]}`, `adm["maestras"]`). Se administran desde «Quién puede entrar» en la app.
- **La maestra rota en cada publicación** (app y scripts): quien tuvo la anterior no abre lo nuevo. Excepciones: Velocidades
  rota solo cuando cambia su contraseña, y Combustible cuando cambia su contraseña o se quita un mail con acceso (así sus
  llaves de carga siguen sirviendo entre bajas). Como la contraseña del reporte es compartida, **dar de baja a alguien = quitar su mail y cambiar la contraseña del reporte** en la misma publicación. Los accesos se re-envuelven todos en cada publicación; `cargar_gastos.py` re-cifra `originales.json` con la maestra nueva y la app lo hace también (sube los dos archivos).
- Sin mails habilitados (`adm` sin `usuarios`) todo sigue en modo antiguo: solo contraseña, `v = 2`. Es el estado de lo publicado hasta octubre 2026 y la app lo abre igual.
- **La fuerza de las contraseñas sigue siendo la seguridad del sitio**: el archivo cifrado es público y se ataca sin límite de intentos. Política única en `P.fuerza` (Python) y `fuerza` (JavaScript): mínimo 14 caracteres, sin palabras previsibles ni años, estimación de entropía. La app no publica con una contraseña que no cumpla; «Generar» arma una frase de 6 palabras (`P.frase()` en consola). Los scripts avisan si la de administración es débil; una `LYSI_GASTOS` nueva débil se rechaza.
- Sesión en el navegador: los campos se vacían al entrar; al cerrar un reporte o Administración se borra todo lo descifrado de memoria; cierre automático a los 15 minutos sin actividad (también al volver de una pestaña en segundo plano). Los campos llevan `autocomplete="one-time-code"` y las marcas de los gestores de contraseñas para que no ofrezcan guardarla.
- Cambiar una contraseña o rotar la maestra no protege las versiones anteriores de `datos.json`, que quedan en el historial público del repositorio cifradas con las llaves de ese momento.
- Pendientes: Pyodide en un Web Worker aislado con integridad (SRI) y CSP; token de GitHub fine-grained acotado a este repositorio; contraseña propia por persona (haría que quitar un mail alcance para dar de baja); eventualmente una capa de acceso externa (Cloudflare Access o repositorio privado) para tener bloqueo de intentos y auditoría.

## Pantalla de carga

La cisterna animada de `motor/camion.py` (diseño elegido por Ivo, redibujado en vector: humo, ruedas, ruta y rebote por CSS; quieta con «reducir movimiento»). `construir()` en `motor/app.py` suma su CSS y una `<template id="lc-tpl">` con el dibujo. Aparece en pantalla completa mientras se abre un informe y, chica, junto al texto en toda espera de `estado()` (mensaje con «…» y sin clase: motor de cálculo de las herramientas, conexiones, publicar). Si se cambia el dibujo, regenerar `index.html`.

## Reglas

- No inventar ni corregir datos: si el control muestra un error de archivo (export equivocado, fechas de otro mes), se lo informa a Ivo y no se publica.
- Si falta alguno de los cuatro archivos, avisar cuál. Con solo cargas + Filarus el mes sirve de arranque para el siguiente, pero no se calcula completo.
- Para medir un mes tiene que estar cargado el mes anterior.
- Las decisiones de criterio (mandar una unidad a investigar por un motivo que las reglas no detectan) las toma Ivo y se registran desde Administración en la app, no acá.
- No cambiar `motor/` ni `index.html` en una carga mensual. Si hay que cambiar una regla, es un cambio de software: se hace aparte, se valida contra agosto y septiembre 2026 (484 888 km / 30,41 y 535 206 km / 30,60), se regenera `index.html` (`python3 -c "from motor import app; open('index.html','w',encoding='utf-8').write(app.cascara())"`) y, si cambia cómo se arma Combustible, se vuelve a armar lo publicado con `LYSI_ADMIN='<contraseña>' python3 regenerar.py` (control) y después `--publicar`.
- Este repositorio es público: nunca subir contraseñas, tokens ni archivos fuente sin cifrar. Los archivos de Ivo se copian a una carpeta **fuera** del repositorio, y al publicar se agrega solo lo necesario (`git add datos.json`), nunca `git add -A`.
- Antes de publicar, `git pull`: si alguien publicó desde la app mientras tanto, hay que volver a correr el control sobre la versión nueva.
- Volver atrás una publicación: `git revert` del commit de `datos.json`. Esa versión abre con las contraseñas que tenía en ese momento.
