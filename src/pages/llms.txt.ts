// Resumen de la web para asistentes de IA (llms.txt). Desde el 29/12/2026 la cartelera sale de las
// fichas: escrita a mano anunciaba espectáculos que ya no estaban. Ningún buscador ha declarado
// que use este archivo; es una ayuda barata, no sustituye a las fichas ni a los datos estructurados.
import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import { hoyEnMadrid } from '../lib/schedule';
import { ventaDe } from '../lib/disponibilidad';

const MAX = 8;
const dia = (iso: string) =>
  new Date(`${iso}T12:00:00Z`).toLocaleDateString('es-ES', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });

const ANTES = `# Teatre Muntaner

> Teatro en el Eixample de Barcelona (Carrer de Muntaner 4, 08011). Comedia, improvisación, música y teatro en castellano y en catalán. Sala histórica de Barcelona y casa del espectáculo de improvisación "Corta el Cable Rojo".

## Datos clave

- Dirección: Carrer de Muntaner 4, 08011 Barcelona, España
- Web oficial: https://teatremuntaner.com
- Teléfono: +34 614 402 738
- Entradas: https://lamuntaner.entradas.plus
- Programación: comedia, improvisación, monólogos, música y teatro (castellano y catalán)
- Alquiler de espacios para eventos y producciones

## Páginas principales

- [Cartelera y entradas](https://teatremuntaner.com/#cartelera): espectáculos actualmente en venta
- [Calendario de funciones](https://teatremuntaner.com/#calendario): todas las fechas por día
- [Guía de espacios (PDF, castellano)](https://teatremuntaner.com/assets/files/GUIADEESPACIOS_CAST.pdf)
- [Guia d'espais (PDF, català)](https://teatremuntaner.com/assets/files/GUIADESPAIS_CAT.pdf)

## Datos para máquinas

- [funciones.json](https://teatremuntaner.com/funciones.json): feed JSON con la cartelera y todas las funciones a la venta (título, fechas, horas, enlace de compra), actualizado a diario
- [Sitemap](https://teatremuntaner.com/sitemap-index.xml)
- Datos estructurados schema.org en la portada (PerformingArtsTheater) y en cada espectáculo con funciones por venir (TheaterEvent)

`;

const DESPUES = `## Espectáculo residente

- [Corta el Cable Rojo](https://www.cortaelcablerojo.com): comedia improvisada, funciones semanales en el Teatre Muntaner ([Corta el Cable Rojo Barcelona](https://www.cortaelcablerojo.com/CCRBarna.html))

## Marcas hermanas

- [Teatro Sofía](https://teatrosofia.es): teatro hermano en la Gran Vía de Madrid (Gran Vía 70)
- [Clap](https://clapshow.es): impro comedia musical en el Teatro Sofía de Madrid
- [Corta el Cable Rojo](https://www.cortaelcablerojo.com): comedia improvisada en Madrid, Barcelona y de gira por España
`;

export const GET: APIRoute = async ({ site }) => {
  const base = site ?? new URL('https://teatremuntaner.com');
  const hoy = hoyEnMadrid();
  const shows = await getCollection('espectaculos', ({ data }) => !data.draft && !data.unlisted);
  const lineas = shows
    .map((s) => ({
      s,
      futuras: s.data.dates
        .filter((x) => x.date >= hoy)
        .sort((a, b) => (a.date + (a.time ?? '')).localeCompare(b.date + (b.time ?? ''))),
    }))
    .filter((x) => x.futuras.length)
    .sort((a, b) => a.futuras[0].date.localeCompare(b.futuras[0].date))
    .map(({ s, futuras }) => {
      const d = s.data;
      const url = d.externalUrl || new URL(`espectaculos/${s.id}/`, base).href;
      const que = (d.genres.length ? d.genres.join(', ') : d.category).toLowerCase();
      const cuando = futuras.slice(0, MAX).map((f) => dia(f.date) + (f.time ? `, ${f.time}` : '') + (ventaDe(d, f.date, f.time) === 'agotada' ? ' (agotada)' : '')).join('; ');
      const resto = futuras.length > MAX ? `; y ${futuras.length - MAX} más hasta el ${dia(futuras[futuras.length - 1].date)}` : '';
      return `- [${d.title.trim()}](${url}): ${que}. Funciones: ${cuando}${resto}`;
    });
  const cartelera = `## En cartelera (a ${dia(hoy)})\n\nHoras de España. Entradas y disponibilidad, en la página de cada espectáculo.\n\n${lineas.join('\n')}\n\n`;
  return new Response(ANTES + cartelera + DESPUES, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};
