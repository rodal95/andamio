// guía: Una página de una lista de la API, con búsqueda: la usa buscar() de los servicios.
import { http } from './http';

/** De a cuántos registros muestra la lista. Se le pide lo mismo a la API (?page_size=). */
export const POR_PAGINA = 20;

/**
 * Una página de la lista: sus registros, cuántos hay en total y cuántas páginas son.
 * @template T
 * @typedef {Object} Pagina
 * @property {T[]} resultados
 * @property {number} total
 * @property {number} paginas
 */

/**
 * Pide una página de la lista (?page=) con búsqueda (?search=). La API de Django la manda por
 * páginas ({ count, results }); FastAPI, Express y Next.js full stack, entera: se corta acá.
 * @template T
 * @param {string} ruta
 * @param {string} busqueda
 * @param {number} pagina
 * @returns {Promise<Pagina<T>>}
 */
export async function pedirPagina(ruta, busqueda, pagina) {
  const parametros = new URLSearchParams({ page: String(pagina), page_size: String(POR_PAGINA) });
  if (busqueda) parametros.set('search', busqueda);
  const datos = await http.get(`${ruta}?${parametros}`);
  const resultados = Array.isArray(datos) ? datos.slice((pagina - 1) * POR_PAGINA, pagina * POR_PAGINA) : datos.results;
  const total = Array.isArray(datos) ? datos.length : datos.count;
  return { resultados, total, paginas: Math.max(1, Math.ceil(total / POR_PAGINA)) };
}
