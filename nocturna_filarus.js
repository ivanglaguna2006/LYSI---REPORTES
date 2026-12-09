// Circulación nocturna: baja de Filarus los días DESDE..HASTA y los guarda en Descargas como
// CN_filarus_<DESDE>_al_<HASTA>.json (lo lee sumar_nocturna.py).
// Se corre con Claude in Chrome (javascript_tool) en una pestaña de new.filarus.com ya iniciada, después de
// reemplazar DESDE y HASTA (AAAA-MM-DD). Hace el mismo pedido que Reportes → Circulación Nocturna con
// «Inicio de Jornada» = cada día, sin flota ni móvil y «Moviles con Circulación» tildado: un pedido por día.
const DESDE = '__DESDE__', HASTA = '__HASTA__';
const $http = angular.element(document.body).injector().get('$http');
const dias = [];
for (let d = new Date(DESDE + 'T00:00:00Z'); d <= new Date(HASTA + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + 1)) {
  const f = d.toISOString().slice(0, 10);
  const r = await $http.get('filapi/InfCirNocturna', {params: {fechaJornada: f + 'T03:00:00.000Z', flota_id: 0, movil_id: 0, soloCN: 1, toExcel: 'NO'}});
  if (!Array.isArray(r.data)) throw new Error('Filarus no devolvió una lista para ' + f);
  dias.push({fecha: f, filas: r.data.map(x => ({Movil: x.MovilEmpr_id, Flota: x.FlotaDesc, Chofer: x.ChoferNombre,
    CNFechaHoraInicio: x.CNFechaHoraInicio, CNFechaHoraFin: x.CNFechaHoraFin, Duracion: x.CNMinutosMovimiento,
    DistanciaKM: x.CNKmRecorrido}))});
}
const nombre = 'CN_filarus_' + DESDE + '_al_' + HASTA + '.json';
const a = document.createElement('a');
a.href = URL.createObjectURL(new Blob([JSON.stringify({desde: DESDE, hasta: HASTA, dias})], {type: 'application/json'}));
a.download = nombre; document.body.appendChild(a); a.click(); a.remove();
JSON.stringify({archivo: nombre, dias: dias.length, filas: dias.reduce((s, x) => s + x.filas.length, 0),
  sin_circulacion: dias.filter(x => !x.filas.length).map(x => x.fecha)});
