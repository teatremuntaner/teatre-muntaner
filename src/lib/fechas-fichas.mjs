// CUÁNDO CAMBIÓ CADA FICHA DE VERDAD, para el sitemap (29/12/2026). Google y Bing piden la fecha
// del último cambio real, no la hora en que se compiló. Sale del historial de git; si no se
// puede saber (sin git, o copia recortada del historial), no se pone ninguna.
import { execFileSync } from 'node:child_process';

const git = (...args) =>
  execFileSync('git', args, { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, stdio: ['ignore', 'pipe', 'ignore'] });

/** Map: 'espectaculos/clap.md' -> '2026-12-27T13:39:10Z' */
export function fechasDeFichas(carpetas) {
  const fechas = new Map();
  try {
    if (git('rev-parse', '--is-shallow-repository').trim() !== 'false') return fechas;
    let cuando = '';
    const salida = git('-c', 'core.quotepath=off', 'log', '--format=@%cI', '--name-only', '--', ...carpetas.map((c) => `src/content/${c}`));
    for (const linea of salida.split('\n')) {
      if (linea.startsWith('@')) cuando = new Date(linea.slice(1)).toISOString();
      else if (linea.endsWith('.md')) {
        const clave = linea.replace(/^.*src\/content\//, '');
        if (!fechas.has(clave)) fechas.set(clave, cuando);
      }
    }
  } catch {
    fechas.clear();
  }
  return fechas;
}

export const masReciente = (...f) => f.filter(Boolean).sort().at(-1);
