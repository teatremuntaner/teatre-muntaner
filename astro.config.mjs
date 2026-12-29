// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';
import remarkEspacios from './plugins/remark-espacios.mjs';
import remarkTerceros from './plugins/remark-terceros.mjs';
import { fechasDeFichas, masReciente } from './src/lib/fechas-fichas.mjs';

const fichas = fechasDeFichas(['espectaculos', 'espectaculos-ca']);
// La portada enseña la cartelera: cambia cuando cambia cualquier ficha.
const fechaDe = (url) => {
  const ruta = new URL(url).pathname;
  if (ruta === '/ca/' || ruta === '/es/') return masReciente(...fichas.values());
  const slug = /\/espectaculos\/([^/]+)\/$/.exec(ruta)?.[1];
  if (!slug) return undefined;
  return masReciente(fichas.get(`espectaculos/${slug}.md`), ruta.startsWith('/ca/') && fichas.get(`espectaculos-ca/${slug}.md`));
};

// https://astro.build/config
export default defineConfig({
  site: 'https://teatremuntaner.com',
  // Netlify sirve desde la raíz. Se puede sobreescribir con SITE_BASE.
  base: process.env.SITE_BASE ?? '/',
  // Los landings de campaña y las confirmaciones de formularios son noindex:
  // no deben consumir rastreo ni aparecer en el sitemap.
  integrations: [sitemap({
    serialize: (item) => {
      const lastmod = fechaDe(item.url);
      return lastmod ? { ...item, lastmod } : item;
    },
    // La raiz "/" redirige a la portada en catalan (/ca/) desde el 09/11/2026: fuera del sitemap.
    filter: (page) => !page.includes('/landing/') && !page.includes('/aviso-recibido/') && new URL(page).pathname !== '/',
  })],
  // Las sinopsis se pegan en el gestor desde Word o Google Docs y traen espacios duros
  // y espacios delante de coma o punto. Se limpian al publicar, no en el archivo, y así
  // vale igual para la colección en catalán, que se genera sola.
  // El porqué está en plugins/remark-espacios.mjs.
  // remark-terceros: un <iframe> pegado en una sinopsis no se carga sin consentimiento (E267).
  markdown: {
    remarkPlugins: [remarkEspacios, remarkTerceros],
  },
});
