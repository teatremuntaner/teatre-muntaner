// LAS FUNCIONES QUE YA HAN EMPEZADO SE ESCONDEN EN EL NAVEGADOR (Carlos, 01/12/2026).
//
// La web es estática: lo que sabe de las fechas es lo del día en que se compiló. Hasta ahora
// el sincronizador de Qwantic hacía un commit (y un despliegue de pago) cada vez que una
// función empezaba y Qwantic dejaba de venderla, y así la página nunca enseñaba como «a la
// venta» una función de ayer. Desde hoy ese commit ya no se hace (scripts/merece_despliegue.py):
// sale con el siguiente cambio de verdad. Para que entretanto no se vea nada pasado, cada cosa
// que depende de una función lleva en la página la fecha y la hora en que deja de valer, y el
// navegador la esconde a esa hora de Madrid:
//
//   data-hasta="AAAA-MM-DDTHH:MM"   se esconde cuando empieza esa función (una hora de la
//                                    lista, la tarjeta de la cartelera, el botón de comprar…)
//   data-desde="AAAA-MM-DDTHH:MM"   empieza oculto y aparece cuando empieza esa función
//                                    («Funciones finalizadas», cuando ya no queda ninguna)
//
// Es lo mismo que hace `isArchived` al compilar, pero con la hora: al compilar se compara por
// fecha (una función de hoy se enseña todo el día) y aquí, que sí se sabe la hora, en cuanto
// empieza. Una función sin hora vale hasta que acaba su día, como al compilar.
//
// Sin JavaScript, o en un navegador que no sabe de husos horarios, no se esconde nada: la
// página se queda como salió del despliegue, que es lo que había antes.

export type ConFecha = { date: string; time?: string | null };

/** La clave de una función, en hora de Madrid: 'AAAA-MM-DDTHH:MM'. Sin hora, 'AAAA-MM-DDT99:99',
 *  que queda detrás de cualquier hora de ese día y delante del día siguiente. Se comparan como
 *  texto: con este formato, el orden del texto es el del tiempo. */
export function claveFuncion(date: string, time?: string | null): string {
  const h = /^(\d{1,2}):(\d{2})/.exec((time ?? '').trim());
  return `${String(date).slice(0, 10)}T${h ? `${h[1].padStart(2, '0')}:${h[2]}` : '99:99'}`;
}

/** La clave de la última función de la lista: cuando empieza, ya no queda ninguna por venir.
 *  '' si no hay fechas (sin fechas no se esconde nada, como `isArchived`). */
export function ultimaFuncion(dates: ConFecha[] = []): string {
  let max = '';
  for (const s of dates) {
    if (!s?.date) continue;
    const k = claveFuncion(s.date, s.time);
    if (k > max) max = k;
  }
  return max;
}

/** Cuándo pasa a estar TODO AGOTADO aunque al compilar no lo estuviera: la clave de la última
 *  función con entradas, si detrás de ella solo quedan funciones agotadas. Con una de las 19:00
 *  a la venta y otra de las 21:00 agotada, a las 19:00 el botón de comprar tiene que pasar a
 *  «Agotado» (Codex, 01/12/2026). '' si no pasa nunca, o si ya estaba todo agotado. */
export function agotadoDesde<T extends ConFecha>(dates: T[] = [], agotada: (s: T) => boolean): string {
  let conEntradas = '';
  for (const s of dates) {
    if (!s?.date || agotada(s)) continue;
    const k = claveFuncion(s.date, s.time);
    if (k > conEntradas) conEntradas = k;
  }
  return conEntradas && ultimaFuncion(dates) > conEntradas ? conEntradas : '';
}

/** Las claves de las funciones desde `hoy`, separadas por espacios, para que el navegador rehaga
 *  el filtro «Esta semana» con la fecha de hoy y no con la del día en que se compiló la web.
 *  Todas, no solo las de unos días: la web puede pasar días sin desplegarse. */
export function clavesProximas(dates: ConFecha[] = [], hoy: string): string {
  return dates
    .filter((s) => s?.date && s.date >= hoy)
    .map((s) => claveFuncion(s.date, s.time))
    .sort()
    .join(' ');
}

/** El día `dias` días después de `iso` (AAAA-MM-DD), contando días de calendario. */
export function sumaDiasIso(iso: string, dias: number): string {
  const [a, m, d] = iso.split('-').map(Number);
  return new Date(Date.UTC(a, m - 1, d + dias)).toISOString().slice(0, 10);
}

/** Ahora, en Madrid: 'AAAA-MM-DDTHH:MM'. null si el navegador no sabe calcularlo; entonces no se
 *  esconde nada. Intl ya sabe del cambio de hora: no hay que sumar ni restar nada a mano. */
export function ahoraEnMadrid(ahora: Date = new Date()): string | null {
  try {
    const p: Record<string, string> = {};
    for (const x of new Intl.DateTimeFormat('en-GB', {
      timeZone: 'Europe/Madrid',
      year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
    }).formatToParts(ahora)) p[x.type] = x.value;
    const k = `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}`;
    return /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(k) ? k : null;
  } catch {
    return null;
  }
}

/** ¿Ha empezado ya la función de esa clave? Sin clave o sin hora, no. */
export const yaEmpezada = (clave: string | undefined | null, ahora: string | null): boolean =>
  !!clave && !!ahora && clave <= ahora;

/** Ejecuta `revisa` ahora y cada vez que la hora puede haber cambiado: al empezar cada minuto
 *  (no 60 segundos después de cargar: una página abierta a las 19:59:58 no puede enseñar la
 *  función de las 20:00 hasta las 20:00:58), al volver a la pestaña y al volver con «atrás» (la
 *  página sale de la caché del navegador tal cual). */
export function alPasarElTiempo(revisa: (ahora: string) => void): void {
  const una = () => {
    const ahora = ahoraEnMadrid();
    if (ahora) revisa(ahora);
  };
  una();
  // Los minutos de Madrid empiezan con los de UTC: los husos van en horas enteras.
  const alSiguienteMinuto = () => setTimeout(() => { una(); alSiguienteMinuto(); }, 60_000 - (Date.now() % 60_000) + 50);
  alSiguienteMinuto();
  window.addEventListener('pageshow', una);
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') una();
  });
}
