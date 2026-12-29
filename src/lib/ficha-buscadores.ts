// LO QUE LEEN DE CADA FICHA LOS BUSCADORES Y LOS ASISTENTES DE IA (29/12/2026).
// Descripción, duración y horas con su zona. Todo sale de la ficha; nada se inventa.

const HUSO = 'Europe/Madrid';

/** '2027-01-03' + '19:00' -> '2027-01-03T19:00:00+01:00'. Con la zona escrita, quien lee la
 *  hora desde fuera de España no la confunde con la suya. Sin hora, solo la fecha. */
export function inicioConZona(date: string, time?: string | null, masMinutos = 0): string {
  const h = /^(\d{1,2}):(\d{2})/.exec((time ?? '').trim());
  if (!h) return date;
  const local = new Date(`${date}T${h[1].padStart(2, '0')}:${h[2]}:00Z`);
  local.setUTCMinutes(local.getUTCMinutes() + masMinutos);
  const desfase = (d: Date) => {
    const n = new Intl.DateTimeFormat('en-US', { timeZone: HUSO, timeZoneName: 'longOffset' })
      .formatToParts(d).find((p) => p.type === 'timeZoneName')?.value ?? '';
    return /GMT([+-]\d{2}:\d{2})/.exec(n)?.[1] ?? '+00:00';
  };
  // Primera vuelta como si la hora fuera UTC; la segunda, ya con el instante de verdad.
  const aprox = desfase(local);
  const horas = Number(aprox.slice(0, 3));
  const real = desfase(new Date(local.getTime() - horas * 3600000));
  return local.toISOString().slice(0, 19) + real;
}

/** Los minutos que dura, de como se escriban en el gestor: «90», «60´», «75 min», «70 minutos
 *  (sin descanso)». null si no consta o no se entiende. */
export function minutosDe(duration?: string | null): number | null {
  const m = /^\s*(\d{2,3})\s*(?:$|[´'’]|m)/i.exec(duration ?? '');
  return m ? Number(m[1]) : null;
}

const recorta = (s: string, max: number) =>
  s.length > max ? s.slice(0, max - 1).replace(/\s+\S*$/, '').replace(/[\s,;:.]+$/, '') + '…' : s;

// Lemas que son un aviso y no cuentan de qué va el espectáculo.
const ES_AVISO = /mayores? de|majors? de|\bpromo\b|descuento|descompte|cancelad|cancel·lad|\bidioma\b|en italiano|en italià/i;
const LEMA_LARGO = 70;

/** Descripción para buscadores. Antes era el lema a secas, y con lemas como «El show sin
 *  etiquetas» o «Espectáculo para mayores de 18 años» nadie sabía de qué iba. Un lema largo se
 *  queda; uno corto va seguido de la sinopsis; un aviso cede el sitio a la sinopsis. */
export function descripcionDe(lema: string, sinopsis: string, porDefecto: string, max = 155): string {
  const aviso = ES_AVISO.test(lema) && lema.length < LEMA_LARGO;
  let texto = sinopsis.replace(/^sinopsis?\s*:\s*/i, '').trim();
  // El aviso repetido al empezar la sinopsis tampoco cuenta de qué va.
  if (aviso && texto.toLowerCase().startsWith(lema.toLowerCase())) texto = texto.slice(lema.length).replace(/^[\s.:·-]+/, '');
  if (!texto) return lema || porDefecto;
  if (!lema || aviso) return recorta(texto, max);
  if (lema.length >= LEMA_LARGO || texto.toLowerCase().startsWith(lema.toLowerCase())) {
    return lema.length >= LEMA_LARGO ? lema : recorta(texto, max);
  }
  return recorta(`${lema}${/[.!?…]$/.test(lema) ? '' : '.'} ${texto}`, max);
}

/** Quién actúa. En alguna ficha el campo «artista» lleva una descripción («impro comedia
 *  musical») y no un nombre: entonces, el título. */
export const interpreteDe = (artist: string | null | undefined, title: string) =>
  artist && /^[^\p{L}]*\p{Lu}/u.test(artist) ? artist : title;

/** El título de la página, con la ciudad si no la lleva ya. */
export const tituloConCiudad = (title: string, ciudad: string, en: string) =>
  title.toLowerCase().includes(ciudad.toLowerCase()) ? title : `${title} ${en} ${ciudad}`;
