/**
 * Tarjeta regalo del Teatre Muntaner (condiciones de Nave 8 del 21/12/2026).
 * TARJETA_REGALO_HASTA = último día de COMPRA, inclusive. A partir del día siguiente
 * desaparecen el botón del menú y el bloque de la portada, y la página /tarjeta-regalo/
 * dice que ya no está a la venta.
 * El CANJE va aparte: cada tarjeta vale 365 días desde su compra (la página de compra lo
 * muestra como «Válido hasta»), en la taquilla y en la web del Teatre Muntaner. Esos
 * textos están en src/i18n/parts/regalo.es.json y, en catalán, en ui.ca.lock.json.
 * La página de compra es permanente: en Navidad se anuncia como regalo de Navidad y luego
 * como «Regala por Enamorados». Por eso ningún texto de la web dice «de Navidad».
 */
export const TARJETA_REGALO_HASTA = '2027-12-31';
/** Página de compra en cada idioma de la web. */
export const TARJETA_REGALO_URL = {
  es: 'https://lamuntaner.entradas.plus/entradas/es/purchase-gift-card-t-regalo-t-muntaner',
  ca: 'https://lamuntaner.entradas.plus/entradas/ca/purchase-gift-card-t-regalo-t-muntaner',
} as const;
